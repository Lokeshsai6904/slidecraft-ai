"""Content providers return plain slide data. The browser owns the layout."""
import json
import os
from urllib.request import Request, urlopen


class ProviderError(Exception):
    pass


EXAMPLES = [
    ("Designing a campus garden", "A shared growing space for students.", ["Learn by planting", "Make room for pollinators"]),
    ("Choose the site", "Observe the space before preparing a bed.", ["Map sunlight", "Check access to water"]),
    ("Meet the gardeners", "Ask future volunteers how they want to contribute.", ["Collect interests", "Agree on a schedule"]),
    ("Prepare the soil", "Start with a small trial plot.", ["Test drainage", "Add compost"]),
    ("Choose plants", "Match the planting plan to the season.", ["Include native flowers", "Label each variety"]),
    ("Organize supplies", "Keep shared tools easy to find.", ["Create an inventory", "Set up storage"]),
    ("Plan watering", "Give each shift a clear responsibility.", ["Check soil moisture", "Record rainfall"]),
    ("Track growth", "Use a weekly observation log.", ["Photograph changes", "Record flowering dates"]),
    ("Share the harvest", "Invite the campus community to participate.", ["Host a garden walk", "Exchange seeds"]),
    ("Review the season", "Use observations to plan the next planting.", ["Discuss results", "Choose one improvement"]),
]


def validate(slides, count):
    if not isinstance(slides, list) or len(slides) != count:
        raise ValueError("slide count")
    for slide in slides:
        if not isinstance(slide, dict) or slide.get("layout") not in ("title", "list", "statement"):
            raise ValueError("layout")
        slide.setdefault("notes", "")
        for key, limit in [("title", 100), ("content", 240), ("notes", 1000)]:
            if not isinstance(slide.get(key), str) or len(slide[key]) > limit:
                raise ValueError(key)
        bullets = slide.get("bullets")
        if (not slide["title"].strip() or not isinstance(bullets, list) or len(bullets) > 4
                or any(not isinstance(item, str) or len(item) > 90 for item in bullets)):
            raise ValueError("slide text")
    return slides


def generate(brief):
    if brief["mode"] == "demo":
        return [dict(title=t, content=c, bullets=b, notes="Discuss this example with the audience.",
                     layout="title" if i == 0 else "list")
                for i, (t, c, b) in enumerate(EXAMPLES[:brief["count"]])]
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise ProviderError("Configure an API key or select Demo.")
    prompt = ("Return JSON with a slides array of exactly the requested count. Each slide has title "
              "(1–100 characters), content (up to 240), bullets (0–4 strings up to 90 each), "
              "notes (up to 1000), layout (title, list or statement). Use plain text.")
    body = dict(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), response_format={"type": "json_object"},
                messages=[{"role": "system", "content": prompt}, {"role": "user", "content": json.dumps(brief)}])
    request = Request("https://api.openai.com/v1/chat/completions", data=json.dumps(body).encode(),
                      headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=50) as response:
            message = json.load(response)["choices"][0]["message"]["content"]
        return validate(json.loads(message)["slides"], brief["count"])
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        raise ProviderError("Generation failed. Check provider settings, retry, or choose Demo.") from error
