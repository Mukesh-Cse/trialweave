import csv
import io
import logging
import threading
from contextlib import asynccontextmanager
from typing import Literal
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from fastapi.responses import RedirectResponse
from identity import reviewer, accounts, subjects, issuer, configure, basic
from pydantic import BaseModel, Field

from fastapi import Request
from prometheus_client import generate_latest, Histogram, CONTENT_TYPE_LATEST
from intelligence import compare, initialize, similarities, rerank, MODEL
from engine import ingest, rank

log = logging.getLogger("uvicorn.error")


def db():
    return psycopg.connect(row_factory=dict_row)


def process():
    with db() as conn:
        job = conn.execute("""SELECT * FROM reviews WHERE state='queued'
            ORDER BY created FOR UPDATE SKIP LOCKED LIMIT 1""").fetchone()
        if not job:
            return False
        try:
            rows = rank(ingest(job["kind"], job["source"]), lambda texts: similarities(conn, job["id"], texts))
        except Exception as exc:
            message = str(exc) if isinstance(exc, ValueError) else "Import failed. Retry later."
            log.warning("import_failed id=%s type=%s", job["id"], type(exc).__name__)
            conn.execute("UPDATE reviews SET state='failed', error=%s WHERE id=%s",
                         (message, job["id"]))
        else:
            conn.execute("UPDATE reviews SET state='ready', reports=%s, source='' WHERE id=%s",
                         (Jsonb(rows), job["id"]))
            log.info("import_ready id=%s reports=%d", job["id"], len(rows))
        return True


def worker(stop):
    while not stop.is_set():
        try:
            if not process():
                stop.wait(0.7)
        except Exception:
            log.exception("Worker failed")
            stop.wait(3)


