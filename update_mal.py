import os
import re
import sys
import requests

MAL_USERNAME = "daredevil_x"
MAL_SESSION_COOKIE = os.environ.get("MAL_SESSION_COOKIE", "").strip()
MAL_CSRF_TOKEN = os.environ.get("MAL_CSRF_TOKEN", "").strip()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

def fetch_mal_list(media_type, status_id, limit=10):
    """
    Fetch anime/manga list directly from MyAnimeList's public load.json endpoint.
    status_id:
      Anime: 1 = Watching, 2 = Completed
      Manga: 1 = Reading,  2 = Completed
    order=5 sorts by Last Updated (descending).
    """
    url = f"https://myanimelist.net/{media_type}/{MAL_USERNAME}/load.json"
    params = {"status": status_id, "order": 5, "offset": 0}
    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        items = resp.json()
        return items[:limit] if isinstance(items, list) else []
    except Exception as e:
        print(f"Error fetching {media_type} (status={status_id}): {e}")
        return []

def build_bbcode_grid(items, media_type):
    """Convert MAL load.json items into clickable BBCode cover links."""
    blocks = []
    for item in items:
        rel_url = item.get("anime_url") if media_type == "animelist" else item.get("manga_url")
        img_url = item.get("anime_image_path") if media_type == "animelist" else item.get("manga_image_path")
        if rel_url and img_url:
            page_url = f"https://myanimelist.net{rel_url}" if rel_url.startswith("/") else rel_url
            blocks.append(f"[url={page_url}][img]{img_url}[/img][/url]")
    return " ".join(blocks)

def generate_bio():
    watching = fetch_mal_list("animelist", 1, limit=10)
    completed_anime = fetch_mal_list("animelist", 2, limit=10)
    reading = fetch_mal_list("mangalist", 1, limit=10)
    completed_manga = fetch_mal_list("mangalist", 2, limit=10)

    if not any([watching, completed_anime, reading, completed_manga]):
        print("All list fetches returned empty. Aborting update so bio is not wiped.")
        sys.exit(1)

    bio = f"""Anime, manga, and an unreasonable amount of time spent organising my backlog. Currently trying to finish what I start.

[b]Watching This Season[/b]
{build_bbcode_grid(watching, "animelist") if watching else "Nothing right now."}

[b]Last Completed Anime[/b]
{build_bbcode_grid(completed_anime, "animelist") if completed_anime else "None yet."}

[b]Currently Reading[/b]
{build_bbcode_grid(reading, "mangalist") if reading else "Nothing right now."}

[b]Last Completed Manga[/b]
{build_bbcode_grid(completed_manga, "mangalist") if completed_manga else "None yet."}
"""
    return bio

def extract_csrf_token(html):
    """Check meta tags and hidden form inputs for MAL's CSRF token."""
    patterns = [
        r'<meta\s+name=["\']csrf_token["\']\s+content=["\']([^"\']+)["\']',
        r'<meta\s+content=["\']([^"\']+)["\']\s+name=["\']csrf_token["\']',
        r'name=["\']csrf_token["\'][^>]*value=["\']([^"\']+)["\']',
        r'value=["\']([^"\']+)["\'][^>]*name=["\']csrf_token["\']',
        r'"csrf_token"\s*:\s*"([^"]+)"',
    ]
    for pattern in patterns:
        match = re.search(pattern, html, re.IGNORECASE)
        if match:
            return match.group(1)
    return None

def update_mal_bio(bio_text):
    if not MAL_SESSION_COOKIE:
        print("ERROR: Missing MAL_SESSION_COOKIE environment variable.")
        sys.exit(1)

    session = requests.Session()
    session.headers.update(HEADERS)

    # Support either a raw 32-char MALHLOGSESSID or a full "Cookie:" header string
    if "=" in MAL_SESSION_COOKIE:
        session.headers["Cookie"] = MAL_SESSION_COOKIE
    else:
        session.cookies.set("MALHLOGSESSID", MAL_SESSION_COOKIE, domain=".myanimelist.net")

    edit_url = "https://myanimelist.net/editprofile.php"
    r = session.get(edit_url, timeout=20)
    if r.status_code != 200 or "login.php" in r.url:
        print(f"ERROR: Failed to authenticate with MAL (status={r.status_code}, url={r.url}).")
        print("Paste the full 'Cookie' request header from editprofile.php into MAL_SESSION_COOKIE.")
        sys.exit(1)

    csrf_token = MAL_CSRF_TOKEN or extract_csrf_token(r.text)
    if not csrf_token:
        title_match = re.search(r"<title>(.*?)</title>", r.text, re.IGNORECASE | re.DOTALL)
        page_title = title_match.group(1).strip() if title_match else "Unknown"
        print(f"ERROR: Could not find csrf_token on editprofile.php (page title: {page_title!r}, url: {r.url}).")
        sys.exit(1)

    payload = {
        "csrf_token": csrf_token,
        "profile_about": bio_text,
        "subprofile": "Submit",
    }

    post_resp = session.post(edit_url, data=payload, timeout=20)
    if post_resp.status_code == 200:
        print("Successfully updated MAL biography.")
    else:
        print(f"ERROR: Failed to update MAL biography. Status code: {post_resp.status_code}")
        sys.exit(1)

if __name__ == "__main__":
    new_bio = generate_bio()
    print("--- Generated Bio ---\n" + new_bio)
    update_mal_bio(new_bio)
