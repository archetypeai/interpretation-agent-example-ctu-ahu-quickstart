#!/usr/bin/env python3
"""Stage 3: Review. The unusual episodes, and what stands out in each, from the data alone.

Not part of the Label-Free Anomaly Discovery agent: this example's own post-processing of its output
(Stage 2), run locally. No label is read.

    python run/review.py
    python run/review.py --top 8

For each unit:
1. Episodes: od's flagged windows (label `anomaly`), merged when they overlap or touch, ranked by their
   highest score.
2. What stands out: for every point, its level (mean) and spread (std) over the episode's highest-scoring
   window, as a robust z against the unit's usual window: (value - median) / interquartile range over the
   valid windows. On/off points that hardly ever change have no interquartile range; their standard
   deviation is used instead, so "the fan stopped" can still stand out.
Writes eval_out/review/review.md and review.json.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import CHANNELS, EVAL_OUT, STEP_S, UNITS, output_file, prepared_file, rel, write_json  # noqa: E402

SHOW = 3


def short(channel: str) -> str:
    """A point's name without its quantity, for tables: `fan_fresh_air (real)`."""
    quantity, kind, component = channel.split("__")
    return f"{component} {quantity.split('_')[0]} ({'cmd' if kind == 'required_value' else 'real'})"


def window_features(unit: str, o: pd.DataFrame) -> pd.DataFrame:
    """Per output window: each point's mean and std over the input rows it covers."""
    d = pd.read_csv(prepared_file(unit))
    t = d.timestamp.to_numpy()
    rows = []
    for a, b in zip(o.start_timestamp, o.finish_timestamp):
        w = d.iloc[np.searchsorted(t, a, "left"):np.searchsorted(t, b, "right")]
        rows.append({f"{c} level": w[c].mean() for c in CHANNELS} | {f"{c} spread": w[c].std() for c in CHANNELS})
    return pd.DataFrame(rows)


def usual(feats: pd.DataFrame, valid: pd.Series) -> pd.Series:
    """Each feature's usual value: its median over the unit's valid windows."""
    return feats[valid].median()


def robust_z(feats: pd.DataFrame, valid: pd.Series) -> pd.DataFrame:
    base = feats[valid]
    med = base.median()
    scale = (base.quantile(.75) - base.quantile(.25))
    scale = scale.where(scale > 0, base.std()).replace(0, np.nan)
    return (feats - med) / scale


def episodes(o: pd.DataFrame) -> list[list[int]]:
    """Flagged windows, merged while each starts before the previous one ends (plus one sample)."""
    out, cur = [], []
    for i in np.flatnonzero((o.predicted_label == "anomaly").to_numpy()):
        if cur and o.start_timestamp[i] > o.finish_timestamp[cur[-1]] + STEP_S:
            out.append(cur)
            cur = []
        cur.append(int(i))
    return out + ([cur] if cur else [])


def stands_out(z: pd.Series) -> list[tuple[str, float]]:
    z = z.dropna()
    return [(f, round(float(v), 1)) for f, v in z.reindex(z.abs().sort_values(ascending=False).index)[:SHOW].items()]


def when(ts: float) -> str:
    return pd.Timestamp(ts, unit="s").strftime("%a %b %d %H:%M")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=5, help="episodes shown per unit")
    args = ap.parse_args()
    md, js = ["# Review: unusual episodes found by the Label-Free Anomaly Discovery agent", ""], {}
    for unit in UNITS:
        o = pd.read_csv(output_file(unit))
        valid = ~o.invalid.astype(str).str.lower().eq("true")
        z = robust_z(window_features(unit, o), valid)
        eps = sorted(episodes(o), key=lambda e: -o.anomaly_score[e].max())
        head = (f"## {unit}: {int(valid.sum())} windows scored; {int((o.predicted_label == 'anomaly').sum())} "
                f"flagged in {len(eps)} episodes\n")
        print(head.replace("## ", "=== "))
        md += [head, "| # | from (UTC) | to | windows | peak score | what stands out in the peak window (robust z) |",
               "|---|---|---|---|---|---|"]
        js[unit] = []
        for k, e in enumerate(eps[:args.top], 1):
            peak = max(e, key=lambda i: o.anomaly_score[i])
            top = stands_out(z.loc[peak])
            text = ", ".join(f"{short(f.rsplit(' ', 1)[0])} {f.rsplit(' ', 1)[1]} {v:+.0f}" for f, v in top)
            row = {"rank": k, "start": when(o.start_timestamp[e[0]]), "end": when(o.finish_timestamp[e[-1]]),
                   "windows": len(e), "peak": round(float(o.anomaly_score[peak]), 3), "peak_window": peak,
                   "stands_out": [{"feature": f, "z": v} for f, v in top],
                   "start_epoch": int(o.start_timestamp[e[0]]), "end_epoch": int(o.finish_timestamp[e[-1]])}
            js[unit].append(row)
            print(f"  {k}. {row['start']} -> {row['end']}  {len(e):2d} windows  peak {row['peak']:.2f}  {text}")
            md.append(f"| {k} | {row['start']} | {row['end']} | {len(e)} | {row['peak']:.2f} | {text} |")
        md.append("")
        print()
    out = EVAL_OUT / "review"
    out.mkdir(parents=True, exist_ok=True)
    (out / "review.md").write_text("\n".join(md) + "\n")
    write_json(out / "review.json", js)
    print(f"wrote {rel(out / 'review.md')}, {rel(out / 'review.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
