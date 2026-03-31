from telethon import TelegramClient
from telethon.tl.types import InputPhoneContact
from telethon.tl.functions.contacts import ImportContactsRequest, DeleteContactsRequest
import asyncio
import os

# --- CONFIGURATION ---
api_id = os.getenv("api_id")
api_hash = os.getenv("api_hash")
session_name = "telethon_session"  # Make sure the .session file is in the same folder

# Helper to run async code from Flask
def send_telegram_otp(phone_number, otp_code):
    async def _send():
        async with TelegramClient(session_name, api_id, api_hash) as client:
            try:
                # 1. Add contact temporarily to bypass privacy settings
                contact = InputPhoneContact(
                    client_id=0,
                    phone=phone_number,
                    first_name="Driver",
                    last_name="Login"
                )
                result = await client(ImportContactsRequest([contact]))
                
                if not result.users:
                    print(f"❌ Could not find user {phone_number} on Telegram")
                    return False

                user = result.users[0]

                # 2. Send Message
                message = f"🔐 Your Login Code: **{otp_code}**\n\nDo not share this code."
                await client.send_message(user.id, message)
                
                # 3. Cleanup
                try:
                    await client(DeleteContactsRequest(id=[user.id]))
                except:
                    pass
                    
                return True
            except Exception as e:
                print(f"❌ Telegram Error: {e}")
                return False

    # Run the async function
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop.run_until_complete(_send())