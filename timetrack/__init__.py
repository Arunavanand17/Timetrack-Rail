import logging
import os
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from timetrack.config import Config
from timetrack.db import init_db
from timetrack.routes.ai_routes import ai_bp
from timetrack.routes.auth_routes import auth_bp
from timetrack.routes.community_routes import community_bp
from timetrack.routes.journey_routes import journey_bp
from timetrack.routes.train_routes import train_bp


def create_app(test_config: dict | None = None) -> Flask:
    load_dotenv()
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app = Flask(
        __name__,
        template_folder=os.path.join(base_dir, 'templates'),
        static_folder=os.path.join(base_dir, 'static'),
    )
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    if app.config.get('USING_EPHEMERAL_SECRET') and not app.config.get('TESTING'):
        logging.getLogger(__name__).warning(
            'SECRET_KEY is not set; using an ephemeral random secret. Set SECRET_KEY in production.'
        )

    init_db(app.config['DATABASE_PATH'])

    @app.before_request
    def handle_options_and_csrf():
        if request.method == 'OPTIONS':
            return '', 204
        # Origin-based CSRF protection for cookie-authenticated state-changing endpoints
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE') and request.path.startswith('/api/'):
            origin = request.headers.get('Origin', '').rstrip('/')
            if origin:
                allowed = {o.rstrip('/') for o in (app.config.get('ALLOWED_ORIGINS') or [])}
                same_origin = request.host_url.rstrip('/')
                if origin != same_origin and origin not in allowed:
                    return jsonify(error='Cross-origin request rejected.'), 403

    @app.after_request
    def apply_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        allowed = app.config.get('ALLOWED_ORIGINS') or []
        origin = request.headers.get('Origin', '')
        if origin and origin in allowed:
            response.headers['Access-Control-Allow-Origin'] = origin
            response.headers['Access-Control-Allow-Credentials'] = 'true'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
            response.headers['Access-Control-Allow-Methods'] = 'GET,POST,PUT,PATCH,DELETE,OPTIONS'
        return response

    @app.errorhandler(404)
    def not_found(err):
        if request.path.startswith('/api/'):
            return jsonify(error='Endpoint not found.'), 404
        return render_template('index.html'), 200

    @app.errorhandler(413)
    def too_large(err):
        return jsonify(error='Request payload is too large.'), 413

    @app.errorhandler(500)
    def server_error(err):
        if request.path.startswith('/api/'):
            return jsonify(error='An unexpected server error occurred.'), 500
        return 'Internal Server Error', 500

    app.register_blueprint(auth_bp)
    app.register_blueprint(train_bp)
    app.register_blueprint(journey_bp)
    app.register_blueprint(community_bp)
    app.register_blueprint(ai_bp)

    @app.get('/favicon.ico')
    def favicon():
        return '', 204

    @app.get('/')
    def home():
        return render_template('index.html')

    return app
