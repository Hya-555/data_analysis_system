"""Export routes."""
import os
import uuid
from flask import (Blueprint, render_template, request, jsonify,
                   current_app, send_file)

from modules.utils import load_dataframe, get_user_dir
from modules.data_io import (get_dataframe_summary, export_to_csv,
                             export_to_excel)

export_bp = Blueprint('export', __name__)


@export_bp.route('/')
def index():
    """Export page."""
    try:
        df = load_dataframe()
        summary = get_dataframe_summary(df)
        return render_template('export.html', summary=summary,
                              columns=list(df.columns))
    except FileNotFoundError:
        from flask import flash, redirect, url_for
        flash('请先上传数据文件', 'warning')
        return redirect(url_for('main.index'))


@export_bp.route('/api/generate', methods=['POST'])
def api_generate():
    """Generate export file."""
    try:
        df = load_dataframe()
        data = request.get_json()

        file_format = data.get('format', 'csv')
        columns = data.get('columns')
        encoding = data.get('encoding', 'utf-8')
        include_index = data.get('include_index', False)

        # Generate unique filename
        user_dir = get_user_dir()
        file_id = uuid.uuid4().hex[:8]

        if file_format == 'csv':
            filename = f'export_{file_id}.csv'
            file_path = os.path.join(user_dir, filename)
            export_to_csv(df, file_path, encoding=encoding,
                         columns=columns, include_index=include_index)
            file_size = os.path.getsize(file_path)
        elif file_format == 'excel':
            filename = f'export_{file_id}.xlsx'
            file_path = os.path.join(user_dir, filename)
            export_to_excel(df, file_path, columns=columns,
                           include_index=include_index)
            file_size = os.path.getsize(file_path)
        else:
            return jsonify({'success': False,
                           'error': f'不支持的格式: {file_format}'}), 400

        # Store filename mapping
        file_map_path = os.path.join(user_dir, 'export_files.json')
        file_map = {}
        if os.path.exists(file_map_path):
            import json
            with open(file_map_path, 'r', encoding='utf-8') as f:
                file_map = json.load(f)

        file_map[filename] = file_path
        with open(file_map_path, 'w', encoding='utf-8') as f:
            import json
            json.dump(file_map, f, ensure_ascii=False)

        return jsonify({
            'success': True,
            'filename': filename,
            'format': file_format,
            'size': file_size,
            'size_display': format_file_size(file_size),
            'download_url': f'/export/download/{filename}',
        })

    except FileNotFoundError:
        return jsonify({'success': False, 'error': '没有找到数据文件'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f'导出失败: {str(e)}'}), 500


@export_bp.route('/download/<filename>')
def download(filename):
    """Serve file download."""
    user_dir = get_user_dir()
    file_map_path = os.path.join(user_dir, 'export_files.json')

    import json
    if os.path.exists(file_map_path):
        with open(file_map_path, 'r', encoding='utf-8') as f:
            file_map = json.load(f)
        if filename in file_map:
            file_path = file_map[filename]
            if os.path.exists(file_path):
                return send_file(
                    file_path,
                    as_attachment=True,
                    download_name=filename,
                )

    return jsonify({'success': False, 'error': '文件不存在或已过期'}), 404


def format_file_size(bytes_val):
    """Format file size for display."""
    if bytes_val < 1024:
        return f'{bytes_val} B'
    elif bytes_val < 1024 * 1024:
        return f'{bytes_val / 1024:.1f} KB'
    else:
        return f'{bytes_val / (1024 * 1024):.2f} MB'
