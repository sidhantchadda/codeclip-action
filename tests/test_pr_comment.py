import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


script = Path(__file__).resolve().parents[1] / "pr-comment.py"
spec = importlib.util.spec_from_file_location("pr_comment", script)
comments = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comments)


class PullRequestCommentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name) / "output"
        env = patch.dict(os.environ, {
            "GITHUB_OUTPUT": str(self.output),
            "GITHUB_STEP_SUMMARY": str(Path(tmp.name) / "summary"),
            "GITHUB_REPOSITORY": "example/repo",
            "PR_NUMBER": "12",
        })
        env.start()
        self.addCleanup(env.stop)
        self.url = "https://trycodeclip.com/c/Ab34Cd"
        self.started = json.dumps({"type": "started", "clip_url": self.url})

    def test_comment_is_published_before_investigation_finishes(self):
        for existing, verb, route in [
            ("", "POST", "repos/example/repo/issues/12/comments"),
            ("123\n", "PATCH", "repos/example/repo/issues/comments/123"),
        ]:
            with self.subTest(verb=verb), patch.object(subprocess, "check_output", return_value=existing), patch.object(subprocess, "run") as gh:
                def events():
                    yield self.started
                    self.assertIn(verb, gh.call_args.args[0])
                    self.assertIn(route, gh.call_args.args[0])
                    yield '{"type":"submitted"}'

                comments.consume(events())
                self.assertIn(self.url, self.output.read_text())
                gh.assert_called_once()

    def test_comment_failure_still_allows_report_submission(self):
        drained = []
        def events():
            yield self.started
            drained.append(True)
            yield '{"type":"submitted"}'

        with patch.object(comments, "publish", side_effect=subprocess.CalledProcessError(1, "gh")):
            with self.assertRaisesRegex(RuntimeError, "job summary"):
                comments.consume(events())
        self.assertTrue(drained)
