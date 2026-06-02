"""Flask application factory."""
import os
from flask import Flask

from config import Config


def create_app(config_class=Config) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure required directories exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['DATA_FOLDER'], exist_ok=True)
    os.makedirs(app.config['EXPORT_FOLDER'], exist_ok=True)

    # Register blueprints
    from routes.main import main_bp
    from routes.cleaning import cleaning_bp
    from routes.visualize import visualize_bp
    from routes.ml import ml_bp
    from routes.export import export_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(cleaning_bp, url_prefix='/cleaning')
    app.register_blueprint(visualize_bp, url_prefix='/visualize')
    app.register_blueprint(ml_bp, url_prefix='/ml')
    app.register_blueprint(export_bp, url_prefix='/export')

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return render_template('error.html',
                               code=404,
                               message='页面未找到',
                               description='您访问的页面不存在或已被移除。'), 404

    @app.errorhandler(413)
    def too_large(e):
        from flask import flash, redirect, url_for
        flash('文件大小超过限制（最大10MB）', 'danger')
        return redirect(url_for('main.index'))

    @app.errorhandler(500)
    def server_error(e):
        return render_template('error.html',
                               code=500,
                               message='服务器错误',
                               description='服务器内部错误，请稍后重试。'), 500

    @app.errorhandler(Exception)
    def handle_exception(e):
        # Log the error
        app.logger.exception('Unhandled exception: %s', str(e))
        return render_template('error.html',
                               code=500,
                               message='服务器错误',
                               description='服务器内部错误，请稍后重试。'), 500

    return app


# Late imports to avoid circular dependencies
from flask import render_template
