"""Data cleaning: missing value handling and outlier detection."""
import pandas as pd
import numpy as np
from scipy import stats


def get_null_summary(df: pd.DataFrame) -> list:
    """Return per-column null statistics, sorted by null count descending."""
    result = []
    for col in df.columns:
        null_count = int(df[col].isnull().sum())
        result.append({
            'column': str(col),
            'dtype': str(df[col].dtype),
            'null_count': null_count,
            'null_pct': round(null_count / len(df) * 100, 2) if len(df) > 0 else 0,
            'total_rows': len(df),
        })
    result.sort(key=lambda x: x['null_count'], reverse=True)
    return result


def handle_missing_values(df: pd.DataFrame, columns: list, method: str,
                          fill_value: str = None):
    """
    Handle missing values in specified columns.

    Args:
        df: Input DataFrame
        columns: List of column names to process
        method: 'drop' | 'mean' | 'median' | 'mode' | 'custom' | 'ffill' | 'bfill'
        fill_value: Custom fill value, used when method='custom'

    Returns:
        (new_df, stats_dict)
    """
    new_df = df.copy()
    before_counts = {col: int(df[col].isnull().sum()) for col in columns}
    rows_before = len(new_df)

    for col in columns:
        if col not in new_df.columns:
            raise ValueError(f'列 "{col}" 不存在')

        null_mask = new_df[col].isnull()

        if method == 'drop':
            new_df = new_df.dropna(subset=[col])
        elif method == 'mean':
            if not pd.api.types.is_numeric_dtype(new_df[col]):
                raise ValueError(f'列 "{col}" 不是数值类型，无法使用均值填充')
            new_df[col] = new_df[col].fillna(new_df[col].mean())
        elif method == 'median':
            if not pd.api.types.is_numeric_dtype(new_df[col]):
                raise ValueError(f'列 "{col}" 不是数值类型，无法使用中位数填充')
            new_df[col] = new_df[col].fillna(new_df[col].median())
        elif method == 'mode':
            mode_vals = new_df[col].mode()
            if len(mode_vals) > 0:
                new_df[col] = new_df[col].fillna(mode_vals[0])
        elif method == 'custom':
            if fill_value is None:
                fill_value = ''
            new_df[col] = new_df[col].fillna(fill_value)
        elif method == 'ffill':
            new_df[col] = new_df[col].ffill()
        elif method == 'bfill':
            new_df[col] = new_df[col].bfill()
        else:
            raise ValueError(f'不支持的填充方法: {method}')

    rows_after = len(new_df)
    after_counts = {col: int(new_df[col].isnull().sum()) for col in columns}

    method_names = {
        'drop': '删除缺失值所在行',
        'mean': '均值填充',
        'median': '中位数填充',
        'mode': '众数填充',
        'custom': f'自定义值填充 ({fill_value})',
        'ffill': '前向填充',
        'bfill': '后向填充',
    }

    stats = {
        'method': method_names.get(method, method),
        'columns': columns,
        'before': before_counts,
        'after': after_counts,
        'rows_before': rows_before,
        'rows_after': rows_after,
        'rows_removed': rows_before - rows_after,
    }
    return new_df, stats


def detect_outliers_iqr(df: pd.DataFrame, column: str, multiplier: float = 1.5) -> dict:
    """Detect outliers using IQR method."""
    if column not in df.columns:
        raise ValueError(f'列 "{column}" 不存在')

    if not pd.api.types.is_numeric_dtype(df[column]):
        raise ValueError(f'列 "{column}" 不是数值类型，无法检测异常值')

    data = df[column].dropna()
    q1 = float(data.quantile(0.25))
    q3 = float(data.quantile(0.75))
    iqr = q3 - q1
    lower_bound = q1 - multiplier * iqr
    upper_bound = q3 + multiplier * iqr

    outlier_mask = (data < lower_bound) | (data > upper_bound)
    outlier_indices = data[outlier_mask].index.tolist()
    outlier_values = data[outlier_mask].tolist()

    return {
        'column': column,
        'method': 'IQR',
        'q1': round(q1, 4),
        'q3': round(q3, 4),
        'iqr': round(iqr, 4),
        'multiplier': multiplier,
        'lower_bound': round(lower_bound, 4),
        'upper_bound': round(upper_bound, 4),
        'outlier_indices': [int(i) if not isinstance(i, str) else i for i in outlier_indices],
        'outlier_count': len(outlier_indices),
        'outlier_pct': round(len(outlier_indices) / len(data) * 100, 2),
        'outlier_values': [round(float(v), 4) if isinstance(v, (int, float)) else v
                           for v in outlier_values[:50]],  # Limit to 50 values
    }


def detect_outliers_zscore(df: pd.DataFrame, column: str, threshold: float = 3.0) -> dict:
    """Detect outliers using Z-Score method."""
    if column not in df.columns:
        raise ValueError(f'列 "{column}" 不存在')

    if not pd.api.types.is_numeric_dtype(df[column]):
        raise ValueError(f'列 "{column}" 不是数值类型，无法检测异常值')

    data = df[column].dropna()
    mean = float(data.mean())
    std = float(data.std())

    if std == 0:
        return {
            'column': column,
            'method': 'Z-Score',
            'mean': round(mean, 4),
            'std': 0,
            'threshold': threshold,
            'outlier_indices': [],
            'outlier_count': 0,
            'outlier_pct': 0,
            'outlier_values': [],
        }

    z_scores = np.abs(stats.zscore(data, nan_policy='omit'))
    outlier_mask = z_scores > threshold
    outlier_indices = data[outlier_mask].index.tolist()
    outlier_values = data[outlier_mask].tolist()

    return {
        'column': column,
        'method': 'Z-Score',
        'mean': round(mean, 4),
        'std': round(std, 4),
        'threshold': threshold,
        'outlier_indices': [int(i) if not isinstance(i, str) else i for i in outlier_indices],
        'outlier_count': len(outlier_indices),
        'outlier_pct': round(len(outlier_indices) / len(data) * 100, 2),
        'outlier_values': [round(float(v), 4) if isinstance(v, (int, float)) else v
                           for v in outlier_values[:50]],
    }


def handle_outliers(df: pd.DataFrame, column: str, indices: list, action: str):
    """Handle detected outliers.

    Args:
        df: Input DataFrame
        column: Column name
        indices: List of row indices to handle
        action: 'remove' | 'clip' | 'replace_mean' | 'replace_median'
    """
    new_df = df.copy()
    rows_before = len(new_df)

    if action == 'remove':
        new_df = new_df.drop(indices)
    elif action == 'clip':
        data = new_df[column].dropna()
        q1 = data.quantile(0.25)
        q3 = data.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        new_df.loc[indices, column] = new_df.loc[indices, column].clip(lower, upper)
    elif action == 'replace_mean':
        mean_val = new_df[column].dropna().mean()
        new_df.loc[indices, column] = mean_val
    elif action == 'replace_median':
        median_val = new_df[column].dropna().median()
        new_df.loc[indices, column] = median_val
    else:
        raise ValueError(f'不支持的处理方式: {action}')

    action_names = {
        'remove': '删除异常值所在行',
        'clip': '替换为边界值（截尾）',
        'replace_mean': '替换为均值',
        'replace_median': '替换为中位数',
    }

    stats = {
        'column': column,
        'action': action_names.get(action, action),
        'rows_before': rows_before,
        'rows_after': len(new_df),
        'removed': rows_before - len(new_df),
        'modified': len(indices) if action != 'remove' else len(indices),
    }
    return new_df, stats
