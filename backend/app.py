import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
PROFILES_PATH = DATA_DIR / "profiles.json"

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "OPTIONS,GET,POST",
    "Content-Type": "application/json",
}

FILLERS = {
    "try", "test", "check", "score", "buy", "get", "give", "gift", "idea", "ideas",
    "something", "anything", "nothing", "stuff", "thing", "things", "idk", "dunno",
    "maybe", "pls", "please", "hi", "hello", "yo", "ok", "okay", "it", "this", "that",
}
VOWELS = set("aeiouy")

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")


def ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_profiles() -> dict:
    ensure_data_dir()
    if PROFILES_PATH.exists():
        try:
            return json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def save_profiles(profiles: dict) -> None:
    ensure_data_dir()
    PROFILES_PATH.write_text(json.dumps(profiles, indent=2, ensure_ascii=False), encoding="utf-8")


def slugify_id(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return cleaned or "guest"


def list_public_profiles(profiles: dict) -> list[dict]:
    """Return spoiler-free profile metadata (never expose raw likes/hates/owns)."""
    items = []
    for pid, p in profiles.items():
        items.append({
            "id": pid,
            "name": p.get("name", pid.title()),
            "circle": p.get("circle", "Friend Circle"),
            "likes_count": len(p.get("likes", [])) or (1 if p.get("likes_text") else 0),
            "hates_count": len(p.get("hates", [])) or (1 if p.get("hates_text") else 0),
            "owns_count": len(p.get("owns", [])) or (1 if p.get("owns_text") else 0),
        })
    return items


def build_profile_payload(body: dict) -> tuple[str, dict]:
    name = (body.get("name") or "").strip()
    if not name:
        raise ValueError("Name is required.")

    profile_id = slugify_id(body.get("id") or name)
    circle = (body.get("circle") or "Friend Circle").strip()

    likes = [str(x).strip() for x in (body.get("likes") or []) if str(x).strip()]
    hates = [str(x).strip() for x in (body.get("hates") or []) if str(x).strip()]
    owns = [str(x).strip() for x in (body.get("owns") or []) if str(x).strip()]

    likes_extra = (body.get("likes_text") or "").strip()
    hates_extra = (body.get("hates_text") or "").strip()
    owns_extra = (body.get("owns_text") or "").strip()

    def join_parts(items: list[str], extra: str) -> str:
        parts = list(items)
        if extra:
            parts.append(extra)
        return ", ".join(parts)

    profile = {
        "name": name,
        "circle": circle,
        "likes": likes,
        "hates": hates,
        "owns": owns,
        "likes_text": join_parts(likes, likes_extra),
        "hates_text": join_parts(hates, hates_extra),
        "owns_text": join_parts(owns, owns_extra),
    }
    return profile_id, profile


def looks_like_gibberish_or_filler(text: str) -> bool:
    cleaned = text.strip().lower()
    if len(cleaned) < 2:
        return True
    tokens = re.findall(r"[a-z0-9\-\+]+", cleaned)
    meaningful = [t for t in tokens if t not in FILLERS]
    if not meaningful:
        return True
    for tok in meaningful:
        alpha = re.sub(r"[^a-z]", "", tok)
        if len(alpha) >= 6 and not any(c in VOWELS for c in alpha):
            return True
        if re.search(r"[bcdfghjklmnpqrstvwxz]{5,}", alpha):
            return True
    return False


def call_groq_json(system_prompt: str, user_prompt: str) -> tuple[dict | None, str | None]:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return None, "GROQ_API_KEY environment variable is not set."

    payload = {
        "model": GROQ_MODEL,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    req = urllib.request.Request(
        GROQ_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "Giftrix/1.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            content = body["choices"][0]["message"]["content"]
            return json.loads(content), None
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="ignore")
        return None, f"Groq HTTP {e.code}: {detail[:200]}"
    except Exception as e:
        return None, f"Groq request failed: {e}"


def score_with_groq(profile: dict, gift_idea: str) -> tuple[dict | None, str | None]:
    system_prompt = (
        "You are Giftrix, a spoiler-free gift evaluator. "
        "Decide if the input is a real gift/item/experience, infer its implied traits, and score fit from 0 to 100. "
        "NEVER quote or leak exact words from hates_text or owns_text in reason or pivots. "
        "Return strictly valid JSON with keys: "
        "is_real_gift (bool), status ('scored'|'low_fit'|'needs_clarification'), confidence (0.0-1.0), "
        "giftrix_score (0-100 or null), verdict ('Strong Hit'|'Mixed Signal'|'Risky Pick'|'Hard Pass'|'Already Covered'|'Not a Recognized Gift'), "
        "reason (1-2 spoiler-free sentences), inferred_traits (list of up to 4 short strings), pivots (list of 2 concrete gift suggestions)."
    )

    user_prompt = json.dumps({
        "recipient_name": profile.get("name", "Guest"),
        "likes_text": profile.get("likes_text", ""),
        "hates_text": profile.get("hates_text", ""),
        "owns_text": profile.get("owns_text", ""),
        "gift_idea": gift_idea,
    })

    data, err = call_groq_json(system_prompt, user_prompt)
    if err or not isinstance(data, dict):
        return None, err or "Invalid JSON from Groq."

    is_real = bool(data.get("is_real_gift", True))
    score = data.get("giftrix_score")
    if not is_real or score is None:
        status = "needs_clarification"
        score = None
    else:
        score = int(max(0, min(100, float(score))))
        status = data.get("status") or ("scored" if score >= 45 else "low_fit")

    try:
        confidence = round(max(0.05, min(0.99, float(data.get("confidence", 0.8)))), 2)
    except (TypeError, ValueError):
        confidence = 0.75

    pivots = data.get("pivots") if isinstance(data.get("pivots"), list) else []
    traits = data.get("inferred_traits") if isinstance(data.get("inferred_traits"), list) else []

    return {
        "recipient": profile.get("name", "Guest"),
        "gift_idea": gift_idea,
        "status": status,
        "confidence": confidence,
        "giftrix_score": score,
        "verdict": str(data.get("verdict") or ("Not a Recognized Gift" if score is None else "Mixed Signal")),
        "reason": str(data.get("reason") or "Evaluated against recipient taste profile."),
        "inferred_traits": [str(t) for t in traits[:4]],
        "pivots": [str(p) for p in pivots[:2]],
        "engine": f"groq:{GROQ_MODEL}",
    }, None


def fallback_score(profile: dict, gift_idea: str, error_msg: str) -> dict:
    return {
        "recipient": profile.get("name", "Guest"),
        "gift_idea": gift_idea,
        "status": "needs_clarification",
        "confidence": 0.1,
        "giftrix_score": None,
        "verdict": "Groq Unavailable",
        "reason": error_msg,
        "inferred_traits": [],
        "pivots": ["Spoiler-free gift card to a favorite spot", "Curated snack or drink bundle"],
        "engine": "fallback",
    }


def _response(status_code: int, payload: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(payload),
    }


def lambda_handler(event, context):
    method = (event.get("httpMethod") or "POST").upper()
    path = (event.get("path") or "/score").rstrip("/") or "/"

    if method == "OPTIONS":
        return {"statusCode": 200, "headers": CORS_HEADERS, "body": ""}

    # GET /profiles -> spoiler-free list of circle members
    if path == "/profiles" and method == "GET":
        profiles = load_profiles()
        return _response(200, {"profiles": list_public_profiles(profiles)})

    # POST /profiles -> create or update a member's checked boxes
    if path == "/profiles" and method == "POST":
        try:
            body = json.loads(event.get("body") or "{}")
            profile_id, profile = build_profile_payload(body)
        except json.JSONDecodeError:
            return _response(400, {"error": "Invalid JSON body"})
        except ValueError as e:
            return _response(400, {"error": str(e)})

        profiles = load_profiles()
        profiles[profile_id] = profile
        save_profiles(profiles)

        return _response(200, {
            "saved": True,
            "profile": {
                "id": profile_id,
                "name": profile["name"],
                "circle": profile["circle"],
                "likes_count": len(profile["likes"]),
                "hates_count": len(profile["hates"]),
                "owns_count": len(profile["owns"]),
            },
        })

    # POST /score -> evaluate a gift idea
    if path == "/score" and method == "POST":
        profiles = load_profiles()
        try:
            body = json.loads(event.get("body") or "{}")
        except json.JSONDecodeError:
            return _response(400, {"error": "Invalid JSON body"})

        gift_idea = (body.get("gift_idea") or "").strip()
        inline_persona = body.get("persona")
        if isinstance(inline_persona, dict):
            profile = inline_persona
        else:
            recipient_id = (body.get("recipient_id") or "").strip().lower()
            profile = profiles.get(recipient_id)
            if not profile:
                return _response(404, {"error": f"Recipient '{recipient_id}' not found"})

        if looks_like_gibberish_or_filler(gift_idea):
            result = {
                "recipient": profile.get("name", "Guest"),
                "gift_idea": gift_idea,
                "status": "needs_clarification",
                "confidence": 0.05,
                "giftrix_score": None,
                "verdict": "Not a Gift Idea",
                "reason": "Enter a concrete item or experience rather than filler or random characters.",
                "inferred_traits": [],
                "pivots": ["Spoiler-free gift card to a favorite spot", "Curated winter snack box"],
                "engine": "pre-filter",
            }
        else:
            result, err = score_with_groq(profile, gift_idea)
            if result is None:
                result = fallback_score(profile, gift_idea, err or "Unknown error calling Groq.")

        return _response(200, result)

    return _response(404, {"error": f"Route not found: {method} {path}"})