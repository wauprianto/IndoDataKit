"""Run after installing the pandas extra. All example data are synthetic."""

import json
from pathlib import Path

from indodatakit.pandas import clean_dataframe, load_dataset

schema = json.loads(Path(__file__).with_name("schema.json").read_text(encoding="utf-8"))
source = load_dataset("sample")
cleaned, report = clean_dataframe(source, schema, errors="coerce")
assert source.loc[0, "provinsi"] == "Jabar"
assert report.invalid == 3

# Keep the count of valid observations alongside every mean.
summary = cleaned.groupby("provinsi", as_index=False).agg(
    n=("nominal", "count"), mean_idr=("nominal", "mean")
)
print(summary.to_string(index=False))
print(report.as_dict())
