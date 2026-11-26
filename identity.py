"""Exchange the job's GitHub identity for a credential scoped to this PR."""
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request


def request(url, **kwargs):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, **kwargs), timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        try:
            message = json.load(exc).get("error")
        except ValueError:
            message = None
        sys.exit(f"Codeclip connection failed ({exc.code}): {message or 'Check the repository connection in Codeclip.'}")


config = request("https://trycodeclip.com/config.json")
parts = urllib.parse.urlsplit(os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"])
query = urllib.parse.parse_qsl(parts.query) + [("audience", "https://trycodeclip.com/github-actions")]
url = urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(query)))
identity = request(url, headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
session = request(config["apiUrl"] + "/github-ci/exchange", method="POST",
                  headers={"Authorization": "Bearer " + identity["value"]}, data=b"{}")
if str(session["number"]) != os.environ["PR_NUMBER"]:
    sys.exit("The GitHub run and PR event disagree")
path = Path(os.environ["CODECLIP_CONFIG_DIR"]) / "session.json"
path.write_text(json.dumps({"service": config, "access_token": session["token"], "expires_at": session["expires"]}))
print(session["workspace"])
