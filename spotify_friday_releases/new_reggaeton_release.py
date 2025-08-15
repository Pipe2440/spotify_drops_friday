
from datetime import datetime, timedelta
import pandas as pd
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Config
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI")
SCOPE = "playlist-modify-public playlist-modify-private"
CSV_PATH = "all_releases.csv"
PLAYLIST_LIMIT = 2

# Get most recent Friday (or today if it's Friday)
today = datetime.today()
days_since_friday = (today.weekday() - 4) % 7
most_recent_friday = (today - timedelta(days=days_since_friday)).replace(hour=0, minute=0, second=0, microsecond=0)
drop_week_str = most_recent_friday.strftime("%-m/%-d")
playlist_name = f"{drop_week_str} Drops"

# Authenticate
sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    redirect_uri=REDIRECT_URI,
    scope=SCOPE
))

# Read CSV
df = pd.read_csv(CSV_PATH)
df['drop_week'] = pd.to_datetime(df['drop_week'], errors='coerce').dt.normalize()
df_this_week = df[df['drop_week'] == most_recent_friday]

if df_this_week.empty:
    print(f"No releases found for drop week: {drop_week_str}")
    exit()

# Build track list
track_uris = []
for _, row in df_this_week.iterrows():
    album_url = str(row['spotify_url']).strip()
    if not album_url:
        continue

    album_id = album_url.split("/")[-1].split("?")[0]
    album_data = sp.album(album_id)
    album_type = album_data.get("album_type", "").lower()
    tracks = album_data.get("tracks", {}).get("items", [])

    if album_type == "album":
        # Add ALL tracks
        for t in tracks:
            track_uris.append(t['uri'])
    else:
        # Add only first track (single)
        if tracks:
            track_uris.append(tracks[0]['uri'])

# Remove duplicates while preserving order
seen = set()
track_uris = [uri for uri in track_uris if not (uri in seen or seen.add(uri))]

# Create playlist
user_id = sp.current_user()["id"]
new_playlist = sp.user_playlist_create(user=user_id, name=playlist_name, public=True)
sp.playlist_add_items(playlist_id=new_playlist["id"], items=track_uris)
print(f"✅ Created playlist: {playlist_name} with {len(track_uris)} tracks.")

# Maintain only the 2 most recent drop playlists
playlists = sp.current_user_playlists(limit=50)['items']
drop_playlists = [p for p in playlists if "Drops" in p['name']]
drop_playlists_sorted = sorted(drop_playlists, key=lambda x: x['name'], reverse=True)

if len(drop_playlists_sorted) > PLAYLIST_LIMIT:
    for playlist in drop_playlists_sorted[PLAYLIST_LIMIT:]:
        sp.current_user_unfollow_playlist(playlist['id'])
        print(f"🗑️ Deleted old playlist: {playlist['name']}")
