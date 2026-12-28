import os
import re
import sys
import html
import requests

MAL_USERNAME = "daredevil_x"
MAL_SESSION_COOKIE = os.environ.get("MAL_SESSION_COOKIE", "").strip()
MAL_CSRF_TOKEN = os.environ.get("MAL_CSRF_TOKEN", "").strip()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://myanimelist.net/editprofile.php",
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

def extract_csrf_token(page_html):
    patterns = [
        r'<meta\s+name=["\']csrf_token["\']\s+content=["\']([^"\']+)["\']',
        r'<meta\s+content=["\']([^"\']+)["\']\s+name=["\']csrf_token["\']',
        r'name=["\']csrf_token["\'][^>]*value=["\']([^"\']+)["\']',
        r'value=["\']([^"\']+)["\'][^>]*name=["\']csrf_token["\']',
        r'"csrf_token"\s*:\s*"([^"]+)"',
    ]
    for pattern in patterns:
        match = re.search(pattern, page_html, re.IGNORECASE)
        if match:
            return match.group(1)
    return None

def parse_form_payload(page_html, bio_text):
    """Find the edit profile form containing a textarea and populate all existing fields."""
    forms = re.findall(r'<form\b[^>]*>(.*?)</form>', page_html, re.IGNORECASE | re.DOTALL)
    target_form = None
    for f in forms:
        if re.search(r'<textarea\b', f, re.IGNORECASE):
            target_form = f
            break

    if not target_form:
        return None, None, None

    payload = {}

    # Preserve existing inputs (hidden, text, submit)
    for tag in re.findall(r'<input\b[^>]*>', target_form, re.IGNORECASE):
        name_m = re.search(r'name=["\']([^"\']+)["\']', tag, re.IGNORECASE)
        if not name_m:
            continue
        name = name_m.group(1)
        val_m = re.search(r'value=["\']([^"\']*)["\']', tag, re.IGNORECASE)
        val = html.unescape(val_m.group(1)) if val_m else ""
        type_m = re.search(r'type=["\']([^"\']+)["\']', tag, re.IGNORECASE)
        input_type = type_m.group(1).lower() if type_m else "text"

        if input_type in ("checkbox", "radio"):
            if re.search(r'\bchecked\b', tag, re.IGNORECASE):
                payload[name] = val
        elif input_type == "submit":
            if name not in payload:
                payload[name] = val or "Submit"
        else:
            payload[name] = val

    # Find the textarea for the About Me / biography field
    textarea_name = None
    for m in re.finditer(r'<textarea\b([^>]*)>(.*?)</textarea>', target_form, re.IGNORECASE | re.DOTALL):
        attrs = m.group(1)
        name_m = re.search(r'name=["\']([^"\']+)["\']', attrs, re.IGNORECASE)
        if not name_m:
            continue
        name = name_m.group(1)
        existing_text = html.unescape(m.group(2))
        if any(k in name.lower() for k in ("about", "bio", "profile")):
            textarea_name = name
            payload[name] = bio_text
        else:
            payload[name] = existing_text

    # Fallback: use the first textarea if none matched the keywords
    if not textarea_name:
        m = re.search(r'<textarea\b[^>]*name=["\']([^"\']+)["\']', target_form, re.IGNORECASE)
        if m:
            textarea_name = m.group(1)
            payload[textarea_name] = bio_text

    return payload, textarea_name, target_form

def update_mal_bio(bio_text):
    if not MAL_SESSION_COOKIE:
        print("ERROR: Missing MAL_SESSION_COOKIE environment variable.")
        sys.exit(1)

    session = requests.Session()
    session.headers.update(HEADERS)

    if "=" in MAL_SESSION_COOKIE:
        session.headers["Cookie"] = MAL_SESSION_COOKIE
    else:
        session.cookies.set("MALHLOGSESSID", MAL_SESSION_COOKIE, domain=".myanimelist.net")

    edit_url = "https://myanimelist.net/editprofile.php"
    r = session.get(edit_url, timeout=20)
    if r.status_code != 200 or "login.php" in r.url:
        print(f"ERROR: Failed to authenticate with MAL (status={r.status_code}, url={r.url}).")
        sys.exit(1)

    csrf_token = MAL_CSRF_TOKEN or extract_csrf_token(r.text)
    if not csrf_token:
        title_match = re.search(r"<title>(.*?)</title>", r.text, re.IGNORECASE | re.DOTALL)
        page_title = title_match.group(1).strip() if title_match else "Unknown"
        print(f"ERROR: Could not find csrf_token on editprofile.php (page title: {page_title!r}, url: {r.url}).")
        sys.exit(1)

    payload, textarea_name, _ = parse_form_payload(r.text, bio_text)
    if not payload or not textarea_name:
        print("ERROR: Could not find the About Me textarea form on editprofile.php.")
        sys.exit(1)

    payload["csrf_token"] = csrf_token
    print(f"Submitting to {edit_url} | textarea={textarea_name!r} | fields={list(payload.keys())}")

    post_resp = session.post(edit_url, data=payload, timeout=20)
    if post_resp.status_code != 200:
        print(f"ERROR: Failed to update MAL biography. Status code: {post_resp.status_code}")
        sys.exit(1)

    # Verify by checking the returned page for our bio marker
    if "Watching This Season" in post_resp.text:
        print("SUCCESS: MAL biography updated and verified on editprofile.php.")
    else:
        print("WARNING: POST returned 200, checking profile response...")
        verify = session.get(f"https://myanimelist.net/profile/{MAL_USERNAME}", timeout=20)
        if "Watching This Season" in verify.text:
            print("SUCCESS: MAL biography updated and verified on public profile.")
        else:
            print("ERROR: Submitted form returned 200, but biography text did not appear on profile.")
            sys.exit(1)

if __name__ == "__main__":
    new_bio = generate_bio()
    print("--- Generated Bio ---\n" + new_bio)
    update_mal_bio(new_bio)
