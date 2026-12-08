"""Tests of todo: python3 -m unittest -q (from the project folder)."""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import todo  # noqa: E402


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = todo.main(list(argv))
    return rc, out.getvalue()


class TodoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["TODO_DATA"] = os.path.join(self.tmp.name, "todo.json")

    def tearDown(self):
        os.environ.pop("TODO_DATA", None)
        self.tmp.cleanup()

    def test_add_and_list(self):
        run("add", "buy bread")
        run("add", "call back")
        rc, out = run("list")
        self.assertEqual(rc, 0)
        self.assertIn("[ ] 1. buy bread", out)
        self.assertIn("[ ] 2. call back", out)

    def test_done(self):
        run("add", "buy bread")
        rc, out = run("done", "1")
        self.assertEqual(rc, 0)
        self.assertIn("[x] 1. buy bread", out)

    def test_done_missing(self):
        with contextlib.redirect_stderr(io.StringIO()):
            rc, _ = run("done", "7")
        self.assertEqual(rc, 1)

    def test_created_is_stored(self):
        item = todo.add("x")
        self.assertRegex(item["created"], r"^\d{4}-\d{2}-\d{2}$")

    def test_health(self):
        rc, out = run("--health")
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith("ok "))


if __name__ == "__main__":
    unittest.main()
