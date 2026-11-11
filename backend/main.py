import sys
import os
sys.path.append(os.path.dirname(__file__))

from flask import Flask, jsonify
from app.routes import main, client_ip
from dotenv import load_dotenv
from flask_cors import CORS
from flask_limiter import Limiter

# Load environment variables from .env file
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # form posts here are tiny

# Rate limiting (max 5 requests per minute, 20 per day per IP). Storage is
# per-instance memory, so serverless instances do not share counts.
limiter = Limiter(
    client_ip,
    app=app,
    default_limits=["20 per day", "5 per minute"],
    storage_uri="memory://"
)


@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify({"error": f"Rate limit exceeded: {e.description}"}), 429


# Only allow explicitly configured origins (comma-separated). With none set,
# CORS stays off: the frontend calls the API same-origin through the rewrite.
allowed_origins = [o.strip() for o in os.getenv("ALLOWED_ORIGIN", "").split(",") if o.strip()]
if allowed_origins:
    CORS(app, resources={r"/api/*": {"origins": allowed_origins}}, methods=["POST"])


@app.after_request
def set_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


# Register blueprint
app.register_blueprint(main, url_prefix='/api')

if __name__ == "__main__":
    # The Werkzeug debugger allows remote code execution, so it is opt-in.
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
