
from flask import Flask, request, jsonify, redirect, render_template
import sqlite3
import random
import string
from urllib.parse import urlparse

app = Flask(__name__)


# Step 1: Initialize database
def init_db():
    conn = sqlite3.connect("urls.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_url TEXT NOT NULL,
            short_code TEXT NOT NULL UNIQUE
        )
    """)

    conn.commit()
    conn.close()


# Short code generation code
def generate_short_code(length=6):
    characters = string.ascii_letters + string.digits
    return ''.join(random.choices(characters, k=length))


# Save URL code
def save_url(original_url):
    conn = sqlite3.connect("urls.db")

    try:
        cursor = conn.cursor()

        while True:
            short_code = generate_short_code()

            cursor.execute(
                "SELECT id FROM urls WHERE short_code = ?",
                (short_code,)
            )

            if cursor.fetchone() is None:
                break

        cursor.execute(
            "INSERT INTO urls (original_url, short_code) VALUES (?, ?)",
            (original_url, short_code)
        )

        conn.commit()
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
        return jsonify({"error": "URL must start with http:// or https://"}), 400

    if not parsed_url.hostname:
        return jsonify({"error": "Invalid URL"}), 400

    short_code = save_url(original_url)

    return jsonify({
        "original_url": original_url,
        "short_url": request.host_url + short_code
    })


# Redirect URL route
@app.route("/<short_code>")
def redirect_url(short_code):
    conn = sqlite3.connect("urls.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT original_url FROM urls WHERE short_code = ?",
        (short_code,)
    )

    result = cursor.fetchone()
    conn.close()

    if result:
        return redirect(result[0])

    return "Short URL not found!", 404
# Stats route
@app.route("/stats")
def stats():
    conn = sqlite3.connect("urls.db")
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM urls")
    total_urls = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "total_urls": total_urls
    })


# Home page route
@app.route("/")
def home():
    return render_template("index.html")


# Initialize the database
init_db()

if __name__ == "__main__":
    app.run(debug=True)
