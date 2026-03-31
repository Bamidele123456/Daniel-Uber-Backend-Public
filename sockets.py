from flask_socketio import join_room, leave_room
from extensions import socketio
from extensions import db
from datetime import datetime

@socketio.on('connect')
def handle_connect():
    print("🔌 Client connected via WebSocket")

@socketio.on('join_driver')
def handle_join(data):
    driver_id = data.get('driver_id')
    if driver_id:
        join_room(driver_id)
        print(f"👤 Driver joined room: {driver_id}")

@socketio.on('join_admin')
def handle_admin_join(data):
    join_room('admin')
    print("🛡️ Admin joined room")

# backend/app.py

@socketio.on('update_location')
def handle_location_update(data):
    try:
        driver_id = data.get('driver_id')
        address = data.get('address') # <--- Get the address text
        lat = data.get('lat')
        lng = data.get('lng')
        
        if driver_id:
            from bson import ObjectId
            # Update MongoDB with address
            db.drivers.update_one(
                {"_id": ObjectId(driver_id)},
                {
                    "$set": {
                        "location": {
                            "address": address, 
                            "lat": lat, 
                            "lng": lng
                        }, 
                        "last_active": datetime.now()
                    }
                }
            )
            
            # Broadcast to Admin
            socketio.emit('driver_location_update', {
                "_id": driver_id,
                "address": address,
                "lat": lat,
                "lng": lng
            }, room='admin')
            
            print(f"📍 Location updated for {driver_id}: {address}")
            
    except Exception as e:
        print(f"❌ Location Error: {e}")