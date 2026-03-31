from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.types import InputPhoneContact
from telethon.tl.functions.contacts import ImportContactsRequest, DeleteContactsRequest
import asyncio
import os
import sys
import os
from dotenv import load_dotenv
import requests

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
DEFAULT_USER_ID = os.getenv("DEFAULT_USER_ID")

# --- CONFIGURATION ---
api_id = os.getenv("api_id")
api_hash = os.getenv("api_hash")
your_phone = os.getenv("your_phone")

# Use absolute path for session file so Flask can find it
def resource_path(relative_path):
    base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

session_path = resource_path("telethon_session")

# Global Client
client = TelegramClient(session_path, api_id, api_hash)

async def init_telegram():
    """Connects to Telegram. Must be called inside the async loop."""
    if not client.is_connected():
        await client.connect()
    
    # Check auth
    if not await client.is_user_authorized():
        print(f"❌ TELEGRAM ERROR: Session not authorized for {your_phone}")
        print("Run this script LOCALLY first to generate 'telethon_session.session', then upload it.")
        return False
    
    print("✅ Telegram Connected")
    return True

async def send_notification(message_text, target_phone):
    """Sends a message to a specific phone number."""
    try:
        if not client.is_connected():
            await client.connect()

        # 1. Create a temporary contact so we can message them
        contact = InputPhoneContact(
            client_id=0,
            phone=target_phone,
            first_name="Driver",
            last_name="Temp"
        )
        
        result = await client(ImportContactsRequest([contact]))
        
        if not result.users:
            print(f"⚠️ Telegram: Could not find user {target_phone}")
            return

        user = result.users[0]

        # 2. Send the message
        await client.send_message(user.id, message_text)
        print(f"📨 Telegram sent to {target_phone}")

        # 3. Cleanup (Delete contact)
        try:
            await client(DeleteContactsRequest(id=[user]))
        except:
            pass

    except Exception as e:
        print(f"❌ Telegram Error ({target_phone}): {e}")

async def send_notification_bot(text):
    base_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    chat_id = DEFAULT_USER_ID

    payload = {
        'chat_id': chat_id,
        'text': text
    }

    try:
        response = requests.post(base_url, data=payload)
        response.raise_for_status()
        print(f"Message sent successfully to (ID: {chat_id}).")
    except requests.exceptions.RequestException as e:
        print(f"Error sending message to (ID: {chat_id}): {e}")