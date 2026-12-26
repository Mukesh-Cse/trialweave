import requests

session = requests.Session()
session.auth = ("alice", "integration")
root = "http://127.0.0.1:8000"
reports = session.get(root + "/reviews").json()
for item in reports:
    url = root + "/reviews/" + item["id"]
    data = session.get(url).json()
    if len(data["reports"]) == 4:
        break
else:
    raise RuntimeError("Missing PubMed review")
assert "Semantic similarity" in str(data["reports"][0]["neighbors"])
endpoint = url + "/compare/1/2"
result = session.post(endpoint, json={}).json()
print("Evidence model", result["method"], result["input_tokens"], result["output_tokens"], flush=True)
assert result["method"] == "qwen2.5:0.5b"
for span in result["evidence"]:
    source = data["reports"][span["report"]-1][span["field"]]
    assert source[span["start"]:span["end"]] == span["text"]
assert session.post(endpoint, json={}).json()["cached"]
assert "trialweave_inference_seconds" in session.get(root + "/metrics").text
print("Vector ranking, grounded selection, cache and metrics passed")
