from twilio.rest import Client
import time as pytime
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Twilio config (move these to a secure config file or environment variables)
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "your_account_sid")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "your_auth_token")
TWILIO_PHONE_NUMBER = os.environ.get("TWILIO_PHONE_NUMBER", "your_twilio_number")   # Your Twilio number
ALERT_PHONE_NUMBER = os.environ.get("ALERT_PHONE_NUMBER", "your_target_number") # The target mobile number to alert

# Initialize Twilio client once
twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def send_alert(weapon_str, current_time):
    """Send an SMS or call alert via Twilio"""
    print("Preparing to send Twilio alert...!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
    alert_msg = f"🚨 ALERT: {weapon_str} detected at {current_time:.2f} seconds in webcam feed!, sent by Mr.Nagappan"

    try:
        # Send SMS
        print("Sending SMS alert...!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        message = twilio_client.messages.create(
            body=alert_msg,
            from_=TWILIO_PHONE_NUMBER,
            to=ALERT_PHONE_NUMBER
        )
        print(f"SMS sent! SID: {message.sid}")

        # Make a call (optional)
        call = twilio_client.calls.create(
            twiml=f'<Response><Say>{alert_msg}</Say></Response>',
            from_=TWILIO_PHONE_NUMBER,
            to=ALERT_PHONE_NUMBER
        )
        print(f"Call initiated! SID: {call.sid}")
        print("Twilio alert process completed successfully.!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")

    except Exception as e:
        print(f"Failed to send Twilio alert: {str(e)}")