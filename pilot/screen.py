"""Public-data feasibility screen. Run with Python 3.12 on GitHub Actions."""
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from math import log, sqrt
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

TRIALS = {
    "SPRINT": ("NCT01206062", "sprint"),
    "ACCORD": ("NCT00000620", "accord"),
    "ALLHAT": ("NCT00000542", "allhat"),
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


@dataclass(frozen=True)
class Report:
    title: str
    abstract: str
    authors: frozenset[str]


def parse(record):
    title = record.find("Article/ArticleTitle")
    if title is None:
        raise ValueError("Missing title")
    abstract = " ".join("".join(node.itertext()) for node in record.findall("Article/Abstract/AbstractText"))
    authors = frozenset(
        (author.findtext("LastName", "") + ":" + author.findtext("Initials", "")).lower()
        for author in record.findall("Article/AuthorList/Author") if author.findtext("LastName")
    )
    return Report("".join(title.itertext()), abstract, authors)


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
            records[pmid] = (family, parse(record))
    return records


def tokenize(title):
    return set(WORDS.findall(ID.sub("", title).lower())) - STOP


def predict(report):
    tokens = tokenize(report.title)
    hits = [family for family, (_, alias) in TRIALS.items() if alias in tokens]
    return hits[0] if len(hits) == 1 else None


def evaluate(records, assign):
    predictions = {pmid: assign(report) for pmid, (_, report) in records.items()}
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


ANCHORS = {
    "SPRINT": ["26551272", "34010531", "28834483"],
    "ACCORD": ["20228401", "22584134", "40685691"],
    "ALLHAT": ["12479763", "16651474"],
}
MULTI = "37646208"


def fetch_pinned():
    manifest = json.loads(Path("pilot/manifest.json").read_text())
    ids = list(manifest) + [pmid for group in ANCHORS.values() for pmid in group] + [MULTI]
    if len(set(ids)) != len(ids):
        raise ValueError("Anchor and test sets must be disjoint")
    xml = request("efetch", id=",".join(ids), retmode="xml")
    raw = {item.findtext("PMID"): item for item in xml.findall("PubmedArticle/MedlineCitation")}
    if set(raw) != set(ids):
        raise ValueError("Missing PubMed records")
    records = {}
    for pmid, family in manifest.items():
        registry_ids = {t.upper() for t in raw[pmid].itertext() for t in ID.findall(t)}
        if registry_ids != {TRIALS[family][0]}:
            raise ValueError(f"Registry evidence changed for {pmid}")
        records[pmid] = (family, parse(raw[pmid]))
    anchors = {name: [parse(raw[pmid]) for pmid in group] for name, group in ANCHORS.items()}
    return records, anchors, parse(raw[MULTI])


def features(report):
    text = ID.sub("", report.title + " " + report.abstract)
    tokens = Counter(WORDS.findall(text.lower()))
    for word in STOP:
        tokens.pop(word, None)
    for author in report.authors:
        tokens["author:" + author] = 2
    return tokens


def ranker(anchors):
    profiles = {name: [features(report) for report in group] for name, group in anchors.items()}
    corpus = [tokens for group in profiles.values() for tokens in group]
    df = Counter(term for doc in corpus for term in doc)

    def vector(tokens):
        weights = {word: (1 + log(count)) * (1 + log((1 + len(corpus)) / (1 + df[word])))
                   for word, count in tokens.items() if word in df}
        norm = sqrt(sum(w * w for w in weights.values()))
        return {word: value / norm for word, value in weights.items()} if norm else {}

    vectors = {name: [vector(doc) for doc in group] for name, group in profiles.items()}

    def assign(report):
        title = tokenize(report.title)
        if sum(alias in title for _, alias in TRIALS.values()) > 1:
            return None
        query = vector(features(report))
        scores = {}
        for name, group in vectors.items():
            similarities = [sum(w * anchor.get(term, 0) for term, w in query.items()) for anchor in group]
            scores[name] = max(similarities)
        best, runner_up = sorted(scores, key=scores.get, reverse=True)[:2]
        if scores[best] < 0.18 or scores[best] - scores[runner_up] < 0.06:
            return None
        return best

    return assign


def main():
    records, anchors, multi = fetch_pinned()
    assign = ranker(anchors)
    results = {
        "sample": dict(Counter(family for family, _ in records.values())),
        "n": len(records),
        "masked_title_alias": evaluate(records, predict),
        "masked_anchor_tfidf": evaluate(records, assign),
        "multi_trial_deferred": assign(multi) is None,
        "decisions": {pmid: assign(report) for pmid, (_, report) in records.items()},
        "label": "single PubMed registry ID, unadjudicated",
    }
    print(json.dumps(results, indent=2))
    Path("pilot-result.json").write_text(json.dumps(results, indent=2) + "\n")
    if not results["multi_trial_deferred"]:
        raise SystemExit("Multi-trial paper incorrectly assigned")


if __name__ == "__main__":
    main()
