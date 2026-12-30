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

# Include API routes
app.include_router(router)


@app.on_event("startup")
async def startup_event():
    """Initialize database and seed default data on startup."""
    init_db()
    import sqlite3
    conn = sqlite3.connect("sarvam_platform.db")
    cursor = conn.cursor()

    # Seed default user (id=1)
    cursor.execute("INSERT OR IGNORE INTO users (id, username, email, display_name, skill_area) VALUES (1, 'default_user', 'default@sarvam.ai', 'Sarvam Learner', 'general')")

    # Seed default badges (using new schema)
    default_badges = [
        ('First Steps', 'Complete your first lesson', 'milestone', '🎯', '#3b82f6', 'common', 50, 'tasks', 1, 0),
        ('3-Day Streak', 'Maintain a 3-day learning streak', 'streak', '🔥', '#f59e0b', 'common', 100, 'streak_days', 3, 0),
        ('7-Day Streak', 'Maintain a 7-day learning streak', 'streak', '🔥', '#f59e0b', 'common', 200, 'streak_days', 7, 0),
        ('30-Day Streak', 'Maintain a 30-day learning streak', 'streak', '⚡', '#ef4444', 'rare', 500, 'streak_days', 30, 0),
        ('100-Day Streak', 'Maintain a 100-day learning streak', 'streak', '👑', '#8b5cf6', 'epic', 1000, 'streak_days', 100, 0),
        ('365-Day Streak', 'Maintain a 365-day learning streak', 'streak', '🏆', '#fbbf24', 'legendary', 5000, 'streak_days', 365, 0),
        ('First Quiz', 'Complete your first quiz', 'milestone', '📝', '#10b981', 'common', 50, 'tasks', 1, 0),
        ('Quiz Master', 'Score 90%+ on 10 quizzes', 'milestone', '📝', '#10b981', 'rare', 300, 'tasks', 10, 0),
        ('Perfectionist', 'Score 100% on a quiz', 'milestone', '💯', '#fbbf24', 'rare', 200, 'tasks', 1, 0),
        ('Early Bird', 'Complete a lesson before 8 AM', 'special', '🌅', '#f59e0b', 'common', 100, 'tasks', 1, 0),
        ('Night Owl', 'Complete a lesson after 10 PM', 'special', '🦉', '#6366f1', 'common', 100, 'tasks', 1, 0),
        ('Weekend Warrior', 'Complete lessons on both Saturday and Sunday', 'streak', '⚔️', '#ef4444', 'common', 200, 'tasks', 2, 0),
        ('Polyglot', 'Learn 3+ languages', 'skill', '🌍', '#3b82f6', 'epic', 500, 'skills_mastered', 3, 0),
        ('Fitness Enthusiast', 'Complete 50 fitness sessions', 'skill', '💪', '#ef4444', 'rare', 300, 'tasks', 50, 0),
        ('Chef in Training', 'Cook 25 recipes', 'skill', '👨‍🍳', '#f59e0b', 'rare', 300, 'tasks', 25, 0),
        ('Code Warrior', 'Solve 100 coding challenges', 'skill', '💻', '#3b82f6', 'epic', 500, 'tasks', 100, 0),
        ('Content Creator', 'Share 10 milestones on social media', 'social', '📱', '#ec4899', 'rare', 300, 'social', 10, 0),
        ('Mentor', 'Help 5 other learners', 'social', '🤝', '#10b981', 'epic', 500, 'social', 5, 0),
        ('Consistency King', 'Maintain a 60-day streak', 'streak', '👑', '#8b5cf6', 'legendary', 2000, 'streak_days', 60, 0),
        ('Speed Learner', 'Complete a roadmap in half the estimated time', 'special', '⚡', '#fbbf24', 'epic', 500, 'tasks', 1, 1),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO badges (name, description, category, icon, color, rarity, points_reward, requirement_type, requirement_value, is_secret)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, default_badges)

    # Seed default vouchers
    default_vouchers = [
        ('5% Discount Voucher', '5% off on any course', 'discount', 5, 50, None, None, 100, 1),
        ('10% Discount Voucher', '10% off on any course', 'discount', 10, 120, None, None, 50, 1),
        ('20% Discount Voucher', '20% off on any course', 'discount', 20, 300, None, None, 20, 1),
        ('50% Discount Voucher', '50% off on any course', 'discount', 50, 800, None, None, 10, 1),
        ('Free Course Voucher', 'One free course of your choice', 'digital', 100, 1500, None, None, 5, 1),
        ('Premium Badge', 'Exclusive premium profile badge', 'digital', 0, 500, 'PREMIUM_BADGE', None, 20, 1),
        ('Streak Freeze', 'Protect your streak for one missed day', 'special', 0, 200, 'STREAK_FREEZE', None, 50, 1),
        ('Double XP Weekend', 'Earn 2x XP for 48 hours', 'special', 0, 400, 'DOUBLE_XP', None, 20, 1),
        ('Custom Avatar', 'Unlock a custom profile avatar', 'digital', 0, 300, 'CUSTOM_AVATAR', None, 30, 1),
        ('Private Coaching Session', 'One 30-min session with an expert', 'experience', 0, 2000, None, None, 3, 1),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO vouchers (title, description, category, discount_percent, points_cost, code, expires_at, max_uses, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, default_vouchers)

    conn.commit()
    conn.close()
    print("Database initialized and seeded successfully")


@app.get("/", include_in_schema=False)
async def root():
    """Serve the main frontend UI."""
    return FileResponse("templates/index.html")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)