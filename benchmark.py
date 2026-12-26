"""Evaluate report retrieval separately from the study assignment pilot."""
import json
from pathlib import Path
from statistics import mean

from engine import rank
from intelligence import embed
from pilot.screen import ID, fetch_pinned


def evaluate(records, mask, hybrid=False):
    rows = []
    labels = []
    for pmid, (family, report) in records.items():
        labels.append(family)
        rows.append(dict(id=len(rows) + 1, title=ID.sub("", report.title),
                         abstract=ID.sub("", report.abstract), authors=";".join(sorted(report.authors)),
                         pmid=pmid, doi="", ids=[] if mask else [family]))
    def dense(texts):
        matrix = embed(texts)
        return matrix @ matrix.T
    rank(rows, dense if hybrid else None)
    precision, recall = [], []
    for i, row in enumerate(rows):
        neighbors = row["neighbors"]
        assert all(candidate["id"] != row["id"] for candidate in neighbors)
        hits = sum(labels[candidate["id"] - 1] == labels[i] for candidate in neighbors)
        precision.append(hits / len(neighbors))
        recall.append(hits / (labels.count(labels[i]) - 1))
    return {"precision_at_10": round(mean(precision), 4), "recall_at_10": round(mean(recall), 4)}


if __name__ == "__main__":
    records, _, _ = fetch_pinned()
    metrics = {"reports": len(records), "masked": evaluate(records, True),
               "hybrid_masked": evaluate(records, True, True),
               "identifier_control": evaluate(records, False)}
    print("Retrieval metrics", metrics)
    Path("/tmp/metrics.json").write_text(json.dumps(metrics, indent=2))
