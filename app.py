from flask import Flask
from extensions import db
from routes import register_routes
from flask_cors import CORS
from extensions import socketio

def create_app():
    app = Flask(__name__)
    CORS(app)
    # Register routes
    register_routes(app)
    socketio.init_app(app)  # <--- This links the global socketio to this specific app
    import sockets

    return app

if __name__ == "__main__":
    app = create_app()
    socketio.run(app, debug=True, port=5000)
