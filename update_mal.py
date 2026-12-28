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

NSFW_GENRES = {"hentai", "erotica"}
NSFW_RATINGS = {"rx", "r+"}
SECTION_DIVIDER = "────────────────────────────────────────"
VERIFY_MARKER = "Currently Watching"

def is_nsfw(item):
    """Return True if a MAL load.json entry has an NSFW genre or rating."""
    genres = item.get("genres") or []
    for g in genres:
        name = g.get("name", "") if isinstance(g, dict) else str(g)
        if name.strip().lower() in NSFW_GENRES:
            return True
    rating = str(item.get("anime_mpaa_rating_string") or "").strip().lower()
    if rating in NSFW_RATINGS:
        return True
    return False

def fetch_mal_list(media_type, status_id, limit=10):
    """
    Fetch anime/manga list directly from MyAnimeList's public load.json endpoint.
    status_id:
      Anime: 1 = Watching, 2 = Completed
      Manga: 1 = Reading,  2 = Completed
    order=5 sorts by Last Updated (descending).
    Filters out NSFW entries (Hentai, Erotica, Rx, R+) before slicing to `limit`.
    """
    url = f"https://myanimelist.net/{media_type}/{MAL_USERNAME}/load.json"
    params = {"status": status_id, "order": 5, "offset": 0}
    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        items = resp.json()
        if not isinstance(items, list):
            return []
        safe_items = [item for item in items if not is_nsfw(item)]
        skipped = len(items) - len(safe_items)
        if skipped:
            print(f"Filtered {skipped} NSFW item(s) from {media_type} (status={status_id}).")
        return safe_items[:limit]
    except Exception as e:
        print(f"Error fetching {media_type} (status={status_id}): {e}")
        return []

FAVOURITE_CHARACTERS_MALE = [
    ("Guts", "https://myanimelist.net/character/422/Guts", "https://cdn.myanimelist.net/r/70x100/images/characters/13/284125.jpg"),
    ("Lelouch Lamperouge", "https://myanimelist.net/character/417/Lelouch_Lamperouge", "https://cdn.myanimelist.net/r/70x100/images/characters/8/406163.jpg"),
    ("Sung Jinwoo", "https://myanimelist.net/character/174185/Jin-woo_Sung", "https://cdn.myanimelist.net/r/70x100/images/characters/2/540692.jpg"),
    ("Rintarou Okabe", "https://myanimelist.net/character/35252/Rintarou_Okabe", "https://cdn.myanimelist.net/r/70x100/images/characters/6/122643.jpg"),
    ("Spike Spiegel", "https://myanimelist.net/character/1/Spike_Spiegel", "https://cdn.myanimelist.net/r/70x100/images/characters/11/516853.jpg"),
    ("Kim Dokja", "https://myanimelist.net/character/190996/Dok-ja_Kim", "https://cdn.myanimelist.net/r/70x100/images/characters/14/553114.jpg"),
    ("Eren Yeager", "https://myanimelist.net/character/40882/Eren_Yeager", "https://cdn.myanimelist.net/r/70x100/images/characters/10/216895.jpg"),
    ("Doyeon Choi", "https://myanimelist.net/character/292724/Doyeon_Choi", "https://cdn.myanimelist.net/r/70x100/images/characters/16/626349.jpg"),
    ("Koyomi Araragi", "https://myanimelist.net/character/22036/Koyomi_Araragi", "https://cdn.myanimelist.net/r/70x100/images/characters/16/559456.jpg"),
    ("Shinei Nouzen", "https://myanimelist.net/character/150823/Shinei_Nouzen", "https://cdn.myanimelist.net/r/70x100/images/characters/16/510122.jpg"),
]

def to_thumbnail_url(img_url, size="70x100"):
    """Rewrite a MAL CDN image URL to the requested /r/<WxH>/ thumbnail size."""
    base = img_url.split("?")[0]
    if re.search(r"/r/\d+x\d+/", base):
        return re.sub(r"/r/\d+x\d+/", f"/r/{size}/", base)
    return base.replace("https://cdn.myanimelist.net/", f"https://cdn.myanimelist.net/r/{size}/", 1)

