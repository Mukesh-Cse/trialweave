import csv
import io
import time
import unittest
import requests
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
AUTH = ("alice", "integration")


def create(kind, source):
    response = requests.post(BASE + "/reviews", auth=AUTH,
                             json=dict(name="Validation", kind=kind, source=source))
    response.raise_for_status()
    url = BASE + "/reviews/" + response.json()["id"]
    for _ in range(150):
        result = requests.get(url, auth=AUTH).json()
        if result["state"] != "queued":
            return url, result
        time.sleep(1)
    raise TimeoutError("Import timeout")


class Integration(unittest.TestCase):
    def test_api(self):
        url, data = create("ris", "TY  - JOUR\nTI  - Study NCT01206062\nER  -\nTY  - JOUR\nTI  - Study NCT00000620\nER  -")
        self.assertTrue(data["reports"][0]["neighbors"][0]["caution"])
        self.assertEqual(requests.get(url).status_code, 401)
        self.assertEqual(requests.get(url, auth=("bob", "other")).status_code, 404)
        decision = dict(revision=0, action="assign", studies=["SPRINT", "ACCORD"])
        endpoint = url + "/reports/1"
        self.assertEqual(requests.post(endpoint, auth=AUTH, json=decision).status_code, 200)
        self.assertEqual(requests.post(endpoint, auth=AUTH, json=decision).status_code, 409)
        rows = list(csv.DictReader(io.StringIO(requests.get(url + "/export", auth=AUTH).text)))
        self.assertEqual([r["study"] for r in rows], ["ACCORD", "SPRINT", ""])
        second = url + "/reports/2"
        conflict = dict(revision=1, action="assign", studies=["SPRINT"])
        self.assertEqual(requests.post(second, auth=AUTH, json=conflict).status_code, 422)
        conflict["reason"] = "Verified alias in test fixture"
        self.assertEqual(requests.post(second, auth=AUTH, json=conflict).status_code, 200)
        for action in ("separate", "defer"):
            change = dict(revision=conflict["revision"] + 1, action=action)
            response = requests.post(second, auth=AUTH, json=change)
            self.assertEqual(response.json()["decisions"]["2"]["action"], action)
            conflict["revision"] += 1
        self.assertEqual(create("csv", "title\nonly one")[1]["state"], "failed")

    def test_pubmed(self):
        _, data = create("pmid", "26551272,39819096,20228401,37646208")
        self.assertEqual(data["state"], "ready", data["error"])
        self.assertEqual(len(data["reports"]), 4)
        neighbors = data["reports"][0]["neighbors"]
        self.assertEqual(neighbors[0]["id"], 2)
        self.assertTrue(next(n for n in neighbors if n["id"] == 3)["caution"])
        print("Live PubMed neighbors", data["reports"][0]["neighbors"], flush=True)

    def test_browser(self):
        with sync_playwright() as driver:
            browser = driver.chromium.launch()
            page = browser.new_page(http_credentials={"username": AUTH[0], "password": AUTH[1]})
            page.set_default_timeout(10000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(BASE)
            page.fill("#name", "Reviewer workflow")
            page.select_option("#kind", "csv")
            page.fill("#source", "title,nct\nPrimary report,NCT01206062\nFollow-up,NCT01206062\nOther,NCT00000620")
            page.get_by_text("Import reports", exact=True).last.click()
            page.wait_for_selector("#workspace")
            page.get_by_text("Shared NCT01206062", exact=False).first.wait_for()
            page.get_by_text("Compare evidence", exact=True).first.click()
            page.locator("blockquote").first.wait_for(timeout=100000)
            self.assertEqual(page.locator("blockquote").count(), 2)
            page.fill("#studies", "SPRINT")
            page.click("[data-action=assign]")
            page.get_by_text("Revision 1", exact=False).wait_for()
            page.click("[data-action=undo]")
            page.get_by_text("Revision 2", exact=False).wait_for()
            page.click("#audit")
            page.wait_for_selector("#history")
            with page.expect_download() as download:
                page.click("#download")
            self.assertIn("pending", download.value.path().read_text())
            page.screenshot(path="review.png", full_page=True)
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
