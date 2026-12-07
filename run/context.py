#!/usr/bin/env python3
"""Stage 4b (optional): Context. How the Interpretation Agent's answer changes with what it is told.

    python run/context.py --sensor-attribution                          # AHU1's episode 1
    python run/context.py --sensor-attribution --unit AHU24 --episode 1
    python run/context.py                                               # Stage 3's robust-z points in steps 4-5

One episode's peak window, sent five times. Each request adds one piece of context to the one before:
  1 data only          the window and the points as the dataset names them (what each measures, its unit,
                       "required value" or "real value"); "anomaly" and "normal" with generic definitions;
                       no reference
  2 + reference        Stage 4's ordinary window of the same unit as `normal` (the background state)
  3 + command/response each command described with what it drives (fan command -> fan running, valve ->
                       coil water temperature, zone set point -> zone temperature), as in Stage 4
  4 + contributing     `contributing_channels`: the points od names (Stage 3's robust-z points without
                       --sensor-attribution)
  5 + what stands out  the `anomaly` definition says what stands out, in the points' units, and `normal`
                       says what the unit's own control does: Stage 4's request, unchanged
The window and the reference are the same throughout; only the context changes. Uses Stage 4's
deployment (out/interpret_state.json) and stops it at the end (--keep leaves it up). Reads no label.
Writes eval_out/context/context.{md,json} and the five requests.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import od_api  # noqa: E402
from common import CHANNELS, COMPONENT, EVAL_OUT, UNITS, UNITS_OF, read_json, rel, write_json  # noqa: E402
from grade import calls_normal  # noqa: E402
from interpret import STATE, ask, requests_for, setup  # noqa: E402


def plain(column: str) -> dict:
    """A point as the dataset names it: what it measures and its unit; nothing about what drives what."""
    quantity, kind, component = column.split("__")
    return {"measures": f"{COMPONENT.get(component, component)} {quantity.replace('_', ' ')}",
            "units": UNITS_OF[quantity], "description": kind.replace("_", " ")}


PLAIN = {c: plain(c) for c in CHANNELS}
GENERIC = {
    "anomaly": {"label": "anomaly", "definition": "a 2-hour stretch unlike most of this unit's operation over six months"},
    "normal": {"label": "normal", "definition": "the unit operating as it usually does over these six months"},
}
STEPS = [
    ("1", "data only", "the window; the points as the dataset names them; generic states; no reference"),
    ("2", "+ reference", "an ordinary window of the same unit near the same time as `normal`"),
    ("3", "+ command/response", "each command described with what it drives"),
    ("4", "+ contributing channels", "the points that stand out in this window"),
    ("5", "+ what stands out", "the anomaly and normal definitions say what stands out (Stage 4's request)"),
]


def variants(full: dict) -> list[dict]:
    """The five requests, from Stage 4's (the last) back to data only."""
    r5 = copy.deepcopy(full)
    q = r5["request"]
    r4 = copy.deepcopy(r5)
    r4["request"]["context"]["state_definitions"] = GENERIC
    r3 = copy.deepcopy(r4)
    r3["request"]["detection"].pop("contributing_channels", None)
    r2 = copy.deepcopy(r3)
    r2["request"]["context"]["sensor_metadata"] = PLAIN
    r1 = copy.deepcopy(r2)
    r1["request"]["context"].pop("references")
    r1["request"]["context"].pop("background_state")
    out = [r1, r2, r3, r4, r5]
    for (n, _, _), r in zip(STEPS, out):
        r["request"]["id"] = f"{q['id']}_context{n}"
    return out


def checks(text: str, body: dict, standing_out: list[str]) -> dict:
    """What the answer does, by words and numbers: quotes a level from the reference window (any point's average,
    to 2 decimals; n/a without a reference), names a point Stage 3 found standing out, calls the window normal."""
    ref = body["request"]["context"].get("references", {}).get("normal")
    quotes = None
    if ref:
        means = [sum(v) / len(v) for v in ref["data"].values()]
        numbers = [float(n) for n in re.findall(r"-?\d+\.\d+", text)]
        quotes = any(abs(n - m) < 0.006 for n in numbers for m in means)
    return {
        "quotes a reference level": quotes,
        "names a point that stands out": any(c in text for c in standing_out),
        "calls it normal": calls_normal(text),
    }


def yes(v) -> str:
    return "n/a" if v is None else "yes" if v else "no"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--unit", default="AHU1", choices=UNITS)
    ap.add_argument("--episode", type=int, default=1, help="Stage 3's episode rank in that unit")
    ap.add_argument("--keep", action="store_true", help="leave the serving deployment running")
    ap.add_argument("--sensor-attribution", action="store_true",
                    help="od's points in steps 4-5, as interpret.py --sensor-attribution sends them")
    args = ap.parse_args()
    review = read_json(EVAL_OUT / "review" / "review.json")
    eps = [e for e in review[args.unit] if e["rank"] == args.episode]
    if not eps or "stands_out" not in eps[0]:
        raise SystemExit(f"no episode {args.episode} with a description in {args.unit}: run run/review.py")
    item = requests_for(args.unit, eps, args.sensor_attribution)[0]
    reqs = variants(item["request"])
    out = EVAL_OUT / "context"
    (out / "requests").mkdir(parents=True, exist_ok=True)
    st = read_json(STATE) if STATE.exists() else {}
    session = setup(st)
    rows = []
    try:
        for (n, name, what), body in zip(STEPS, reqs):
            (out / "requests" / f"{body['request']['id']}.json").write_text(json.dumps(body))
            t0 = time.time()
            reply = ask(session, body)
            text = reply["response"]["data"]["text"]
            usage = reply["response"]["data"].get("usage") or {}
            rows.append({"step": n, "name": name, "adds": what, "answer": text,
                         "checks": checks(text, body, item["contributing_channels"]),
                         "prompt_tokens": usage.get("prompt_tokens"), "seconds": round(time.time() - t0, 1)})
            print(f"  {n} {name:<24} {rows[-1]['seconds']:5.1f} s  {usage.get('prompt_tokens')} prompt tokens  "
                  + ", ".join(k for k, v in rows[-1]["checks"].items() if v), flush=True)
    finally:
        od_api.end_session(session)
        if not args.keep:
            od_api.agents().deployments.stop(st["deployment"])
            print(f"stopped deployment {st['deployment']} (--keep leaves it up)")
    write_json(out / "context.json", {"unit": args.unit, "episode": args.episode, "attribution": args.sensor_attribution,
                                      "peak_window": item["peak_window"],
                                      "episode_span": item["episode_span"], "reference_window": item["reference_window"],
                                      "stands_out": item["stands_out"], "steps": rows})
    md = [f"# Context: one window, five requests ({args.unit}, episode {args.episode}, {item['peak_window']} UTC)", "",
          f"The same 2-hour window and reference ({item['reference_window']}) each time; each step adds one piece of "
          f"context. What stands out (Stage 3): {'; '.join(item['stands_out'])}.", "",
          "| step | adds | quotes a reference level | names a point that stands out | calls it normal | prompt tokens |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        c = r["checks"]
        md.append(f"| {r['step']} {r['name']} | {r['adds']} | {yes(c['quotes a reference level'])} | "
                  f"{yes(c['names a point that stands out'])} | {yes(c['calls it normal'])} | {r['prompt_tokens']} |")
    md += [""] + [f"**{r['step']} {r['name']}.** {r['answer']}\n" for r in rows]
    (out / "context.md").write_text("\n".join(md) + "\n")
    print(f"wrote {rel(out / 'context.md')}, {rel(out / 'context.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
