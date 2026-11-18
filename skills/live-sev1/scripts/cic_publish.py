#!/usr/bin/env python3
"""Guard + publish helpers for the shareable /cic-monitor skill.

  cic_publish.py [--set cic|sev1] check   [--window 8]   pull latest; say whether someone else just refreshed
  cic_publish.py publish [--trailer ..] verify nothing sensitive, commit ONLY the two data
                                        files, rebase on origin/main, push (never force)

Run from anywhere inside the clone. Exit code 0 = ok / nothing to do, 1 = failed (report it).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    IST = ZoneInfo("Asia/Kolkata")
except Exception:  # pragma: no cover
    IST = timezone.utc

ROOT = Path(__file__).resolve().parents[3]
SETS = {
    "cic": {"files": ["live-cic.json", "live-cic-history.json"], "label": "CIC monitor refresh"},
    "sev1": {"files": ["live-sev1.json", "live-sev1-history.json"], "label": "Live Sev1 refresh"},
}
FILES = SETS["cic"]["files"]
LABEL = SETS["cic"]["label"]


def sh(*cmd, check=True):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} -> {r.stderr.strip() or r.stdout.strip()}")
    return r


def me() -> str:
    for cmd in (["gh", "api", "user", "--jq", ".login"], ["git", "config", "user.name"]):
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=15).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            out = ""
        if out:
            return out
    return "unknown"


def cmd_check(args) -> int:
    try:
        sh("git", "pull", "--rebase", "--autostash", "origin", "main")
    except RuntimeError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1
    path = ROOT / FILES[0]
    meta = json.loads(path.read_text()).get("meta", {}) if path.exists() else {}
    gen = meta.get("generated")
    age = None
    if gen:
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(gen)).total_seconds() / 60
    who = meta.get("refreshedBy")
    mine = me()
    skip = age is not None and age < args.window and who not in (None, "unknown", mine)
    print(json.dumps({"ok": True, "skip": skip, "ageMin": None if age is None else round(age, 1),
                      "refreshedBy": who, "me": mine, "windowMin": args.window,
                      "previousSnapshot": gen}))
    return 0


def cmd_publish(args) -> int:
    data = (ROOT / FILES[0]).read_text()
    hist = (ROOT / FILES[1]).read_text()
    for name, body in ((FILES[0], data), (FILES[1], hist)):
        if "http" in body or "lastComment" in body or '"internalBridge"' in body:
            print(f"REFUSING to publish: {name} contains a URL, comment or bridge field")
            return 1
    sh("git", "add", *FILES)
    if sh("git", "diff", "--cached", "--quiet", "--", *FILES, check=False).returncode == 0:
        print("nothing changed; no commit")
        return 0
    stamp = datetime.now(IST).strftime("%H:%M")
    msg = f"{LABEL} {stamp} IST by {me()}"
    if args.trailer:
        msg += f"\n\n{args.trailer}"
    sh("git", "commit", "-q", "-m", msg, "--", *FILES)
    try:
        sh("git", "pull", "--rebase", "--autostash", "origin", "main")
        sh("git", "push", "origin", "main")
    except RuntimeError as exc:
        print(f"PUSH FAILED: {exc}")
        sh("git", "rebase", "--abort", check=False)
        return 1
    print(f"PUSHED {stamp} IST")
    return 0


def main() -> int:
    global FILES, LABEL
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--set", choices=sorted(SETS), default="cic", help="which data files: cic (default) or sev1")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--window", type=float, default=8, help="skip if someone else refreshed within N minutes")
    c.set_defaults(fn=cmd_check)
    p = sub.add_parser("publish")
    p.add_argument("--trailer", default="", help="attribution line for the commit message, if your session requires one")
    p.set_defaults(fn=cmd_publish)
    args = ap.parse_args()
    FILES, LABEL = SETS[args.set]["files"], SETS[args.set]["label"]
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
