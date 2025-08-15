import requests
import pandas as pd
from datetime import datetime, timedelta
import time
import schedule
import os
import base64
from dotenv import load_dotenv

# ─────────────────────────────────────────────────────────────
# LOAD ENV
# ─────────────────────────────────────────────────────────────
load_dotenv()
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
CSV_INPUT = "top_reggaeton_arists.csv"
CSV_OUTPUT = "all_releases.csv"
DAYS_BACK = 7

# Optional: Debug env loading
if not CLIENT_ID or not CLIENT_SECRET:
    raise EnvironmentError("❌ SPOTIFY_CLIENT_ID or SPOTIFY_CLIENT_SECRET not found in .env file.")

# ─────────────────────────────────────────────────────────────
# AUTH TOKEN (Fixed with Basic Auth)
# ─────────────────────────────────────────────────────────────
def get_access_token(client_id, client_secret):
    auth_str = f"{client_id}:{client_secret}"
    b64_auth_str = base64.b64encode(auth_str.encode()).decode()

    headers = {
        "Authorization": f"Basic {b64_auth_str}",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    data = {
        "grant_type": "client_credentials"
    }

    res = requests.post("https://accounts.spotify.com/api/token", headers=headers, data=data)
    res.raise_for_status()
    return res.json()['access_token']

# ─────────────────────────────────────────────────────────────
# RECENT RELEASES FOR ARTIST
# ─────────────────────────────────────────────────────────────
def get_recent_releases(artist_id, access_token, since_date, drop_week):
    headers = {"Authorization": f"Bearer {access_token}"}
    params = {
        "include_groups": "album,single",
        "limit": 50,
        "market": "US"
    }
    url = f"https://api.spotify.com/v1/artists/{artist_id}/albums"

    releases = []
    seen = set()

    while url:
        res = requests.get(url, headers=headers, params=params)
        res.raise_for_status()
        data = res.json()

        for album in data["items"]:
            release_date = album["release_date"]
            if len(release_date) == 4:
                continue
            if len(release_date) == 7:
                release_date += "-01"

            try:
                date_obj = datetime.strptime(release_date, "%Y-%m-%d")
            except ValueError:
                continue

            if date_obj < since_date:
                continue

            key = (album["name"], release_date)
            if key in seen:
                continue
            seen.add(key)

            album_id = album["id"]

            # Get full album data (needed to check track count & popularity)
            album_info = requests.get(f"https://api.spotify.com/v1/albums/{album_id}", headers=headers)
            album_info.raise_for_status()
            album_data = album_info.json()

            total_tracks = album_data.get("total_tracks", 0)

            releases.append({
                "artist_name": "",
                "release_name": album["name"],
                "release_date": release_date,
                "spotify_url": album["external_urls"]["spotify"],
                "album_cover_url": album["images"][0]["url"] if album["images"] else "",
                "popularity": album_data.get("popularity", None),
                "total_tracks": total_tracks,  # Keeps singles and albums
                "album_type": album["album_type"],  # New column to tag "single" or "album"
                "album_id": album_id,
                "saved_on": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "drop_week": drop_week
            })

        url = data.get("next")
        params = None
        time.sleep(0.2)

    return releases

# ─────────────────────────────────────────────────────────────
# SAVE TO CSV
# ─────────────────────────────────────────────────────────────
def save_to_csv(data):
    new_df = pd.DataFrame(data)

    if os.path.exists(CSV_OUTPUT):
        existing_df = pd.read_csv(CSV_OUTPUT)
        combined_df = pd.concat([existing_df, new_df], ignore_index=True)
        combined_df.drop_duplicates(subset="album_id", keep="first", inplace=True)
        combined_df.to_csv(CSV_OUTPUT, index=False)
        print(f"🔁 Merged. Total rows: {len(combined_df)}")
    else:
        new_df.to_csv(CSV_OUTPUT, index=False)
        print(f"✅ Created CSV with {len(new_df)} rows")

# ─────────────────────────────────────────────────────────────
# MAIN EXECUTION
# ─────────────────────────────────────────────────────────────
def fetch_releases():
    access_token = get_access_token(CLIENT_ID, CLIENT_SECRET)

    today = datetime.today()
    weekday = today.weekday()
    days_since_friday = (weekday - 4) % 7
    if weekday == 4 and today.hour < 12:
        days_since_friday = 7
    most_recent_friday = today - timedelta(days=days_since_friday)
    drop_week = most_recent_friday.strftime("%Y-%m-%d")
    since_date = most_recent_friday - timedelta(days=DAYS_BACK)

    print(f"🎯 Searching releases from {since_date.date()} to {today.date()} (Drop week: {drop_week})")

    artists_df = pd.read_csv(CSV_INPUT)
    all_data = []

    for _, row in artists_df.iterrows():
        artist_name = row["artist_name"]
        artist_id = row["spotify_id"]
        print(f"🔍 {artist_name}")
        try:
            releases = get_recent_releases(artist_id, access_token, since_date, drop_week)
            for release in releases:
                release["artist_name"] = artist_name
                all_data.append(release)
        except Exception as e:
            print(f"❌ Error with {artist_name}: {e}")
        time.sleep(0.1)

    save_to_csv(all_data)
    print(f"🎉 Done. {len(all_data)} new releases processed.")

# ─────────────────────────────────────────────────────────────
# SCHEDULE (Optional for auto-run)
# ─────────────────────────────────────────────────────────────
schedule.every().friday.at("10:00").do(fetch_releases)

if __name__ == "__main__":
    fetch_releases()
    print("📅 Waiting for Friday 10:00 AM...")
    while True:
        schedule.run_pending()
        time.sleep(60)
