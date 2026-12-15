#!/usr/bin/env python3
"""Stage 2: Discover. Run the Label-Free Anomaly Discovery agent (`od`) over each unit's file, in batch.

    python run/discover.py --sensor-attribution           # with od's split of each score by point
    python run/discover.py --sensor-attribution --rerun   # new sessions even where an output exists
    python run/discover.py                                # without the split (a deployment without it)

Agent Lifecycle 2.0, every object in one project:
  1. project       `Interpretation Agent CTU AHU quickstart` (reused if it exists)
  2. blueprint     a copy of `od` with this example's values: the timestamp column, the 20 points, windows of
                   24 rows (2 h) every 12 rows (1 h), and max_temporal_gap 600 s, so a window that spans a night
                   or a missing row is marked invalid. Everything else is od's default.
  3. package       the copy, its encoder resolved once
  4. deployment    kind `batch`
  5. sessions      one per unit: od fits on that unit's windows and scores the same windows
No label and no normal reference. Ids go to out/discover_attr_state.json (out/discover_state.json
without --sensor-attribution), so a rerun resumes. Writes eval_out/discover/od-ctu_<unit>.csv.

--sensor-attribution copies od with `attribution: true` (where od lists it): each output row then has a
`sensor_score_<point>` per point, od's split of the window's score above 1, adding up to anomaly_score - 1.
Its own copy of od and state (out/discover_attr_state.json); the same output. A split od can't make
doesn't fail the session (it warns and leaves the columns empty), so this checks the session's events, that
every valid window has its scores, and that they add up, and stops on any of them.
"""
from __future__ import annotations

import argparse
import datetime
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from archetypeai import ApiError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import od_api  # noqa: E402
from common import CHANNELS, OUT, STEP, UNITS, WINDOW, has_split, output_file, prepared_file, read_json, rel, write_json  # noqa: E402

PROJECT = "Interpretation Agent CTU AHU quickstart"
BLUEPRINT_KEY = "od-ctu-ahu-iqs"
STATE = OUT / "discover_state.json"
VALUES = {"timestamp_column": "timestamp", "data_columns": CHANNELS, "window_size": WINDOW, "step_size": STEP,
          "max_temporal_gap": 600}
ATTR_STATE = OUT / "discover_attr_state.json"
ATTR_TOL = 1e-3                              # the sensor scores add up to anomaly_score - 1, within f32 rounding


def log(msg: str) -> None:
    print(f"{datetime.datetime.now():%H:%M:%S} {msg}", flush=True)


def setup(st: dict, state: Path = STATE, key: str = BLUEPRINT_KEY, values: dict = VALUES) -> None:
    od_api.check_key()
    if st.get("endpoint") and st["endpoint"] != od_api.root():
        raise SystemExit(f"{rel(state)} is for {st['endpoint']}; move it aside to run on {od_api.root()}")
    if st.get("values", values) != values:
        raise SystemExit(f"{rel(state)} pins other values: run run/cleanup.py --state {rel(state)} --yes, "
                         "and move it aside")
    st["endpoint"] = od_api.root()
    agents = od_api.agents()
    if "project" not in st:
        st["project"] = od_api.find_project(PROJECT) or od_api.client().projects.create(
            PROJECT, "Label-Free AD and the Interpretation Agent on CTU AHUs")["id"]
        write_json(state, st)
    log(f"project    {st['project']} ({PROJECT})")
    if "blueprint" not in st:
        st["blueprint"] = od_api.find_blueprint(st["project"], key) or agents.blueprints.copy(
            "od", st["project"], key, name="Label-Free AD CTU AHU", overrides={"values": values})["id"]
        st["values"] = values
        write_json(state, st)
    log(f"blueprint  {st['blueprint']} ({key}: copy of od, window {WINDOW}, step {STEP}"
        + (", attribution)" if values.get("attribution") else ")"))
    if "package" not in st:
        st["package"] = agents.packages.create(st["blueprint"], name="Label-Free AD CTU AHU")["id"]
        write_json(state, st)
    od_api.wait(agents.packages.get, st["package"], {"ready"}, label=f"package    {st['package']}")
    if "deployment" not in st or od_api.status_of(agents.deployments.get, st["deployment"]) in {None, *od_api.TERMINAL_BAD}:
        st["deployment"] = agents.deployments.create(st["package"], kind="batch")["id"]
        write_json(state, st)
    od_api.wait(agents.deployments.get, st["deployment"], {"ready"}, label=f"deployment {st['deployment']}")


