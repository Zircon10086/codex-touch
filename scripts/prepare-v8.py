#!/usr/bin/env python3
"""Fetch the sandboxed ARM64 V8 pair pinned by the Codex checkout."""

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import urllib.request


def verify(path, digest):
    if path.is_symlink():
        raise ValueError(f"Unexpected symlink for {path.name}")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {path.name}")


def artifact(directory, version, name, digest):
    path = directory / name
    if path.is_symlink() or path.exists():
        verify(path, digest)
        return path
    url = f"https://github.com/openai/codex/releases/download/rusty-v8-v{version}/{name}"
    with tempfile.NamedTemporaryFile(dir=directory) as tmp:
        with urllib.request.urlopen(url, timeout=120) as response:
            shutil.copyfileobj(response, tmp)
        tmp.flush()
        verify(Path(tmp.name), digest)
        os.link(tmp.name, path)
    return path


def main():
    source = Path(os.environ["CODEX_REPO_ROOT"])
    target = sys.argv[1]
    if target != "aarch64-unknown-linux-gnu":
        raise ValueError("Expected the Debian ARM64 target")
    lock = tomllib.loads((source / "codex-rs/Cargo.lock").read_text())
    version, = {p["version"] for p in lock["package"] if p["name"] == "v8"}
    manifest = "third_party/v8/rusty_v8_" + version.replace(".", "_") + ".sha256"
    pins = subprocess.check_output(["git", "-C", source, "show", "HEAD:" + manifest], text=True)
    digests = {name: digest for digest, name in (line.split() for line in pins.splitlines() if line.strip())}
    directory = Path(os.environ["TMPDIR"]) / "codex-package" / f"rusty-v8-{version}-{target}"
    directory.mkdir(parents=True, exist_ok=True)
    profile = f"ptrcomp_sandbox_release_{target}"
    names = [f"librusty_v8_{profile}.a.gz", f"src_binding_{profile}.rs"]
    paths = [artifact(directory, version, name, digests[name]) for name in names]
    print(*paths, digests[names[0]], sep="\n")


if __name__ == "__main__":
    main()
