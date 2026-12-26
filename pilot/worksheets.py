"""Prepare two matched batches for a counterbalanced human feasibility study."""
import csv
import json
import random
from pathlib import Path


def generate(data, output):
    labels = json.loads(Path("pilot/manifest.json").read_text())
    predictions = data["baseline_decisions"]
    if set(labels) != set(predictions):
        raise ValueError("Incomplete pilot predictions")
    rng = random.Random(217)
    batches = [[], []]
    for family in sorted(set(labels.values())):
        for covered in (True, False):
            ids = sorted(pmid for pmid in labels if labels[pmid] == family
                         and (predictions[pmid] is not None) == covered)
            rng.shuffle(ids)
            for i, pmid in enumerate(ids):
                batches[(i + int(len(batches[0]) > len(batches[1]))) % 2].append(pmid)
    if set(batches[0]) & set(batches[1]) or sum(map(len, batches)) != len(labels):
        raise ValueError("Invalid allocation")
    output.mkdir(exist_ok=True)
    for name, ids in zip(("A", "B"), batches):
        rng.shuffle(ids)
        for condition in ("manual", "assisted"):
            with (output / f"{name}-{condition}.csv").open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["pmid", "source", "suggestion", "reviewer_assignment", "evidence", "reason"])
                for pmid in ids:
                    hint = predictions[pmid] if condition == "assisted" else ""
                    writer.writerow([pmid, f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/", hint, "", "", ""])
    print("Worksheet counts", [len(batch) for batch in batches])


if __name__ == "__main__":
    generate(json.loads(Path("pilot-result.json").read_text()), Path("worksheets"))