def check_attribution(out: Path, session: str) -> str:
    """'' if od split every valid window's score: a sensor_score_<point> per point, adding up to anomaly_score - 1."""
    for e in od_api.agents().sessions.get_events(session, limit=100).get("data", []):
        if "sensor attribution skipped" in str(e):
            return f"od skipped attribution: {str(e)[:300]}"
    o = pd.read_csv(out)
    cols = [f"sensor_score_{c}" for c in CHANNELS]
    missing = [c for c in cols if c not in o]
    if missing:
        return f"no {', '.join(missing[:3])}… in the output"
    v = o[~o.invalid.astype(str).str.lower().eq("true")]
    if v[cols].isna().any().any():
        return f"{int(v[cols].isna().any(axis=1).sum())} valid windows without sensor scores"
    err = float(np.abs(v[cols].sum(axis=1) - (v.anomaly_score - 1)).max())
    return f"the sensor scores miss anomaly_score - 1 by up to {err:.2g}" if err > ATTR_TOL else ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rerun", action="store_true", help="new sessions even where an output exists")
    ap.add_argument("--sensor-attribution", action="store_true", help="od's split of each score by point (attribution: true), in its own copy of od")
    args = ap.parse_args()
    if args.sensor_attribution:
        state, key, values = ATTR_STATE, f"{BLUEPRINT_KEY}-attr", {**VALUES, "attribution": True}
    else:
        state, key, values = STATE, BLUEPRINT_KEY, VALUES
    st = read_json(state) if state.exists() else {}
    setup(st, state, key, values)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    runs = st.setdefault("runs", {})
    for unit in UNITS:                           # start every session, then collect
        src, out = prepared_file(unit), output_file(unit)
        if not src.exists():
            raise SystemExit(f"{rel(src)} missing: run prep/prepare.py")
        if out.exists() and not args.rerun and has_split(pd.read_csv(out, nrows=0).columns) == args.sensor_attribution:
            log(f"{unit}: {rel(out)} exists (--rerun to redo)")
            continue
        if args.rerun or unit not in runs or runs[unit].get("status") in od_api.TERMINAL_BAD:
            if runs.get(unit, {}).get("session"):
                try:
                    od_api.end_session(runs[unit]["session"])
                except ApiError as e:
                    log(f"{unit}: could not end {runs[unit]['session']}: {e}")
            fid = od_api.upload(src, f"od-ctu-{unit}-{stamp}.csv")
            ses = od_api.agents().sessions.create(st["deployment"], source=[fid])["id"]
            runs[unit] = {"file_id": fid, "session": ses, "started": stamp}
            write_json(state, st)
            log(f"{unit}: uploaded {fid}, session {ses}")
    failed = []
    for unit in UNITS:
        out = output_file(unit)
        if out.exists() and not args.rerun and has_split(pd.read_csv(out, nrows=0).columns) == args.sensor_attribution:
            continue
        t0 = time.time()
        ses = od_api.wait(od_api.agents().sessions.get, runs[unit]["session"], {"completed"}, every_s=10, timeout_s=3600,
                          label=f"{unit}: session {runs[unit]['session']}")
        runs[unit]["status"] = ses["status"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(od_api.download_result(runs[unit]["session"]))
        if args.sensor_attribution and (problem := check_attribution(out, runs[unit]["session"])):
            runs[unit]["status"] = "failed"
            write_json(state, st)
            out.unlink()
            log(f"{unit}: {problem}")
            failed.append(unit)
            continue
        o = pd.read_csv(out)
        inv = o.invalid.astype(str).str.lower().eq("true")
        log(f"{unit}: {len(o)} windows, {int(inv.sum())} invalid (span a gap), "
            f"{int((o.predicted_label == 'anomaly').sum())} flagged; {time.time() - t0:.0f} s -> {rel(out)}")
        write_json(state, st)
    if failed:
        log(f"no attribution for {', '.join(failed)}: rerun to start new sessions")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
