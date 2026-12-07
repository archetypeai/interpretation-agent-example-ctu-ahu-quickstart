#!/usr/bin/env python3
"""The Interpretation Agent's answers with and without od's sensor attribution, side by side.

    python run/compare.py
    python run/compare.py --faults-only      # print only the episodes with a labelled fault (reads the labels)

With: Stage 4's answers (eval_out/interpret/, `interpret.py --sensor-attribution`). Without: the same
episodes sent with Stage 3's robust-z points (eval_out/interpret_without/, production, 2026-12-01).
Attribution leaves od's scores alone, so both send the same episodes, windows, references and metadata;
only `contributing_channels` and the `anomaly` definition differ. Per episode: the points each sent and
both answers, tagged with its labelled fault once `grade.py` has run.
Writes eval_out/interpret/side_by_side.md.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import EVAL_OUT, WITHOUT, read_json, rel  # noqa: E402


def short(channel: str) -> str:
    _, kind, component = channel.split("__")
    return f"{component}/{'cmd' if kind == 'required_value' else 'real'}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--faults-only", action="store_true", help="print only the episodes with a labelled fault; writes nothing")
    args = ap.parse_args()
    this = read_json(EVAL_OUT / "interpret" / "interpret.json")
    if not this.get("attribution"):
        raise SystemExit("eval_out/interpret/ is a run without od's attribution: run run/interpret.py --sensor-attribution")
    without = {(e["unit"], e["episode"]): e for e in read_json(WITHOUT / "interpret.json")["episodes"]}
    with_ = this["episodes"]
    grade = EVAL_OUT / "grade" / "grade.json"
    grade = grade if grade.exists() else None
    if args.faults_only and grade is None:
        raise SystemExit("no grade.json: run run/grade.py first")
    faults = {(u, e["rank"]): e["fault"] for u, g in read_json(grade)["units"].items() for e in g["episodes"]} \
        if grade else {}
    md = ["# The Interpretation Agent with and without the Label-Free Anomaly Discovery Agent's sensor attribution", "",
          "The same window, reference and metadata in both requests; only `contributing_channels` and the `anomaly` "
          "definition differ. **With:** the points od's attribution names (Stage 4). **Without:** Stage 3's "
          "robust-z points (`interpret.py` without the flag).", ""]
    shown = differ = 0
    for e in with_:
        k = (e["unit"], e["episode"])
        w = without.get(k)
        if not w or (args.faults_only and not faults.get(k)):
            continue
        same = set(e["contributing_channels"]) == set(w["contributing_channels"])
        shown += 1
        differ += not same
        tag = f" — {faults[k] or 'no labelled fault'}" if k in faults else ""
        md += [f"## {k[0]} #{k[1]} {e['peak_window']}{tag}{' (same points)' if same else ''}", "",
               f"- **with** sent: {', '.join(map(short, e['contributing_channels']))}",
               f"- **without** sent: {', '.join(map(short, w['contributing_channels']))}", "",
               f"**With:** {e['answer']}", "", f"**Without:** {w['answer']}", ""]
        print(f"{k[0]:<5} #{k[1]}  with: {', '.join(map(short, e['contributing_channels'])):<60} "
              f"without: {', '.join(map(short, w['contributing_channels']))}")
    md.insert(4, f"{shown} episodes; the points differ in {differ}.\n")
    out = EVAL_OUT / "interpret" / "side_by_side.md"
    if args.faults_only:
        print(f"\n{shown} episodes, the points differ in {differ}")
        return 0
    out.write_text("\n".join(md) + "\n")
    print(f"\n{shown} episodes, the points differ in {differ}; wrote {rel(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
