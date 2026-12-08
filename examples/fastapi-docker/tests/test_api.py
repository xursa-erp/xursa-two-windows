"""Checks of the example API. They run INSIDE the stand container (scripts/check.sh), against the running service."""
import json
import unittest
import urllib.error
import urllib.request

BASE = "http://localhost:8000"


def call(path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


class ApiTest(unittest.TestCase):
    def test_1_health(self):
        self.assertEqual(call("/health"), (200, {"status": "ok"}))

    def test_2_add_and_list(self):
        before = call("/items")[1]["items"]
        status, body = call("/items", {"title": "buy milk"})
        self.assertEqual(status, 201)
        self.assertEqual(body["items"], before + ["buy milk"])
        self.assertEqual(call("/items")[1]["items"], before + ["buy milk"])

    def test_3_bad_request(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            call("/items", {})
        self.assertEqual(caught.exception.code, 422)


if __name__ == "__main__":
    unittest.main()
