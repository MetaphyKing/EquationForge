"""
EquationForge Core - Data Loading Module
Handles CSV, JSON, and inline data ingestion with validation.

Author: ATLAS | Team Brain | Logan Smith / Metaphy LLC
"""

import csv
import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class DataSet:
    """Represents a loaded dataset ready for equation discovery."""
    columns: List[str]
    rows: List[Dict[str, float]]
    source: str
    row_count: int
    metadata: Dict = field(default_factory=dict)

    def get_column(self, col: str) -> List[float]:
        """Extract a single column as a flat list."""
        return [row[col] for row in self.rows if col in row]

    def get_columns(self, cols: List[str]) -> List[List[float]]:
        """Extract multiple columns as a list of lists."""
        return [[row.get(c, 0.0) for c in cols] for row in self.rows]

    def get_X_y(self, features: List[str], target: str) -> Tuple[List[List[float]], List[float]]:
        """Return feature matrix X and target vector y."""
        X = []
        y = []
        for row in self.rows:
            if target not in row:
                continue
            try:
                x_row = [float(row.get(f, 0.0)) for f in features]
                y_val = float(row[target])
                X.append(x_row)
                y.append(y_val)
            except (ValueError, TypeError):
                continue
        return X, y


def load_csv(filepath: str, numeric_only: bool = True,
             delimiter: str = ',') -> DataSet:
    """
    Load a CSV file into a DataSet.

    Args:
        filepath: Path to the CSV file
        numeric_only: If True, skip non-numeric columns
        delimiter: Column delimiter (default: comma)

    Returns:
        DataSet with all numeric data

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file is empty or has no numeric columns
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    rows_raw = []
    with open(filepath, 'r', newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        for row in reader:
            rows_raw.append(dict(row))

    if not rows_raw:
        raise ValueError(f"CSV file is empty: {filepath}")

    all_columns = list(rows_raw[0].keys())

    if numeric_only:
        numeric_cols = _detect_numeric_columns(rows_raw, all_columns)
    else:
        numeric_cols = all_columns

    if not numeric_cols:
        raise ValueError(f"No numeric columns found in: {filepath}")

    rows = []
    for raw_row in rows_raw:
        row = {}
        for col in numeric_cols:
            val = raw_row.get(col, '').strip()
            try:
                row[col] = float(val)
            except (ValueError, TypeError):
                row[col] = float('nan')
        rows.append(row)

    return DataSet(
        columns=numeric_cols,
        rows=rows,
        source=os.path.abspath(filepath),
        row_count=len(rows),
        metadata={'original_columns': all_columns, 'format': 'csv'}
    )


def load_json(filepath: str, records_key: Optional[str] = None) -> DataSet:
    """
    Load a JSON file into a DataSet.
    Supports: list of dicts, or {key: [list of dicts]}

    Args:
        filepath: Path to the JSON file
        records_key: If JSON is a dict, the key containing the records list

    Returns:
        DataSet with all numeric data

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If JSON structure is not supported
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, list):
        records = data
    elif isinstance(data, dict):
        if records_key and records_key in data:
            records = data[records_key]
        else:
            # Try to find a list value
            for v in data.values():
                if isinstance(v, list) and v and isinstance(v[0], dict):
                    records = v
                    break
            else:
                raise ValueError(
                    f"JSON must be a list of dicts or dict with a list. "
                    f"Use --records-key to specify the key."
                )
    else:
        raise ValueError(f"Unsupported JSON structure in: {filepath}")

    if not records:
        raise ValueError(f"JSON records list is empty: {filepath}")

    return load_inline(records, source=os.path.abspath(filepath))


def load_inline(data: List[Dict], source: str = "<inline>") -> DataSet:
    """
    Load a list of dicts into a DataSet.

    Args:
        data: List of row dictionaries
        source: Source identifier for metadata

    Returns:
        DataSet ready for equation discovery
    """
    if not data:
        raise ValueError("Data list is empty")

    all_columns = list(data[0].keys())
    numeric_cols = _detect_numeric_columns(data, all_columns)

    if not numeric_cols:
        raise ValueError("No numeric columns found in provided data")

    rows = []
    for raw_row in data:
        row = {}
        for col in numeric_cols:
            val = raw_row.get(col)
            if val is None:
                row[col] = float('nan')
            else:
                try:
                    row[col] = float(val)
                except (ValueError, TypeError):
                    row[col] = float('nan')
        rows.append(row)

    return DataSet(
        columns=numeric_cols,
        rows=rows,
        source=source,
        row_count=len(rows),
        metadata={'original_columns': all_columns, 'format': 'inline'}
    )


def validate(dataset: DataSet) -> List[str]:
    """
    Validate a DataSet and return a list of warnings.

    Returns:
        List of warning strings (empty = all good)
    """
    warnings = []

    if dataset.row_count == 0:
        warnings.append("Dataset is empty")
        return warnings

    if dataset.row_count < 10:
        warnings.append(
            f"Small dataset ({dataset.row_count} rows). "
            f"Results may not be statistically significant."
        )

    for col in dataset.columns:
        values = dataset.get_column(col)
        nan_count = sum(1 for v in values if v != v)  # NaN check
        if nan_count > 0:
            pct = 100 * nan_count / len(values)
            warnings.append(
                f"Column '{col}' has {nan_count} NaN values ({pct:.1f}%)"
            )

        finite_values = [v for v in values if v == v and not _is_inf(v)]
        if len(finite_values) < 3:
            warnings.append(
                f"Column '{col}' has fewer than 3 valid values — cannot fit"
            )
        elif _is_constant(finite_values):
            warnings.append(
                f"Column '{col}' is constant (all values = {finite_values[0]}) "
                f"— no information content"
            )

    return warnings


def filter_nan_rows(dataset: DataSet, columns: List[str]) -> DataSet:
    """Remove rows where any of the specified columns is NaN."""
    clean_rows = []
    for row in dataset.rows:
        if all(
            col in row and row[col] == row[col] and not _is_inf(row[col])
            for col in columns
        ):
            clean_rows.append(row)

    return DataSet(
        columns=dataset.columns,
        rows=clean_rows,
        source=dataset.source,
        row_count=len(clean_rows),
        metadata={**dataset.metadata, 'filtered': True, 'original_rows': dataset.row_count}
    )


def _detect_numeric_columns(rows: List[Dict], columns: List[str]) -> List[str]:
    """Return columns that contain at least 50% numeric values."""
    numeric = []
    for col in columns:
        numeric_count = 0
        for row in rows[:100]:  # Sample first 100 rows
            val = str(row.get(col, '')).strip()
            try:
                float(val)
                numeric_count += 1
            except (ValueError, TypeError):
                pass
        if numeric_count >= len(rows[:100]) * 0.5:
            numeric.append(col)
    return numeric


def _is_constant(values: List[float]) -> bool:
    """Check if all values are the same."""
    return len(set(values)) <= 1


def _is_inf(val: float) -> bool:
    """Check if value is infinity."""
    try:
        return val == float('inf') or val == float('-inf')
    except (TypeError, OverflowError):
        return False
