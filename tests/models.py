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

other = ("bob", "other")
members = url + "/members"
response = session.post(members, json={"reviewers": ["bob"], "revision": 0})
assert response.status_code == 200, response.text
assert requests.get(url, auth=other).status_code == 200
assert requests.post(members, auth=other, json={"reviewers": [], "revision": 1}).status_code == 403
assert requests.post(url + "/reports/1", auth=other,
                     json={"revision": 1, "action": "assign", "studies": ["SPRINT"]}).ok
assert session.get(url + "/history").json()[0]["actor"] == "bob"
assert session.post(members, json={"reviewers": [], "revision": 2}).ok
assert requests.get(url + "/export", auth=other).status_code == 404
print("Grant, decision attribution, owner controls and revocation passed")