def build_bbcode_grid(items, media_type):
    """Convert MAL load.json items into clickable BBCode cover links (~70x100px)."""
    blocks = []
    for item in items:
        rel_url = item.get("anime_url") if media_type == "animelist" else item.get("manga_url")
        img_url = item.get("anime_image_path") if media_type == "animelist" else item.get("manga_image_path")
        if rel_url and img_url:
            page_url = f"https://myanimelist.net{rel_url}" if rel_url.startswith("/") else rel_url
            thumb_url = to_thumbnail_url(img_url, "70x100")
            blocks.append(f"[url={page_url}][img]{thumb_url}[/img][/url]")
    return " ".join(blocks)

def build_character_grid(characters):
    """Convert (name, url, img_url) tuples into clickable BBCode portrait links (~70x100px)."""
    return " ".join(f"[url={url}][img]{img_url}[/img][/url]" for _, url, img_url in characters)

def generate_bio():
    watching = fetch_mal_list("animelist", 1, limit=10)
    completed_anime = fetch_mal_list("animelist", 2, limit=10)
    reading = fetch_mal_list("mangalist", 1, limit=10)
    completed_manga = fetch_mal_list("mangalist", 2, limit=10)

    if not any([watching, completed_anime, reading, completed_manga]):
        print("All list fetches returned empty. Aborting update so bio is not wiped.")
        sys.exit(1)

    bio = f"""um, i just watch anime and read manga

[b]Currently Watching ({len(watching)})[/b]
{SECTION_DIVIDER}
{build_bbcode_grid(watching, "animelist") if watching else "Nothing right now."}

[b]Currently Reading ({len(reading)})[/b]
{SECTION_DIVIDER}
{build_bbcode_grid(reading, "mangalist") if reading else "Nothing right now."}

[b]Last Completed Anime ({len(completed_anime)})[/b]
{SECTION_DIVIDER}
{build_bbcode_grid(completed_anime, "animelist") if completed_anime else "None yet."}

[b]Last Completed Manga ({len(completed_manga)})[/b]
{SECTION_DIVIDER}
{build_bbcode_grid(completed_manga, "mangalist") if completed_manga else "None yet."}

[b]Favourite Characters: Extended (Male) ({len(FAVOURITE_CHARACTERS_MALE)})[/b]
{SECTION_DIVIDER}
{build_character_grid(FAVOURITE_CHARACTERS_MALE)}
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
    """Find the edit profile form containing profile_aboutme and preserve all existing fields."""
    forms = re.findall(r'<form\b[^>]*>(.*?)</form>', page_html, re.IGNORECASE | re.DOTALL)
    target_form = None
    for f in forms:
        if "profile_aboutme" in f:
            target_form = f
            break

    if not target_form:
        return None

    payload = {}

    # Preserve existing <input> fields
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
                payload[name] = val or "1"
        elif input_type == "submit":
            if name not in payload:
                payload[name] = val or "Submit"
        else:
            payload[name] = val

    # Preserve existing <select> dropdowns
    for sel_m in re.finditer(r'<select\b([^>]*)>(.*?)</select>', target_form, re.IGNORECASE | re.DOTALL):
        attrs, options_html = sel_m.group(1), sel_m.group(2)
        name_m = re.search(r'name=["\']([^"\']+)["\']', attrs, re.IGNORECASE)
        if not name_m:
            continue
        name = name_m.group(1)
        selected_m = re.search(r'<option\b[^>]*\bselected\b[^>]*value=["\']([^"\']*)["\']', options_html, re.IGNORECASE)
        if not selected_m:
            selected_m = re.search(r'<option\b[^>]*value=["\']([^"\']*)["\'][^>]*\bselected\b', options_html, re.IGNORECASE)
        if selected_m:
            payload[name] = html.unescape(selected_m.group(1))

    # Preserve existing <textarea> fields, ONLY replacing profile_aboutme
    for m in re.finditer(r'<textarea\b([^>]*)>(.*?)</textarea>', target_form, re.IGNORECASE | re.DOTALL):
        attrs = m.group(1)
        name_m = re.search(r'name=["\']([^"\']+)["\']', attrs, re.IGNORECASE)
        if not name_m:
            continue
        name = name_m.group(1)
        existing_text = html.unescape(m.group(2))
        if name == "profile_aboutme":
            payload[name] = bio_text
        else:
            payload[name] = existing_text

    # Preserve existing form value for about_me_published instead of forcing it.
    # (Forcing "1" can keep MAL's Modern About Me design active, which hides classic profile_aboutme.)
    return payload, target_form

def describe_about_me_fields(target_form):
    """Return a readable summary of any about/publish/theme inputs in the form for debugging."""
    details = []
    for tag in re.findall(r'<input\b[^>]*>', target_form, re.IGNORECASE):
        name_m = re.search(r'name=["\']([^"\']+)["\']', tag, re.IGNORECASE)
        if not name_m:
            continue
        name = name_m.group(1)
        if not any(k in name.lower() for k in ("about", "publish", "theme", "classic", "design")):
            continue
        type_m = re.search(r'type=["\']([^"\']+)["\']', tag, re.IGNORECASE)
        val_m = re.search(r'value=["\']([^"\']*)["\']', tag, re.IGNORECASE)
        checked = bool(re.search(r'\bchecked\b', tag, re.IGNORECASE))
        details.append(
            f"{name} (type={type_m.group(1) if type_m else 'text'}, "
            f"value={val_m.group(1) if val_m else ''!r}, checked={checked})"
        )
    return details

def check_modern_about_me(profile_html):
    """Return the active Modern About Me theme id if rendered, otherwise None."""
    m = re.search(
        r'id=["\']modern-about-me["\'][^>]*data-ga-pageview-param=["\']([^"\']*)["\']',
        profile_html,
        re.IGNORECASE,
    )
    if m:
        return m.group(1)
    if re.search(r'id=["\']modern-about-me["\']', profile_html, re.IGNORECASE):
        return "unknown"
    return None

def update_mal_bio(bio_text):
    if not MAL_SESSION_COOKIE:
        print("ERROR: Missing MAL_SESSION_COOKIE environment variable.")
        sys.exit(1)

    print(f"Generated bio length: {len(bio_text)} characters.")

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

    parsed = parse_form_payload(r.text, bio_text)
    if not parsed:
        print("ERROR: Could not find profile_aboutme form on editprofile.php.")
        sys.exit(1)

    payload, target_form = parsed
    if "profile_aboutme" not in payload:
        print("ERROR: Parsed form did not contain profile_aboutme.")
        sys.exit(1)

    about_fields = describe_about_me_fields(target_form)
    if about_fields:
        print("Detected About Me form fields:")
        for field in about_fields:
            print(f"  - {field}")

    payload["csrf_token"] = csrf_token
    print(f"Submitting to {edit_url} | target='profile_aboutme' | fields={list(payload.keys())}")

    post_resp = session.post(edit_url, data=payload, timeout=20)
    if post_resp.status_code != 200:
        print(f"ERROR: Failed to update MAL biography. Status code: {post_resp.status_code}")
        sys.exit(1)

    # Print MAL's own feedback banner if present
    for cls in ("goodresult", "badresult"):
        msg = re.search(rf'class=["\'][^"\']*{cls}[^"\']*["\'][^>]*>(.*?)</div>', post_resp.text, re.IGNORECASE | re.DOTALL)
        if msg:
            clean_msg = re.sub(r"<[^>]+>", " ", msg.group(1)).strip()
            print(f"MAL {cls}: {clean_msg}")

    # Confirm whether the classic profile_aboutme textarea actually saved our text
    saved_check = session.get(edit_url, timeout=20)
    saved_match = re.search(
        r'<textarea\b[^>]*name=["\']profile_aboutme["\'][^>]*>(.*?)</textarea>',
        saved_check.text,
        re.IGNORECASE | re.DOTALL,
    )
    saved_classic = bool(saved_match and VERIFY_MARKER in html.unescape(saved_match.group(1)))
    print(f"Classic profile_aboutme saved on editprofile.php: {saved_classic}")

    verify = session.get(f"https://myanimelist.net/profile/{MAL_USERNAME}", timeout=20)
    if VERIFY_MARKER in verify.text:
        print("SUCCESS: MAL biography updated and verified on public profile.")
    else:
        modern_theme = check_modern_about_me(verify.text)
        if modern_theme:
            print(
                f"ERROR: Public profile is rendering MAL's Modern About Me design ({modern_theme}) "
                "instead of the classic BBCode profile_aboutme field. "
                "Switch your profile's About Me Design to 'Classic' in "
                "https://myanimelist.net/editprofile.php so classic BBCode renders publicly."
            )
        else:
            print("ERROR: Submitted form returned 200, but biography text did not appear on profile.")
        sys.exit(1)

if __name__ == "__main__":
    new_bio = generate_bio()
    print("--- Generated Bio ---\n" + new_bio)
    update_mal_bio(new_bio)
