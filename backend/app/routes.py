import re
import time
import threading
from collections import defaultdict, deque
from flask import Blueprint, request, jsonify
from zoneinfo import ZoneInfo
from datetime import datetime
from app.email_sender import email_sender

main = Blueprint("main", __name__)

# Strict single-address pattern: no whitespace, control characters, commas or
# angle brackets, so it cannot be used for header injection or multi-recipient sends.
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")
MAX_EMAIL_LENGTH = 254

# Best-effort rate limiting (per instance; serverless instances do not share memory).
RATE_LIMIT_MAX = 3
RATE_LIMIT_WINDOW = 3600
_hits = defaultdict(deque)
_hits_lock = threading.Lock()


def _client_ip():
    # Vercel appends the real client address to X-Forwarded-For; take the last hop
    # rather than the first, which a client can set to anything.
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.remote_addr or "unknown"


def _rate_limited(key):
    now = time.monotonic()
    with _hits_lock:
        q = _hits[key]
        while q and now - q[0] > RATE_LIMIT_WINDOW:
            q.popleft()
        if len(q) >= RATE_LIMIT_MAX:
            return True
        q.append(now)
        return False


@main.route("/logs", methods=['POST'])
def track_log():
    user_email = (request.form.get("user_email") or "").strip()
    if len(user_email) > MAX_EMAIL_LENGTH or not EMAIL_RE.fullmatch(user_email):
        return jsonify(error="Please enter a valid email address."), 400

    client_ip = _client_ip()
    if _rate_limited(client_ip) or _rate_limited(user_email.lower()):
        return jsonify(error="Too many requests. Please try again later."), 429

    if request.form.get("check_box") == "1":
        user_ip = client_ip
    else:
        user_ip = "Not Authorized"

    timestamp = datetime.now(ZoneInfo("America/New_York")).strftime("%Y/%m/%d %H:%M:%S")

    email_sender(user_email, user_ip, timestamp)
    return jsonify(message="Thanks! You will receive an email from me. Please check your inbox!")
