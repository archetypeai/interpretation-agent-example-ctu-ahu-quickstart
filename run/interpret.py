#!/usr/bin/env python3
"""Stage 4: Interpret. The Interpretation Agent explains each episode Stage 3 found, in words.

    python run/interpret.py                 # the top 5 episodes of each unit: 20 requests
    python run/interpret.py --top 3 --keep  # fewer; leave the serving deployment up
    python run/interpret.py --dry-run       # write the requests only

Which detections are sent: a subset of what od flagged. Stage 3 merges od's flagged windows into episodes
ranked by their highest score; this stage sends the top --top episodes per unit (default 5, a review budget,
at most what Stage 3 wrote) and, for each, only its highest-scoring window. Only `anomaly` is sent as a
detection; ordinary windows go in only as references.

No label is read: the agent gets what Stages 2 and 3 found, and the input data. For each episode:
1. Window: the episode's highest-scoring window (24 rows, 2 h, the 20 points), as od scored it.
2. Reference (`normal`): an ordinary window of the same unit near the same time: valid, not flagged, a
   score at or under the unit's median, within 7 days and as close as possible in time of day, so the
   season and the daily regime (heating, cooling, start-up) match.
3. What stands out in the window, as Stage 3 measures it: the top 3 become `contributing_channels` and the
   `anomaly` definition. This is the detection's finding; the agent explains it.
4. Sensor metadata from the point names, with each command described with what it drives (fan command ->
   fan running, valve -> coil water temperature, zone set point -> zone temperature).
The agent runs as a serving deployment in the same project as od. Writes eval_out/interpret/interpret.{md,json}
and requests/, and out/interpret_state.json (deleted by run/cleanup.py).
"""
from __future__ import annotations

import argparse
import datetime
import json
import shutil
import sys
import textwrap
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import od_api  # noqa: E402
from common import CHANNELS, EVAL_OUT, OUT, UNITS, describe, output_file, prepared_file, read_json, rel, write_json  # noqa: E402
from discover import PROJECT  # noqa: E402
from review import robust_z, usual, window_features  # noqa: E402

STATE = OUT / "interpret_state.json"
BLUEPRINT_KEY = "interp-ctu-ahu-iqs"
METADATA = {c: describe(c) for c in CHANNELS}
NORMAL = {"label": "normal",
          "definition": "The unit running under its own control, as it usually does over these six months: fans "
                        "run with their commands, coil water temperatures follow their valves, and the zone "
                        "temperature follows its set point."}


def magnitude(z: float) -> str:
    return "far" if abs(z) >= 20 else "much" if abs(z) >= 5 else "somewhat"


def fmt(v: float) -> str:
    return f"{v:.2f}" if abs(v) < 10 else f"{v:.1f}"


def phrase(feature: str, z: float, value: float, typical: float) -> str:
    """What stands out, in the point's own units: this window's value against the unit's usual one."""
    channel, kind = feature.rsplit(" ", 1)
    unit = describe(channel)["units"].split(" ")[0]
    if kind == "level":
        return (f"{channel} averages {fmt(value)} {unit} here against a usual {fmt(typical)} "
                f"({magnitude(z)} {'higher' if z > 0 else 'lower'})")
    return (f"{channel} swings with a standard deviation of {fmt(value)} {unit} here against a usual "
            f"{fmt(typical)} ({magnitude(z)} {'more' if z > 0 else 'less'})")


def records(frame: pd.DataFrame) -> dict:
    return {"format": "columnar",
            "schema": {"timestamp": {"name": "time", "ty": "epoch_ms"},
                       "variates": [{"name": c, "dtype": "f32"} for c in CHANNELS]},
            "timestamps": [int(t) * 1000 for t in frame.timestamp],
            "data": {c: [round(float(v), 4) for v in frame[c]] for c in CHANNELS}}


def rows_of(data: pd.DataFrame, a: float, b: float) -> pd.DataFrame:
    t = data.timestamp.to_numpy()
    return data.iloc[np.searchsorted(t, a, "left"):np.searchsorted(t, b, "right")]


