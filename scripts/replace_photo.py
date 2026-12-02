#!/usr/bin/env python3
"""Replace a breed's quiz photo with the lead image of its English Wikipedia article.

Usage: python3 scripts/replace_photo.py <slug> [<slug> ...]

The slug is the breed's folder name under images/ (and its "slug" in
breeds.json). The article title is taken from the breed's English name, or
from an explicit "slug=Article title" argument. The new photo overwrites
images/<slug>/1.jpg; breeds.json is not touched because the path stays the same.
"""

import json
import os
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://en.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "dog-breed-quiz/1.0 (https://github.com/Yadin1120/funbis-calc)"}
WIDTH = 800


def get(url, binary=False):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
    return data if binary else json.loads(data.decode("utf-8"))


def lead_image(title):
    # "ja:秋田犬" reads the lead image of another language's article.
    api = API
    lang, colon, rest = title.partition(":")
    if colon and len(lang) in (2, 3) and lang.isalpha():
        api, title = "https://%s.wikipedia.org/w/api.php" % lang, rest
    query = urllib.parse.urlencode({
        "action": "query", "format": "json", "redirects": 1,
        "prop": "pageimages", "piprop": "thumbnail|name",
        "pithumbsize": WIDTH, "titles": title,
    })
    pages = get(api + "?" + query)["query"]["pages"]
    page = next(iter(pages.values()))
    thumb = page.get("thumbnail", {}).get("source")
    return thumb, page.get("pageimage")


def main(args):
    with open(os.path.join(ROOT, "breeds.json"), encoding="utf-8") as handle:
        breeds = {b["slug"]: b for b in json.load(handle)}
    failed = 0
    for arg in args:
        slug, _, title = arg.partition("=")
        if slug not in breeds:
            print("unknown slug: %s" % slug)
            failed += 1
            continue
        title = title or breeds[slug]["name_en"]
        try:
            url, name = lead_image(title)
            if not url:
                raise ValueError("no lead image on '%s'" % title)
            data = get(url, binary=True)
        except Exception as exc:  # report and move on to the next breed
            print("%s: failed -- %s" % (slug, exc))
            failed += 1
            continue
        path = os.path.join(ROOT, "images", slug, "1.jpg")
        with open(path, "wb") as handle:
            handle.write(data)
        print("%s: %s (%d KB)" % (slug, name, len(data) // 1024))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
