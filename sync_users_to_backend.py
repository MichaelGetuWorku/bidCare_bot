"""One-time tool: copy users already saved in the bot's data/users.json to the backend.

Use it when people registered BEFORE the backend was connected (they exist only locally).
Run from the bot folder, with the backend running:

    python sync_users_to_backend.py

Needs BACKEND_URL and BOT_API_KEY (read from the environment or the .env file).
Safe to run more than once: users already in the backend are left unchanged.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

USERS_FILE = Path(os.environ.get("USERS_FILE", Path(__file__).parent / "data" / "users.json"))


def post(base: str, key: str, payload: dict):
    req = urllib.request.Request(
        base + "/customers/register", data=json.dumps(payload).encode(), method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read() or b"{}")
        except ValueError:
            body = {}
        return e.code, body


def main() -> int:
    base, key = os.environ.get("BACKEND_URL", "").rstrip("/"), os.environ.get("BOT_API_KEY", "")
    if not base or not key:
        print("Set BACKEND_URL and BOT_API_KEY in the bot's .env first.")
        return 1
    if not USERS_FILE.exists():
        print(f"No users file at {USERS_FILE}. Nothing to sync.")
        return 0
    data = json.loads(USERS_FILE.read_text(encoding="utf-8"))
    prefs = data.get("_prefs", {})
    counts = {"created": 0, "already there": 0, "failed": 0}
    for tid, user in data.items():
        if tid.startswith("_") or not isinstance(user, dict):
            continue
        payload = {"telegram_id": int(tid), "name": user.get("name", "Unknown"), "phone": user.get("phone", ""),
                   "username": user.get("username"), "language": prefs.get(tid, {}).get("lang", "en")}
        try:
            status, body = post(base, key, payload)
        except urllib.error.URLError as e:
            print(f"Cannot reach the backend at {base}: {e.reason}\nIs 'python manage.py runserver' running?")
            return 1
        if status == 201:
            counts["created"] += 1
            print(f"  created        {user.get('name')} ({tid})")
        elif status == 200:
            counts["already there"] += 1
            print(f"  already there  {user.get('name')} ({tid})")
        else:
            counts["failed"] += 1
            print(f"  FAILED {status} {body.get('code', '')}  {user.get('name')} ({tid})")
    print("\nDone:", ", ".join(f"{n} {k}" for k, n in counts.items()))
    return 0 if not counts["failed"] else 2


if __name__ == "__main__":
    sys.exit(main())
