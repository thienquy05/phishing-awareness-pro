import sys
import os
sys.path.append(os.path.dirname(__file__))

from flask import Flask
from app.routes import main
from dotenv import load_dotenv
from flask_cors import CORS

# Load environment variables from .env file
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # form posts here are tiny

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
