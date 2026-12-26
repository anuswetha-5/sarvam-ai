"""
Main FastAPI entry point for the Sarvam AI Skill-Learning Platform.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from app.database import init_db
from app.routes import router

app = FastAPI(
    title="Sarvam AI Skill-Learning Platform",
    description="Adaptive Skill-Learning & Consistency Platform for Sarvam Year-End Hackathon",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include API routes (router already has prefix="/api")
app.include_router(router)


@app.on_event("startup")
async def startup_event():
    """Initialize database and seed default data on startup."""
    init_db()
    import sqlite3
    conn = sqlite3.connect("sarvam_platform.db")
    cursor = conn.cursor()

    # Seed default user (id=1)
    cursor.execute("INSERT OR IGNORE INTO users (id, username, email, skill_area) VALUES (1, 'default_user', 'default@sarvam.ai', 'general')")

    # Seed default badges
    default_badges = [
        ("3-Day Streak", "Maintain a 3-day learning streak", "streak", 3, 0, 0, "🔥", "#f59e0b"),
        ("7-Day Streak", "Maintain a 7-day learning streak", "streak", 7, 0, 0, "⚡", "#ef4444"),
        ("30-Day Streak", "Maintain a 30-day learning streak", "streak", 30, 0, 0, "👑", "#8b5cf6"),
        ("First Quiz", "Complete your first mini quiz", "test", 0, 70, 1, "📝", "#10b981"),
        ("Test Master", "Score 90%+ on a quiz", "test", 0, 90, 5, "🎯", "#3b82f6"),
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO badges (name, description, category, required_streak, required_score, required_tasks, icon, color) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        default_badges,
    )

    # Seed default vouchers (user_id=1)
    default_vouchers = [
        ("5% Discount Voucher", "5% off on courses", 50, False),
        ("Premium Badge", "Premium badge for your profile", 100, False),
        ("Streak Booster", "Double streak points for 7 days", 75, False),
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO vouchers (user_id, title, description, cost_points, redeemed) VALUES (1, ?, ?, ?, ?)",
        default_vouchers,
    )

    conn.commit()
    conn.close()
    print("Database initialized and seeded successfully")


@app.get("/", include_in_schema=False)
async def root():
    """Serve the main frontend UI."""
    return FileResponse("templates/index.html")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)