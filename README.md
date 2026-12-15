# The Label-Free Anomaly Discovery Agent and the Interpretation Agent on air-handling units: quickstart

> Six months of building-management logs from four air-handling units, every 5 minutes. Nobody
> has labelled them. The **Label-Free Anomaly Discovery Agent** finds the stretches that are
> unlike the rest of each unit's operation; this example measures what stands out in each, and
> the **Interpretation Agent** explains it in words, against an ordinary stretch of the same unit.
> The dataset's fault labels are opened only at the end, to grade both.

## TL;DR

- **What:** two Archetype AI platform agents in a row, through **Agent Lifecycle 2.0**
  (project → blueprint → package → deployment → session):
  - the **Label-Free Anomaly Discovery Agent** (blueprint `od`), in **batch**: scores every 2-hour window of a unit's six months
    against the unit's other windows (Omega 1.5 embeddings plus 7 statistics per point, fused into a Local
    Outlier Factor). No labels, no normal reference, nothing trained ahead of time.
  - the **Interpretation Agent** (blueprint `interpretation-agent`), in **serving**: one request for each of the top 5
    episodes per unit (20 of the 269 episodes the Label-Free Anomaly Discovery Agent flagged), answered in 2–4 seconds with an explanation
    that quotes measured values.
- **Data:** the [CTU air-handling-unit fault dataset](https://doi.org/10.17632/jkw85sm4v4.1) (Nehasil 2021,
  Czech Technical University in Prague, CC BY 4.0): six real air-handling units, March–August 2019,
  every 5 minutes, with **25 kinds of fault induced on purpose** (closed dampers, fans off, stuck
  valves, spoofed sensors, …) and labelled. This example uses the four units with data.
- **Why this dataset suits the Interpretation Agent:** its points come as commands and their responses
  (a fan's command and whether it runs; a valve's command and the coil water temperature; a zone set
  point and the zone temperature), the relation the agent's tools are built to compare.
- **The stages:**

| stage | what happens | where | time |
|---|---|---|---|
| 0 | **Download** the dataset from Mendeley Data (29 MB) | your computer | ~10 s |
| 1 | **Prepare** one file per unit: operating rows, 20 points, no labels | your computer | ~30 s |
| 2 | **Discover:** the Label-Free Anomaly Discovery Agent scores every 2-hour window of each unit, and with `--sensor-attribution` says which points made each score | platform, batch | ~7 min |
| 3 | **Review:** flagged windows become episodes; what stands out in each, from the data, and the points `od` names | your computer | ~10 s |
| 4 | **Interpret:** the Interpretation Agent explains each episode's peak window, sent the points `od` names | platform, serving | a few minutes to deploy, then ~1 min |
| 4c | *Optional:* the answers with and without `od`'s attribution, side by side | your computer | ~1 s |
| 5 | **Grade:** open the fault labels; compare the detections and the explanations | your computer | ~10 s |

- **Result:** the Label-Free Anomaly Discovery Agent catches **61 of the 79 induced fault runs** with no labels (every run of 12 of the 23
  fault types in these units). On AHU1, the three top episodes are all induced faults, and each explanation
  names the right part of the unit: the dampers closed (the fans stop running though commanded), and the
  supply-air sensor reading 117 °C on average against a usual 21 °C. None of the 20 explanations calls an
  episode normal. Many top episodes on the other units have no fault label: some are unlabelled events
  worth a look, others ordinary control swings.

## How it works

```mermaid
flowchart LR
    D["Mendeley Data<br/>6 unit spreadsheets"] --> S01["Stages 0–1<br/>download, prepare<br/>(your computer)"]
    S01 --> S2["Stage 2: Discover<br/><b>Label-Free Anomaly<br/>Discovery Agent</b> (batch)<br/>a score per 2-hour window,<br/>and which points made it"]
    S2 --> S3["Stage 3: Review<br/>episodes, what stands out,<br/>od's points (your computer)"]
    S3 --> S4["Stage 4: Interpret<br/><b>Interpretation Agent</b> (serving)<br/>an explanation per episode"]
    S4 --> S5["Stage 5: Grade<br/>against the fault labels<br/>(your computer)"]
    L[("fault labels<br/>ctu_&lt;unit&gt;_labels.csv")] -.->|read only here| S5
```

- **The Label-Free Anomaly Discovery Agent says *that* a window is unusual, and which points made it so.** It returns a
  score and a label per window, and with `--sensor-attribution` (its `attribution` value) each score split
  by point.
- **Stage 3 picks the points `od` names, and measures them.** For an episode's highest-scoring window, the
  points with the largest shares of the score, and each one's level or spread against the unit's usual
  window. For AHU1's dampers-closed episode: the two fans, the exhaust fan running 0.08 of the time against
  a usual 1.00.
- **Only the top 5 episodes per unit go to the Interpretation Agent,** ranked by their highest window
  score: a subset of what the Label-Free Anomaly Discovery Agent flagged, sized for review (Stage 4 says how they are chosen).
