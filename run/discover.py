#!/usr/bin/env python3
"""Stage 2: Discover. Run the Label-Free Anomaly Discovery agent (`od`) over each unit's file, in batch.

    python run/discover.py
    python run/discover.py --rerun     # new sessions even where an output exists

Agent Lifecycle 2.0, every object in one project:
  1. project       `Interpretation Agent CTU AHU quickstart` (reused if it exists)
  2. blueprint     a copy of `od` with this example's values: the timestamp column, the 20 points, windows of
                   24 rows (2 h) every 12 rows (1 h), and max_temporal_gap 600 s, so a window that spans a night
                   or a missing row is marked invalid. Everything else is od's default.
  3. package       the copy, its encoder resolved once
  4. deployment    kind `batch`
  5. sessions      one per unit: od fits on that unit's windows and scores the same windows
No label and no normal reference. Ids go to out/discover_state.json, so a rerun resumes.
Writes eval_out/discover/od-ctu_<unit>.csv.
"""
from __future__ import annotations

import argparse
import datetime
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import od_api  # noqa: E402
from common import CHANNELS, OUT, STEP, UNITS, WINDOW, output_file, prepared_file, read_json, rel, write_json  # noqa: E402

PROJECT = "Interpretation Agent CTU AHU quickstart"
BLUEPRINT_KEY = "od-ctu-ahu-iqs"
STATE = OUT / "discover_state.json"
VALUES = {"timestamp_column": "timestamp", "data_columns": CHANNELS, "window_size": WINDOW, "step_size": STEP,
          "max_temporal_gap": 600}


def log(msg: str) -> None:
    print(f"{datetime.datetime.now():%H:%M:%S} {msg}", flush=True)


def setup(st: dict) -> None:
    od_api.check_key()
    if st.get("endpoint") and st["endpoint"] != od_api.root():
        raise SystemExit(f"{rel(STATE)} is for {st['endpoint']}; move it aside to run on {od_api.root()}")
    st["endpoint"] = od_api.root()
    if "project" not in st:
        st["project"] = od_api.find_project(PROJECT) or od_api.request(
            "POST", "/projects", {"name": PROJECT, "description": "Label-Free AD and the Interpretation Agent on CTU AHUs"})["id"]
        write_json(STATE, st)
    log(f"project    {st['project']} ({PROJECT})")
    if "blueprint" not in st:
        found = [b for b in od_api.request("GET", f"/agents/blueprints?project_id={st['project']}&key={BLUEPRINT_KEY}")["data"]
                 if b.get("blueprint_key") == BLUEPRINT_KEY]
        st["blueprint"] = found[0]["id"] if found else od_api.request(
            "POST", "/agents/blueprints/od/copy",
            {"project_id": st["project"], "blueprint_key": BLUEPRINT_KEY, "name": "Label-Free AD CTU AHU",
             "overrides": {"values": VALUES}})["id"]
        st["values"] = VALUES
        write_json(STATE, st)
    log(f"blueprint  {st['blueprint']} ({BLUEPRINT_KEY}: copy of od, window {WINDOW}, step {STEP})")
    if "package" not in st:
        st["package"] = od_api.request("POST", "/agents/packages", {
            "blueprint_ids": [st["blueprint"]], "target": {"kind": "platform"}, "name": "Label-Free AD CTU AHU"})["id"]
        write_json(STATE, st)
    od_api.wait(f"/agents/packages/{st['package']}", {"ready"}, label=f"package    {st['package']}")
    if "deployment" not in st or od_api.status_of(f"/agents/deployments/{st['deployment']}") in {None, *od_api.TERMINAL_BAD}:
        st["deployment"] = od_api.request("POST", "/agents/deployments", {"package_id": st["package"], "kind": "batch"})["id"]
        write_json(STATE, st)
    od_api.wait(f"/agents/deployments/{st['deployment']}", {"ready"}, label=f"deployment {st['deployment']}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rerun", action="store_true", help="new sessions even where an output exists")
    args = ap.parse_args()
    st = read_json(STATE) if STATE.exists() else {}
    setup(st)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    runs = st.setdefault("runs", {})
    for unit in UNITS:                           # start every session, then collect
        src, out = prepared_file(unit), output_file(unit)
        if not src.exists():
            raise SystemExit(f"{rel(src)} missing: run prep/prepare.py")
        if out.exists() and not args.rerun:
            log(f"{unit}: {rel(out)} exists (--rerun to redo)")
            continue
        if args.rerun or unit not in runs or runs[unit].get("status") in od_api.TERMINAL_BAD:
            if runs.get(unit, {}).get("session"):
                try:
                    od_api.end_session(runs[unit]["session"])
                except SystemExit as e:
                    log(f"{unit}: could not end {runs[unit]['session']}: {e}")
            fid = od_api.upload(src, f"od-ctu-{unit}-{stamp}.csv")
            ses = od_api.request("POST", "/agents/sessions", {
                "deployment_id": st["deployment"], "connectors": {"source": [{"type": "file", "id": fid}]}})["id"]
            runs[unit] = {"file_id": fid, "session": ses, "started": stamp}
            write_json(STATE, st)
            log(f"{unit}: uploaded {fid}, session {ses}")
    for unit in UNITS:
        out = output_file(unit)
        if out.exists() and not args.rerun:
            continue
        t0 = time.time()
        ses = od_api.wait(f"/agents/sessions/{runs[unit]['session']}", {"completed"}, every_s=10, timeout_s=3600,
                          label=f"{unit}: session {runs[unit]['session']}")
        runs[unit]["status"] = ses["status"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(od_api.download_result(runs[unit]["session"]))
        o = pd.read_csv(out)
        inv = o.invalid.astype(str).str.lower().eq("true")
        log(f"{unit}: {len(o)} windows, {int(inv.sum())} invalid (span a gap), "
            f"{int((o.predicted_label == 'anomaly').sum())} flagged; {time.time() - t0:.0f} s -> {rel(out)}")
        write_json(STATE, st)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
