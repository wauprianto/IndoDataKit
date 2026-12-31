"""Optional DataFrame integration. Importing the core never imports pandas."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .table import _Cleaner, Report

if TYPE_CHECKING:
    import pandas as pd


def clean_dataframe(frame: pd.DataFrame, schema: Mapping[str, str], *,
                    errors: str = "raise", input_number_format: str = "indonesian",
                    max_invalid: int | None = None) -> tuple[pd.DataFrame, Report]:
    """Keep index and non-target dtypes. Selected columns use object dtype."""
    try:
        import pandas as pd
        import numpy as np
    except ImportError:
        raise ImportError("Install IndoDataKit with the pandas extra") from None
    if not isinstance(frame, pd.DataFrame) or not frame.columns.is_unique:
        raise ValueError("Expected a DataFrame with unique column names")
    cleaner = _Cleaner(schema, errors, frame.columns,
                       input_number_format=input_number_format,
                       max_invalid=max_invalid)
    columns = list(schema)
    out = frame.copy(deep=True)
    cleaned: dict[str, list] = {col: [] for col in columns}
    # Iterate the original arrays to preserve scalar dtype (notably float32,
    # whose conversion through Python float changes its decimal spelling).
    for values in zip(*(frame[col].array for col in columns)):
        record = {}
        for col, value in zip(columns, values):
            if not pd.api.types.is_scalar(value):
                raise ValueError("Cleaning rules require scalar cells")
            # Decimal signaling NaNs cannot safely pass through pd.isna.
            # A quiet NaN is missing (as in pandas); signaling/infinite
            # Decimals reach validation as invalid rather than crashing here.
            adapted: Any = value
            if isinstance(value, Decimal):
                adapted = None if value.is_qnan() else value
            elif pd.isna(value):
                adapted = None
            elif isinstance(value, np.bool_):
                adapted = bool(value)
            elif isinstance(value, np.integer):
                adapted = int(value)
            elif isinstance(value, np.floating):
                # str uses the scalar dtype's shortest decimal representation.
                # Converting float32 to Python float first introduces binary
                # artifacts and can change a user's intended decimal value.
                adapted = Decimal(str(value))
            record[col] = adapted
        result = cleaner.apply(record)
        for col in columns:
            cleaned[col].append(result[col])
    for col in columns:
        out[col] = pd.Series(cleaned[col], index=frame.index, dtype=object)
    return out, cleaner.finalize()


def load_dataset(name: str) -> pd.DataFrame:
    """Return a bundled dataset with codes kept as strings."""
    import pandas as pd
    from .datasets import rows

    return pd.DataFrame(rows(name), dtype="string")
