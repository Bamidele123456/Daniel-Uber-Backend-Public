import os
import json
from pywebpush import webpush, WebPushException
from dotenv import load_dotenv

load_dotenv()

def send_web_push(subscription_info, payload):
    """
    Sends a Web Push notification to a specific device using Google's FCM servers.
    """
    try:
        # Pull your secret keys from the .env file
        vapid_private_key = os.getenv("VAPID_PRIVATE_KEY")
        vapid_claim_email = os.getenv("VAPID_CLAIM_EMAIL")

        if not vapid_private_key or not vapid_claim_email:
            print("❌ Error: Missing VAPID_PRIVATE_KEY or VAPID_CLAIM_EMAIL in .env file.")
            return False

        # Fire the message to the phone
        webpush(
            subscription_info=subscription_info,
            data=json.dumps(payload),
            vapid_private_key=vapid_private_key,
            vapid_claims={"sub": vapid_claim_email}
        )
        return True

    except WebPushException as ex:
        print(f"❌ Push failed: {repr(ex)}")
        if ex.response and ex.response.json():
            print(ex.response.json())
        return False
    except Exception as e:
        print(f"❌ Unexpected Push Error: {e}")
        return False