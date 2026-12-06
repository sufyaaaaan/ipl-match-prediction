import json
from pathlib import Path

from flask import Flask, jsonify

app = Flask(__name__)
INFO = json.loads((Path(__file__).parent / "student_info.json").read_text(encoding="utf-8"))
VERSION = "v2"


@app.route("/")
def home():
    return jsonify({"status": "success", "message": "Hello from inside a Docker Container!"})


@app.route("/info")
def info():
    """Lab 11 Task A: research metadata endpoint."""
    return jsonify({**INFO, "image_version": VERSION})


if __name__ == "__main__":
    # host=0.0.0.0 is MANDATORY so the container accepts external traffic
    app.run(host="0.0.0.0", port=5000)