- **The Interpretation Agent explains that finding.** It is given the episode's highest-scoring window, an ordinary window of the same
  unit near the same time, what stands out (in the points' own units) and what each point measures and
  drives, and answers with an explanation measured against the ordinary window. That is the agent's
  contract: the detection findings come from an upstream agent, and the Interpretation Agent interprets
  them.
- **The fault labels are read only in Stage 5.**
- **Without `--sensor-attribution`** (a deployment whose `od` lacks it), Stage 3 picks the points from the
  data alone, by robust z, and every stage works the same. Stage 4c compares the two.

## The data

Building-management-system logs of six air-handling units at the Czech Technical University, 2019-03-01 to
2019-08-31, one row every 5 minutes (52,705 rows per unit). The dataset's author induced 25 kinds of fault
by hand, 118 times, and labelled every row. AHU2 and AHU8 are nearly empty, so this example uses AHU1,
AHU18, AHU23 and AHU24.

**The points** are named `<quantity>__<kind>__<component>`: `kind` is `required_value` (a command or set
point from the unit's controller) or `real_value` (a measurement). The 20 every unit has:

| group | command | response |
|---|---|---|
| supply and exhaust fans | `signal__required_value__fan_fresh_air`, `…__fan_exahust_air` (%) | `logic__real_value__fan_fresh_air`, `…__fan_exahust_air`: whether the fan runs (0/1, as 5-minute averages) |
| dampers | `logic__required_value__valve_outdoor_air`, `…__valve_exahust_air_outlet` (0/1) | the fans run only with the dampers open |
| heating coil | `signal__required_value__heater_valve` (%), `logic__required_value__heater`, `…__heater_pump`, `water_temperature__required_value__heater` | `water_temperature__real_value__heater_behind` (°C, water leaving the coil), `…__heater_before` (plant supply) |
| cooling coil | `signal__required_value__chiller_valve` (%), `logic__required_value__chiller`, `…__chiller_pump` | `water_temperature__real_value__chiller_behind` (°C) |
| zone temperature | `air_temperature__required_value__exahust_air_inlet` (the set point, °C) | `air_temperature__real_value__exahust_air_inlet` (°C, extract air from the zone) |
| supply air | — | `air_temperature__real_value__supply_air_outlet` (°C) |
| heat recovery | `signal__required_value__heat_recovery_bypass` (%) | — |

**The faults** (the dataset's own names): dampers closed in heating, cooling or ventilation; fans off;
heating or cooling valve closed, fully open or stuck at 50 %; heating or cooling pump on or off in the wrong
regime; zone inlet or outlet sensor reporting −20 °C or 150 °C; quick regime cycling; heat exchanger closed;
differential-pressure sensor tubes disconnected. Each lasts 1–3.5 hours. Two (the pressure-sensor tubes)
act on points that are empty in the data, and are seen only through their side effects.

## Setup

```sh
git clone https://github.com/archetypeai/interpretation-agent-example-ctu-ahu-quickstart.git
cd interpretation-agent-example-ctu-ahu-quickstart
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt          # archetypeai (the official client), numpy, pandas, openpyxl
cp .env.example .env                     # then fill in ATAI_API_KEY and ATAI_API_ENDPOINT
```

- **Endpoint:** `https://platform.u1.archetypeai.app/api`, with your Archetype AI API key. It serves both
  `od` and `interpretation-agent`.
- **`--sensor-attribution` needs an `od` that lists `attribution`** (`GET /api/agents/blueprints/od`):
  production as of 2026-12-14. Elsewhere, leave the flag out of `discover.py` and `interpret.py`; every stage works the same, with
  Stage 3's robust-z points. A state file in `out/` is pinned to the deployment it was made on: a run on
  another one stops with `… is for https://…`.
- **`.env` wins over** `ATAI_API_KEY` / `ATAI_API_ENDPOINT` exported in your shell. Every platform script
  prints the endpoint it uses and the key's last 4 characters.
- **Skip to Stage 2:** the prepared files are in the repo (`data/prepared/`), so Stages 0–1 are optional.
- **Before your first run,** move `eval_out/` aside to compare your outputs with ours. Platform ids go to
  `out/`, which is not in the repo.

## The stages

Every script runs from the repo folder and is safe to rerun.

### Stage 0: download

```sh
python prep/download.py
```

Lists the dataset's files through Mendeley Data's public API and downloads them into `data/raw/`
(6 unit spreadsheets, the fault schedule, a point-naming diagram), checking each file's size.

### Stage 1: prepare

```sh
python prep/prepare.py
```

One file per unit, from its spreadsheet:
- **the rows where the unit is on** (`logic__real_value__air_handling_unit` = 1) and every point is present:
  when the unit is off its points don't describe operation, and nights become gaps the Label-Free Anomaly Discovery Agent won't window across;
- **without the first hour of each on-period:** fans ramp up and the heating overshoots at every start, and
  left in, those start-ups are what a label-free detector finds first (fault detection on HVAC leaves start-up
  transients out for the same reason);
- **the 20 points every unit has**, and `timestamp` in seconds since 1970 (the sheet's Prague local time,
  converted to UTC).

No label goes into these files. The fault labels go to a sidecar per unit, which only Stage 5 reads.

**Expect:**

```
AHU1: 17,038 of 52,705 rows (unit on 18,743, less 1,681 start-up rows), 20 points, 572 fault rows in 23 runs (3.4%)
AHU18: 13,136 of 52,705 rows (unit on 14,755, less 1,596 start-up rows), 20 points, 415 fault rows in 18 runs (3.2%)
AHU23: 20,610 of 52,705 rows (unit on 21,834, less 1,223 start-up rows), 20 points, 442 fault rows in 20 runs (2.1%)
AHU24: 11,377 of 52,705 rows (unit on 12,929, less 1,552 start-up rows), 20 points, 368 fault rows in 18 runs (3.2%)
```

Faults are 2–3.5 % of each unit's rows: rare, as a label-free detector assumes. **Writes:**
`data/prepared/ctu_<unit>.csv`, `ctu_<unit>_labels.csv` and `prepare_report.json`.

### Stage 2: Discover

```sh
python run/discover.py --sensor-attribution
```

**`--sensor-attribution`** asks `od` which points made each score: it sets `attribution: true` in the copy of
`od`, and each output row gets a `sensor_score_<point>` column per point (below). Labels and scores are the
same as without it. Without the flag, `python run/discover.py` runs `od` as before (its own copy and state,
`out/discover_state.json`; the same output).

In the project `Interpretation Agent CTU AHU quickstart` (reused if it exists): a copy of `od` with this
example's values (the `timestamp` column, the 20 points, windows of 24 rows (2 h) every 12 rows (1 h), and
`max_temporal_gap` 600 s so a window that spans a night or a missing row is marked invalid), packaged,
deployed as `batch`, and one session per unit. The Label-Free Anomaly Discovery Agent fits on each unit's own windows and scores the same windows.

**Expect:**

```
AHU1: 1418 windows, 262 invalid (span a gap), 90 flagged; 224 s -> eval_out/discover/od-ctu_AHU1.csv
AHU18: 1093 windows, 250 invalid (span a gap), 127 flagged; 11 s -> eval_out/discover/od-ctu_AHU18.csv
AHU23: 1716 windows, 189 invalid (span a gap), 203 flagged; 184 s -> eval_out/discover/od-ctu_AHU23.csv
AHU24: 947 windows, 215 invalid (span a gap), 122 flagged; 1 s -> eval_out/discover/od-ctu_AHU24.csv
```

**Writes:** `eval_out/discover/od-ctu_<unit>.csv` (`finish_timestamp, start_timestamp, predicted_label,
invalid, anomaly_score`, and with `--sensor-attribution` a `sensor_score_<point>` for each of the 20 points),
and `out/discover_attr_state.json`.

#### What `od` returns with `--sensor-attribution`

The output without the flag, plus a `sensor_score_<point>` column for each of the 20 points (25 columns).
They split the window's score above 1 by point, so **they add up to `anomaly_score − 1`**: 1 is LOF's
"as dense as its neighbours", and only the excess is split. A point scores high when it sets the window
apart from its nearest windows more than it sets them apart from theirs; a negative score means the point
makes the window look *more* ordinary. A point's Omega embedding and its 7 statistics count together.

On our run (production, 2026-12-14): every label and score is the same as without the flag (production,
2026-12-01), every valid window's scores add up to `anomaly_score − 1` within 2×10⁻⁷, and invalid windows
have none. On flagged windows the top point takes a
median 41% of the score above 1; 30% of all values are negative.

A split `od` can't make doesn't fail the session: `od` posts a warning event (`sensor attribution skipped:
…`) and leaves the columns empty. `discover.py --sensor-attribution` checks the events, that every valid window
has its scores, and that they add up; on a failure it deletes that unit's output and a rerun starts a new
session for it.


### Stage 3: Review

```sh
python run/review.py
```

This example's own code, run locally. Flagged windows that overlap or touch merge into an **episode**, ranked
by its highest score. For the episode's highest-scoring window: every point's level (mean) and spread (std)
as a robust z against the unit's usual window. On/off points that hardly ever change have no interquartile
range; their standard deviation is used instead, so "the fan stopped" can still stand out. When Stage 2 ran
with `--sensor-attribution`, each episode also gets an `od:` line: the points `od` says made the peak
window's score (below), which Stage 4 sends. No label is read.

**Expect** (AHU1):

```
=== AHU1: 1156 windows scored; 90 flagged in 40 episodes
  1. Tue Jun 11 09:00 -> Tue Jun 11 13:55   4 windows  peak 3.14  fan_exahust_air logic (real) level -14, fan_exahust_air logic (real) spread +6, fan_fresh_air logic (real) spread +4
       od: fan_exahust_air logic (real) 57%, fan_fresh_air logic (real) 30%
  2. Wed Jul 17 10:25 -> Wed Jul 17 14:20   3 windows  peak 3.13  supply_air_outlet air (real) level +106, supply_air_outlet air (real) spread +32, chiller_valve signal (cmd) spread +11
       od: supply_air_outlet air (real) 64%
  3. Fri Mar 01 07:00 -> Fri Mar 01 14:55   7 windows  peak 3.03  heater water (cmd) spread +17, fan_exahust_air logic (real) level -14, fan_fresh_air logic (real) level -13
       od: fan_fresh_air logic (real) 42%, fan_exahust_air logic (real) 41%
```

Times are UTC. **Writes:** `eval_out/review/review.{md,json}`.

#### How `od`'s points are picked

For each episode, `review.py` takes its peak window's 20 sensor scores, divides each by
`anomaly_score − 1` to get its **share**, and keeps the points with the largest positive shares **until
they cover 60% of the score above 1, at most 3** (`od_channels()` in `run/review.py`). AHU18 #3 (labelled
"dampers closed during heating"), peak window 2019-03-01 08:00 UTC, score 3.2548 (2.2548 above 1):

| point | sensor score | share | positive shares so far |
|---|---|---|---|
| `logic__real_value__fan_exahust_air` | +0.9009 | **40.0%** | 40.0% |
| `logic__real_value__fan_fresh_air` | +0.8133 | **36.1%** | **76.0%**: past 60%, stop |
| `logic__required_value__heater` | +0.2536 | 11.2% | |
| `water_temperature__required_value__heater` | +0.1348 | 6.0% | |
| `signal__required_value__heat_recovery_bypass` | +0.1254 | 5.6% | |
| 4 more | | 0.4–2.8% each | |
| `valve_exahust_air_outlet`, `valve_outdoor_air` | 0 | 0% | |
| 9 more | | −1.5% to −0.0% each | |

The shares add up to 100% (the positive ones to 104%; the negatives take back the rest). The fans
stopping, which no nearby window does, take three quarters of the score; the heating points, the
controller reacting, come next; the damper commands, which still say "open" as in the neighbouring
windows, take nothing. Across the 20 episodes this gives 2 points for 12, 1 for 5 (a point over 60% on
its own: AHU18 #5's fresh-air fan at 63%) and 3 for 3 (AHU24 #1, split 26 / 26 / 25%).

**60% and 3 are this example's choice,** not `od`'s or the platform's: the Interpretation Agent skill
advises the 2–3 channels a detection rests on. At 80%, AHU18 #3 would also send
`logic__required_value__heater` (87%). Other rules (the top 2; every point over 10%) are untested.


### Stage 4: Interpret

```sh
python run/interpret.py --sensor-attribution             # the top 5 episodes of each unit: 20 requests
python run/interpret.py --sensor-attribution --dry-run   # write the requests only
```

**`--sensor-attribution`** sends the points `od` names (Stage 3) as `contributing_channels`. Without it,
`python run/interpret.py` sends Stage 3's robust-z points instead; everything else in the request is the
same (Stage 4c compares the two).

**Which detections are sent: a subset of what the Label-Free Anomaly Discovery Agent flagged.**

1. The Label-Free Anomaly Discovery Agent labels each window `anomaly` or `normal` with its own threshold (Stage 2).
2. Stage 3 merges flagged windows that overlap or touch into **episodes** and ranks the episodes by their
   highest window score.
3. Stage 4 sends the **top 5 episodes per unit**, and for each only its **highest-scoring window**.

| unit | windows flagged by the Label-Free Anomaly Discovery Agent | episodes | sent to the Interpretation Agent |
|---|---|---|---|
| AHU1 | 90 | 40 | 5 |
| AHU18 | 127 | 53 | 5 |
| AHU23 | 203 | 118 | 5 |
| AHU24 | 122 | 58 | 5 |
| total | 542 | 269 | 20 |

- **Why 5:** it isn't learned from the data. It's a review budget: 20 explanations a person can read and
  check against the labels in Stage 5. Ranking by score puts the likeliest faults first: in Stage 5, a higher
  score means a fault more often (AUROC 0.80–0.90 per unit).
- **Why one window per episode:** an episode is one event. Its highest-scoring window is where it differs
  most from the rest of the unit, and one request per episode keeps the explanations one-to-one with the
  events.
- **Only `anomaly` is sent as a detection.** No ordinary window is sent to be explained, so this example
  does not test whether the agent would call an ordinary window ordinary. Ordinary windows only go in as
  references (below).
- **To send more:** `python run/review.py --top 10 && python run/interpret.py --sensor-attribution --top 10`
  (40 requests).
  `interpret.py` can only send what `review.py` wrote, so raise both.

For each episode sent, one request to the Interpretation Agent:

| part of the request | what goes in | from |
|---|---|---|
| `detection.window` | the episode's highest-scoring window: 24 rows (2 h), the 20 points | Stage 2 and the input file |
| `detection.predicted_state` | `anomaly` | Stage 2 |
| `detection.contributing_channels` | the points `od` says made the window's score (without `--sensor-attribution`: the points of the 3 robust-z features that stand out most) | Stages 2 and 3 |
| `context.references.normal` | an ordinary window of the same unit: valid, not flagged, a score at or under the unit's median, within 7 days and as close as possible in time of day, so the season and daily regime match | Stages 2 and 3 |
| `context.state_definitions` | `anomaly`: for each of those points, its level or its spread (whichever is further from usual), as this window's value against the unit's usual one, in the point's units; `normal`: the unit under its own control | Stage 3 |
| `context.sensor_metadata` | per point, from its name: what it measures, its unit, command or measurement, and for a command what it drives | the dataset's naming |

For AHU1's top episode, the request carries:

```json
"contributing_channels": ["logic__real_value__fan_exahust_air", "logic__real_value__fan_fresh_air"],
"anomaly": {"label": "anomaly", "definition": "A 2-hour stretch the anomaly detector found unlike most of this unit's operation over six months. Against the unit's usual 2 hours: logic__real_value__fan_exahust_air averages 0.08 0/1 here against a usual 1.00 (much lower); logic__real_value__fan_fresh_air swings with a standard deviation of 0.20 0/1 here against a usual 0.00 (somewhat more)."},
"normal": {"label": "normal", "definition": "The unit running under its own control, as it usually does over these six months: fans run with their commands, coil water temperatures follow their valves, and the zone temperature follows its set point."},
"signal__required_value__fan_fresh_air": {"measures": "supply (fresh-air) fan signal", "units": "%", "description": "command or set point from the unit's controller; logic__real_value__fan_fresh_air (whether the fan runs) should follow it"},
"signal__required_value__heater_valve": {"measures": "heating coil valve signal", "units": "%", "description": "command or set point from the unit's controller; water_temperature__real_value__heater_behind and the supply air temperature rise as it opens"}
```

The window is 2019-06-11 10:00 UTC; the reference, 2019-06-12 09:55. Every request is saved as sent in
`eval_out/interpret/requests/`. To look at one:

```sh
jq 'walk(if type == "array" and length > 4 and (.[0] | type) == "number" then .[0:3] + ["… \(length) values"] else . end)' \
  eval_out/interpret/requests/ctu_AHU1_ep1.json
jq '.request | {contributing_channels: .detection.contributing_channels, states: .context.state_definitions}' \
  eval_out/interpret/requests/ctu_AHU24_ep4.json
```

**`contributing_channels` is not every channel.** The window, the reference and the metadata carry all 20;
`contributing_channels` tells the agent which few the detection rests on. Its tools can still measure any
of the 20 (the AHU1 #2 answer points at the heating valve and the coil water, neither sent as contributing),
but with all 20 described and none marked, the agent explained a stopped exhaust fan as warm air and
fouled coils (Stage 4b).

For AHU18 #3 (dampers closed during heating):

```json
"contributing_channels": ["logic__real_value__fan_exahust_air", "logic__real_value__fan_fresh_air"],
"anomaly": {"label": "anomaly", "definition": "A 2-hour stretch the anomaly detector found unlike most of this unit's operation over six months. Against the unit's usual 2 hours: logic__real_value__fan_exahust_air averages 0.12 0/1 here against a usual 1.00 (much lower); logic__real_value__fan_fresh_air averages 0.08 0/1 here against a usual 1.00 (much lower)."}
```

where, without `--sensor-attribution`, Stage 3's robust z picks the heating valve, the heating water set point and the heat-recovery bypass
(`heater_valve swings with a standard deviation of 4.89 % here against a usual 0.00 (far more); …`).

The agent runs as a **serving** deployment in the same project as the Label-Free Anomaly Discovery Agent: a copy of `interpretation-agent`,
packaged, deployed, one session, each request sent to `POST /agents/sessions/{id}/query`. The deployment is
stopped at the end (`--keep` leaves it up).

Each answer is printed under its episode's line as it arrives, wrapped to the terminal (at most 100
columns). What it says (production, 2026-12-14; all 20 in `eval_out/interpret/interpret.md`):

| episode | fault label (read only in Stage 5) | the Interpretation Agent's answer (shortened) |
|---|---|---|
| AHU1 #1, Jun 11 | dampers closed during cooling | "the exhaust fan … running at a significantly lower rate of 0.08 compared to its usual 1.00 … inspect the exhaust fan's control signals and mechanical components" |
| AHU1 #2, Jul 17 | zone inlet sensor reports 150 °C | "the supply air leaving the unit … averaging 117.3 degC … significantly higher than the usual 21.1 degC … a potential issue with the heating logic or valve control". The values are right; the cause (a spoofed sensor) is not. |
| AHU1 #3, Mar 1 | dampers closed during heating | "the fresh-air and exhaust fans running at a significantly lower rate … averaging 0.08 … compared to … 1.00 … verify the fan power supply and control signals" |
| AHU18 #5, May 10 | a differential-pressure sensor tube disconnected | "the supply (fresh-air) fan logic … averaging 0.12 … the usual 1.00 … check the physical status and control signals of the fresh-air fan" |
| AHU24 #4, Mar 29 | none | "The exhaust air temperature … swung with a standard deviation of 53.0 degC, far exceeding the usual 0.14 degC … check the sensors and control loops for the exhaust air temperature". The same 150 °C zone-sensor fault is labelled on AHU1 that day, but not on AHU24: probably an unlabelled induced fault. |
| AHU23 #1, Jul 11 | none | fan commands swinging (standard deviation 5.16% and 10.3% against near zero): "the controller is actively modulating the fans": ordinary control activity, or an unlogged event |

**Writes:** `eval_out/interpret/interpret.{md,json}` (per episode: the window, the reference window, what
stands out, the answer, its tokens and time) and `requests/`.

### Stage 4b: Context (optional)

```sh
python run/context.py --sensor-attribution                          # AHU1, episode 1 (dampers closed during cooling)
python run/context.py --sensor-attribution --unit AHU24 --episode 1
```

**`--sensor-attribution`** puts `od`'s points in steps 4 and 5, as Stage 4 sends them; without it, Stage 3's
robust-z points.

How much does the answer depend on what the agent is told? One episode's window (AHU1 #1), sent five
times. The window and the reference window stay the same; each step adds one piece of context to the
request before it, and step 5 is Stage 4's request. Reads no label. The results below are from production
(2026-12-14), with `--sensor-attribution`. For this episode `od` names the same two fans as robust z, so
steps 1–4 are the same requests with or without the flag; only step 5's `anomaly` definition differs (it
leaves out the exhaust fan's spread). The same ladder as the
[MetroPT-3 quickstart](https://github.com/archetypeai/interpretation-agent-example-metropt-quickstart)'s.

What each step's request holds (saved in `eval_out/context/requests/`):

| field | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| `detection.window` | the window | same | same | same | same |
| `context.references.normal`, `background_state` | none | Stage 4's reference window | same | same | same |
| `sensor_metadata` | as the dataset names each point: what it measures, its unit, `required value` or `real value` | same | each command with what it drives (as in Stage 4) | same | same |
| `detection.contributing_channels` | none | none | none | the exhaust and fresh-air fans (`od`'s points; here the same as robust z's) | same |
| `state_definitions` | generic: "a 2-hour stretch unlike most of this unit's operation over six months" | generic | generic | generic | what stands out, in the points' units (as in Stage 4) |

| step | adds | quotes a reference level | names a point that stands out | prompt tokens |
|---|---|---|---|---|
| 1 data only | the window; the points as the dataset names them; generic states; no reference | n/a | yes | 4,446 |
| 2 + reference | an ordinary window of the same unit as `normal` | yes | yes | 27,645 |
| 3 + command/response | each command described with what it drives | yes | **no** | 15,228 |
| 4 + contributing channels | the points that stand out in this window | yes | yes | 14,905 |
| 5 + what stands out | the definitions say what stands out (Stage 4's request) | yes | yes | 4,803 |

What each answer says (all five in `eval_out/context/context.md`):

1. **Data only:** finds the exhaust fan at 0.0833 over the window, "contrasting with the typical behavior
   recorded in the healthy baseline where it averaged 0.9583": with no reference sent, that is the
   fresh-air fan in the same window, an invented baseline. "Inspect the exhaust fan motor and control
   wiring".
2. **+ reference:** the exhaust fan "dropped from 1.0 to 0.0, indicating the fan stopped", and reads the
   heat-recovery bypass cycling between 0% and 100% as "a control loop attempting to compensate for the
   lost exhaust flow"; "check the exhaust fan motor and control wiring".
3. **+ command/response:** **loses the fan.** It quotes the extract air (26.18 °C against 24.86 °C) and
   the supply air (21.08 °C against 20.99 °C), reads "running hotter than usual", and suggests "the cooling
   coils and air filters". With 20 points described and none singled out, it reads ones that moved a
   little.
4. **+ contributing channels:** back on the fan: "the exhaust fan … dropped from a continuous 1.0 status to
   0.0 … whereas in the healthy baseline it remains consistently at 1.0 … inspect the exhaust fan's power
   supply and mechanical components".
5. **+ what stands out:** every figure against the unit's usual window (the exhaust fan at 0.08 against
   1.00; the fresh-air fan's standard deviation 0.20 against 0.00): Stage 4's answer for this episode.

Production gave these same answers, word for word, on 2026-12-01 and 2026-12-14. The agent's answer to
one request still depends on where it runs: on another deployment (2026-12-07) the same requests 1–3 drew
other answers. Step 1 found the fan "contrasting with the typical behavior of the unit" and asked for a
healthy baseline, step 2 said "inspect the exhaust fan mechanism and its control logic", and step 3 quoted
only the extract air and suggested to "check the exhaust fan operation and damper positions". Step 4's
answer was the same word for word.

No step here names the dampers, the labelled cause (on the other deployment step 3 did, only as something
to check): a closed damper shows up here as the fans it stops. On this unit the signature is large enough that the agent finds it with no
context at all; in the MetroPT ladder, the leak was read as a fault only from step 4. In both, **what keeps
the answer on the finding is `contributing_channels`:** here, without them, more description (step 3) moved
it to a temperature, on both deployments. The two checks are mechanical (a reference window's average
quoted to 2 decimals; a standing-out point named), so read the answers too.

**Writes:** `eval_out/context/context.{md,json}` and `requests/`.

### Stage 4c (optional): with and without `od`'s sensor attribution

```sh
python run/compare.py                    # both answers per episode: eval_out/interpret/side_by_side.md
python run/compare.py --faults-only      # only the 8 episodes with a labelled fault
```

**With** is Stage 4 (`interpret.py --sensor-attribution`, `eval_out/interpret/`). **Without** is the same 20
episodes sent with Stage 3's robust-z points, kept in `eval_out/interpret_without/` (production,
2026-12-01). Attribution leaves `od`'s scores alone, so both send the same episodes, peak windows,
references and metadata; only `contributing_channels` and the `anomaly` definition differ, in 18 of the 20
episodes. The same requests without attribution sent on another deployment (2026-12-07) gave the same
answer word for word for 19 of the 20, and the 20th (AHU1 #5) the same reading in other words. Stage 5 grades both on the
fault episodes. To make the "without" side yourself: `python run/interpret.py` (it writes to
`eval_out/interpret/`), move that folder to `eval_out/interpret_without/`, then run Stage 4 again with the
flag.

On the 8 episodes with a labelled fault:

| episode | labelled fault | with: `od`'s points | without: robust-z points | which answer is better |
|---|---|---|---|---|
| AHU18 #3 | dampers closed, heating | both fans | heating valve, heating set point, bypass | **With**: "the exhaust fan … and the fresh-air fan … running at significantly lower rates … verify the physical status and control signals of the exhaust and fresh-air fans". The robust-z answer is all heating-control volatility and never mentions the fans |
| AHU1 #3 | dampers closed, heating | both fans | heating set point, both fans | **With**: the fans not running, and to check why they don't engage. The robust-z answer leads with the heating set point and recommends checking its stability |
| AHU18 #5 | a fan pressure tube disconnected | fresh-air fan | heating valve, heating set point, fresh-air fan | **With**: the fresh-air fan isn't running; check the fan. The robust-z answer recommends inspecting the heating valve actuators |
| AHU18 #4, AHU23 #3 | quick regime cycling | zone set point | set point, heating valve (+ supply air) | both find the swinging set point; the robust-z answer adds the heating valve and the supply-air effect |
| AHU1 #1 | dampers closed, cooling | both fans | both fans | the same points; much the same answer |
| AHU1 #2 | zone sensor reading 150 °C | supply-air temperature | supply-air temperature, cooling valve | neither says sensor fault: one blames heating, the other cooling |
| AHU24 #1 | heating pump on during ventilation | fan commands, set point | fan commands | both miss it, through the fans |

**3 better, 2 slightly less complete, 3 the same or both wrong.** The agent leads with the first
contributing point; robust z often puts the controller's reaction (heating set points swinging) ahead of
the fault, and the answer then sends the operator to the wrong part. `od`'s points are fewer and closer to
the fault, and its answers shorter. Eight labelled episodes on one dataset: an illustration, not a
statistic.

Stage 5's word check scores both alike (7 of 8 explanations name the part; none calls a fault
normal; the points sent name it in 7 of 8 with and 6 of 8 without) and misses this: it counts any mention of the part's words, and the robust-z answer to AHU18 #3
passes on "heat-recovery bypass **damper**". Read the answers.

**Writes:** `eval_out/interpret/side_by_side.md`.

#### Why the two picks differ: robust z against `od`'s split

Stage 3's robust z describes each feature on its own: `(this window's value − the unit's usual value) /
interquartile range`, over the unit's valid windows (the standard deviation across windows when the
interquartile range is 0). A point that almost never moves has a tiny interquartile range, so any movement
gets an enormous z: AHU18's heating valve command has a spread of exactly 0 in 74% of its windows and an
interquartile range of 0.0025, so a swing with a standard deviation of 4.89% is **z +1961**, and it comes
first. That swing is the controller reacting to the closed dampers, not the fault. Robust z can't tell a
fault from the controller's response to it, compares the window with the median window rather than its
nearest ones, and has nothing to do with why `od` flagged the window.

`od`'s split says how much each point set the window apart from its nearest windows, in the space `od`
used. A valve that swings in many similar windows adds little; fans that stop, which nothing nearby does,
add most. On AHU18 four of the five episodes lead with the heating valve's spread by robust z (z +1961 to
+8712); `od` names the fans or the zone set point.

### Stage 5: Grade

```sh
python run/grade.py
```

The only stage that reads the fault labels. Per unit: the Label-Free Anomaly Discovery Agent's AUROC for "the window is a fault", how many of
the 20 highest-scoring windows touch a fault, which labelled fault runs a flagged window overlaps, which
episodes are faults, and for each Stage 4 explanation of a fault window whether it names the part of the unit
the fault is in and whether it calls the window normal. When Stage 4 ran with `--sensor-attribution`, each
fault episode is graded with it and without it (Stage 4c's `eval_out/interpret_without/`), each also on
whether the points sent name the part.

**Expect:**

```
=== AHU1: AUROC 0.806; top-20 windows touching a fault 16/20; fault runs caught 18/23; flagged windows touching a fault 47/90
  1. Tue Jun 11 09:00  Dampers are closed during cooling regime (100% of the window)
       with: channels name the part: yes; explanation names the part: yes; calls it normal: no
       without: channels name the part: yes; explanation names the part: yes; calls it normal: no
  …
=== fault runs caught by the Label-Free Anomaly Discovery Agent, all units: 61/79
  4/4  Both fan differential pressure sensor tubes are disconnected
  4/4  Dampers are closed during cooling regime
  …
  0/4  Heating pump is OFF during heating regime

=== the Interpretation Agent on the fault episodes, with and without od's attribution
  with attribution     channels name the part 7/8; explanation names the part 7/8; calls it normal 0/8
  without attribution  channels name the part 6/8; explanation names the part 7/8; calls it normal 0/8
```

**Writes:** `eval_out/grade/grade.json`.

### Clean up the platform

```sh
python run/cleanup.py           # list what would be deleted
python run/cleanup.py --yes     # delete it
```

Stage 4's objects first (sessions, the serving deployment, its package, the copy of `interpretation-agent`),
then Stage 2's (sessions, the batch deployment, its package, the copy of `od`; with and without
`--sensor-attribution`), then the project if nothing else is left in it. Uploaded files stay.

## Results

Our run on production on 2026-12-01. The run with `--sensor-attribution` on production (2026-12-14; the
outputs in `eval_out/`) gave every label and score the same, so the same table:

| unit | windows scored | flagged | flagged touching a fault | AUROC | fault runs caught | top-20 windows touching a fault | top-5 episodes that are faults |
|---|---|---|---|---|---|---|---|
| AHU1 | 1,156 | 90 | 47 | 0.81 | 18 / 23 | 16 | 3 |
| AHU18 | 843 | 127 | 37 | 0.83 | 14 / 18 | 12 | 3 |
| AHU23 | 1,527 | 203 | 42 | 0.90 | 18 / 20 | 7 | 1 |
| AHU24 | 732 | 122 | 25 | 0.80 | 11 / 18 | 13 | 1 (+1 probably unlabelled) |

- **Faults caught in every run** (no labels): dampers closed in any regime, fans off, heating valve closed,
  heating pump on during ventilation, zone sensors reading 150 °C, the zone outlet sensor reading −20 °C, both
  pressure-sensor faults
  (through their effect on the fans). **Missed:** heating pump off (0/4) and the heat exchanger closed (0/1),
  which barely move the logged points.
- **Explanations:** 20, in 2–4 s each, with and without `od`'s attribution. Each explanation of a fault
  window names the right part of the unit except AHU24 #1 (a heating fault during ventilation, explained
  through the fan commands). None calls an episode normal. With attribution, the points sent name the part
  in 7 of 8 fault episodes, against 6 of 8 by robust z, and three answers lead with the fault instead of the
  controller's reaction to it (Stage 4c).

## What this says

- **On data with commands and responses, both agents do their part.** The Label-Free Anomaly Discovery Agent ranks induced faults high without
  any label; the Interpretation Agent explains them with the pair that diverged (a fan commanded but not
  running) and the values against an ordinary window of the same unit.
- **It explains the signature, not always the cause.** For a supply-air sensor stuck at 150 °C it reports the
  temperature correctly but blames the heating; for what is probably the same fault on AHU24's extract-air
  sensor (unlabelled there) it suggests checking the sensors.
- **The contributing channels keep the explanation on the finding.** With 20 points described and no
  `contributing_channels`, the agent explained a stopped exhaust fan as warm air and fouled coils (Stage 4b).
  The agent leads with the first point it is sent, so which points matters: `od`'s own split names the
  fault's points more often than a robust z, which favours points that almost never move (Stage 4c).
- **A label-free detector finds more than the labels.** Most flagged windows touch no labelled fault. Some
  are probably unlabelled events (AHU24's 150 °C extract-air reading on the day the same fault is labelled on
  AHU1); others are ordinary control activity. The ranking is better than the threshold: on AHU1, 16 of the
  20 highest-scoring windows are faults.
- **Preparation matters for a label-free detector.** With start-ups left in, they fill the top of the ranking;
  without them (Stage 1), more of the top windows are faults.

## Repo layout

| path | what it is |
|---|---|
| `common.py` | paths, units, windows, the 20 points and their descriptions |
| `od_api.py` | the Lifecycle 2.0 calls, on the official python client ([`archetypeai`](https://github.com/archetypeai/python-client)) |
| `prep/download.py`, `prep/prepare.py` | Stages 0 and 1 |
| `run/discover.py` | Stage 2: the Label-Free Anomaly Discovery Agent on the platform, batch (`--sensor-attribution`: and its split of each score by point) |
| `run/review.py` | Stage 3: episodes, what stands out, and `od`'s points when Stage 2 has them, local |
| `run/interpret.py` | Stage 4: the Interpretation Agent, serving (`--sensor-attribution`: sent `od`'s points) |
| `run/compare.py` | Stage 4c: the answers with and without `od`'s attribution, side by side, local |
| `run/context.py` | Stage 4b (optional): one window, five requests, more context each time |
| `run/grade.py` | Stage 5: against the fault labels, local; with and without `od`'s attribution |
| `run/cleanup.py` | deletes what Stages 2 and 4 made on the platform |
| `data/prepared/` | the four input files and their label sidecars (Stage 1) |
| `eval_out/` | every stage's output from our run |

## Licence

- **The code and documentation:** Apache License 2.0 ([LICENSE](LICENSE)).
- **The data files in `data/prepared/`** and the request files in `eval_out/interpret/requests/`,
  `eval_out/interpret_without/requests/` and
  `eval_out/context/requests/`: derived from
  the CTU dataset and licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), like the
  original; **not** Apache-2.0. Their attribution is below and in
  [`data/prepared/README.md`](data/prepared/README.md).
- **The rest of `eval_out/`:** the outputs of our run, under the Apache License 2.0.

## Data attribution

The data comes from **Versatile AHU fault detection: design, field validation and practical application**:
Nehasil, O. (2021), Czech Technical University in Prague, Mendeley Data, V1,
[doi:10.17632/jkw85sm4v4.1](https://doi.org/10.17632/jkw85sm4v4.1), licensed under the
[Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/).
The accompanying article is in Energy and Buildings (2021), doi:10.1016/j.enbuild.2021.110781.

**What was changed** (December 2026, by `prep/prepare.py`): for AHU1, AHU18, AHU23 and AHU24, the rows where
the unit is on and every point is present, less the first hour of each on-period; the 20 points every unit
has; timestamps converted from Prague local time to seconds since 1970 (UTC); the fault labels moved to a
separate file per unit, with "no fault" left blank. The author and the university are not involved in this
example and do not endorse it.
