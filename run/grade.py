#!/usr/bin/env python3
"""Stage 5: Grade. Open the fault labels and compare.

Not part of either agent: this example's own evaluation, run locally. The only stage that reads the fault
labels (data/prepared/ctu_<unit>_labels.csv); the agents never saw them.

    python run/grade.py

Per unit:
- od's ranking: the AUROC of its score for "the window is a fault" (at least half its rows labelled)
  against every other valid window, and how many of the 20 highest-scoring windows touch a fault;
- od's detections: each labelled fault run, caught or not (a flagged window overlapping it);
- each Stage 3 episode: the fault its peak window holds, if any;
- each Stage 4 explanation of a fault window: does it name the part of the unit the fault is in (by the
  points it mentions), and does it call the window normal? Word checks; read the answers too.
Writes eval_out/grade/grade.json.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import EVAL_OUT, UNITS, labels_file, output_file, read_json, rel, write_json  # noqa: E402

# The part of the unit each fault is in, by a word of its label, and the points an explanation would name.
PARTS = [
    ("fan", ["fan_fresh_air", "fan_exahust_air", "supply (fresh-air) fan", "exhaust fan", "fan"]),
    ("damper", ["valve_outdoor_air", "valve_exahust_air_outlet", "damper", "fan_fresh_air", "fan_exahust_air", "fan"]),
    ("dampres", ["valve_outdoor_air", "valve_exahust_air_outlet", "damper", "fan_fresh_air", "fan_exahust_air", "fan"]),
    ("heating", ["heater", "heating"]),
    ("cooling", ["chiller", "cooling"]),
    ("zone inlet", ["supply_air_outlet", "supply air"]),
    ("zone outlet", ["exahust_air_inlet", "extract air", "zone temperature"]),
    ("regimes", ["exahust_air_inlet", "set point", "heater", "chiller", "regime"]),
    ("heat exchanger", ["heat_recovery", "heat recovery", "bypass"]),
    ("pressure", ["fan_fresh_air", "fan_exahust_air", "fan"]),
]


def part_words(fault: str) -> list[str]:
    low = fault.lower()
    for key, words in PARTS:
        if key in low:
            return words
    return []


def calls_normal(text: str) -> bool:
    low = text.lower().replace("*", "")
    return any(w in low for w in ("operating normally", "normal state", "no specific fault", "no fault",
                                  "within normal", "operating within expected"))


def auroc(y, s) -> float:
    y, s = np.asarray(y, bool), np.asarray(s, float)
    pos, neg = s[y], s[~y]
    if not len(pos) or not len(neg):
        return float("nan")
    ranks = pd.Series(np.concatenate([pos, neg])).rank().to_numpy()
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def fault_in(lab: pd.DataFrame, a: float, b: float) -> tuple[float, str]:
    m = (lab.timestamp >= a) & (lab.timestamp <= b)
    f = lab.fault[m]
    named = f[f != ""]
    return (float((f != "").mean()) if m.any() else 0.0), (named.mode().iloc[0] if len(named) else "")


def main() -> int:
    review = read_json(EVAL_OUT / "review" / "review.json")
    interp = EVAL_OUT / "interpret" / "interpret.json"
    answers = {(e["unit"], e["episode"]): e for e in read_json(interp)["episodes"]} if interp.exists() else {}
    result, by_fault = {"units": {}}, defaultdict(lambda: [0, 0])
    for unit in UNITS:
        o = pd.read_csv(output_file(unit))
        lab = pd.read_csv(labels_file(unit), keep_default_na=False)
        valid = o[~o.invalid.astype(str).str.lower().eq("true")].copy()
        share_name = [fault_in(lab, a, b) for a, b in zip(valid.start_timestamp, valid.finish_timestamp)]
        valid["share"], valid["fault"] = [s for s, _ in share_name], [n for _, n in share_name]
        flagged = valid.predicted_label.eq("anomaly")
        runs = []
        faulty = lab.fault != ""
        starts = lab.index[faulty & (lab.fault != lab.fault.shift())]
        for i in starts:
            j = i
            while j + 1 < len(lab) and lab.fault[j + 1] == lab.fault[i]:
                j += 1
            hit = valid[flagged & (valid.finish_timestamp >= lab.timestamp[i]) & (valid.start_timestamp <= lab.timestamp[j])]
            runs.append({"fault": lab.fault[i], "start": str(pd.Timestamp(lab.timestamp[i], unit="s")),
                         "caught": bool(len(hit))})
            by_fault[lab.fault[i]][0] += bool(len(hit))
            by_fault[lab.fault[i]][1] += 1
        top20 = valid.sort_values("anomaly_score", ascending=False).head(20)
        ur = {"valid_windows": len(valid), "flagged": int(flagged.sum()),
              "flagged_touching_a_fault": int((flagged & (valid.share > 0)).sum()),
              "auroc": round(auroc(valid.share >= 0.5, valid.anomaly_score), 3),
              "top20_touching_a_fault": int((top20.share > 0).sum()),
              "fault_runs": len(runs), "caught": sum(r["caught"] for r in runs), "runs": runs, "episodes": []}
        print(f"=== {unit}: AUROC {ur['auroc']}; top-20 windows touching a fault {ur['top20_touching_a_fault']}/20; "
              f"fault runs caught {ur['caught']}/{ur['fault_runs']}; flagged windows touching a fault "
              f"{ur['flagged_touching_a_fault']}/{ur['flagged']}")
        for e in review[unit]:
            row = o.loc[e["peak_window"]]
            share, name = fault_in(lab, row.start_timestamp, row.finish_timestamp)
            ep = {"rank": e["rank"], "start": e["start"], "fault": name, "fault_share": round(share, 2)}
            a = answers.get((unit, e["rank"]))
            if a:
                text = a["answer"].lower()
                words = part_words(name)
                ep["names_the_part"] = bool(words) and any(w.lower() in text for w in words) if name else None
                ep["calls_it_normal"] = calls_normal(a["answer"])
            ur["episodes"].append(ep)
            tag = f"{name} ({share:.0%} of the window)" if name else "no labelled fault"
            extra = ""
            if "calls_it_normal" in ep:
                extra = (f"; explanation names the part: {'n/a' if ep['names_the_part'] is None else 'yes' if ep['names_the_part'] else 'no'}"
                         f"; calls it normal: {'yes' if ep['calls_it_normal'] else 'no'}")
            print(f"  {e['rank']}. {e['start']}  {tag}{extra}")
        result["units"][unit] = ur
        print()
    result["by_fault"] = {k: {"caught": a, "runs": b} for k, (a, b) in sorted(by_fault.items())}
    total = sum(v[0] for v in by_fault.values()), sum(v[1] for v in by_fault.values())
    print(f"=== fault runs caught by the Label-Free Anomaly Discovery Agent, all units: {total[0]}/{total[1]}")
    for k, (a, b) in sorted(by_fault.items(), key=lambda kv: (-kv[1][0] / kv[1][1], kv[0])):
        print(f"  {a}/{b}  {k}")
    write_json(EVAL_OUT / "grade" / "grade.json", result)
    print(f"wrote {rel(EVAL_OUT / 'grade' / 'grade.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