def requests_for(unit: str, episodes: list[dict]) -> list[dict]:
    o = pd.read_csv(output_file(unit))
    data = pd.read_csv(prepared_file(unit))
    valid = ~o.invalid.astype(str).str.lower().eq("true")
    feats = window_features(unit, o)
    z, typical = robust_z(feats, valid), usual(feats, valid)
    ordinary = valid & (o.predicted_label != "anomaly") & (o.anomaly_score <= o.anomaly_score[valid].median())
    out = []
    for ep in episodes:
        peak = ep["peak_window"]
        a, b = o.start_timestamp[peak], o.finish_timestamp[peak]
        near = o.index[ordinary & ((o.start_timestamp - a).abs() <= 7 * 86400)]
        if not len(near):
            near = o.index[ordinary]
        hour = lambda t: pd.Timestamp(t, unit="s").hour + pd.Timestamp(t, unit="s").minute / 60
        gap = pd.Series({i: min(abs(hour(o.start_timestamp[i]) - hour(a)), 24 - abs(hour(o.start_timestamp[i]) - hour(a)))
                         for i in near})
        ref_i = int(gap.sort_values(kind="stable").index[0])
        window, reference = rows_of(data, a, b), rows_of(data, o.start_timestamp[ref_i], o.finish_timestamp[ref_i])
        top = [(s["feature"], s["z"], float(feats.loc[peak, s["feature"]]), float(typical[s["feature"]]))
               for s in ep["stands_out"]]
        channels = list(dict.fromkeys(f.rsplit(" ", 1)[0] for f, *_ in top))
        anomaly = {"label": "anomaly",
                   "definition": "A 2-hour stretch the anomaly detector found unlike most of this unit's operation "
                                 "over six months. Against the unit's usual 2 hours: "
                                 + "; ".join(phrase(*t) for t in top) + "."}
        rid = f"ctu_{unit}_ep{ep['rank']}"
        out.append({
            "unit": unit, "episode": ep["rank"], "episode_span": f"{ep['start']} -> {ep['end']} ({ep['windows']} windows)",
            "peak_window": pd.Timestamp(a, unit="s").strftime("%a %b %d %H:%M"), "peak_score": ep["peak"],
            "reference_window": pd.Timestamp(o.start_timestamp[ref_i], unit="s").strftime("%a %b %d %H:%M"),
            "stands_out": [phrase(*t) for t in top], "contributing_channels": channels,
            "window_epoch": [int(a), int(b)],
            "request": {"request": {
                "id": rid,
                "detection": {"predicted_state": "anomaly", "window": records(window),
                              "contributing_channels": channels},
                "context": {"sensor_metadata": METADATA,
                            "state_definitions": {"anomaly": anomaly, "normal": NORMAL},
                            "references": {"normal": records(reference)},
                            "background_state": "normal"}}},
        })
    return out


def setup(st: dict) -> str:
    """Project (Stage 2's), copy of interpretation-agent, package, serving deployment, session."""
    od_api.check_key()
    if st.get("endpoint") and st["endpoint"] != od_api.root():
        raise SystemExit(f"{rel(STATE)} is for {st['endpoint']}; move it aside to run on {od_api.root()}")
    st["endpoint"] = od_api.root()
    if "project" not in st:
        st["project"] = od_api.find_project(PROJECT) or od_api.request("POST", "/projects", {"name": PROJECT})["id"]
    if "blueprint" not in st:
        found = [b for b in od_api.request("GET", f"/agents/blueprints?project_id={st['project']}&key={BLUEPRINT_KEY}")["data"]
                 if b.get("blueprint_key") == BLUEPRINT_KEY]
        st["blueprint"] = found[0]["id"] if found else od_api.request(
            "POST", "/agents/blueprints/interpretation-agent/copy",
            {"project_id": st["project"], "blueprint_key": BLUEPRINT_KEY, "name": "Interpretation CTU AHU"})["id"]
    if "package" not in st:
        st["package"] = od_api.request("POST", "/agents/packages", {
            "blueprint_ids": [st["blueprint"]], "target": {"kind": "platform"}, "name": "Interpretation CTU AHU"})["id"]
    write_json(STATE, st)
    od_api.wait(f"/agents/packages/{st['package']}", {"ready"}, label=f"package    {st['package']}")
    if "deployment" not in st or od_api.status_of(f"/agents/deployments/{st['deployment']}") != "ready":
        st["deployment"] = od_api.request("POST", "/agents/deployments",
                                          {"package_id": st["package"], "kind": "serving"})["id"]
        write_json(STATE, st)
    od_api.wait(f"/agents/deployments/{st['deployment']}", {"ready"}, label=f"deployment {st['deployment']}")
    session = od_api.request("POST", "/agents/sessions", {"deployment_id": st["deployment"]})["id"]
    st.setdefault("runs", {})["serve"] = {"session": session}
    write_json(STATE, st)
    od_api.wait(f"/agents/sessions/{session}", {"running"}, label=f"session    {session}")
    return session


