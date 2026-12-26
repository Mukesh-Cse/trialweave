import numpy as np

from engine import rank, ingest, trial_terms, neighborhood_support
from intelligence import rerank

rows = rank(ingest("csv", "title\nA one\nA two\nA three\nB one\nB two\nB three"))
assert not rerank(rows, {})
decisions = {str(i): {"action": "assign", "studies": ["A" if i <= 3 else "B"]} for i in range(1, 7)}
assert rerank(rows, decisions)
assert all("priority" in n for row in rows for n in row["neighbors"])
print("Review-specific logistic reranking passed")

assert "EXAMPLE" in trial_terms("EXAMPLE-BP trial")
assert not trial_terms("RESULTS METHODS")
assert np.allclose(neighborhood_support(np.eye(3)), 0)
tiny = rank(ingest("csv", "title,nct\na,NCT00000001\nb,NCT00000002"))
assert tiny[0]["neighbors"][0]["caution"]

assert len(rank(ingest("csv", "title\nApple orange\nBanana pear"))) == 2
assert not trial_terms("No acronym in this example")
