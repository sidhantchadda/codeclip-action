"""Resolve one immutable asset from the same stable release channel as codeclip check-update."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import urllib.request

REPO = "sidhantchadda/homebrew-codeclip"
ASSET = "codeclip-linux-x64.tar.gz"


def resolve(release):
    tag = release["tag_name"]
    if release["draft"] or release["prerelease"] or not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError("Invalid stable CLI release")
    asset, = [a for a in release["assets"] if a["name"] == ASSET]
    url = f"https://github.com/{REPO}/releases/download/{tag}/{ASSET}"
    if asset["browser_download_url"] != url or not re.fullmatch(r"sha256:[0-9a-f]{64}", asset["digest"] or ""):
        raise ValueError("Invalid CLI release asset")
    return tag, url, asset["digest"][7:]


def main():
    release = json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/releases/latest"]))
    tag, url, digest = resolve(release)
    folder = Path(tempfile.mkdtemp(prefix="codeclip-cli-", dir=os.environ["RUNNER_TEMP"]))
    archive = folder / ASSET
    subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location", "--proto", "=https", "--proto-redir", "=https", "--retry", "3", url, "-o", str(archive)], check=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
        raise ValueError("Downloaded CLI does not match the release digest")
    binary = folder / "codeclip"
    with tarfile.open(archive, "r:gz") as tar:
        member = tar.getmember("codeclip")
        if not member.isfile():
            raise ValueError("Missing CLI executable")
        binary.write_bytes(tar.extractfile(member).read())
    binary.chmod(0o700)
    version = subprocess.check_output([str(binary), "--version"], text=True).strip()
    if version != "codeclip " + tag[1:]:
        raise ValueError("CLI binary version differs from the release tag")
    print(version)
    with open(os.environ["GITHUB_ENV"], "a") as env:
        print(f"CODECLIP_CI_BIN={binary}", file=env)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(f"CLI: [{tag}](https://github.com/{REPO}/releases/tag/{tag})", file=summary)


if __name__ == "__main__":
    main()
