from engine import rank, ingest
from intelligence import rerank

rows = rank(ingest("csv", "title\nA one\nA two\nA three\nB one\nB two\nB three"))
assert not rerank(rows, {})
decisions = {str(i): {"action": "assign", "studies": ["A" if i <= 3 else "B"]} for i in range(1, 7)}
assert rerank(rows, decisions)
assert all("priority" in n for row in rows for n in row["neighbors"])
print("Review-specific logistic reranking passed")
