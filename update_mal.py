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

    csrf_token = MAL_CSRF_TOKEN
    if not csrf_token:
        match = re.search(r'name="csrf_token"\s+value="([^"]+)"', r.text)
        if not match:
            print("ERROR: Could not find csrf_token on editprofile.php.")
            sys.exit(1)
        csrf_token = match.group(1)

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
