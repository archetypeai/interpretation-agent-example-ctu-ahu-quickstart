#!/usr/bin/env python3
"""Stage 1: prepare. One input file per unit for the Label-Free Anomaly Discovery agent (od).

    python prep/prepare.py

For each unit with data (AHU1, AHU18, AHU23, AHU24; AHU2 and AHU8 are nearly empty), from its spreadsheet:
- the rows where the unit is on (logic__real_value__air_handling_unit = 1) and every point is present: when the
  unit is off its points don't describe operation, and nights become gaps od won't window across;
- without the first hour of each on-period: fans ramp up and the heating overshoots at every start, and
  left in, those start-ups are what a label-free detector finds first (fault detection on HVAC leaves
  start-up transients out for the same reason);
- the 20 points every unit has (common.CHANNELS), and `timestamp` in seconds since 1970 (the sheet's Prague local
  time, converted to UTC).
No label goes into these files. The fault labels go to a sidecar, ctu_<unit>_labels.csv, which only Stage 4 reads.
Writes data/prepared/ctu_<unit>.csv, ctu_<unit>_labels.csv and prepare_report.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import CHANNELS, ON, PREPARED, RAW, STEP_S, UNITS, WARM_UP, labels_file, prepared_file, rel  # noqa: E402


def main() -> int:
    PREPARED.mkdir(parents=True, exist_ok=True)
    report = {}
    epoch = pd.Timestamp("1970-01-01", tz="UTC")
    for unit in UNITS:
        sheet = RAW / f"{unit}.xlsx"
        if not sheet.exists():
            raise SystemExit(f"{rel(sheet)} missing: run prep/download.py")
        s = pd.read_excel(sheet, sheet_name="Sheet1")
        t = pd.to_datetime(s["Time"]).dt.tz_localize("Europe/Prague", nonexistent="NaT", ambiguous="NaT")
        s["timestamp"] = ((t.dt.tz_convert("UTC") - epoch) // pd.Timedelta("1s")).where(t.notna())
        on = s[ON].fillna(0) >= 0.999
        period = (on != on.shift()).cumsum()                 # each run of on (or off) rows
        warm = on & (on.groupby(period).cumcount() < WARM_UP)
        rows = s[on & ~warm & s["timestamp"].notna() & s[CHANNELS].notna().all(axis=1)]
        rows[["timestamp", *CHANNELS]].astype({"timestamp": "int64"}).to_csv(prepared_file(unit), index=False)
        labels = rows[["timestamp", "fault"]].copy()
        labels["fault"] = labels["fault"].astype(str).str.strip().replace({"no fault": ""})
        labels.astype({"timestamp": "int64"}).to_csv(labels_file(unit), index=False)
        faulty = labels.fault != ""
        report[unit] = {"rows": len(rows), "of": len(s), "on_rows": int(on.sum()), "warm_up_rows": int(warm.sum()),
                        "fault_rows": int(faulty.sum()),
                        "fault_runs": int((faulty & (labels.fault != labels.fault.shift())).sum()),
                        "first": str(pd.Timestamp(rows.timestamp.iloc[0], unit="s")),
                        "last": str(pd.Timestamp(rows.timestamp.iloc[-1], unit="s"))}
        print(f"{unit}: {len(rows):,} of {len(s):,} rows (unit on {int(on.sum()):,}, less {int(warm.sum()):,} start-up rows), "
              f"{len(CHANNELS)} points, "
              f"{report[unit]['fault_rows']} fault rows in {report[unit]['fault_runs']} runs "
              f"({100 * report[unit]['fault_rows'] / len(rows):.1f}%)")
    (PREPARED / "prepare_report.json").write_text(json.dumps(report, indent=1))
    print(f"wrote {rel(PREPARED)}/ctu_<unit>.csv and ctu_<unit>_labels.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
