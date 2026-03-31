from flask import Blueprint, request, jsonify
from extensions import db, socketio
import threading
import dany_new  # Import the bot file

bot_bp = Blueprint('bot', __name__)

# ... (Login route stays the same) ...

@bot_bp.route('/api/start', methods=['POST'])
def start_bot():
    if dany_new.BOT_RUNNING:
        return jsonify({"message": "Bot is already running"}), 400

    # 1. Set Flag
    dany_new.BOT_RUNNING = True
    
    # 2. Launch Thread
    bot_thread = threading.Thread(target=dany_new.start_bot_process)
    bot_thread.start()
    
    return jsonify({"message": "Bot Started"}), 200

@bot_bp.route('/api/stop', methods=['POST'])
def stop_bot():
    dany_new.BOT_RUNNING = False
    return jsonify({"message": "Stopping Bot..."}), 200