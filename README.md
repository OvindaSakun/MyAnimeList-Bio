# MyAnimeList-Bio

Auto-updates your MyAnimeList Classic About Me biography via GitHub Actions using live `load.json` lists, NSFW filtering, `70x100` thumbnails, and a custom 10-character strip.

[![daredevil_x's MyAnimeList Profile](preview.jpg)](https://myanimelist.net/profile/daredevil_x)

Live reference: [daredevil_x's MyAnimeList profile](https://myanimelist.net/profile/daredevil_x)

## Setup

1. Fork this repository.
2. In `update_mal.py`, change `MAL_USERNAME` to your MyAnimeList username (and optionally edit the intro line and `FAVOURITE_CHARACTERS_MALE` URLs).
3. On MyAnimeList (`https://myanimelist.net/editprofile.php`), set your **About Me Design** to **Classic** and save (Modern themes hide the classic BBCode bio).
4. While logged in to `editprofile.php` (tip: use an incognito window or a separate browser profile—see **Notes**), open DevTools (**F12** → **Network**), refresh, click the first `editprofile.php` request → **Headers** → **Request Headers**, and copy the full value after `cookie:`.
5. In your forked repo, go to **Settings → Secrets and variables → Actions** and add a new repository secret named `MAL_SESSION_COOKIE` with that cookie value.
6. Go to **Actions → Auto-Update MAL Bio → Run workflow** to trigger the first update (after that, it runs automatically every 6 hours).

## Notes

- **Keep your cookie separate from your main browser:** Log in to MyAnimeList once in a dedicated incognito window, separate browser profile, or a different browser you don't normally use, grab the `cookie:` header from `editprofile.php`, and close that window **without clicking Log Out**. That way you can log out and back in freely in your main browser without breaking the GitHub Action's `MAL_SESSION_COOKIE` (it will still eventually expire whenever MAL rotates the session or you change your password).
- Logging out of the session tied to `MAL_SESSION_COOKIE` or changing your password invalidates it, so update the repository secret if you do either.
- Make any character strip edits in `update_mal.py` rather than directly on MyAnimeList so the scheduled workflow does not overwrite them.
