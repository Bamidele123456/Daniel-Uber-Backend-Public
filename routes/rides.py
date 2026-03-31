from flask import Blueprint, request, jsonify
from push_notifications import send_web_push
from extensions import db, socketio
from bson import ObjectId
from datetime import datetime

rides_bp = Blueprint('rides', __name__)

# ... (Keep your existing Login/Start/Stop routes) ...

# --- 1. GET RIDE HISTORY ---
@rides_bp.route('/api/rides', methods=['POST'])
def get_rides():
    data = request.json
    driver_name = data.get("driver_name")
    if not driver_name:
        return jsonify({"error": "Missing driver_name"}), 400

    # Fetch last 50 rides for this driver, sorted by newest first
    rides = list(db.rides.find({"driver_name": driver_name}).sort("_id", -1).limit(50))
    
    # Convert ObjectId to string for JSON
    for ride in rides:
        ride["_id"] = str(ride["_id"])
    
    return jsonify(rides), 200

@rides_bp.route('/api/test-ride', methods=['POST'])
def test_ride():
    """
    Trigger this manually to test if the Frontend receives notifications.
    Body: { "driver_id": "65c...", "action": "ACCEPTED" }
    """
    data = request.json
    driver_id = data.get('driver_id')
    action = data.get('action', 'ACCEPTED')
    print(f"🚨 Test Ride Triggered for Driver ID: {driver_id} with action: {action}")
    
    # --- MOCK DISTANCE METRICS ---
    mock_eta_km = 2.4
    mock_eta_mins = 6
    mock_trip_km = 14.5
    mock_trip_mins = 22
    
    fake_ride = {
        "type": "new_ride",
        "price": 15.50,
        "pickup": "Test Pickup St. 123",
        "dropoff": "Test Dropoff Ave. 456",
        "driver": "Precious",
        "driver_name": "Precious",
        "action": action,
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "eta_km": mock_eta_km,
        "eta_mins": mock_eta_mins,
        "trip_km": mock_trip_km,
        "trip_mins": mock_trip_mins
    }

    # 1. Store in DB (so it shows in history)
    db.rides.insert_one({
        "driver_name": "Precious",
        "price": 15.50,
        "pickup": "Test Pickup St. 123",
        "dropoff": "Test Dropoff Ave. 456",
        "action": action,
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "eta_km": mock_eta_km,
        "eta_mins": mock_eta_mins,
        "trip_km": mock_trip_km,
        "trip_mins": mock_trip_mins
    })

    # 2. Emit to Frontend (The "Ping")
    socketio.emit('ride_update', fake_ride, room=driver_id)
    socketio.emit('ride_update', fake_ride, room='admin')

    try:
        # Fetch the driver from the database to get their unique push token
        driver_doc = db.drivers.find_one({"_id": ObjectId(driver_id)})
        
        if driver_doc and "push_subscription" in driver_doc:
            print(f"📲 Found push subscription for {driver_doc.get('name', 'Driver')}. Sending push...")
            
            # --- UPDATED: Format the push notification with distance metrics ---
            push_payload = {
                "title": f"🚕 Test Ride {action}!",
                "body": f"€{fake_ride['price']} | ETA: {mock_eta_mins}m | Trip: {mock_trip_km}km",
                "url": "/dashboard"
            }
            
            # Send it!
            success = send_web_push(driver_doc["push_subscription"], push_payload)
            if success:
                print("✅ Push Sent Successfully!")
            else:
                print("❌ Push Failed inside send_web_push")
        else:
            print(f"⚠️ Driver {driver_id} has not enabled push notifications yet (No subscription found).")
            
    except Exception as e:
        print(f"❌ Push trigger CRASHED: {e}")
    
    return jsonify({"message": f"Sent fake ride to Room {driver_id}"}), 200

@rides_bp.route('/api/drivers/push-subscribe', methods=['POST'])
def push_subscribe():
    try:
        data = request.json
        driver_id = data.get('driver_id')
        subscription = data.get('subscription')
        
        if not driver_id or not subscription:
            return jsonify({"error": "Missing driver ID or subscription data"}), 400
            
        # Save the subscription object directly to the driver's database document
        db.drivers.update_one(
            {"_id": ObjectId(driver_id)},
            {"$set": {"push_subscription": subscription}}
        )
        
        print(f"📲 Saved Push Subscription for driver {driver_id}")
        return jsonify({"message": "Subscription saved successfully"}), 200
        
    except Exception as e:
        print(f"❌ Push Subscribe Error: {e}")
        return jsonify({"error": str(e)}), 500
    
@rides_bp.route('/api/admin/push-subscribe', methods=['POST'])
def admin_push_subscribe():
    try:
        data = request.json
        subscription = data.get('subscription')
        
        if not subscription:
            return jsonify({"error": "Missing subscription data"}), 400
            
        # We can store the admin subscription in a simple settings/admin collection
        db.settings.update_one(
            {"role": "admin"},
            {"$set": {"push_subscription": subscription}},
            upsert=True
        )
        
        print(f"📡 Saved Push Subscription for ADMIN")
        return jsonify({"message": "Admin subscription saved"}), 200
        
    except Exception as e:
        print(f"❌ Admin Push Subscribe Error: {e}")
        return jsonify({"error": str(e)}), 500