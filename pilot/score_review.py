"""Score a completed counterbalanced pilot against independently adjudicated memberships."""
import csv
import json
import sys
from itertools import combinations
from statistics import mean


def score(rows):
    groups = {}
    seen = set()
    for row in rows:
        key = (row["batch"], row["condition"])
        if key[1] not in {"manual", "assisted"} or not row["pmid"]:
            raise ValueError("Invalid batch entry")
        unique = (*key, row["pmid"])
        if unique in seen:
            raise ValueError("Duplicate observation")
        seen.add(unique)
        truth = set(filter(None, row["reference"].split("|")))
        decision = set(filter(None, row["decision"].split("|")))
        seconds = float(row["seconds"])
        if not truth or not 0 < seconds < 86400:
            raise ValueError("Missing adjudication or invalid duration")
        groups.setdefault(key, {})[row["pmid"]] = (truth, decision, seconds)
    results = []
    for batch in sorted({key[0] for key in groups}):
        manual = groups.get((batch, "manual"), {})
        assisted = groups.get((batch, "assisted"), {})
        if len(manual) < 2 or manual.keys() != assisted.keys():
            raise ValueError("Unmatched batch")
        if any(manual[k][0] != assisted[k][0] for k in manual):
            raise ValueError("Inconsistent reference labels")
        record = {"batch": batch}
        for name, records in (("manual", manual), ("assisted", assisted)):
            false_links = missed = 0
            for (a, x, _), (b, y, _) in combinations(records.values(), 2):
                false_links += bool(x & y) and not bool(a & b)
                missed += bool(a & b) and not bool(x & y)
            record[name] = dict(minutes_per_100=mean(r[2] for r in records.values()) * 100 / 60,
                                false_links=false_links, missed_links=missed,
                                unresolved=sum(not row[1] for row in records.values()))
        results.append(record)
    if not results:
        raise ValueError("Empty evaluation")
    return results


if __name__ == "__main__":
    with open(sys.argv[1], newline="", encoding="utf-8-sig") as source:
        print(json.dumps(score(csv.DictReader(source)), indent=2))
