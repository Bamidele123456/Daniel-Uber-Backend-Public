
import asyncio
import re
from playwright.async_api import async_playwright
from datetime import datetime
import unicodedata
import threading
from push_notifications import send_web_push
from extensions import rides
from telegram import init_telegram, send_notification, send_notification_bot

# Import your project extensions
from extensions import db, socketio 
from telegram import init_telegram, send_notification

# --- CONFIGURATION ---
TARGET_URL = "https://vsdispatch.uber.com/"
BOT_RUNNING = False  # Global Flag
processed_rides = set()

# --- HELPER FUNCTIONS ---
def clean_text(text):
    return unicodedata.normalize("NFKC", text).replace('\u00a0', ' ').strip()

def normalize_price(text):
    text = clean_text(text)
    # Remove currency symbols
    text = re.sub(r'(?i)(eur|€)', '', text)
    # Replace comma with dot
    text = text.replace(',', '.').strip()
    match = re.search(r'\d+(\.\d+)?', text)
    return float(match.group()) if match else 0.0

# --- MAIN ASYNC LOOP ---
async def run_bot_logic():
    global BOT_RUNNING
    await init_telegram()
    print("🚀 High-Speed Bot Process Started")

    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir="./user_data",
            headless=False,
            args=["--no-sandbox", "--disable-setuid-sandbox"]
        )
        
        page = await context.new_page()
        
        try:
            print(f"🌍 Navigating to {TARGET_URL}...")
            await page.goto(TARGET_URL, timeout=60000)
            print("✅ Page Loaded")
        except Exception as e:
            print(f"❌ Navigation Error: {e}")
            return

        while BOT_RUNNING:
            try:
                # 1. OPTIMIZATION: Fetch Settings OUTSIDE the row loop
                # This saves time so we don't query DB for every single row
                settings = db.settings.find_one({"_id": "global_config"}) or {}
                delay_ms = settings.get("delay", 0)
                decline_all_mode = settings.get("decline_all", False)

                # 2. Scan Table
                rows = await page.locator("table tbody tr").all()
                
                for row in rows:
                    if not await row.is_visible(): continue
                    
                    # 3. Fast Extraction
                    # We grab all text at once to minimize browser round-trips
                    cells = await row.locator("td").all_inner_texts()
                    if len(cells) < 8: continue

                    price_raw = cells[1]
                    price = normalize_price(price_raw)
                    pickup = clean_text(cells[2])
                    dropoff = clean_text(cells[3])
                    driver_name = clean_text(cells[5]) 
                    customer_name = clean_text(cells[4])
                    
                    ride_id = f"{driver_name}|{pickup}|{dropoff}|{price}"
                    
                    # Skip if already processed
                    if ride_id in processed_rides:
                        continue
                    processed_rides.add(ride_id)
                    print(f"⚡ Processing: {driver_name} (€{price})")

                    # 4. CRITICAL DECISION LOGIC (Pure Math = Fast)
                    final_action = "DECLINED" # Default safety

                    if decline_all_mode:
                        final_action = "DECLINED"
                    else:
                        # Fetch Drivers (Fast Index Lookup)
                        drivers_list = db.drivers.find_one({"name": driver_name})
                        
                        if not drivers_list:
                            # Unregistered Driver Logic
                            # Example: Accept if price > 5.0, otherwise Decline
                            final_action = "ACCEPTED" if price >= 2.0 else "DECLINED"
                        else:
                            # Registered Logic: If ANY driver's criteria is met, Accept
                            max_price = float(drivers_list.get("max_price") or 0.0)
                            min_price = float(drivers_list.get("min_price") or 2.0)
                            # This uses a generator expression for max speed
                            wants_it = (price >= min_price or price == 0.0) and (
                                        max_price == 0.0 or price <= max_price) and not drivers_list.get("decline_all",
                                                                                                         False)

                            final_action = "ACCEPTED" if wants_it else "DECLINED"

                    # 5. EXECUTE PHYSICAL ACTION (PRIORITY #1)
                    # We click FIRST. We log LATER.
                    try:
                        if final_action == "ACCEPTED":
                            if delay_ms > 0:
                                # Only wait if absolutely necessary
                                await asyncio.sleep(delay_ms / 1000)
                                print(f"⏱️ Delayed for {delay_ms}ms")
                            
                            print("🖱️ CLICKED ACCEPT")
                            btn = row.locator('button[data-testid="accept-btn"]')
                            if await btn.count() > 0:
                                await btn.click()
                                print("🖱️ CLICKED ACCEPT")
                        else:
                            btn = row.locator('button[data-testid="decline-btn"]')
                            if await btn.count() > 0:
                                await btn.click()
                                # Handle Confirm Modal (Fast Check)
                                confirm = page.locator('button[data-testid="modal-btn-submit"]')
                                if await confirm.count() > 0:
                                    await confirm.click()
                                print("🖱️ CLICKED DECLINE")
                    except Exception as click_err:
                        print(f"❌ Click Failed: {click_err}")
                        # If click fails, we shouldn't log it as success, but we continue for now

                    # 6. POST-ACTION LOGGING (Lower Priority)
                    # Now that we have clicked, we can take our time to update the DB and UI
                    timestamp_str = datetime.now().strftime("%H:%M:%S")

                    eta_km = ""                    
                    eta_mins = ""
                    trip_km = ""                    
                    trip_mins = ""
                    trip_info = f"{trip_km}km ({trip_mins}m)" if trip_km else "(NoInfo)"
                    eta_info = f"{eta_km}km" if eta_km else "NoGPS"

                    
                    
                    payload = {
                        "type": "new_ride",
                        "price": price,
                        "pickup": pickup,
                        "dropoff": dropoff,
                        "driver": driver_name,  # Socket uses 'driver'
                        "driver_name": driver_name,  # History uses 'driver_name'
                        "action": final_action,
                        "timestamp": timestamp_str,
                        "eta_km": eta_km,
                        "eta_mins": eta_mins,
                        "trip_km": trip_km,
                        "trip_mins": trip_mins
                    }

                    # A. Log to Database
                    db.rides.insert_one({
                        "driver_name": driver_name,
                        "pickup": pickup,
                        "dropoff": dropoff,
                        "price": price,
                        "action": final_action,
                        "timestamp": datetime.now(),
                        "eta_km": eta_km,
                        "eta_mins": eta_mins,
                        "trip_km": trip_km,
                        "trip_mins": trip_mins
                    })

                    # C. Send to Specific Driver(s)
                    if drivers_list:
                        telegram_enabled = drivers_list.get("telegram_enabled", False)
                        phone = drivers_list.get("phone", "")
                        min_price = drivers_list.get("min_price", 1.0)

                        action = "ACCEPTED" if final_action == "ACCEPTED" else "DECLINED"
                        status_icon = "✅" if action == "ACCEPTED" else "🛑"

                        group_msg_text = (
                            f"{status_icon} €{price} for {trip_info}\n"
                            f"{driver_name}: ({eta_info}) to {customer_name}\n"
                            f"Pickup: {pickup}\n"
                            f"Dropoff: {dropoff}\n"
                        )
                        await send_notification_bot(group_msg_text)

                        if telegram_enabled and phone:
                            user_msg_text = (
                                f"{status_icon} €{price} for {trip_info}\n"
                                f"{driver_name} {eta_info} ➤ {customer_name}\n"
                                f"Pickup: {pickup}\n"
                                f"Dropoff: {dropoff}\n"
                            )
                            print(f"📲 Telegram Msg for {driver_name}: {user_msg_text}")
                            await send_notification(user_msg_text, phone)

                        # Custom payload for driver if they have different settings
                        driver_payload = payload.copy()
                        driver_payload["action"] = action
                        is_muted = drivers_list.get("is_muted", False)
                        if not is_muted:
                            socketio.emit('ride_update', driver_payload, room=str(drivers_list["_id"]))

                            # --- NEW: DRIVER PUSH NOTIFICATION ---
                            if "push_subscription" in drivers_list:
                                try:
                                    driver_push_payload = {
                                        "title": f"€{price} {trip_info}",
                                        "body": f"{status_icon} {driver_name} ➤ ETA: {eta_info}",
                                        "url": "/dashboard"
                                    }
                                    send_web_push(drivers_list["push_subscription"], driver_push_payload)
                                    print(f"📲 Web Push Sent to {driver_name}")
                                except Exception as driver_push_err:
                                    print(f"❌ Web Push Error for {driver_name}: {driver_push_err}")

                    # B. Send to Admin
                    socketio.emit('ride_update', payload, room='admin')
                    try:
                        admin_settings = db.settings.find_one({"role": "admin"})
                        if admin_settings and "push_subscription" in admin_settings:
                            admin_push_payload = {
                                "title": f"€{price} {trip_info}",
                                "body": f"{status_icon} {driver_name} ➤ ETA: {eta_info}",
                                "url": "/admin"
                            }
                            send_web_push(admin_settings["push_subscription"], admin_push_payload)
                    except Exception as admin_push_err:
                        print(f"❌ Admin Push Error: {admin_push_err}")

                # Short sleep to prevent CPU spiking, but keep it snappy
                await asyncio.sleep(0.5)

            except Exception as e:
                print(f"⚠️ Loop Error: {e}")
                await asyncio.sleep(1)

        await context.close()
        print("🛑 Bot Stopped.")

def start_bot_process():
    """This function is called by Flask in a separate thread."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(run_bot_logic())
