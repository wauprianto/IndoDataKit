"""Optional DataFrame integration. Importing the core never imports pandas."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from .table import _Cleaner, Report

if TYPE_CHECKING:
    import pandas as pd


def clean_dataframe(frame: pd.DataFrame, schema: Mapping[str, str], *,
                    errors: str = "raise") -> tuple[pd.DataFrame, Report]:
    """Keep index and non-target dtypes. Selected columns use object dtype."""
    try:
        import pandas as pd
    except ImportError:
        raise ImportError("Install IndoDataKit with the pandas extra") from None
    if not isinstance(frame, pd.DataFrame) or not frame.columns.is_unique:
        raise ValueError("Expected a DataFrame with unique column names")
    cleaner = _Cleaner(schema, errors, frame.columns)
    columns = list(schema)
    out = frame.copy(deep=True)
    cleaned: dict[str, list] = {col: [] for col in columns}
    for values in frame[columns].itertuples(index=False, name=None):
        record = {}
        for col, value in zip(columns, values):
            if not pd.api.types.is_scalar(value):
                raise ValueError("Cleaning rules require scalar cells")
            record[col] = None if pd.isna(value) else value
        result = cleaner.apply(record)
        for col in columns:
            cleaned[col].append(result[col])
    for col in columns:
        out[col] = pd.Series(cleaned[col], index=frame.index, dtype=object)
    return out, cleaner.report


def load_dataset(name: str) -> pd.DataFrame:
    """Return a bundled dataset with codes kept as strings."""
    import pandas as pd
    from .datasets import rows

    return pd.DataFrame(rows(name), dtype="string")
