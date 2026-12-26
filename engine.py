"""Parse reports and rank neighbors. All suggestions require adjudication."""
import csv
import io
import re
from collections import Counter, defaultdict

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from pilot.screen import ID, parse, request


def identifiers(text):
    return sorted(set(ID.findall(text.upper())))


def pubmed(ids):
    if not 1 <= len(ids) <= 100 or any(not re.fullmatch(r"\d{1,9}", i) for i in ids):
        raise ValueError("Provide 1–100 numeric PMIDs")
    root = request("efetch", id=",".join(ids), retmode="xml")
    found = {}
    for item in root.findall("PubmedArticle/MedlineCitation"):
        pmid = item.findtext("PMID")
        report = parse(item)
        registry = item.findall(".//AccessionNumber")
        found[pmid] = dict(title=report.title, abstract=report.abstract, pmid=pmid,
                           authors=";".join(sorted(report.authors)),
                           nct=" ".join(node.text or "" for node in registry))
    if set(ids) != set(found):
        raise ValueError("PubMed could not resolve every identifier")
    return [found[i] for i in ids]


def ris(text):
    fields = {"TI": "title", "T1": "title", "AB": "abstract", "N2": "abstract",
              "AU": "authors", "A1": "authors", "DO": "doi", "AN": "accession",
              "N1": "nct"}
    row = defaultdict(list)
    for line in text.splitlines():
        match = re.match(r"^([A-Z0-9]{2})\s*-\s*(.*)", line)
        if not match:
            continue
        tag, value = match.groups()
        if tag == "ER":
            yield {key: ";".join(values) for key, values in row.items()}
            row.clear()
        elif tag in fields:
            row[fields[tag]].append(value)
    if row:
        raise ValueError("RIS record missing ER terminator")


def ingest(kind, text):
    text = text.lstrip("\ufeff")
    if kind == "pmid":
        rows = pubmed(re.split(r"[,\s]+", text.strip()))
    elif kind == "ris":
        rows = list(ris(text))
    else:
        rows = list(csv.DictReader(io.StringIO(text)))
    if not 2 <= len(rows) <= 500:
        raise ValueError("Import 2–500 reports")
    result = []
    for index, row in enumerate(rows, 1):
        data = {(key or "").strip().lower(): (value or "").strip()
                for key, value in row.items() if isinstance(value, str)}
        title = data.get("title", "")
        pmid = data.get("pmid", "")
        if not title or (pmid and not re.fullmatch(r"\d{1,9}", pmid)):
            raise ValueError(f"Check title and PMID on record {index}")
        abstract = data.get("abstract", "")
        title_lower = title.lower()
        role = next((name for pattern, name in [
            (r"protocol|design and rationale", "Protocol"),
            (r"follow.up|long.term", "Follow-up"),
            (r"subgroup|secondary analysis|post.hoc", "Secondary"),
            (r"correction|erratum", "Correction")
        ] if re.search(pattern, title_lower)), "Unknown")
        result.append(dict(id=index, title=title, pmid=pmid, abstract=abstract,
                           doi=data.get("doi", "").lower(), authors=data.get("authors", ""),
                           ids=identifiers(" ".join([title, abstract, data.get("nct", "")])),
                           role=role))
    return result


def trial_terms(text):
    """Keep distinctive trial acronyms, including hyphenated names and arm suffixes."""
    terms = set()
    for match in re.finditer(r"\b[A-Z][A-Z0-9]{2,}(?:[-–][A-Z0-9]+)*\b", text):
        name = match.group().replace("–", "-")
        stem = name.split("-")[0]
        if len(stem) < 4 and "-" not in name:
            continue
        if name in {"METHODS", "RESULTS", "CONCLUSIONS", "BACKGROUND", "OBJECTIVE",
                    "CONCLUSION", "DESIGN", "PURPOSE", "IMPORTANCE", "OBJECTIVES",
                    "INTERVENTIONS", "OUTCOMES", "CONTEXT", "PARTICIPANTS", "SETTING"}:
            continue
        terms.add(name)
        if len(stem) >= 4:
            terms.add(stem)
    return terms


