"""Machine learning routes."""
from flask import Blueprint, render_template, request, jsonify

from modules.utils import load_dataframe
from modules.data_io import get_column_info
from modules.ml_analysis import run_kmeans, run_linear_regression

ml_bp = Blueprint('ml', __name__)


@ml_bp.route('/')
def index():
    """ML analysis page."""
    try:
        df = load_dataframe()
        columns = get_column_info(df)
        numeric_cols = [c for c in columns if c['is_numeric']]
        return render_template('ml_analysis.html', columns=columns,
                              numeric_cols=numeric_cols)
    except FileNotFoundError:
        from flask import flash, redirect, url_for
        flash('请先上传数据文件', 'warning')
        return redirect(url_for('main.index'))


@ml_bp.route('/api/columns')
def api_columns():
    """Return column metadata as JSON."""
    try:
        df = load_dataframe()
        return jsonify({'success': True, 'data': get_column_info(df)})
    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@ml_bp.route('/api/kmeans', methods=['POST'])
def api_kmeans():
    """Run K-Means clustering."""
    try:
        df = load_dataframe()
        data = request.get_json()

        feature_cols = data.get('columns', [])
        n_clusters = data.get('k', 3)
        max_k = data.get('max_k', 10)

        if len(feature_cols) < 2:
            return jsonify({'success': False,
                           'error': '请至少选择2个特征列'}), 400

        result = run_kmeans(df, feature_cols, n_clusters=n_clusters,
                           max_k=max_k)
        return jsonify(result)

    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件'}), 400
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f'分析失败: {str(e)}'}), 500


@ml_bp.route('/api/linear-regression', methods=['POST'])
def api_linear_regression():
    """Run Linear Regression."""
    try:
        df = load_dataframe()
        data = request.get_json()

        feature_cols = data.get('feature_cols', [])
        target_col = data.get('target_col', '')
        test_size = data.get('test_size', 0.2)

        if not feature_cols:
            return jsonify({'success': False,
                           'error': '请至少选择一个特征列'}), 400
        if not target_col:
            return jsonify({'success': False,
                           'error': '请选择目标变量'}), 400

        result = run_linear_regression(
            df, feature_cols, target_col, test_size=test_size
        )
        return jsonify(result)

    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件'}), 400
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f'分析失败: {str(e)}'}), 500
