"""IndoDataKit — tools for Indonesian data."""

from . import clean
from .currency import format_number, format_rupiah, parse_number, parse_percent, parse_rupiah
from .dates import format_date, parse_date, parse_datetime
from .phone import normalize_phone
from .region import normalize_province, normalize_regency
from .table import CellError, InvalidThresholdError, Report, clean_csv, clean_records

__version__ = "1.0.0rc1"
__all__ = [
    "clean", "parse_rupiah", "format_rupiah", "parse_number", "format_number", "parse_percent",
    "parse_date", "format_date", "parse_datetime", "normalize_phone", "normalize_province",
    "normalize_regency", "clean_csv", "clean_records", "Report", "CellError", "InvalidThresholdError", "__version__",
]
