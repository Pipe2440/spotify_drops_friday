import spotipy
from spotipy.oauth2 import SpotifyOAuth
from flask import Flask, request
import threading
import webbrowser
import time
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Spotify credentials from .env
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI")

# Optional: Debug to verify credentials loaded correctly
print("CLIENT_ID loaded:", CLIENT_ID is not None)
print("CLIENT_SECRET loaded:", CLIENT_SECRET is not None)
print("REDIRECT_URI:", REDIRECT_URI)

# Required scopes
SCOPE = "playlist-modify-public playlist-modify-private"

# Flask app for handling the OAuth callback
app = Flask(__name__)
token_info = None  # Global variable to hold token after authorization

@app.route('/callback')
def callback():
    global token_info
    code = request.args.get('code')

    sp_oauth = SpotifyOAuth(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
        scope=SCOPE
    )

    # Get the full token_info dictionary
    token_info = sp_oauth.get_access_token(code)
    return "✅ Authorization successful! You can close this tab."

def start_flask():
    app.run(port=8888)

def authenticate():
    threading.Thread(target=start_flask, daemon=True).start()
    time.sleep(1)  # Give Flask a moment to start

    sp_oauth = SpotifyOAuth(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
        scope=SCOPE
    )

    auth_url = sp_oauth.get_authorize_url()
    print(f"🔗 Opening browser for Spotify authorization: {auth_url}")
    webbrowser.open(auth_url)

    # Wait for token_info to be set by the callback
    while token_info is None:
        time.sleep(1)

    return token_info['access_token']

if __name__ == "__main__":
    access_token = authenticate()
    print(f"\n✅ Access token:\n{access_token}")
