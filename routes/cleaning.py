"""Data cleaning routes."""
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify

from modules.utils import load_dataframe, save_dataframe, load_cleaning_history, save_cleaning_history
from modules.data_cleaning import (
    get_null_summary, handle_missing_values,
    detect_outliers_iqr, detect_outliers_zscore, handle_outliers
)

cleaning_bp = Blueprint('cleaning', __name__)


@cleaning_bp.route('/')
def index():
    """Data cleaning page."""
    try:
        df = load_dataframe()
        null_summary = get_null_summary(df)
        history = load_cleaning_history()
        return render_template('cleaning.html', null_summary=null_summary, history=history)
    except FileNotFoundError:
        from flask import flash, redirect, url_for
        flash('请先上传数据文件', 'warning')
        return redirect(url_for('main.index'))


@cleaning_bp.route('/api/null-summary')
def api_null_summary():
    """Return null summary as JSON."""
    try:
        df = load_dataframe()
        return jsonify({'success': True, 'data': get_null_summary(df)})
    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@cleaning_bp.route('/api/missing', methods=['POST'])
def api_missing():
    """Handle missing values."""
    try:
        df = load_dataframe()
        data = request.get_json()

        columns = data.get('columns', [])
        method = data.get('method', 'drop')
        fill_value = data.get('fill_value')

        if not columns:
            return jsonify({'success': False, 'error': '请选择要处理的列'}), 400

        new_df, stats = handle_missing_values(df, columns, method, fill_value)
        save_dataframe(new_df)

        # Record history
        history = load_cleaning_history()
        history.append({
            'timestamp': datetime.now().isoformat(),
            'operation': '缺失值处理',
            'method': stats['method'],
            'columns': columns,
            'rows_before': stats['rows_before'],
            'rows_after': stats['rows_after'],
        })
        save_cleaning_history(history)

        return jsonify({
            'success': True,
            'stats': stats,
            'null_summary': get_null_summary(new_df),
        })
    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件'}), 400
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f'服务器错误: {str(e)}'}), 500


@cleaning_bp.route('/api/outliers/detect', methods=['POST'])
def api_outliers_detect():
    """Detect outliers."""
    try:
        df = load_dataframe()
        data = request.get_json()

        column = data.get('column')
        method = data.get('method', 'iqr')

        if not column:
            return jsonify({'success': False, 'error': '请选择要检测的列'}), 400

        if method == 'zscore':
            threshold = float(data.get('threshold', 3.0))
            result = detect_outliers_zscore(df, column, threshold)
        else:
            multiplier = float(data.get('multiplier', 1.5))
            result = detect_outliers_iqr(df, column, multiplier)

        return jsonify({'success': True, 'data': result})
    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件'}), 400
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f'服务器错误: {str(e)}'}), 500


@cleaning_bp.route('/api/outliers/handle', methods=['POST'])
def api_outliers_handle():
    """Handle detected outliers."""
    try:
        df = load_dataframe()
        data = request.get_json()

        column = data.get('column')
        indices = data.get('indices', [])
        action = data.get('action', 'remove')

        if not column:
            return jsonify({'success': False, 'error': '请选择列'}), 400
        if not indices:
            return jsonify({'success': False, 'error': '没有检测到异常值'}), 400

        new_df, stats = handle_outliers(df, column, indices, action)
        save_dataframe(new_df)

        # Record history
        history = load_cleaning_history()
        history.append({
            'timestamp': datetime.now().isoformat(),
            'operation': '异常值处理',
            'method': stats['action'],
            'columns': [column],
            'rows_before': stats['rows_before'],
            'rows_after': stats['rows_after'],
        })
        save_cleaning_history(history)

        return jsonify({
            'success': True,
            'stats': stats,
            'null_summary': get_null_summary(new_df),
        })
    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件'}), 400
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f'服务器错误: {str(e)}'}), 500
