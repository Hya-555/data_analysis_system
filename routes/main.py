"""Main routes: home, upload, preview."""
import os
import uuid
from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, jsonify, current_app)
from werkzeug.utils import secure_filename

from modules.utils import (init_session, get_session_id, get_upload_dir,
                           save_dataframe, load_dataframe, get_user_dir)
from modules.data_io import allowed_file, read_file, get_dataframe_summary, get_paginated_data

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Homepage with upload form."""
    init_session()
    has_data = os.path.exists(os.path.join(get_user_dir(), 'current.pkl'))
    return render_template('index.html', has_data=has_data)


@main_bp.route('/upload', methods=['POST'])
def upload():
    """Handle file upload."""
    init_session()

    if 'file' not in request.files:
        flash('请选择文件', 'warning')
        return redirect(url_for('main.index'))

    file = request.files['file']
    if file.filename == '':
        flash('请选择文件', 'warning')
        return redirect(url_for('main.index'))

    if not allowed_file(file.filename):
        flash('不支持的文件格式，请上传 CSV 或 Excel 文件 (.csv, .xlsx, .xls)', 'danger')
        return redirect(url_for('main.index'))

    # Save the uploaded file
    upload_dir = get_upload_dir()
    original_filename = secure_filename(file.filename)
    # Add UUID prefix to avoid name collisions
    saved_filename = f"{uuid.uuid4().hex[:8]}_{original_filename}"
    file_path = os.path.join(upload_dir, saved_filename)
    file.save(file_path)

    # Check file size
    if os.path.getsize(file_path) > 10 * 1024 * 1024:
        os.remove(file_path)
        flash('文件大小超过限制（最大10MB）', 'danger')
        return redirect(url_for('main.index'))

    # Read the file into DataFrame
    try:
        df = read_file(file_path, original_filename)
    except ValueError as e:
        os.remove(file_path)
        flash(f'文件读取失败: {str(e)}', 'danger')
        return redirect(url_for('main.index'))
    except Exception as e:
        os.remove(file_path)
        flash(f'文件解析错误，请检查文件格式: {str(e)}', 'danger')
        return redirect(url_for('main.index'))

    # Save DataFrame
    save_dataframe(df)
    flash(f'文件上传成功！共 {len(df)} 行 {len(df.columns)} 列数据', 'success')
    return redirect(url_for('main.preview'))


@main_bp.route('/preview')
def preview():
    """Data preview page."""
    try:
        df = load_dataframe()
        summary = get_dataframe_summary(df)
        return render_template('preview.html', summary=summary)
    except FileNotFoundError:
        flash('请先上传数据文件', 'warning')
        return redirect(url_for('main.index'))


@main_bp.route('/preview/api/info')
def preview_api_info():
    """Return dataframe summary as JSON."""
    try:
        df = load_dataframe()
        summary = get_dataframe_summary(df)
        return jsonify({'success': True, 'data': summary})
    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件，请先上传数据'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@main_bp.route('/preview/api/data')
def preview_api_data():
    """Return paginated data as JSON."""
    try:
        df = load_dataframe()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        per_page = min(per_page, 200)  # Cap at 200 rows per page
        result = get_paginated_data(df, page=page, per_page=per_page)
        return jsonify({'success': True, 'data': result})
    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件，请先上传数据'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
