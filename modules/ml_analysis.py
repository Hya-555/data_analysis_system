"""Machine learning analysis: K-Means clustering and Linear Regression."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.cluster import KMeans
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.decomposition import PCA
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

FONT_FAMILY = 'Microsoft YaHei, SimHei, sans-serif'
CHART_THEME = {
    'font': {'family': FONT_FAMILY, 'size': 12},
    'plot_bgcolor': '#f8f9fa',
    'paper_bgcolor': '#ffffff',
    'margin': {'l': 60, 'r': 30, 't': 50, 'b': 60},
}


def _prepare_features(df, feature_cols, target_col=None):
    """
    Encode categoricals, drop NaN, standardize.
    Returns (X_scaled, y_array_or_None, scaler, valid_indices).
    """
    work_df = df[feature_cols].copy()

    # Encode categorical columns
    for col in work_df.columns:
        if not pd.api.types.is_numeric_dtype(work_df[col]):
            le = LabelEncoder()
            mask = work_df[col].notna()
            work_df.loc[mask, col] = le.fit_transform(
                work_df.loc[mask, col].astype(str)
            )
            work_df[col] = pd.to_numeric(work_df[col], errors='coerce')

    # Drop rows with NaN in features
    valid_mask = work_df.notna().all(axis=1)
    X = work_df[valid_mask].values

    # Handle target if provided
    y = None
    if target_col is not None:
        y = df.loc[valid_mask, target_col].values
        # Drop NaN in target too
        target_valid = ~pd.isna(y)
        X = X[target_valid]
        y = y[target_valid]

    if len(X) < 2:
        raise ValueError('有效数据行数不足（至少需要2行），请先处理缺失值')

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    valid_indices = df.index[valid_mask]

    return X_scaled, y, scaler, valid_indices, list(work_df.columns)


def _find_elbow(inertias: list) -> int:
    """Find elbow point using perpendicular distance method."""
    if len(inertias) <= 2:
        return 2

    n = len(inertias)
    xs = np.arange(1, n + 1)
    ys = np.array(inertias)

    # Line from first to last point
    start = np.array([xs[0], ys[0]])
    end = np.array([xs[-1], ys[-1]])
    line_vec = end - start
    line_len = np.linalg.norm(line_vec)

    if line_len == 0:
        return 2

    line_unit = line_vec / line_len

    max_dist = 0
    best_k = 2
    for i in range(1, n - 1):
        pt = np.array([xs[i], ys[i]])
        t = np.dot(pt - start, line_unit)
        t = max(0, min(line_len, t))
        proj = start + t * line_unit
        dist = np.linalg.norm(pt - proj)
        if dist > max_dist:
            max_dist = dist
            best_k = i + 1  # 1-indexed

    return best_k


def run_kmeans(df: pd.DataFrame, feature_cols: list, n_clusters: int = 3,
               max_k: int = 10) -> dict:
    """
    Full K-Means pipeline with elbow method and PCA visualization.

    Returns dict with success, charts, stats, etc.
    """
    # Validate
    if len(feature_cols) < 2:
        raise ValueError('K-Means聚类至少需要2个特征列')

    # Prepare features
    X_scaled, _, scaler, valid_indices, processed_cols = _prepare_features(
        df, feature_cols
    )

    if len(X_scaled) < 5:
        raise ValueError(f'有效数据行数不足（当前{len(X_scaled)}行），至少需要5行')

    max_k = min(max_k, len(X_scaled) - 1, 15)
    if n_clusters > max_k:
        n_clusters = max_k

    # Elbow method
    inertias = []
    for k in range(1, max_k + 1):
        km = KMeans(n_clusters=k, random_state=42, n_init='auto')
        km.fit(X_scaled)
        inertias.append(float(km.inertia_))

    # Build elbow chart
    elbow_fig = go.Figure()
    elbow_fig.add_trace(go.Scatter(
        x=list(range(1, max_k + 1)),
        y=inertias,
        mode='lines+markers',
        line=dict(color='#1f77b4', width=2),
        marker=dict(size=8),
        name='Inertia',
    ))
    # Mark user's k
    elbow_fig.add_trace(go.Scatter(
        x=[n_clusters],
        y=[inertias[n_clusters - 1]],
        mode='markers',
        marker=dict(color='red', size=12, symbol='star'),
        name=f'K={n_clusters}',
    ))
    elbow_fig.update_layout(
        title={'text': '手肘法 - 最优K值分析', 'x': 0.5},
        xaxis_title='K值（聚类数）',
        yaxis_title='Inertia（簇内平方和）',
        **CHART_THEME,
    )

    # Find optimal K
    optimal_k = _find_elbow(inertias)

    # Run K-Means with user's K
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init='auto')
    labels = km.fit_predict(X_scaled)

    # PCA for visualization
    pca = PCA(n_components=2)
    X_pca = pca.fit_transform(X_scaled)
    centers_pca = pca.transform(km.cluster_centers_)

    # Build cluster chart
    cluster_fig = go.Figure()
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
              '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']

    for i in range(n_clusters):
        mask = labels == i
        cluster_fig.add_trace(go.Scatter(
            x=X_pca[mask, 0],
            y=X_pca[mask, 1],
            mode='markers',
            name=f'聚类 {i + 1}',
            marker=dict(color=colors[i % len(colors)], size=6, opacity=0.6),
        ))

    cluster_fig.add_trace(go.Scatter(
        x=centers_pca[:, 0],
        y=centers_pca[:, 1],
        mode='markers',
        name='聚类中心',
        marker=dict(color='black', size=12, symbol='x', line=dict(width=2)),
    ))

    pca_var = pca.explained_variance_ratio_
    cluster_fig.update_layout(
        title={'text': f'K-Means 聚类结果 (K={n_clusters})', 'x': 0.5},
        xaxis_title=f'PCA 1 ({pca_var[0]:.1%} 方差)',
        yaxis_title=f'PCA 2 ({pca_var[1]:.1%} 方差)',
        **CHART_THEME,
    )

    # Per-cluster statistics
    cluster_stats = {}
    for i in range(n_clusters):
        mask = labels == i
        cluster_data = {}
        cluster_data['size'] = int(mask.sum())
        cluster_data['pct'] = round(mask.sum() / len(labels) * 100, 1)
        for j, col in enumerate(processed_cols):
            cluster_data[f'{col}_mean'] = round(float(X_scaled[mask, j].mean()), 4)
            cluster_data[f'{col}_std'] = round(float(X_scaled[mask, j].std()), 4)
        cluster_stats[f'聚类 {i + 1}'] = cluster_data

    return {
        'success': True,
        'elbow_chart': elbow_fig.to_json(),
        'cluster_chart': cluster_fig.to_json(),
        'inertia_values': inertias,
        'cluster_labels': labels.tolist(),
        'cluster_stats': cluster_stats,
        'optimal_k_suggestion': optimal_k,
        'n_iter': int(km.n_iter_),
        'processed_columns': processed_cols,
        'pca_variance_ratio': [round(float(v), 4) for v in pca_var],
    }


def run_linear_regression(df: pd.DataFrame, feature_cols: list,
                          target_col: str, test_size: float = 0.2) -> dict:
    """
    Full Linear Regression pipeline.

    Returns dict with metrics, charts, coefficients.
    """
    if not feature_cols:
        raise ValueError('请至少选择一个特征列')

    if target_col in feature_cols:
        raise ValueError('目标变量不能同时作为特征列')

    # Prepare features and target
    all_cols = feature_cols + [target_col]
    X_scaled, y, scaler, valid_indices, processed_cols = _prepare_features(
        df, all_cols, target_col
    )

    # Split features back from combined preparation
    n_features = len(feature_cols)
    X_scaled_final = X_scaled[:, :n_features]

    if len(X_scaled_final) < 10:
        raise ValueError(f'有效数据行数不足（当前{len(X_scaled_final)}行），至少需要10行')

    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled_final, y, test_size=test_size, random_state=42
    )

    # Train model
    model = LinearRegression()
    model.fit(X_train, y_train)

    # Predictions
    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)

    # Metrics
    train_r2 = float(r2_score(y_train, y_train_pred))
    test_r2 = float(r2_score(y_test, y_test_pred))
    mse = float(mean_squared_error(y_test, y_test_pred))
    mae = float(mean_absolute_error(y_test, y_test_pred))
    rmse = float(np.sqrt(mse))

    # Coefficients
    coefficients = []
    for i, col in enumerate(processed_cols[:n_features]):
        coefficients.append({
            'feature': col,
            'coefficient': round(float(model.coef_[i]), 6),
        })

    # Actual vs Predicted chart
    avp_fig = go.Figure()
    avp_fig.add_trace(go.Scatter(
        x=y_test, y=y_test_pred,
        mode='markers',
        marker=dict(color='#1f77b4', size=6, opacity=0.5),
        name='测试集',
    ))
    # Ideal line
    min_val = min(y_test.min(), y_test_pred.min())
    max_val = max(y_test.max(), y_test_pred.max())
    avp_fig.add_trace(go.Scatter(
        x=[min_val, max_val],
        y=[min_val, max_val],
        mode='lines',
        line=dict(color='red', dash='dash', width=1),
        name='理想拟合线',
    ))
    avp_fig.update_layout(
        title={'text': '实际值 vs 预测值', 'x': 0.5},
        xaxis_title='实际值',
        yaxis_title='预测值',
        **CHART_THEME,
    )

    # Residuals chart
    residuals = y_test - y_test_pred
    residuals_fig = go.Figure()
    residuals_fig.add_trace(go.Histogram(
        x=residuals,
        nbinsx=30,
        marker_color='#2ca02c',
        opacity=0.7,
        name='残差分布',
    ))
    residuals_fig.update_layout(
        title={'text': '残差分布图', 'x': 0.5},
        xaxis_title='残差',
        yaxis_title='频数',
        **CHART_THEME,
    )

    return {
        'success': True,
        'coefficients': coefficients,
        'intercept': round(float(model.intercept_), 6),
        'train_r2': round(train_r2, 4),
        'test_r2': round(test_r2, 4),
        'mse': round(mse, 4),
        'mae': round(mae, 4),
        'rmse': round(rmse, 4),
        'train_size': len(X_train),
        'test_size': len(X_test),
        'actual_vs_predicted_chart': avp_fig.to_json(),
        'residuals_chart': residuals_fig.to_json(),
        'processed_features': processed_cols[:n_features],
    }
