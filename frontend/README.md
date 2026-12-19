# Giftrix

Giftrix is a zero-spoiler gift compatibility web application designed for friend circles, roommates, and gift exchange groups. Recipients privately record their preferences, owned items, and dealbreakers, allowing friends to evaluate open-world gift ideas and receive compatibility scores, inferred traits, and alternative suggestions without exposing raw private data.

## Overview

Most gifting workflows force a compromise between spoiling the surprise by asking directly or guessing blindly and risking duplicates or unwanted items. Giftrix separates preference capture from gift evaluation through a two-phase architecture:

1. **Phase 1 — Profile Setup:** A recipient (e.g., Hugo) creates a private profile by selecting checkboxes for **Likes & Vibes**, **Already Owns**, and **Hard Nos / Dealbreakers**, with optional free-text fields for additional context.
2. **Phase 2 — Gift Evaluation:** A giver (e.g., Jake) selects a recipient from the circle and submits any open-world gift idea (product names, experiences, or brands). The backend evaluates the idea against the recipient's private profile and returns a 0–100 compatibility score, confidence metric, inferred traits, and two clickable spoiler-free pivots.

## Architecture & Key Features

* **Zero-Spoiler Data Isolation:** `GET /profiles` returns only safe public metadata (`id`, `name`, `circle`, and category counts). Raw `likes`, `hates`, and `owns` values remain strictly on the backend and are never exposed to the client.
* **Open-World AI Scoring:** Powered by Groq's inference API (`openai/gpt-oss-20b`) using strict JSON object output. Eliminates brittle hardcoded product catalogs by dynamically inferring latent traits for arbitrary items (e.g., `ps5`) and flagging ambiguous or brand-only queries (e.g., `adidas`) as `needs_clarification`.
* **Deterministic Pre-Filtering:** A lightweight regex and filler-word filter rejects empty, filler, or gibberish inputs before invoking the LLM, reducing latency and API usage.
* **Serverless-Ready Backend Contract:** `backend/app.py` implements a standard `lambda_handler(event, context)` interface mirroring AWS API Gateway / Lambda routing and CORS handling, wrapped locally by `backend/local_server.py`.

## Tech Stack

* **Frontend:** React, Vite, JavaScript (ES6+), CSS3
* **Backend:** Python 3, standard library HTTP server (`lambda_handler` event/response contract)
* **AI / NLP:** Groq API (`openai/gpt-oss-20b`), structured JSON prompting, heuristic/regex pre-filtering
* **Persistence:** Local JSON file storage (`backend/data/profiles.json`)

## Project Structure

```text
giftrix/
├── backend/
│   ├── app.py              # Routing, spoiler-safe helpers, pre-filter, Groq scorer (lambda_handler)
│   ├── local_server.py     # Local HTTP wrapper mirroring API Gateway -> Lambda on port 3000
│   └── data/
│       └── profiles.json   # Local persistence for friend circle profiles
└── frontend/
    ├── src/
    │   ├── App.jsx         # Two-phase React UI (Profile Setup & Gift Testing tabs)
    │   └── App.css         # Component and layout styles
    ├── index.html
    └── package.json