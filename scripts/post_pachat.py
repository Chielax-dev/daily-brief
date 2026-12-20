#!/usr/bin/env python3
"""Post today's key points to the Pachat group after the site updates.

Runs as the last step of .github/workflows/daily-brief.yml when the repository
secret PACHAT_TOKEN is set. Reads data/<New York date>.json and posts the
headline and the five key points (top.zh) with a link to the site. The opKey
is per issue build (date plus the time the issue was generated), so a retry of the
same build never posts twice, while tonight's issue still posts after a manual run.
The token is read from the environment and is never printed.
"""
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUP_URL = "https://pachat.ai/api/v1/groups/1VQLf-1g4pf8Nj6c/messages"
SITE = "https://chielax-dev.github.io/daily-brief/"


def message(d):
    day = dt.date.fromisoformat(d["date"])
    head = d.get("headline")
    head = head.get("zh", "") if isinstance(head, dict) else (head or "")
    top = d.get("top")
    top = top.get("zh", []) if isinstance(top, dict) else (top or [])
    lines = [f"📰 每日早报 · {day.month} 月 {day.day} 日", head, ""]
    for n, pair in enumerate(top, 1):
        title, text = (pair + ["", ""])[:2] if isinstance(pair, list) else ("", str(pair))
        lines.append(f"{n}. {title}：{text}" if title else f"{n}. {text}")
    lines += ["", f"全文和中英双语版：{SITE}"]
    return "\n".join(lines)


def main():
    token = os.environ.get("PACHAT_TOKEN", "").strip()
    if not token:
        print("PACHAT_TOKEN is not set; nothing posted.")
        return 0
    date = dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    path = os.path.join(ROOT, "data", f"{date}.json")
    if not os.path.exists(path):
        print(f"No issue for {date}; nothing posted.")
        return 0
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    stamp = "".join(ch for ch in str((d.get("auto") or {}).get("generated_at", "")) if ch.isdigit())[:14]
    body = {"text": message(d), "tldr": "今天每日早报的 5 条要点",
            "opKey": f"daily-brief-{date}-{stamp}", "ignoreNew": True}
    req = urllib.request.Request(
        GROUP_URL, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "daily-brief"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"Posted the {date} key points to Pachat (HTTP {r.status}).")
    except urllib.error.HTTPError as err:
        print(f"Pachat answered HTTP {err.code}: {err.read(500).decode('utf-8', 'replace')}")
        return 1
    except urllib.error.URLError as err:
        print(f"Could not reach Pachat: {err.reason}")
        return 1
    return 0


if __name__ == "__main__":
    if "--preview" in sys.argv:
        p = sys.argv[sys.argv.index("--preview") + 1]
        print(message(json.load(open(p, encoding="utf-8"))))
    else:
        sys.exit(main())
