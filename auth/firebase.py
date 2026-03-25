# auth/firebase.py

import firebase_admin
from firebase_admin import credentials, auth
import os
from dotenv import load_dotenv

load_dotenv()

# Path from environment (Cloud Run safe)
FIREBASE_CRED_PATH = os.getenv("FIREBASE_CREDENTIALS")

if not firebase_admin._apps:
    cred = credentials.Certificate(FIREBASE_CRED_PATH)
    firebase_admin.initialize_app(cred)


def verify_firebase_token(id_token: str):
    """
    Verifies Firebase ID token, handling the Bearer prefix if present.
    """
    try:
        # Check if the token starts with 'Bearer ' and strip it
        if id_token.startswith("Bearer "):
            id_token = id_token.split("Bearer ")[1]
            
        decoded_token = auth.verify_id_token(id_token)
        return decoded_token
    except Exception as e:
        # Log the error to your console to see exactly why it failed
        print(f"Firebase Auth Error: {e}")
        raise ValueError("Invalid or expired Firebase token")
