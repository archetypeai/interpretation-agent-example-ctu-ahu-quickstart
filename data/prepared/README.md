# Prepared input files: data attribution

`ctu_AHU1.csv`, `ctu_AHU18.csv`, `ctu_AHU23.csv`, `ctu_AHU24.csv` and their `*_labels.csv` sidecars are derived
from the **CTU air-handling-unit fault dataset**:

> Nehasil, O. (2021). *Versatile AHU fault detection: design, field validation and practical application*
> [Dataset]. Czech Technical University in Prague. Mendeley Data, V1. https://doi.org/10.17632/jkw85sm4v4.1

These files are licensed under the
[Creative Commons Attribution 4.0 International License (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/),
like the dataset they come from. They are **not** covered by this repository's Apache License 2.0, which
applies to its code.

**Changes made** (December 2026, by `prep/prepare.py` in this repository):

- only the units with data: AHU1, AHU18, AHU23, AHU24;
- only the rows where the unit is on (`logic__real_value__air_handling_unit` = 1) and every point is present,
  less the first hour (12 rows) of each on-period;
- only the 20 points every unit has, not empty and not constant;
- timestamps converted from the sheets' Prague local time to seconds since 1970 (UTC);
- the fault labels moved to a sidecar file per unit (`ctu_<unit>_labels.csv`), with "no fault" left blank.

The dataset's author and the university are not involved in this example and do not endorse it.
