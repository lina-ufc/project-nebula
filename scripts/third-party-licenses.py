#!/usr/bin/env python3
"""Writes THIRD-PARTY-LICENSES.txt: outside code and fonts in the released app.

Run from the repo root after a dependency change:
    python scripts/third-party-licenses.py

Adds the licence files of every crate the Windows and macOS builds link to
the hand-written credits in scripts/third-party-credits.txt.
"""
import json
import re
import subprocess
from pathlib import Path

TARGETS = ["x86_64-pc-windows-msvc", "aarch64-apple-darwin", "x86_64-apple-darwin"]
LICENCE_FILE = re.compile(r"licen[cs]e|copying|notice|copyright|^ofl|^ufl|^hack-", re.I)


def cargo(*args):
    return subprocess.run(["cargo", *args, "--locked"], check=True, capture_output=True, encoding="utf-8").stdout


linked = set()
for target in TARGETS:
    tree = cargo("tree", "-p", "nebula-app", "-e", "normal", "--target", target, "--prefix", "none", "-f", "{p}")
    linked |= {tuple(line.split()[:2]) for line in tree.splitlines() if line}

crates, texts, missing = [], {}, []
for package in sorted(json.loads(cargo("metadata", "--format-version", "1"))["packages"], key=lambda p: p["name"]):
    if not package["source"] or (package["name"], "v" + package["version"]) not in linked:
        continue
    name = f"{package['name']} {package['version']}"
    crates.append(f"{name} ({package['license']}) {package['repository'] or ''}".rstrip())
    root = Path(package["manifest_path"]).parent
    files = [f for f in sorted(root.rglob("*")) if f.is_file() and LICENCE_FILE.search(f.name)
             and f.suffix.lower() in ("", ".txt", ".md", ".mit", ".apache", ".terms")]
    if not files:
        missing.append(f"{name} ({package['license']}): {', '.join(package['authors']) or package['repository']}")
    for file in files:
        text = file.read_text(encoding="utf-8", errors="replace").strip()
        key = " ".join(text.split())
        texts.setdefault(key, (text, []))[1].append(name)

rule = "=" * 78
out = [Path("scripts/third-party-credits.txt").read_text(encoding="utf-8").strip(), rule,
       "Rust crates linked into the app", "\n".join(crates), rule,
       "Crates that ship no licence file; the licence named in the list above applies", "\n".join(missing)]
for text, names in texts.values():
    out += [rule, "Licence text of: " + ", ".join(dict.fromkeys(names)), text]
Path("THIRD-PARTY-LICENSES.txt").write_text("\n\n".join(out) + "\n", encoding="utf-8", newline="\n")
print(f"{len(crates)} crates, {len(texts)} texts, without a file:", *missing, sep="\n")
