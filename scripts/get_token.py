import requests

def get_firebase_id_token(api_key, email, password):
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={api_key}"
    payload = {
        "email": "raunika.work2511@gmail.com",
        "password": "CompunneL@321",
        "returnSecureToken": True
    }
    
    response = requests.post(url, json=payload)
    data = response.json()
    
    if "idToken" in data:
        print("--- COPY THIS TOKEN ---")
        print(data["idToken"])
        print("-----------------------")
        return data["idToken"]
    else:
        print("Error:", data.get("error", {}).get("message", "Unknown error"))
        return None

# Replace with your actual Web API Key from Firebase Console Settings
API_KEY = "AIzaSyBNUQdSJ_zK8LHy1kEcDw_9az4uZbkgMCc"
get_firebase_id_token(API_KEY, "raunika.work2511@gmail.com", "CompunneL@321")