@asynccontextmanager
async def lifespan(app):
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS reviews (
            id uuid PRIMARY KEY, owner text NOT NULL, name text NOT NULL,
            kind text NOT NULL, source text NOT NULL, state text DEFAULT 'queued',
            error text, created timestamptz DEFAULT now(), reports jsonb DEFAULT '[]',
            decisions jsonb DEFAULT '{}', revision integer DEFAULT 0)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS events (
            review uuid REFERENCES reviews, revision integer, report integer,
            actor text, previous jsonb, decision jsonb, at timestamptz DEFAULT now(),
            PRIMARY KEY(review,revision))""")
        conn.execute("ALTER TABLE reviews ADD COLUMN IF NOT EXISTS members text[] DEFAULT '{}' NOT NULL")
        initialize(conn)
    stop = threading.Event()
    thread = threading.Thread(target=worker, args=(stop,), daemon=True)
    thread.start()
    yield
    stop.set()
    thread.join(timeout=3)


app = FastAPI(lifespan=lifespan)
configure(app)


latency = Histogram("trialweave_request_seconds", "HTTP duration", ["method"])


@app.middleware("http")
async def measure(request: Request, call_next):
    if request.method == "POST" and request.headers.get("sec-fetch-site") == "cross-site":
        return Response(status_code=403)
    with latency.labels(request.method).time():
        response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/metrics")
def metrics(owner=Depends(reviewer)):
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


class Import(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    kind: Literal["csv", "ris", "pmid"]
    source: str = Field(min_length=1, max_length=3000000)
    id: UUID = Field(default_factory=uuid4)


class Decision(BaseModel):
    revision: int
    action: Literal["assign", "defer", "undo", "separate"]
    studies: list[str] = Field(default_factory=list, max_length=10)
    role: Literal["Primary", "Secondary", "Follow-up", "Protocol", "Correction", "Unknown"] = "Unknown"
    reason: str = Field(default="", max_length=1000)


def get_review(conn, key, owner, lock=False):
    query = "SELECT * FROM reviews WHERE id=%s AND (owner=%s OR %s=ANY(members))"
    row = conn.execute(query + (" FOR UPDATE" if lock else ""), (key, owner, owner)).fetchone()
    if not row:
        raise HTTPException(404, "Review unavailable")
    row.pop("source")
    row["can_share"] = row["owner"] == owner
    row["learned"] = rerank(row["reports"], row["decisions"])
    return row


@app.get("/")
def home(request: Request, credentials=Depends(basic)):
    if issuer and request.session.get("subject") not in subjects:
        return RedirectResponse("/login")
    reviewer(request, credentials)
    return FileResponse("index.html")


@app.get("/health")
def health():
    with db() as conn:
        conn.execute("SELECT 1")
    return {"ok": True}


@app.get("/reviews")
def listing(owner=Depends(reviewer)):
    with db() as conn:
        return conn.execute("""SELECT id,name,state,revision FROM reviews
            WHERE owner=%s OR %s=ANY(members) ORDER BY created DESC""", (owner, owner)).fetchall()


@app.post("/reviews", status_code=202)
def create(data: Import, owner=Depends(reviewer)):
    with db() as conn:
        conn.execute("""INSERT INTO reviews(id,owner,name,kind,source) VALUES(%s,%s,%s,%s,%s)
            ON CONFLICT DO NOTHING""", (data.id, owner, data.name, data.kind, data.source))
        return get_review(conn, data.id, owner)


@app.get("/reviews/{key}")
def detail(key: UUID, owner=Depends(reviewer)):
    with db() as conn:
        return get_review(conn, key, owner)


@app.get("/reviews/{key}/history")
def history(key: UUID, owner=Depends(reviewer)):
    with db() as conn:
        get_review(conn, key, owner)
        return conn.execute("SELECT * FROM events WHERE review=%s ORDER BY revision DESC",
                            (key,)).fetchall()


@app.post("/reviews/{key}/reports/{number}")
def decide(key: UUID, number: int, data: Decision, owner=Depends(reviewer)):
    with db() as conn:
        row = get_review(conn, key, owner, True)
        if row["revision"] != data.revision:
            raise HTTPException(409, "Review changed. Reload before saving.")
        if not 1 <= number <= len(row["reports"]):
            raise HTTPException(404, "Unknown report")
        decisions = row["decisions"]
        before = decisions.get(str(number))
        if data.action == "undo":
            event = conn.execute("""SELECT previous FROM events WHERE review=%s AND report=%s
                ORDER BY revision DESC LIMIT 1""", (key, number)).fetchone()
            if not event:
                raise HTTPException(409, "No prior decision")
            after = event["previous"]
        else:
            studies = sorted(set(s.strip() for s in data.studies if s.strip()))
            if data.action == "assign" and (not studies or any(len(s) > 80 for s in studies)):
                raise HTTPException(422, "Enter a study name of 1–80 characters")
            current_ids = set(row["reports"][number - 1]["ids"])
            if data.action == "assign" and current_ids and not data.reason.strip():
                for other in row["reports"]:
                    if other["id"] == number or not other["ids"]:
                        continue
                    assigned = decisions.get(str(other["id"]), {}).get("studies", [])
                    if set(studies).intersection(assigned) and current_ids.isdisjoint(other["ids"]):
                        raise HTTPException(422, "Different trial IDs. Record a reason to confirm this assignment.")
            after = dict(action=data.action, studies=studies if data.action == "assign" else [],
                         role=data.role, reason=data.reason)
        if after is None:
            decisions.pop(str(number), None)
        else:
            decisions[str(number)] = after
        conn.execute("INSERT INTO events(review,revision,report,actor,previous,decision) VALUES(%s,%s,%s,%s,%s,%s)",
                     (key, data.revision + 1, number, owner, Jsonb(before), Jsonb(after)))
        conn.execute("UPDATE reviews SET revision=revision+1, decisions=%s WHERE id=%s",
                     (Jsonb(decisions), key))
        return get_review(conn, key, owner)


def safe(value):
    text = str(value)
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


@app.get("/reviews/{key}/export")
def export(key: UUID, owner=Depends(reviewer)):
    with db() as conn:
        row = get_review(conn, key, owner)
    if row["state"] != "ready":
        raise HTTPException(409, "Review unavailable")
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["revision", "report", "title", "pmid", "doi", "registry_mentions",
                     "status", "study", "role", "reason"])
    for report in row["reports"]:
        decision = row["decisions"].get(str(report["id"]), {})
        for study in decision.get("studies") or [""]:
            writer.writerow(map(safe, [row["revision"], report["id"], report["title"],
                report["pmid"], report["doi"], " ".join(report["ids"]),
                decision.get("action", "pending"), study, decision.get("role", ""),
                decision.get("reason", "")]))
    return Response(stream.getvalue(), media_type="text/csv", headers={
        "Content-Disposition": f'attachment; filename="review-{key}-v{row["revision"]}.csv"'})


@app.post("/reviews/{key}/compare/{first}/{second}")
def evidence(key: UUID, first: int, second: int, owner=Depends(reviewer)):
    with db() as conn:
        row = get_review(conn, key, owner)
        if first == second or min(first, second) < 1 or max(first, second) > len(row["reports"]):
            raise HTTPException(422, "Select two different reports")
        params = (key, first, second, MODEL)
        stored = conn.execute("""SELECT result FROM evidence WHERE review=%s AND first_id=%s
            AND second_id=%s AND model=%s""", params).fetchone()
        if stored:
            return dict(cached=True, **stored["result"])
        result = compare(row["reports"][first-1], row["reports"][second-1])
        if result["method"] == MODEL:
            conn.execute("INSERT INTO evidence VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                         (*params, Jsonb(result)))
        return dict(cached=False, **result)


class Members(BaseModel):
    reviewers: list[str] = Field(max_length=50)
    revision: int


@app.post("/reviews/{key}/members")
def share(key: UUID, data: Members, owner=Depends(reviewer)):
    with db() as conn:
        row = get_review(conn, key, owner, True)
        if not row["can_share"]:
            raise HTTPException(403, "Only the review owner can change membership")
        if row["revision"] != data.revision:
            raise HTTPException(409, "Reload the latest review")
        available = set(subjects.values()) if issuer else set(accounts)
        names = sorted(set(data.reviewers) - {owner})
        if not set(names) <= available:
            raise HTTPException(422, "Unknown reviewer")
        conn.execute("UPDATE reviews SET members=%s, revision=revision+1 WHERE id=%s", (names, key))
        conn.execute("""INSERT INTO events(review,revision,report,actor,previous,decision)
            VALUES(%s,%s,0,%s,%s,%s)""", (key, data.revision+1, owner,
            Jsonb({"members": row["members"]}), Jsonb({"members": names})))
        return get_review(conn, key, owner)
