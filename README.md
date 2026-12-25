# Team
** Anuswetha Rangala **(`@anuswetha-5`)
** Sanmuka kiran Mulampaka **
# Sarvam AI Skill-Learning Platform

Adaptive Skill-Learning & Consistency Platform for the Sarvam Year-End Hackathon ("Learn a New Skill" track).

## Core Philosophy
Consistency is the foundation of mastery. Keep users engaged daily through exciting rewards, social shareability, and tailored guidance so learning any skill becomes effortless.

## Tech Stack
- **Backend**: Python (FastAPI) with SQLite/local JSON persistence
- **Frontend**: Responsive web UI with HTML/Tailwind CSS/Vanilla JS + HTML5 Canvas
- **Sarvam AI SDK**: `sarvamai` loaded safely from `.env`

## Sarvam AI Integrations
1. **Chat Completions** (`sarvam-105b`): Roadmaps, quizzes, captions, code challenges
2. **Text-to-Speech** (`bulbul:v4-flash`): Audio pronunciation, voice guidance
3. **Speech-to-Text** (`saaras`): Voice inputs, check-ins
4. **Translation** (`mayura`): 22 Indian language translation

## Project Structure
```
SARVAM-AI-PLATFORM/
├── .env                  # API key (never commit!)
├── .gitignore            # Ignores .env
├── requirements.txt      # Python dependencies
├── README.md             # This file
├── app/
│   ├── main.py           # FastAPI entry point
│   ├── models.py         # SQLite models
│   ├── sarvam_services.py # All 4 Sarvam APIs
│   └── routes/           # API routes
├── static/               # Static assets
└── templates/            # HTML templates
```

## Getting Started
1. Install dependencies: `pip install -r requirements.txt`
2. Set API key: `echo SARVAM_API_KEY=sk_... > .env`
3. Run: `python -m uvicorn app.main:app --reload`
4. Visit: http://localhost:8000
