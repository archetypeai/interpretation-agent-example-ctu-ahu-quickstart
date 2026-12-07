#!/usr/bin/env python3
"""Stage 5: Grade. Open the fault labels and compare.

Not part of either agent: this example's own evaluation, run locally. The only stage that reads the fault
labels (data/prepared/ctu_<unit>_labels.csv); the agents never saw them.

    python run/grade.py
    python run/grade.py --sensor-attribution  # the Stage 4c run: with od's attribution against without (Stage 4)

Per unit:
- od's ranking: the AUROC of its score for "the window is a fault" (at least half its rows labelled)
  against every other valid window, and how many of the 20 highest-scoring windows touch a fault;
- od's detections: each labelled fault run, caught or not (a flagged window overlapping it);
- each Stage 3 episode: the fault its peak window holds, if any;
- each Stage 4 explanation of a fault window: does it name the part of the unit the fault is in (by the
  points it mentions), and does it call the window normal? Word checks; read the answers too.
Writes eval_out/grade/grade.json.

--sensor-attribution grades the run made with --sensor-attribution at every stage, from eval_out/*_attr/. Each fault
episode's explanation with od's attribution (eval_out/interpret_attr/) is graded beside Stage 4's, without
it (eval_out/interpret/; the same windows, since attribution leaves od's scores alone), each also on
whether the contributing_channels sent name the part, with a total for each. Writes
eval_out/grade_attr/grade.json.
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import EVAL_OUT, UNITS, labels_file, output_file, read_json, rel, stage_dir, write_json  # noqa: E402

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


def names(texts: list[str], words: list[str]) -> bool:
    return bool(words) and any(w.lower() in t.lower() for t in texts for w in words)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sensor-attribution", action="store_true", help="grade the --sensor-attribution run (Dev), both Stage 4 runs")
    args = ap.parse_args()
    review = read_json(stage_dir("review", args.sensor_attribution) / "review.json")
    runs_of = {"with": EVAL_OUT / "interpret_attr", "without": EVAL_OUT / "interpret"} if args.sensor_attribution else \
        {"": EVAL_OUT / "interpret"}
    answers = {k: {(e["unit"], e["episode"]): e for e in read_json(p / "interpret.json")["episodes"]}
               for k, p in runs_of.items() if (p / "interpret.json").exists()}
    totals = {k: defaultdict(int) for k in answers}
    result, by_fault = {"units": {}}, defaultdict(lambda: [0, 0])
    for unit in UNITS:
        o = pd.read_csv(output_file(unit, args.sensor_attribution))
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
            words = part_words(name)
            lines = []
            for run, got in answers.items():
                a = got.get((unit, e["rank"]))
                if not a:
                    continue
                g = {"names_the_part": names([a["answer"]], words) if name else None,
                     "calls_it_normal": calls_normal(a["answer"])}
                if args.sensor_attribution:
                    g = {"contributing_channels": a["contributing_channels"],
                         "channels_name_the_part": names(a["contributing_channels"], words) if name else None} | g
                if run:
                    ep[run] = g
                else:
                    ep |= g
                yn = lambda v: "n/a" if v is None else "yes" if v else "no"
                lines.append((f"{run}: " if run else "") + (f"channels name the part: {yn(g['channels_name_the_part'])}; "
                                                            if args.sensor_attribution else "")
                             + f"explanation names the part: {yn(g['names_the_part'])}; "
                               f"calls it normal: {yn(g['calls_it_normal'])}")
                if name:
                    t = totals[run]
                    t["fault episodes"] += 1
                    t["channels name the part"] += bool(g.get("channels_name_the_part"))
                    t["explanation names the part"] += bool(g["names_the_part"])
                    t["calls it normal"] += g["calls_it_normal"]
            ur["episodes"].append(ep)
            tag = f"{name} ({share:.0%} of the window)" if name else "no labelled fault"
            if len(lines) == 1 and not args.sensor_attribution:
                print(f"  {e['rank']}. {e['start']}  {tag}; {lines[0]}")
            else:
                print(f"  {e['rank']}. {e['start']}  {tag}" + "".join(f"\n       {x}" for x in lines))
        result["units"][unit] = ur
        print()
    result["by_fault"] = {k: {"caught": a, "runs": b} for k, (a, b) in sorted(by_fault.items())}
    total = sum(v[0] for v in by_fault.values()), sum(v[1] for v in by_fault.values())
    print(f"=== fault runs caught by the Label-Free Anomaly Discovery Agent, all units: {total[0]}/{total[1]}")
    for k, (a, b) in sorted(by_fault.items(), key=lambda kv: (-kv[1][0] / kv[1][1], kv[0])):
        print(f"  {a}/{b}  {k}")
    if args.sensor_attribution:
        result["stage4"] = {k: dict(v) for k, v in totals.items()}
        print("\n=== the Interpretation Agent on the fault episodes, with and without od's attribution")
        for k, t in totals.items():
            n = t["fault episodes"]
            print(f"  {k + ' attribution':<20} channels name the part {t['channels name the part']}/{n}; "
                  f"explanation names the part {t['explanation names the part']}/{n}; calls it normal {t['calls it normal']}/{n}")
    out = stage_dir("grade", args.sensor_attribution) / "grade.json"
    write_json(out, result)
    print(f"wrote {rel(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
