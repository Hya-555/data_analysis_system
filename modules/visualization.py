"""Visualization: Plotly chart builders for 6 chart types."""
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

# Shared theme
COLORS = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
          '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']
FONT_FAMILY = 'Microsoft YaHei, SimHei, sans-serif'

CHART_THEME = {
    'font': {'family': FONT_FAMILY, 'size': 12},
    'plot_bgcolor': '#f8f9fa',
    'paper_bgcolor': '#ffffff',
    'colorway': COLORS,
    'margin': {'l': 60, 'r': 30, 't': 50, 'b': 60},
}


def _apply_theme(fig: go.Figure, title: str) -> go.Figure:
    """Apply shared theme and title to a figure."""
    fig.update_layout(
        title={'text': title, 'x': 0.5, 'xanchor': 'center'},
        **CHART_THEME,
    )
    return fig


def _auto_aggregate(df, x_col, y_col):
    """Auto-aggregate if more than 50 unique x values."""
    if df[x_col].nunique() > 50:
        agg_df = df.groupby(x_col)[y_col].mean().reset_index()
        agg_df = agg_df.sort_values(y_col, ascending=False).head(50)
        return agg_df
    return df


def create_bar_chart(df: pd.DataFrame, x_col: str, y_col: str,
                     title: str = '柱状图', orientation: str = 'v',
                     color_col: str = None) -> go.Figure:
    """Create a bar chart. Aggregates by mean if >50 unique x values."""
    plot_df = _auto_aggregate(df, x_col, y_col)

    if orientation == 'h':
        fig = go.Figure(go.Bar(
            y=plot_df[x_col].astype(str),
            x=plot_df[y_col],
            orientation='h',
            marker_color=COLORS[0] if not color_col else None,
        ))
    else:
        fig = go.Figure(go.Bar(
            x=plot_df[x_col].astype(str),
            y=plot_df[y_col],
            marker_color=COLORS[0] if not color_col else None,
        ))

    fig = _apply_theme(fig, title)
    fig.update_xaxes(title=x_col)
    fig.update_yaxes(title=y_col)
    return fig


def create_line_chart(df: pd.DataFrame, x_col: str, y_col: str,
                      title: str = '折线图', color_col: str = None) -> go.Figure:
    """Create a line chart. Downsamples to ~100 points."""
    plot_df = df.dropna(subset=[x_col, y_col]).copy()

    # Sort by x
    if pd.api.types.is_numeric_dtype(plot_df[x_col]):
        plot_df = plot_df.sort_values(x_col)

    # Downsample if needed
    if len(plot_df) > 100:
        step = len(plot_df) // 100
        plot_df = plot_df.iloc[::step]

    fig = go.Figure(go.Scatter(
        x=plot_df[x_col],
        y=plot_df[y_col],
        mode='lines+markers',
        line=dict(color=COLORS[0], width=2),
        marker=dict(size=4),
    ))
    fig = _apply_theme(fig, title)
    fig.update_xaxes(title=x_col)
    fig.update_yaxes(title=y_col)
    return fig


def create_scatter_chart(df: pd.DataFrame, x_col: str, y_col: str,
                         title: str = '散点图', color_col: str = None,
                         size_col: str = None) -> go.Figure:
    """Create a scatter plot."""
    if color_col and color_col in df.columns:
        fig = px.scatter(df, x=x_col, y=y_col, color=color_col,
                         title=title, opacity=0.6)
    else:
        fig = go.Figure(go.Scatter(
            x=df[x_col], y=df[y_col],
            mode='markers',
            marker=dict(color=COLORS[0], size=8, opacity=0.6),
        ))
    fig = _apply_theme(fig, title)
    fig.update_xaxes(title=x_col)
    fig.update_yaxes(title=y_col)
    return fig


def create_pie_chart(df: pd.DataFrame, names_col: str, values_col: str,
                     title: str = '饼图') -> go.Figure:
    """Create a pie chart. Groups slices beyond top 9 into '其他'."""
    agg_df = df.groupby(names_col)[values_col].sum().reset_index()
    agg_df = agg_df.sort_values(values_col, ascending=False)

    if len(agg_df) > 10:
        top = agg_df.head(9)
        other_sum = agg_df.iloc[9:][values_col].sum()
        other_row = pd.DataFrame([{names_col: '其他', values_col: other_sum}])
        agg_df = pd.concat([top, other_row], ignore_index=True)

    fig = go.Figure(go.Pie(
        labels=agg_df[names_col].astype(str),
        values=agg_df[values_col],
        textinfo='label+percent',
        hole=0.3,
    ))
    fig = _apply_theme(fig, title)
    return fig


def create_histogram(df: pd.DataFrame, column: str, bins: int = 20,
                     title: str = '直方图') -> go.Figure:
    """Create a histogram."""
    data = df[column].dropna()
    fig = go.Figure(go.Histogram(
        x=data,
        nbinsx=bins,
        marker_color=COLORS[0],
        opacity=0.75,
    ))
    fig = _apply_theme(fig, title)
    fig.update_xaxes(title=column)
    fig.update_yaxes(title='频数')
    return fig


def create_box_plot(df: pd.DataFrame, column: str, title: str = '箱线图',
                    group_col: str = None) -> go.Figure:
    """Create a box plot. Optionally grouped by a categorical column."""
    if group_col and group_col in df.columns:
        fig = go.Figure()
        for group_name in sorted(df[group_col].dropna().unique()):
            group_data = df[df[group_col] == group_name][column].dropna()
            fig.add_trace(go.Box(
                y=group_data,
                name=str(group_name),
                boxmean='sd',
            ))
    else:
        fig = go.Figure(go.Box(
            y=df[column].dropna(),
            name=column,
            boxmean='sd',
            marker_color=COLORS[0],
        ))
    fig = _apply_theme(fig, title)
    fig.update_yaxes(title=column)
    return fig


def create_correlation_heatmap(df: pd.DataFrame,
                               columns: list = None) -> go.Figure:
    """Create a correlation heatmap for numeric columns."""
    if columns:
        numeric_df = df[columns].select_dtypes(include=[np.number])
    else:
        numeric_df = df.select_dtypes(include=[np.number])

    corr = numeric_df.corr()

    fig = go.Figure(go.Heatmap(
        z=corr.values,
        x=corr.columns.tolist(),
        y=corr.columns.tolist(),
        colorscale='RdBu_r',
        zmin=-1, zmax=1,
        text=corr.round(2).values,
        texttemplate='%{text}',
        textfont=dict(size=10),
    ))
    fig = _apply_theme(fig, '相关性热力图')
    return fig
