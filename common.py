"""Paths, constants and small helpers shared by every stage."""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent
RAW = REPO / "data" / "raw"
PREPARED = REPO / "data" / "prepared"
OUT = REPO / "out"                      # platform ids, so a rerun resumes
EVAL_OUT = REPO / "eval_out"

# Mendeley Data, "Versatile AHU fault detection: design, field validation and practical application" (Nehasil 2021).
DATASET_ID = "jkw85sm4v4"
DATASET_VERSION = 1

# The four units with data (AHU2 and AHU8 are nearly empty in the dataset).
UNITS = ["AHU1", "AHU18", "AHU23", "AHU24"]
STEP_S = 300                            # one row every 5 minutes
WINDOW = 24                             # 2 hours: od's window
STEP = 12                               # a window every hour (windows overlap by half)
ON = "logic__real_value__air_handling_unit"
WARM_UP = 12                            # rows dropped at the start of each on-period: 1 h of start-up

# The 20 points every unit has, not empty and not constant over the six months.
CHANNELS = [
    "air_temperature__real_value__exahust_air_inlet", "air_temperature__real_value__supply_air_outlet",
    "air_temperature__required_value__exahust_air_inlet", "logic__real_value__fan_exahust_air",
    "logic__real_value__fan_fresh_air", "logic__required_value__chiller_pump", "logic__required_value__heater",
    "logic__required_value__heater_pump", "logic__required_value__valve_exahust_air_outlet",
    "logic__required_value__valve_outdoor_air", "signal__required_value__chiller_valve",
    "signal__required_value__fan_exahust_air", "signal__required_value__fan_fresh_air",
    "signal__required_value__heat_recovery_bypass", "signal__required_value__heater_valve",
    "water_temperature__real_value__chiller_behind", "water_temperature__real_value__heater_before",
    "water_temperature__real_value__heater_behind", "logic__required_value__chiller",
    "water_temperature__required_value__heater",
]

COMPONENT = {
    "fan_fresh_air": "supply (fresh-air) fan", "fan_exahust_air": "exhaust fan",
    "valve_outdoor_air": "outdoor-air damper", "valve_exahust_air_outlet": "exhaust-air damper",
    "heater_valve": "heating coil valve", "heater_pump": "heating coil pump", "heater": "heating",
    "heater_behind": "heating coil, water leaving the coil", "heater_before": "heating plant supply water",
    "chiller_valve": "cooling coil valve", "chiller_pump": "cooling coil pump", "chiller": "cooling",
    "chiller_behind": "cooling coil, water leaving the coil", "heat_recovery_bypass": "heat-recovery bypass damper",
    "supply_air_outlet": "supply air leaving the unit", "exahust_air_inlet": "extract air from the zone",
}
UNITS_OF = {"air_temperature": "degC", "water_temperature": "degC", "signal": "%", "logic": "0/1 (5-min average)"}
# What each command drives: the command -> response pairs the Interpretation Agent's tools compare.
DRIVES = {
    "signal__required_value__fan_fresh_air": "logic__real_value__fan_fresh_air (whether the fan runs) should follow it",
    "signal__required_value__fan_exahust_air": "logic__real_value__fan_exahust_air (whether the fan runs) should follow it",
    "signal__required_value__heater_valve": "water_temperature__real_value__heater_behind and the supply air "
                                            "temperature rise as it opens",
    "signal__required_value__chiller_valve": "water_temperature__real_value__chiller_behind falls as it opens",
    "air_temperature__required_value__exahust_air_inlet": "the zone temperature set point; "
                                                          "air_temperature__real_value__exahust_air_inlet should follow it",
    "logic__required_value__valve_outdoor_air": "1 = open; the fans run only with the dampers open",
    "logic__required_value__valve_exahust_air_outlet": "1 = open; the fans run only with the dampers open",
}


def describe(column: str) -> dict:
    """A point's sensor metadata, from its name: what it measures, its unit, command or measurement, and what it drives."""
    quantity, kind, component = column.split("__")
    meta = {"measures": f"{COMPONENT.get(component, component)} {quantity.replace('_', ' ')}",
            "units": UNITS_OF[quantity],
            "description": {"required_value": "command or set point from the unit's controller",
                            "real_value": "measured"}.get(kind, kind)}
    if column in DRIVES:
        meta["description"] += f"; {DRIVES[column]}"
    return meta


def prepared_file(unit: str) -> Path:
    return PREPARED / f"ctu_{unit}.csv"


def labels_file(unit: str) -> Path:
    return PREPARED / f"ctu_{unit}_labels.csv"


WITHOUT = EVAL_OUT / "interpret_without"     # Stage 4's answers without od's attribution (production, 2026-12-01)


def output_file(unit: str) -> Path:
    return EVAL_OUT / "discover" / f"od-ctu_{unit}.csv"


def has_split(columns) -> bool:
    """Whether od's output columns hold its per-point split (discover.py --sensor-attribution)."""
    return all(f"sensor_score_{c}" in columns for c in CHANNELS)


def read_json(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"{rel(path)} not found: run the earlier stage first")
    return json.loads(path.read_text())


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, default=str))


def rel(p: Path) -> str:
    return str(p.relative_to(REPO)) if p.is_relative_to(REPO) else str(p)
