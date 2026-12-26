"""Check persistence and rollback of an interrupted claim on an ephemeral CI stack."""
import subprocess
import time
import uuid

import requests

base = "http://127.0.0.1:8000/reviews"
auth = ("alice", "integration")


def compose(*args, **kwargs):
    return subprocess.run(["docker", "compose", *args], check=True, **kwargs)


def sql(statement):
    compose("exec", "-T", "db", "psql", "-U", "postgres", "-v", "ON_ERROR_STOP=1",
            input=statement, text=True)


previous = requests.get(base, auth=auth).json()
saved = next(item for item in previous if item["revision"] == 4)
key = uuid.uuid4()
compose("stop", "api")
sql(f"""INSERT INTO reviews(id, owner, name, kind, source)
        VALUES ('{key}', 'alice', 'Recovery', 'csv', E'title\\nFirst\\nSecond');
        BEGIN;
        SELECT id FROM reviews WHERE id='{key}' FOR UPDATE SKIP LOCKED;
        UPDATE reviews SET state='failed' WHERE id='{key}';
        ROLLBACK;""")
compose("start", "api")
for _ in range(40):
    try:
        result = requests.get(f"{base}/{key}", auth=auth, timeout=2)
        if result.ok and result.json()["state"] == "ready":
            break
    except requests.RequestException:
        pass
    time.sleep(1)
else:
    raise TimeoutError("Queued import failed to recover")
assert len(result.json()["reports"]) == 2
history = requests.get(f"{base}/{saved['id']}/history", auth=auth).json()
assert [event["revision"] for event in history] == [4, 3, 2, 1]
print("Recovery check passed. Rolled-back claim retried and all revisions persisted.")
