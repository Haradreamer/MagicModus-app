import json
import os
import re
import urllib.request
from datetime import datetime

REPO = os.environ.get("GITHUB_REPOSITORY", "Haradreamer/MagicModus-app")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "MagicModusSync"}
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"


def api_get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_bullets(body):
    out = []
    for line in (body or "").splitlines():
        s = line.strip()
        if s.startswith(("- ", "• ", "* ")):
            clean = re.sub(r"\*\*(.+?)\*\*", r"\1", s[2:].strip())
            if clean:
                out.append(clean)
        if len(out) >= 4:
            break
    return out


def main():
    releases = api_get(f"https://api.github.com/repos/{REPO}/releases?per_page=10")
    valid = [r for r in releases if not r.get("draft") and not r.get("prerelease")]
    if not valid:
        raise SystemExit("No published releases found")

    latest = valid[0]
    apk_asset = next(
        (a for a in latest.get("assets", []) if a["name"].endswith(".apk") and a["name"] != "MagicModus-latest.apk"),
        None,
    )
    if not apk_asset:
        raise SystemExit("No APK asset found in latest release")

    tag = latest["tag_name"]
    version = tag.lstrip("v")
    pub = latest.get("published_at", "")
    date_ru = datetime.fromisoformat(pub.replace("Z", "+00:00")).strftime("%d.%m.%Y") if pub else ""

    rel_cards = []
    for r in valid[:5]:
        ra = next(
            (a for a in r.get("assets", []) if a["name"].endswith(".apk") and a["name"] != "MagicModus-latest.apk"),
            None,
        )
        rpub = r.get("published_at", "")
        rdate = datetime.fromisoformat(rpub.replace("Z", "+00:00")).strftime("%d.%m.%Y") if rpub else ""
        rel_cards.append({
            "tag": r["tag_name"],
            "name": r.get("name") or r["tag_name"],
            "date_ru": rdate,
            "html_url": r["html_url"],
            "apk_name": ra["name"] if ra else "",
            "apk_url": ra["browser_download_url"] if ra else r["html_url"],
            "bullets": parse_bullets(r.get("body", "")),
        })

    payload = {
        "tag": tag,
        "version": version,
        "name": latest.get("name") or f"MagicModus {tag}",
        "published_at": pub,
        "date_ru": date_ru,
        "apk_name": apk_asset["name"],
        "apk_url": apk_asset["browser_download_url"],
        "latest_url": f"https://github.com/{REPO}/releases/latest/download/MagicModus-latest.apk",
        "html_url": latest["html_url"],
        "releases": rel_cards,
    }

    with open("docs/latest.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    dl_html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta http-equiv="refresh" content="0; url={apk_asset['browser_download_url']}" />
  <title>Скачивание MagicModus {tag}…</title>
  <link rel="icon" href="favicon.svg" type="image/svg+xml" />
  <style>
    body {{
      margin: 0; min-height: 100vh; display: grid; place-items: center;
      background: #090b10; color: #f2f5fa; padding: 24px; text-align: center;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    .box {{
      max-width: 520px; padding: 32px 28px; border-radius: 24px;
      background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.12);
    }}
    a.btn {{
      display: inline-block; margin-top: 18px; padding: 14px 28px; border-radius: 999px;
      background: linear-gradient(135deg, #3478f6, #5ac8fa);
      color: #fff; font-weight: 700; text-decoration: none;
    }}
    p.sub {{ color: #9aa7be; font-size: 0.95rem; }}
    a.back {{ color: #6ea8ff; text-decoration: none; display: inline-block; margin-top: 16px; }}
  </style>
  <script>window.location.replace("{apk_asset['browser_download_url']}");</script>
</head>
<body>
  <div class="box">
    <h1>MagicModus {tag}</h1>
    <p class="sub">Загрузка <strong>{apk_asset['name']}</strong> начнётся автоматически…</p>
    <a class="btn" href="{apk_asset['browser_download_url']}">Скачать {apk_asset['name']}</a><br />
    <a class="back" href="./">← Вернуться на сайт MagicModus</a>
  </div>
</body>
</html>
"""
    with open("docs/download.html", "w", encoding="utf-8") as f:
        f.write(dl_html)

    with open("docs/index.html", "r", encoding="utf-8") as f:
        idx = f.read()
    idx = re.sub(
        r'https://github\.com/Haradreamer/MagicModus-app/releases/download/[^"\']+\.apk',
        apk_asset["browser_download_url"],
        idx,
    )
    idx = re.sub(r'(<span class="ver-badge" id="heroVersion">)[^<]+(</span>)', rf"\g<1>{tag}\2", idx)
    with open("docs/index.html", "w", encoding="utf-8") as f:
        f.write(idx)

    today = datetime.utcnow().strftime("%Y-%m-%d")
    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://magicmodus.vercel.app/</loc>
    <lastmod>{today}</lastmod>
  </url>
  <url>
    <loc>https://magicmodus.vercel.app/download.html</loc>
    <lastmod>{today}</lastmod>
  </url>
</urlset>
"""
    with open("docs/sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap)


if __name__ == "__main__":
    main()
