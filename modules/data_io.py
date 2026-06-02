"""File I/O: reading, exporting, and metadata extraction."""
import os
import math
import pandas as pd
import numpy as np

ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ENCODINGS_TO_TRY = ['utf-8', 'gbk', 'gb2312', 'latin-1']


def _safe_json_value(v):
    """Convert NaN/Infinity to None so the value is valid JSON."""
    if v is None:
        return None
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    return v


def _sanitize_dict(d: dict) -> dict:
    """Recursively replace NaN/Infinity values with None in a dict."""
    result = {}
    for key, value in d.items():
        if isinstance(value, dict):
            result[key] = _sanitize_dict(value)
        elif isinstance(value, list):
            result[key] = [_safe_json_value(v) for v in value]
        else:
            result[key] = _safe_json_value(value)
    return result


def allowed_file(filename: str) -> bool:
    """Check extension against ALLOWED_EXTENSIONS."""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def read_file(file_path: str, original_filename: str):
    """
    Read CSV/Excel into DataFrame.
    For CSV: tries multiple encodings, falls back to utf-8 with errors='ignore'.
    For Excel: uses openpyxl engine.
    """
    ext = original_filename.rsplit('.', 1)[1].lower()

    if ext == 'csv':
        # Try each encoding
        for enc in ENCODINGS_TO_TRY:
            try:
                df = pd.read_csv(file_path, encoding=enc)
                if not df.empty:
                    return df
            except (UnicodeDecodeError, UnicodeError):
                continue
        # Final fallback
        df = pd.read_csv(file_path, encoding='utf-8', errors='ignore')
        if df.empty:
            raise ValueError('文件为空或无法解析')
        return df

    elif ext in ('xlsx', 'xls'):
        df = pd.read_excel(file_path, engine='openpyxl')
        if df.empty:
            raise ValueError('文件为空或无法解析')
        return df

    raise ValueError(f'不支持的文件格式: .{ext}')


def get_dataframe_summary(df: pd.DataFrame) -> dict:
    """Return summary statistics for the dataframe."""
    null_counts = df.isnull().sum().to_dict()
    # Guard against division by zero (empty DataFrame)
    n_rows = len(df)
    null_pcts = (df.isnull().sum() / n_rows * 100).round(2) if n_rows > 0 else pd.Series(0, index=df.columns)
    null_pcts = null_pcts.to_dict()

    def _safe_pct(v):
        """Return 0.0 for NaN percentages (no rows = no nulls)."""
        try:
            f = float(v)
            return 0.0 if (math.isnan(f) or math.isinf(f)) else f
        except (ValueError, TypeError):
            return 0.0

    result = {
        'shape': [n_rows, len(df.columns)],
        'rows': n_rows,
        'columns': list(df.columns),
        'dtypes': {col: str(df[col].dtype) for col in df.columns},
        'null_counts': {col: int(null_counts[col]) for col in df.columns},
        'null_percentages': {col: _safe_pct(null_pcts[col]) for col in df.columns},
        'total_nulls': int(df.isnull().sum().sum()),
        'memory_usage_mb': round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2),
    }
    return _sanitize_dict(result)


def get_column_info(df: pd.DataFrame) -> list:
    """Return per-column metadata for dropdowns and display."""
    result = []
    n_rows = len(df)
    for col in df.columns:
        is_num = pd.api.types.is_numeric_dtype(df[col])
        null_count = int(df[col].isnull().sum())
        null_pct = round(null_count / n_rows * 100, 2) if n_rows > 0 else 0.0
        result.append(_sanitize_dict({
            'name': str(col),
            'dtype': str(df[col].dtype),
            'null_count': null_count,
            'null_pct': null_pct,
            'unique_count': int(df[col].nunique()),
            'is_numeric': bool(is_num),
            'sample_values': [str(v) for v in df[col].dropna().head(5).tolist()],
        }))
    return result


def get_paginated_data(df: pd.DataFrame, page: int = 1, per_page: int = 50) -> dict:
    """Return paginated data for table display."""
    total_rows = len(df)
    total_pages = max(1, int(np.ceil(total_rows / per_page)))
    page = max(1, min(page, total_pages))

    start = (page - 1) * per_page
    end = start + per_page
    page_df = df.iloc[start:end]

    # Convert to list of lists, handling NaN/NaT -> None for valid JSON
    rows = page_df.where(page_df.notna(), None).values.tolist()
    # Recursively sanitize any remaining NaN/Inf floats
    rows = [[_safe_json_value(cell) for cell in row] for row in rows]

    return {
        'columns': list(df.columns),
        'rows': rows,
        'page': page,
        'per_page': per_page,
        'total_rows': total_rows,
        'total_pages': total_pages,
    }


def export_to_csv(df: pd.DataFrame, file_path: str, encoding: str = 'utf-8',
                  columns: list = None, include_index: bool = False) -> str:
    """Export df to CSV. Returns file_path."""
    export_df = df[columns] if columns else df
    export_df.to_csv(file_path, index=include_index, encoding=encoding)
    return file_path


def export_to_excel(df: pd.DataFrame, file_path: str,
                    columns: list = None, include_index: bool = False) -> str:
    """Export df to Excel. Returns file_path."""
    export_df = df[columns] if columns else df
    export_df.to_excel(file_path, index=include_index, engine='openpyxl')
    return file_path
