"""Visualization routes."""
from flask import Blueprint, render_template, request, jsonify

from modules.utils import load_dataframe
from modules.data_io import get_column_info
from modules.visualization import (
    create_bar_chart, create_line_chart, create_scatter_chart,
    create_pie_chart, create_histogram, create_box_plot
)

visualize_bp = Blueprint('visualize', __name__)


@visualize_bp.route('/')
def index():
    """Visualization page."""
    try:
        df = load_dataframe()
        columns = get_column_info(df)
        return render_template('visualize.html', columns=columns)
    except FileNotFoundError:
        from flask import flash, redirect, url_for
        flash('请先上传数据文件', 'warning')
        return redirect(url_for('main.index'))


@visualize_bp.route('/api/columns')
def api_columns():
    """Return column metadata as JSON."""
    try:
        df = load_dataframe()
        return jsonify({'success': True, 'data': get_column_info(df)})
    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@visualize_bp.route('/api/generate', methods=['POST'])
def api_generate():
    """Generate a chart and return Plotly JSON."""
    try:
        df = load_dataframe()
        data = request.get_json()

        chart_type = data.get('chart_type', 'bar')
        x_col = data.get('x_col', '')
        y_col = data.get('y_col', '')
        title = data.get('title', '')
        options = data.get('options', {})

        if not title:
            title_map = {
                'bar': f'{y_col or "值"} 按 {x_col or "类别"} - 柱状图',
                'line': f'{y_col or "值"} 按 {x_col or "序列"} - 折线图',
                'scatter': f'{y_col or "Y"} vs {x_col or "X"} - 散点图',
                'pie': f'{y_col or "值"} 按 {x_col or "类别"} - 饼图',
                'histogram': f'{x_col or "数据"} 分布 - 直方图',
                'box': f'{x_col or "数据"} - 箱线图',
            }
            title = title_map.get(chart_type, '图表')

        # Validate columns exist
        for col in [x_col, y_col]:
            if col and col not in df.columns:
                return jsonify({'success': False,
                               'error': f'列 "{col}" 不存在'}), 400

        # Dispatch to chart function
        if chart_type == 'bar':
            if not x_col or not y_col:
                return jsonify({'success': False, 'error': 'Bar chart requires x_col and y_col'}), 400
            fig = create_bar_chart(df, x_col, y_col, title,
                                   orientation=options.get('orientation', 'v'))

        elif chart_type == 'line':
            if not x_col or not y_col:
                return jsonify({'success': False, 'error': 'Line chart requires x_col and y_col'}), 400
            fig = create_line_chart(df, x_col, y_col, title)

        elif chart_type == 'scatter':
            if not x_col or not y_col:
                return jsonify({'success': False, 'error': 'Scatter chart requires x_col and y_col'}), 400
            color_col = options.get('color_col')
            fig = create_scatter_chart(df, x_col, y_col, title,
                                       color_col=color_col)

        elif chart_type == 'pie':
            if not x_col or not y_col:
                return jsonify({'success': False, 'error': 'Pie chart requires names_col (x) and values_col (y)'}), 400
            fig = create_pie_chart(df, x_col, y_col, title)

        elif chart_type == 'histogram':
            if not x_col:
                return jsonify({'success': False, 'error': 'Histogram requires a column'}), 400
            bins = options.get('bins', 20)
            fig = create_histogram(df, x_col, bins=bins, title=title)

        elif chart_type == 'box':
            if not x_col:
                return jsonify({'success': False, 'error': 'Box plot requires a column'}), 400
            group_col = options.get('group_col')
            fig = create_box_plot(df, x_col, title=title, group_col=group_col)

        else:
            return jsonify({'success': False,
                           'error': f'不支持的图表类型: {chart_type}'}), 400

        return jsonify({
            'success': True,
            'chart_json': fig.to_json(),
            'chart_type': chart_type,
            'title': title,
        })

    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件'}), 400
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f'服务器错误: {str(e)}'}), 500
