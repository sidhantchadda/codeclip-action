"""Publish the reservation immediately, then drain the remaining CLI events."""
import json
import os
import re
import subprocess
import sys


def publish(url):
    route = f"repos/{os.environ['GITHUB_REPOSITORY']}/issues/{int(os.environ['PR_NUMBER'])}/comments"
    body = f"<!-- codeclip-pr-video -->\n[Watch the Codeclip for this PR]({url}) · This link shows progress while the video is being generated."
    query = '.[] | select(.user.login == "github-actions[bot]" and (.body | startswith("<!-- codeclip-pr-video -->"))) | .id'
    ids = subprocess.check_output(["gh", "api", "--paginate", route, "--jq", query], text=True).splitlines()
    if ids:
        route = f"repos/{os.environ['GITHUB_REPOSITORY']}/issues/comments/{int(ids[0])}"
    subprocess.run(["gh", "api", "--silent", "-X", "PATCH" if ids else "POST", route, "-f", f"body={body}"], check=True)


def consume(events):
    started = False
    error = None
    for line in events:
        event = json.loads(line)
        if event.get("type") != "started" or started:
            continue
        url = event.get("clip_url", "")
        if not re.fullmatch(r"https://trycodeclip\.com/c/[a-zA-Z0-9]{6}", url):
            raise ValueError("Invalid Codeclip URL")
        started = True
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print(f"clip_url={url}", file=output)
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
            print(f"[Open the PR clip]({url})", file=summary)
        try:
            publish(url)
        except subprocess.SubprocessError as exc:
            # Let the producer finish submitting the report even if commenting fails.
            error = exc
    if error:
        raise RuntimeError("Could not post the PR comment. The clip link is in the job summary.") from error
    if not started:
        raise RuntimeError("Codeclip did not reserve a clip")


if __name__ == "__main__":
    consume(sys.stdin)
