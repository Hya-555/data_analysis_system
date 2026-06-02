"""Session management and dataframe persistence utilities."""
import os
import uuid
import pickle
import json
import shutil
from datetime import datetime, timedelta
from flask import session


def init_session() -> str:
    """Create user_id in Flask session if absent. Returns the UUID."""
    if 'user_id' not in session:
        session['user_id'] = str(uuid.uuid4())
    return session['user_id']


def get_session_id() -> str:
    """Return current user_id, initializing if needed."""
    return init_session()


def get_user_dir() -> str:
    """Return and create data/user_files/<uuid>/ directory. Returns absolute path."""
    from flask import current_app
    user_id = get_session_id()
    user_dir = os.path.join(current_app.config['DATA_FOLDER'], user_id)
    os.makedirs(user_dir, exist_ok=True)
    return user_dir


def get_upload_dir() -> str:
    """Return and create uploads/<uuid>/ directory. Returns absolute path."""
    from flask import current_app
    user_id = get_session_id()
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], user_id)
    os.makedirs(upload_dir, exist_ok=True)
    return upload_dir


def save_dataframe(df, filename: str = 'current.pkl') -> str:
    """Pickle df to get_user_dir()/filename. Returns full path."""
    filepath = os.path.join(get_user_dir(), filename)
    df.to_pickle(filepath)
    return filepath


def load_dataframe(filename: str = 'current.pkl'):
    """Load pickled DataFrame. Raises FileNotFoundError with Chinese message if absent."""
    filepath = os.path.join(get_user_dir(), filename)
    if not os.path.exists(filepath):
        raise FileNotFoundError('没有找到数据文件，请先上传数据')
    return pd.read_pickle(filepath)


def save_cleaning_history(history: list) -> None:
    """Save operation history as JSON in user dir."""
    filepath = os.path.join(get_user_dir(), 'history.json')
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2, default=str)


def load_cleaning_history() -> list:
    """Load operation history, return empty list if absent."""
    filepath = os.path.join(get_user_dir(), 'history.json')
    if not os.path.exists(filepath):
        return []
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def clear_session_data() -> None:
    """Remove all files for current user."""
    user_dir = get_user_dir()
    if os.path.exists(user_dir):
        shutil.rmtree(user_dir)
    upload_dir = get_upload_dir()
    if os.path.exists(upload_dir):
        shutil.rmtree(upload_dir)


def cleanup_old_sessions(max_age_hours: int = 24) -> None:
    """Delete user dirs older than cutoff."""
    from flask import current_app
    for folder in [current_app.config['DATA_FOLDER'], current_app.config['UPLOAD_FOLDER']]:
        if not os.path.exists(folder):
            continue
        cutoff = datetime.now() - timedelta(hours=max_age_hours)
        for dirname in os.listdir(folder):
            dirpath = os.path.join(folder, dirname)
            try:
                mtime = datetime.fromtimestamp(os.path.getmtime(dirpath))
                if mtime < cutoff:
                    shutil.rmtree(dirpath)
            except OSError:
                pass


# Late import to avoid circular dependency at module level
import pandas as pd
