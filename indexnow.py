"""Tell Bing (and the other IndexNow search engines) which pages changed in a build.

Why (1 Jan 2027): ChatGPT became the site's biggest source of real visitors, and
ChatGPT's web search leans heavily on Bing's index. The update and event pages
change four times a day; a search engine that re-reads them every few days hands
out stale answers. IndexNow lets the site say "these addresses changed" the moment
a build goes live.

WHAT COUNTS AS CHANGED is the sitemap's own lastmod, compared with the sitemap the
build started from, plus any address that is new. lastmod is each page's honest
content date (see content_day() and the Search engines notes in CLAUDE.md), so a
page is only sent when its date really moved - roughly once a day for a game page,
and only when something happened for an updates or events page. Pinging every page
on every build would be the very thing IndexNow's guidelines ask sites not to do.

Two steps, because the build job has to work out the list BEFORE it commits (the
old sitemap is still at HEAD then) and send it AFTER the push (so the pages are
live when the search engine comes to look):

    python3 indexnow.py diff OLD.xml NEW.xml LIST.json
    python3 indexnow.py send LIST.json

It never fails the build: every error is printed and the exit code is 0. A missed
ping costs nothing - the search engine finds the page on its own, as it always did.
Standard library only, the same rule as the rest of the build.
"""
import json
import re
import sys
import urllib.request

sys.path.insert(0, "sitegen")
KEY = DOMAIN = None
with open("sitegen/settings.py", encoding="utf-8") as f:
    src = f.read()
m = re.search(r'^INDEXNOW_KEY\s*=\s*"([0-9a-f]+)"', src, re.M)
KEY = m.group(1) if m else None
m = re.search(r'^DOMAIN\s*=\s*"([^"]*)"', src, re.M)
DOMAIN = m.group(1) if m else None

ENDPOINT = "https://api.indexnow.org/indexnow"
MAX_URLS = 10000          # the protocol's own ceiling per request


def entries(xml):
    """{address: lastmod} from a sitemap's text."""
    out = {}
    for block in re.findall(r"<url>(.*?)</url>", xml or "", re.S):
        loc = re.search(r"<loc>\s*(.*?)\s*</loc>", block)
        mod = re.search(r"<lastmod>\s*(.*?)\s*</lastmod>", block)
        if loc:
            out[loc.group(1)] = mod.group(1) if mod else ""
    return out


def changed(old_xml, new_xml):
    old, new = entries(old_xml), entries(new_xml)
    return sorted(u for u, mod in new.items() if old.get(u) != mod)


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def cmd_diff(old_path, new_path, out_path):
    urls = changed(read(old_path), read(new_path))
    # Only our own domain: a preview build's sitemap must never be sent anywhere.
    urls = [u for u in urls if DOMAIN and u.startswith(DOMAIN + "/") or u == DOMAIN]
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(urls, f)
    print(f"IndexNow: {len(urls)} page(s) changed since the last build.")


def cmd_send(list_path):
    try:
        urls = json.loads(read(list_path) or "[]")
    except ValueError:
        urls = []
    if not (KEY and DOMAIN):
        print("IndexNow: no key or domain set, nothing sent.")
        return
    if not urls:
        print("IndexNow: nothing changed, nothing sent.")
        return
    host = DOMAIN.split("://", 1)[1]
    body = json.dumps({"host": host, "key": KEY,
                       "keyLocation": f"{DOMAIN}/{KEY}.txt",
                       "urlList": urls[:MAX_URLS]}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            # 200 and 202 are both success (202: accepted, key still being checked).
            print(f"IndexNow: sent {len(urls[:MAX_URLS])} page(s), answer {r.status}.")
    except Exception as e:                       # noqa: BLE001 - never fail the build
        code = getattr(e, "code", None)
        print(f"IndexNow: not sent ({code or e}). The pages will still be found normally.")


if __name__ == "__main__":
    try:
        if len(sys.argv) == 5 and sys.argv[1] == "diff":
            cmd_diff(*sys.argv[2:5])
        elif len(sys.argv) == 3 and sys.argv[1] == "send":
            cmd_send(sys.argv[2])
        else:
            print(__doc__.split("\n\n")[0])
    except Exception as e:                       # noqa: BLE001
        print(f"IndexNow: skipped ({e}).")
    sys.exit(0)
