from datetime import datetime
from unicodedata import name
from flask import Blueprint, request, jsonify
from extensions import users
import random
from telegram_bot import send_telegram_otp  # Import the Telegram helper function
from extensions import db  # For OTP storage
auth_bp = Blueprint("auth", __name__, url_prefix="")

@auth_bp.route('/api/signup', methods=['POST'])
def signup():
    data = request.json
    name = data.get('name')
    phone = data.get('phone')

    if not name or not phone:
        return jsonify({"error": "Name and Phone are required"}), 400

    # Check if driver exists
    driver = users.find_one({"phone": phone})
    
    if driver:
        return jsonify({
        "message": "User Already Exists", 
    }), 200
    else:
        return jsonify({
        "message": "Sending Code to Telegram", 
    }), 200

@auth_bp.route('/api/admin/send-code', methods=['POST'])
def admin_send_code():
    data = request.json
    phone = ["+4915208901880","+2349162842369"]
    
    if not phone:
        return jsonify({"error": "Phone number required"}), 400


    otp = str(random.randint(1000, 9999))
    
    # Save OTP to DB with a specific 'admin' role to prevent cross-login
    db.admin.update_one(
        {"role": "admin"},
        {"$set": {"code": otp}},
        upsert=True
    )
    
    print(f"🛡️ 📤 Sending Admin OTP {otp} to {phone}...")
    for ph in phone:
        success = send_telegram_otp(ph, otp)
        if not success:
            print(f"❌ Failed to send OTP to {ph}")
    return jsonify({"message": "Admin Code sent to Telegram"}), 200
        
    
@auth_bp.route('/api/admin/verify-code', methods=['POST'])
def admin_verify_code():
    data = request.json
    code = data.get('code')
    
    # Check specifically for an admin OTP
    record = db.admin.find_one({"role": "admin"})
    
    if not record or record.get('code') != code:
        return jsonify({"error": "Invalid Admin Code"}), 401
        
    # Clean up the OTP so it can't be reused
    db.admin.update_one({"role": "admin"}, {"$unset": {"code": 1}})
    
    return jsonify({"message": "Admin Login successful"}), 200


@auth_bp.route('/api/login', methods=['POST'])
def login():
    data = request.json
    phone = data.get('phone')

    if  not phone:
        return jsonify({"error": "Phone are required"}), 400

    # Check if driver exists
    driver = users.find_one({"phone": phone})
    
    if driver:
        # Update existing driver
        users.update_one(
            {"_id": driver["_id"]},
            {"$set": {
                "last_login": datetime.utcnow(),
                "is_active": True
            }}
        )
        driver_id = str(driver["_id"])
        driver_name = driver["name"]

        return jsonify({
        "message": "Login successful", 
        "driver_id": driver_id,
        "driver_name": driver_name
    }), 200
    else:
        return jsonify({
            "message": "User Noty found",
        }), 200

@auth_bp.route('/api/auth/send-code', methods=['POST'])
def send_code():
    data = request.json
    phone = data.get('phone')
    submitted_name = data.get('name', 'Driver')
    
    if not phone:
        return jsonify({"error": "Phone number required"}), 400

    # 1. Clean Phone Number
    phone = phone.replace(" ", "").strip()
    
    # 2. Generate OTP
    otp = str(random.randint(1000, 9999))
    
    # 3. Check if Driver Exists
    driver = db.drivers.find_one({"phone": phone})
    
    # 4. Prepare OTP Data (Works for BOTH New and Old)
    if driver:
        # Existing Driver
        otp_data = {
            "code": otp, 
            "driver_id": str(driver["_id"]), 
            "name": driver["name"],
            "submitted_name": submitted_name
        }
    else:
        # New Driver (Allow them to proceed!)
        otp_data = {
            "code": otp, 
            "driver_id": None, 
            "name": submitted_name,
            "submitted_name": submitted_name
        }

    # 5. Save OTP to DB
    db.otps.update_one(
        {"phone": phone},
        {"$set": otp_data},
        upsert=True
    )
    
    # 6. Send via Telegram (Only written once now!)
    print(f"📤 Sending OTP {otp} to {phone}...")
    success = send_telegram_otp(phone, otp)
    
    if success:
        return jsonify({"message": "Code sent to Telegram"}), 200
    else:
        # Fallback: Print to console for testing
        print(f"⚠️ Telegram failed. Backup Code: {otp}") 
        return jsonify({"message": "Sent (Check Console if Telegram failed)"}), 200
    
@auth_bp.route('/api/auth/verify-code', methods=['POST'])
def verify_code():
    data = request.json
    phone = data.get('phone').replace(" ", "").strip()
    code = data.get('code')
    
    # 1. Verify OTP
    record = db.otps.find_one({"phone": phone})
    
    if not record:
        return jsonify({"error": "No code requested"}), 400
        
    if record['code'] != code:
        return jsonify({"error": "Invalid Code"}), 401

    # 2. Handle Login / Registration
    driver_id = record.get('driver_id')
    driver_name = record.get('name')

    # --- AUTO-REGISTRATION FOR NEW USERS ---
    if not driver_id:
        print(f"🆕 Registering new driver: {phone}")
        new_driver = {
            "phone": phone,
            "name": driver_name,       # Default name
            "min_price": 0.0,       # Default settings
            "telegram_enabled": True,
            "created_at": datetime.now(),
            "location": {"lat": 0, "lng": 0, "address": "Unknown"}
        }
        result = db.drivers.insert_one(new_driver)
        driver_id = str(result.inserted_id)

    # 3. Cleanup OTP (Prevent reuse)
    db.otps.delete_one({"phone": phone})
    
    # 4. Return Success to Frontend
    return jsonify({
        "message": "Login successful",
        "driver_id": driver_id,
        "driver_name": driver_name
    }), 200