def context_scores(rows, texts):
    """Combine exact terms, repeated phrases and coauthor evidence across the import."""
    terms = [trial_terms(text) for text in texts]
    frequencies = Counter(term for group in terms for term in group)
    authors = [set(filter(None, row["authors"].lower().split(";"))) for row in rows]
    phrases = TfidfVectorizer(ngram_range=(2, 4), sublinear_tf=True, max_features=60000,
                              stop_words="english", min_df=2)
    try:
        matrix = phrases.fit_transform(texts)
        scores = 0.6 * (matrix @ matrix.T).toarray()
    except ValueError as exc:
        if "empty vocabulary" not in str(exc) and "no terms remain" not in str(exc).lower():
            raise
        # Very short reports can have no repeated phrases.
        scores = np.zeros((len(rows), len(rows)))
    for i, group in enumerate(terms):
        for j in range(i):
            common = group & terms[j]
            specificity = max((1 - frequencies[t] / len(rows) for t in common), default=0)
            overlap = len(authors[i] & authors[j])
            weight = 0.85 * specificity + 0.42 * min(1, overlap / 3)
            scores[i, j] += weight
            scores[j, i] = scores[i, j]
    return scores, terms


def neighborhood_support(scores):
    """Reward shared strong neighbors without taking transitive closure."""
    affinities = np.maximum(scores, 0).copy()
    np.fill_diagonal(affinities, 0)
    if len(scores) > 7:
        cutoff = np.partition(affinities, -6, axis=1)[:, -6]
        affinities[affinities < cutoff[:, None]] = 0
    affinities **= 2
    norms = np.linalg.norm(affinities, axis=1, keepdims=True)
    affinities /= np.maximum(norms, 1e-8)
    return affinities @ affinities.T


def rank(rows, semantic=None, *, enhanced=True):
    texts = [ID.sub("", r["title"] + " " + r["abstract"]) for r in rows]
    matrix = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                             max_features=40000).fit_transform(["report " + t for t in texts])
    similarities = (matrix @ matrix.T).toarray()
    dense = semantic(texts) if semantic else None
    if enhanced:
        context, terms = context_scores(rows, texts)
        base = similarities if dense is None else 0.6 * similarities + 0.4 * dense
        support = neighborhood_support(base + context)
    for i, row in enumerate(rows):
        neighbors = []
        authors = set(filter(None, row["authors"].lower().split(";")))
        for j, other in enumerate(rows):
            if i == j:
                continue
            reasons = []
            score = float(similarities[i, j])
            if dense is not None:
                score = 0.6 * score + 0.4 * float(dense[i, j])
                reasons.append(f"Semantic similarity {dense[i, j]:.2f}")
            if enhanced:
                common = terms[i] & terms[j]
                if common:
                    reasons.append("Shared terms " + ", ".join(sorted(common)))
                if support[i, j] >= 0.5:
                    reasons.append("Similar neighboring reports")
                score += min(1.0, context[i, j] + 0.55 * support[i, j])
            shared = set(row["ids"]) & set(other["ids"])
            repeated = any(row[key] and row[key] == other[key] for key in ("doi", "pmid"))
            conflict = bool(row["ids"] and other["ids"] and not shared)
            multiple = max(len(row["ids"]), len(other["ids"])) > 1
            if repeated:
                reasons.append("Repeated publication identifier")
                score += 2
            if shared:
                reasons.append("Shared " + ", ".join(sorted(shared)))
                score += 1
            overlap = authors & set(other["authors"].lower().split(";"))
            if overlap:
                reasons.append(f"{len(overlap)} shared author names")
                score += min(0.25, 0.05 * len(overlap))
            if conflict:
                reasons.append("Different trial identifiers")
                score -= 2 if enhanced else 1
            if multiple:
                reasons.append("Multiple trial identifiers")
            reasons.append(f"Text similarity {similarities[i, j]:.2f}")
            neighbors.append(dict(id=other["id"], score=round(score, 5),
                                  features=[float(similarities[i, j]), float(dense[i, j]) if dense is not None else 0,
                                            min(5, len(overlap)), int(bool(shared)), int(conflict), int(repeated)],
                                  reasons=reasons, caution=conflict or multiple))
        row["neighbors"] = sorted(neighbors, key=lambda n: -n["score"])[:10]
    return rows