def ask(session: str, body: dict) -> dict:
    """One query. A busy (429) or not-ready (503) answer is retried; any other error stops the run."""
    for attempt in range(6):
        try:
            return od_api.request("POST", f"/agents/sessions/{session}/query", body, idempotent=False)
        except SystemExit as e:
            if not any(f" -> {c}" in str(e) for c in (429, 503)) or attempt == 5:
                raise
            time.sleep(5 * 2 ** attempt)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=5, help="episodes per unit (at most Stage 3's --top)")
    ap.add_argument("--keep", action="store_true", help="leave the serving deployment running")
    ap.add_argument("--dry-run", action="store_true", help="write the requests, call nothing")
    args = ap.parse_args()
    review = read_json(EVAL_OUT / "review" / "review.json")
    items = [it for unit in UNITS for it in requests_for(unit, review[unit][:args.top])]
    out = EVAL_OUT / "interpret"
    (out / "requests").mkdir(parents=True, exist_ok=True)
    for it in items:
        (out / "requests" / f"{it['request']['request']['id']}.json").write_text(json.dumps(it["request"]))
    print(f"{len(items)} episodes to interpret; requests in {rel(out / 'requests')}")
    if args.dry_run:
        return 0
    st = read_json(STATE) if STATE.exists() else {}
    session = setup(st)
    width = min(shutil.get_terminal_size((100, 20)).columns, 100)
    try:
        for it in items:
            t0 = time.time()
            reply = ask(session, it["request"])
            it["answer"] = reply["response"]["data"]["text"]
            it["usage"] = reply["response"]["data"].get("usage")
            it["seconds"] = round(time.time() - t0, 1)
            print(f"  {it['unit']:<5} #{it['episode']} {it['peak_window']}  {it['seconds']:5.1f} s  "
                  f"{', '.join(c.split('__')[2] + '/' + c.split('__')[1].split('_')[0] for c in it['contributing_channels'])}")
            print(textwrap.fill(it["answer"].replace("**", ""), width=width, initial_indent="    ",
                                subsequent_indent="    ") + "\n", flush=True)
    finally:
        od_api.end_session(session)
        if not args.keep:
            od_api.request("POST", f"/agents/deployments/{st['deployment']}/stop", {}, idempotent=True)
            print(f"stopped deployment {st['deployment']} (--keep leaves it up)")
    report = [{k: v for k, v in it.items() if k != "request"} for it in items]
    write_json(out / "interpret.json", {"run": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                                        "endpoint": st["endpoint"], "episodes": report})
    md = ["# Interpret: the Interpretation Agent on the episodes Stage 3 found", "",
          "Each row is one episode's highest-scoring 2-hour window. The agent got the window, an ordinary window of the "
          "same unit near the same time as `normal`, and what stands out. No label was read.", "",
          "| unit | episode | peak window (UTC) | stands out | Interpretation Agent |", "|---|---|---|---|---|"]
    for it in report:
        md.append(f"| {it['unit']} | #{it['episode']}, {it['episode_span']} | {it['peak_window']} (score {it['peak_score']}) | "
                  f"{'; '.join(it['stands_out'])} | {it.get('answer', '').replace('|', '/')} |")
    (out / "interpret.md").write_text("\n".join(md) + "\n")
    print(f"wrote {rel(out / 'interpret.md')}, {rel(out / 'interpret.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
