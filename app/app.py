import os
from flask import Flask, jsonify, render_template, request

from ai_service import generate, validate, ProviderError

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 256_000
THEMES = ["Minimal Professional", "Corporate Blue", "Modern Editorial", "Swiss Modern"]


@app.get("/")
def dashboard():
    return render_template("index.html", themes=THEMES, ai=bool(os.getenv("OPENAI_API_KEY")))


@app.post("/api/generate")
def create():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send a JSON object."), 400
    for field, limit in [("topic", 100), ("audience", 100), ("instructions", 1500)]:
        value = data.get(field, "")
        if not isinstance(value, str) or len(value) > limit or (field != "instructions" and not value.strip()):
            return jsonify(error=f"Check the {field} field (maximum {limit} characters)."), 400
    if (data.get("theme") not in THEMES or data.get("tone") not in ["Professional", "Conversational", "Academic"]
            or data.get("mode") not in ["demo", "ai"] or type(data.get("count")) is not int
            or not 1 <= data["count"] <= 10):
        return jsonify(error="Choose valid generation settings and 1–10 slides."), 400
    try:
        slides = generate(data)
    except ProviderError as error:
        return jsonify(error=str(error)), 502
    return jsonify(title=data["topic"].strip(), theme=data["theme"], slides=slides, mode=data["mode"])


@app.post("/api/render")
def render():
    deck = request.get_json(silent=True)
    try:
        if not isinstance(deck, dict) or deck.get("theme") not in THEMES:
            raise ValueError()
        if not isinstance(deck.get("title"), str) or not 1 <= len(deck["title"].strip()) <= 100:
            raise ValueError()
        count = len(deck["slides"])
        if not 1 <= count <= 10:
            raise ValueError()
        validate(deck["slides"], count)
        index = int(request.args.get("index", 0))
    except (ValueError, TypeError, KeyError):
        return jsonify(error="Invalid presentation. Check the slide fields and length limits."), 400
    return render_template("player.html", deck=deck, index=index,
                           classes=dict(zip(THEMES, ["minimal", "blue", "editorial", "swiss"])))


if __name__ == "__main__":
    app.run(port=5050)
