"""Paired retrieval benchmark with registry identifiers withheld from the ranker."""
import json
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean

from engine import rank
from intelligence import embed
from pilot.screen import ID, fetch_pinned, parse, request

# Fixed before testing. Query only the registry accession field, never an acronym.
EXTERNAL = ("NCT01179048", "NCT01131676", "NCT01730534", "NCT01032629",
            "NCT03036124", "NCT03057977", "NCT01035255", "NCT03619213")


def external_records():
    manifest = {}
    for trial in EXTERNAL:
        root = request("esearch", term=f"{trial}[si] AND journal article[pt] NOT review[pt]",
                       retmax=24, sort="pub date")
        for item in root.findall("IdList/Id"):
            manifest[item.text] = trial
    if not manifest:
        raise ValueError("No external records available")
    records = {}
    for offset in range(0, len(manifest), 80):
        batch = list(manifest)[offset:offset+80]
        root = request("efetch", id=",".join(batch), retmode="xml")
        for node in root.findall("PubmedArticle/MedlineCitation"):
            pmid = node.findtext("PMID")
            found = {value.upper() for field in node.itertext() for value in ID.findall(field)}
            if found == {manifest[pmid]} and node.find("Article/ArticleTitle") is not None:
                records[pmid] = (manifest[pmid], parse(node))
    return records


def measure(rows, labels, dense, enhanced):
    rank(rows, dense, enhanced=enhanced)
    counts = Counter(labels)
    hits = []
    for i, row in enumerate(rows):
        neighbors = [item["id"] - 1 for item in row["neighbors"]]
        assert len(set(neighbors)) == 10 and i not in neighbors
        hits.append(sum(labels[j] == labels[i] for j in neighbors))
    return {
        "precision_at_10": round(mean(hits) / 10, 4),
        "recall_at_10": round(mean(h / (counts[label] - 1) for h, label in zip(hits, labels)
                                    if counts[label] > 1), 4),
        "hits": sum(hits),
        "by_family": {label: sum(h for h, family in zip(hits, labels) if family == label)
                      for label in sorted(counts)},
    }


def evaluate(records):
    rows, labels = [], []
    for pmid, (family, report) in records.items():
        labels.append(family)
        rows.append(dict(id=len(rows)+1, title=ID.sub("", report.title),
                         abstract=ID.sub("", report.abstract), authors=";".join(sorted(report.authors)),
                         pmid=pmid, doi="", ids=[]))
    vectors = embed([row["title"] + " " + row["abstract"] for row in rows])
    matrix = vectors @ vectors.T

    def dense(texts):
        return matrix

    baseline = measure(rows, labels, dense, False)
    candidate = measure(rows, labels, dense, True)
    deltas = [hits - baseline["by_family"][family] for family, hits in candidate["by_family"].items()]
    # Exact two-sided sign-flip diagnostic. Families share a candidate pool.
    permutations = [abs(sum(d * sign for d, sign in zip(deltas, signs)))
                    for signs in product((-1, 1), repeat=len(deltas))]
    p = mean(value >= abs(sum(deltas)) for value in permutations)
    return dict(reports=len(rows), sizes=dict(Counter(labels)), previous=baseline,
                enhanced=candidate, family_flip_p=p)


if __name__ == "__main__":
    records, _, _ = fetch_pinned()
    pilot = evaluate(records)
    print("Pilot metrics", pilot, flush=True)
    external = external_records()
    assert not set(external).intersection(records)
    if len(set(family for family, _ in external.values())) < 6:
        raise ValueError("Too few independent trial families")
    validation = evaluate(external)
    print("External metrics", validation, flush=True)
    manifest = {pmid: family for pmid, (family, _) in external.items()}
    print("External manifest", json.dumps(manifest), flush=True)
    Path("/tmp/metrics.json").write_text(json.dumps(dict(pilot=pilot, external=validation,
                                                         manifest=manifest), indent=2))
