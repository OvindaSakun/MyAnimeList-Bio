import os
import re
import time
import requests

MAL_USERNAME = "daredevil_x"
MAL_SESSION_COOKIE = os.environ.get("MAL_SESSION_COOKIE")  # Value of your 'MALHLOGSESSID' cookie
MAL_CSRF_TOKEN = os.environ.get("MAL_CSRF_TOKEN")          # Optional fallback; auto-fetched if omitted

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}

def fetch_list(media_type, status, limit=10):
    """Fetch anime/manga list from Jikan API sorted by most recently updated."""
    url = f"https://api.jikan.moe/v4/users/{MAL_USERNAME}/{media_type}"
    params = {"status": status, "order_by": "list_updated_at", "sort": "desc", "limit": limit}
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json().get("data", [])
    except Exception as e:
        print(f"Error fetching {media_type} ({status}): {e}")
        return []

def build_bbcode_grid(items):
    """Convert Jikan API items into clickable BBCode cover links."""
    blocks = []
    for item in items:
        page_url = item.get("url", "")
        images = item.get("images", {}).get("jpg", {})
        img_url = images.get("image_url") or images.get("small_image_url", "")
        if page_url and img_url:
            blocks.append(f"[url={page_url}][img]{img_url}[/img][/url]")
    return " ".join(blocks)

def generate_bio():
    watching = fetch_list("animelist", "watching", limit=10)
    time.sleep(1)  # Respect Jikan rate limit
    completed_anime = fetch_list("animelist", "completed", limit=10)
    time.sleep(1)
    reading = fetch_list("mangalist", "reading", limit=10)
    time.sleep(1)
    completed_manga = fetch_list("mangalist", "completed", limit=10)

    bio = f"""Anime, manga, and an unreasonable amount of time spent organising my backlog. Currently trying to finish what I start.

[b]Watching This Season[/b]
{build_bbcode_grid(watching) if watching else "Nothing right now."}

[b]Last Completed Anime[/b]
{build_bbcode_grid(completed_anime) if completed_anime else "None yet."}

[b]Currently Reading[/b]
{build_bbcode_grid(reading) if reading else "Nothing right now."}

[b]Last Completed Manga[/b]
{build_bbcode_grid(completed_manga) if completed_manga else "None yet."}
"""
    return bio

def update_mal_bio(bio_text):
    if not MAL_SESSION_COOKIE:
        print("Missing MAL_SESSION_COOKIE environment variable.")
        return

    session = requests.Session()
    session.headers.update(HEADERS)
    session.cookies.set("MALHLOGSESSID", MAL_SESSION_COOKIE, domain=".myanimelist.net")

    # Fetch edit profile page to get current CSRF token
    edit_url = "https://myanimelist.net/editprofile.php"
    r = session.get(edit_url, timeout=15)
    if r.status_code != 200 or "login.php" in r.url:
        print("Failed to authenticate with MAL. Your MAL_SESSION_COOKIE may have expired.")
        return

    csrf_token = MAL_CSRF_TOKEN
    if not csrf_token:
        match = re.search(r'name="csrf_token"\s+value="([^"]+)"', r.text)
        if not match:
            print("Could not find CSRF token on editprofile.php.")
            return
        csrf_token = match.group(1)

    payload = {
        "csrf_token": csrf_token,
        "profile_about": bio_text,
        "subprofile": "Submit",
    }

    post_resp = session.post(edit_url, data=payload, timeout=15)
    if post_resp.status_code == 200:
        print("Successfully updated MAL biography.")
    else:
        print(f"Failed to update MAL biography. Status code: {post_resp.status_code}")

if __name__ == "__main__":
    new_bio = generate_bio()
    print("--- Generated Bio ---\n" + new_bio)
    update_mal_bio(new_bio)