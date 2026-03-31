from flask import Blueprint, request, jsonify
from extensions import db, socketio
import threading
from bson import ObjectId


admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/api/admin/drivers', methods=['POST'])
def get_all_drivers():
    drivers = list(db.drivers.find())
    for d in drivers:
        d["_id"] = str(d["_id"])
    return jsonify(drivers), 200

# --- ADMIN: UPDATE DRIVER SETTINGS ---
@admin_bp.route('/api/admin/drivers/<id>', methods=['PUT'])
def update_driver(id):
    try:
        data = request.json
        update_fields = {}
        
        # 1. Update Name (Allow empty strings if you want, or strip)
        if "name" in data: 
            update_fields["name"] = data["name"]

        # 2. Update Phone
        if "phone" in data: 
            update_fields["phone"] = data["phone"]

        # 3. Update Min Price (SAFE CONVERSION)
        if "min_price" in data:
            price = data["min_price"]
            # Only convert if it's a real number (not None, not empty)
            if price is not None and price != "":
                try:
                    update_fields["min_price"] = float(price)
                except ValueError:
                    pass # Ignore invalid numbers instead of crashing
        
        if "max_price" in data:
            max_price = data["max_price"]
            # Only convert if it's a real number (not None, not empty)
            if max_price is not None and max_price != "":
                try:
                    update_fields["max_price"] = float(max_price)
                except ValueError:
                    pass # Ignore invalid numbers instead of crashing

        if 'is_muted' in data:
            update_fields['is_muted'] = bool(data['is_muted'])

        # 4. Update Telegram Status
        if "telegram_enabled" in data: 
            update_fields["telegram_enabled"] = bool(data["telegram_enabled"])

        if "decline_all" in data:
            update_fields["decline_all"] = bool(data["decline_all"])
            
        # Perform Update
        if update_fields:
            db.drivers.update_one({"_id": ObjectId(id)}, {"$set": update_fields})
            
        return jsonify({"message": "Driver updated"}), 200

    except Exception as e:
        print(f"❌ Update Error: {e}")
        return jsonify({"error": str(e)}), 500

# --- ADMIN: GLOBAL HISTORY ---
@admin_bp.route('/api/admin/history', methods=['POST'])
def get_global_history():
    # Get last 100 rides from everyone
    rides = list(db.rides.find().sort("timestamp", -1).limit(100))
    for r in rides:
        r["_id"] = str(r["_id"])
    return jsonify(rides), 200

# --- ADMIN: BOT STATUS ---
@admin_bp.route('/api/status', methods=['POST'])
def get_bot_status():
    import dany_new
    return jsonify({"running": dany_new.BOT_RUNNING}), 200

# In backend/routes.py

@admin_bp.route('/api/admin/drivers/<id>', methods=['DELETE'])
def delete_driver(id):
    try:
        result = db.drivers.delete_one({"_id": ObjectId(id)})
        if result.deleted_count > 0:
            return jsonify({"message": "Driver deleted"}), 200
        else:
            return jsonify({"error": "Driver not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@admin_bp.route('/api/status', methods=['POST']) # CHANGED TO POST
def get_status():
    # Fetch bot running status
    # (In a real app, you might check the thread, but we'll use a simple flag for now)
    from dany_new import BOT_RUNNING
    
    # Fetch Settings (Timer & Decline Mode)
    settings = db.settings.find_one({"_id": "global_config"})
    if not settings:
        settings = {"delay": 0, "decline_all": False}
        db.settings.insert_one({"_id": "global_config", "delay": 0, "decline_all": False})
        
    return jsonify({
        "running": BOT_RUNNING,
        "delay": settings.get("delay", 0),
        "decline_all": settings.get("decline_all", False)
    })

@admin_bp.route('/api/settings', methods=['POST']) # NEW: Update Settings
def update_settings():
    data = request.json
    update_fields = {}
    
    if "delay" in data:
        update_fields["delay"] = int(data["delay"])
    if "decline_all" in data:
        update_fields["decline_all"] = bool(data["decline_all"])
        
    db.settings.update_one(
        {"_id": "global_config"}, 
        {"$set": update_fields}, 
        upsert=True
    )
    return jsonify({"message": "Settings updated"}), 200

@admin_bp.route('/api/admin/drivers/global-price', methods=['POST'])
def global_price_update():
    data = request.json
    
    # We create an empty dictionary and only add what the frontend sent us
    update_fields = {}
    
    if 'min_price' in data:
        update_fields['min_price'] = data['min_price']
    
    if 'max_price' in data:
        update_fields['max_price'] = data['max_price']

    # Update every single driver in the database with the new values!
    db.drivers.update_many({}, {"$set": update_fields})
    
    return jsonify({"message": "Updated global prices for all drivers"}), 200

@admin_bp.route('/api/get-settings', methods=['POST'])
def fetch_current_settings():
    # Fetch the global settings document from the database
    settings = db.settings.find_one({"_id": "global_config"}) or {}
    
    # Return the saved delay, defaulting to 0 if none is saved
    return jsonify({
        "delay": settings.get("delay", 0)
    }), 200
    

