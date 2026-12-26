"""Public-data feasibility screen. Run with Python 3.12 on GitHub Actions."""
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from itertools import combinations
from pathlib import Path

TRIALS = {
    "SPRINT": ("NCT01206062", "sprint"),
    "ACCORD": ("NCT00000620", "accord"),
    "ALLHAT": ("NCT00000542", "allhat"),
    "VALUE": ("NCT00140153", "value"),
}
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
ID = re.compile(r"\bNCT\d{8}\b", re.I)
WORDS = re.compile(r"[a-z]+")
STOP = set("a an and the of to with for on in at by from is are or trial study results randomized".split())


def request(endpoint, **params):
    params.update(db="pubmed", tool="trialweave_pilot")
    url = EUTILS + endpoint + ".fcgi?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        time.sleep(0.5 + attempt * 2)
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return ET.fromstring(response.read())
        except (OSError, ET.ParseError):
            if attempt == 2:
                raise


def fetch():
    """Sample by registry ID, not by whether the acronym appears in the title."""
    records = {}
    for family, (nct, _) in TRIALS.items():
        query = f'{nct}[si] AND journal article[pt] NOT review[pt]'
        root = request("esearch", term=query, retmax=24, sort="pub date")
        ids = [node.text for node in root.findall("IdList/Id")]
        if not ids:
            continue
        xml = request("efetch", id=",".join(ids), retmode="xml")
        for record in xml.findall("PubmedArticle/MedlineCitation"):
            pmid = record.findtext("PMID")
            title = record.find("Article/ArticleTitle")
            if title is None:
                continue
            registry_ids = {t.upper() for t in record.itertext() for t in ID.findall(t)}
            if registry_ids != {nct}:
                continue
            records[pmid] = (family, "".join(title.itertext()))
    return records


def tokenize(title):
    return set(WORDS.findall(ID.sub("", title).lower())) - STOP


def predict(title):
    tokens = tokenize(title)
    hits = [family for family, (_, alias) in TRIALS.items() if alias in tokens]
    return hits[0] if len(hits) == 1 else None


def evaluate(records, assign):
    predictions = {pmid: assign(title) for pmid, (_, title) in records.items()}
    tp = fp = fn = 0
    for a, b in combinations(records, 2):
        same = records[a][0] == records[b][0]
        linked = predictions[a] is not None and predictions[a] == predictions[b]
        tp += same and linked
        fp += not same and linked
        fn += same and not linked
    return {
        "assigned": sum(value is not None for value in predictions.values()),
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "recall": round(tp / (tp + fn), 4) if tp + fn else None,
    }


def main():
    records = fetch()
    counts = Counter(family for family, _ in records.values())
    result = {
        "sample": dict(counts),
        "n": len(records),
        "masked_title_alias": evaluate(records, predict),
        "pmids": {pmid: family for pmid, (family, _) in records.items()},
        "label": "single PubMed registry ID, unadjudicated",
    }
    print(json.dumps(result, indent=2))
    Path("pilot-result.json").write_text(json.dumps(result, indent=2) + "\n")
    if len(records) < 50 or len(counts) < 2:
        raise SystemExit("Insufficient eligible records")


if __name__ == "__main__":
    main()
