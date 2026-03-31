from flask import Blueprint
from .auth import auth_bp
from .main import main_bp
from .bot import bot_bp
from .rides import rides_bp
from .admin import admin_bp

def register_routes(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(bot_bp)
    app.register_blueprint(rides_bp)
    app.register_blueprint(admin_bp)
