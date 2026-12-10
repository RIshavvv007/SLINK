
from flask import Flask, request, jsonify, redirect, render_template
import os
import psycopg
import random
import string
from urllib.parse import urlparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

DATABASE_URL = os.environ.get("DATABASE_URL")


# Database connection
def get_db_connection():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured")

    return psycopg.connect(DATABASE_URL)


# Initialize database
def init_db():
    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                id SERIAL PRIMARY KEY,
                original_url TEXT NOT NULL,
                short_code TEXT NOT NULL UNIQUE
            )
        """)

        conn.commit()
        cursor.close()

    finally:
        conn.close()


# Generate short code
def generate_short_code(length=6):
    characters = string.ascii_letters + string.digits
    return ''.join(random.choices(characters, k=length))


# Save URL
def save_url(original_url):
    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        while True:
            short_code = generate_short_code()

            cursor.execute(
                "SELECT id FROM urls WHERE short_code = %s",
                (short_code,)
            )

            if cursor.fetchone() is None:
                break

        cursor.execute(
            "INSERT INTO urls (original_url, short_code) VALUES (%s, %s)",
            (original_url, short_code)
        )

        conn.commit()
        cursor.close()

        return short_code

    finally:
        conn.close()


# Shorten URL route
@app.route("/shorten", methods=["POST"])
def shorten_url():
    data = request.get_json(silent=True) or {}
    original_url = data.get("url")

    if isinstance(original_url, str):
        original_url = original_url.strip()

    if not original_url:
        return jsonify({"error": "URL is required"}), 400

    if not isinstance(original_url, str):
        return jsonify({"error": "URL must be a text string"}), 400

    parsed_url = urlparse(original_url)

    if " " in original_url:
        return jsonify({"error": "URL cannot contain spaces"}), 400

    if parsed_url.scheme not in ["http", "https"]:
        return jsonify({
            "error": "URL must start with http:// or https://"
        }), 400

    if not parsed_url.hostname:
        return jsonify({"error": "Invalid URL"}), 400

    short_code = save_url(original_url)

    return jsonify({
        "original_url": original_url,
        "short_url": request.host_url + short_code
    })


# Redirect route
@app.route("/<short_code>")
def redirect_url(short_code):
    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT original_url FROM urls WHERE short_code = %s",
            (short_code,)
        )

        result = cursor.fetchone()
        cursor.close()

    finally:
        conn.close()

    if result:
        return redirect(result[0])

    return "Short URL not found!", 404


# Statistics route
@app.route("/stats")
def stats():
    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM urls")
        total_urls = cursor.fetchone()[0]

        cursor.close()

    finally:
        conn.close()

    return jsonify({
        "total_urls": total_urls
    })


# Home page route
@app.route("/")
def home():
    return render_template("index.html")


# Initialize database
init_db()


if __name__ == "__main__":
    app.run(debug=True)
