import re
from flask import Blueprint, request, jsonify
from zoneinfo import ZoneInfo
from datetime import datetime
from app.email_sender import email_sender

main = Blueprint("main", __name__)

# Strict single-address pattern: no whitespace, control characters, commas or
# angle brackets, so it cannot be used for header injection or multi-recipient sends.
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")
MAX_EMAIL_LENGTH = 254


def client_ip():
    # Vercel appends the real client address to X-Forwarded-For; take the last hop
    # rather than the first, which a client can set to anything.
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.remote_addr or "unknown"


@main.route("/logs", methods=['POST'])
def track_log():
    user_email = (request.form.get("user_email") or "").strip()
    if len(user_email) > MAX_EMAIL_LENGTH or not EMAIL_RE.fullmatch(user_email):
        return jsonify(error="Please enter a valid email address."), 400

    if request.form.get("check_box") == "1":
        user_ip = client_ip()
    else:
        user_ip = "Not Authorized"

    timestamp = datetime.now(ZoneInfo("America/New_York")).strftime("%Y/%m/%d %H:%M:%S")

    email_sender(user_email, user_ip, timestamp)
    return jsonify(message="Thanks! You will receive an email from me. Please check your inbox!")
