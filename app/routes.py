"""
API Routes for the Sarvam AI Skill-Learning Platform.

All endpoints related to Sarvam AI integrations, user management,
roadmaps, tasks, badges, vouchers, and social posters.
"""

import json
import os
from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Body, Form
from typing import List, Optional, Dict, Any

from app.database import get_db_connection, init_db
from app.sarvam_services import SarvamServices

router = APIRouter(prefix="/api", tags=["Sarvam AI Platform"])


# Dependency - get a DB connection per request
def get_db():
    """FastAPI dependency that provides a database connection per request."""
    conn = get_db_connection()
    try:
        init_db()
        yield conn
    finally:
        conn.close()


# Global sarvam services (initialized once)
_sarvam_services = None


def get_sarvam_services() -> SarvamServices:
    global _sarvam_services
    if _sarvam_services is None:
        _sarvam_services = SarvamServices()
    return _sarvam_services


# =========================================================================
# User Routes
# =========================================================================

@router.post("/users/", response_model=dict, summary="Create a new user")
def create_user(
    username: str = Body(...),
    email: str = Body(...),
    display_name: str = Body(None),
    skill_area: str = "general",
    conn=Depends(get_db)
):
    """Create a new user in the platform."""
    cursor = conn.cursor()

    # Check if user exists
    existing = cursor.execute(
        "SELECT id FROM users WHERE username = ? OR email = ?",
        (username, email)
    ).fetchone()
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already registered")

    # Create user
    cursor.execute(
        "INSERT INTO users (username, email, display_name, skill_area) VALUES (?, ?, ?, ?)",
        (username, email, display_name, skill_area)
    )
    user_id = cursor.lastrowid
    conn.commit()

    # Initialize user preferences
    cursor.execute(
        "INSERT OR IGNORE INTO user_preferences (user_id) VALUES (?)",
        (user_id,)
    )
    conn.commit()

    return {
        "id": user_id,
        "username": username,
        "email": email,
        "display_name": display_name,
        "skill_area": skill_area,
        "streak_days": 0,
        "total_points": 0,
        "level": 1,
        "xp": 0,
        "xp_to_next_level": 1000
    }


@router.get("/users/{user_id}", response_model=dict, summary="Get user profile")
def get_user(user_id: int, conn=Depends(get_db)):
    """Get user profile and progress."""
    cursor = conn.cursor()
    user_row = cursor.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()

    if not user_row:
        raise HTTPException(status_code=404, detail="User not found")

    user = dict(user_row)

    # Get earned badges
    earned_badges = cursor.execute("""
        SELECT b.*, ub.earned_at, ub.progress
        FROM badges b
        JOIN user_badges ub ON b.id = ub.badge_id
        WHERE ub.user_id = ?
    """, (user_id,)).fetchall()

    # Get vouchers
    vouchers = cursor.execute("""
        SELECT v.*, uv.redeemed_at, uv.code_used
        FROM vouchers v
        JOIN user_vouchers uv ON v.id = uv.voucher_id
        WHERE uv.user_id = ?
    """, (user_id,)).fetchall()

    # Get user skills
    skills = cursor.execute("""
        SELECT s.*, us.current_level, us.xp, us.total_practice_minutes, us.streak_days, us.last_practiced
        FROM skills s
        JOIN user_skills us ON s.id = us.skill_id
        WHERE us.user_id = ?
    """, (user_id,)).fetchall()

    # Get active roadmaps
    roadmaps = cursor.execute("""
        SELECT * FROM roadmaps WHERE user_id = ? AND is_active = TRUE ORDER BY created_at DESC
    """, (user_id,)).fetchall()

    return {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "display_name": user["display_name"],
        "avatar_url": user["avatar_url"],
        "skill_area": user["skill_area"],
        "theme": user["theme"],
        "streak_days": user["streak_days"],
        "longest_streak": user["longest_streak"],
        "total_points": user["total_points"],
        "level": user["level"],
        "xp": user["xp"],
        "xp_to_next_level": user["xp_to_next_level"],
        "last_active": user["last_active"],
        "created_at": user["created_at"],
        "earned_badges": [
            {"id": b["id"], "name": b["name"], "description": b["description"],
             "icon": b["icon"], "color": b["color"], "rarity": b["rarity"],
             "earned_at": b["earned_at"], "progress": b["progress"]}
            for b in earned_badges
        ],
        "vouchers": [
            {"id": v["id"], "title": v["title"], "cost_points": v["cost_points"],
             "redeemed": v["redeemed"], "redeemed_at": v["redeemed_at"]}
            for v in vouchers
        ],
        "skills": [
            {"id": s["id"], "name": s["name"], "slug": s["slug"], "category": s["category"],
             "icon": s["icon"], "color": s["color"], "level": s["current_level"],
             "xp": s["xp"], "practice_minutes": s["total_practice_minutes"],
             "streak": s["streak_days"], "last_practiced": s["last_practiced"]}
            for s in skills
        ],
        "roadmaps": [
            {"id": r["id"], "skill_name": r["skill_name"], "skill_category": r["skill_category"],
             "title": r["title"], "level": r["level"], "target_level": r["target_level"],
             "duration_days": r["duration_days"], "daily_minutes": r["daily_minutes"],
             "progress": r["progress_percent"], "is_active": r["is_active"],
             "created_at": r["created_at"], "completed_at": r["completed_at"]}
            for r in roadmaps
        ]
    }


@router.put("/users/{user_id}", response_model=dict, summary="Update user profile")
def update_user(
    user_id: int,
    display_name: str = Body(None),
    avatar_url: str = Body(None),
    skill_area: str = Body(None),
    daily_goal_minutes: int = Body(None),
    theme: str = Body(None),
    conn=Depends(get_db)
):
    """Update user profile."""
    cursor = conn.cursor()

    updates = []
    params = []

    if display_name is not None:
        updates.append("display_name = ?")
        params.append(display_name)
    if avatar_url is not None:
        updates.append("avatar_url = ?")
        params.append(avatar_url)
    if skill_area is not None:
        updates.append("skill_area = ?")
        params.append(skill_area)
    if daily_goal_minutes is not None:
        updates.append("daily_goal_minutes = ?")
        params.append(daily_goal_minutes)
    if theme is not None:
        updates.append("theme = ?")
        params.append(theme)

    if not updates:
        return {"message": "No fields to update"}

    params.append(user_id)
    cursor.execute(
        f"UPDATE users SET {', '.join(updates)} WHERE id = ?",
        params
    )
    conn.commit()

    return {"message": "Profile updated successfully"}


@router.get("/users/{user_id}/stats", response_model=dict, summary="Get user statistics")
def get_user_stats(user_id: int, conn=Depends(get_db)):
    """Get detailed user statistics."""
    cursor = conn.cursor()

    user = cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Get activity stats
    activity = cursor.execute("""
        SELECT action_type, COUNT(*) as count, SUM(xp_earned) as total_xp
        FROM activity_log
        WHERE user_id = ?
        GROUP BY action_type
    """, (user_id,)).fetchall()

    # Weekly activity
    week_ago = (datetime.now() - timedelta(days=7)).isoformat()
    weekly = cursor.execute("""
        SELECT date(created_at) as day, COUNT(*) as count, SUM(xp_earned) as xp
        FROM activity_log
        WHERE user_id = ? AND created_at >= ?
        GROUP BY date(created_at)
        ORDER BY day
    """, (user_id, week_ago)).fetchall()

    # Skill stats
    skills = cursor.execute("""
        SELECT s.name, s.category, us.current_level, us.xp, us.total_practice_minutes, us.streak_days
        FROM user_skills us
        JOIN skills s ON us.skill_id = s.id
        WHERE us.user_id = ?
    """, (user_id,)).fetchall()

    # Badge count by rarity
    badges = cursor.execute("""
        SELECT b.rarity, COUNT(*) as count
        FROM user_badges ub
        JOIN badges b ON ub.badge_id = b.id
        WHERE ub.user_id = ?
        GROUP BY b.rarity
    """, (user_id,)).fetchall()

    return {
        "user": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user["display_name"],
            "level": user["level"],
            "xp": user["xp"],
            "xp_to_next_level": user["xp_to_next_level"],
            "streak_days": user["streak_days"],
            "longest_streak": user["longest_streak"],
            "total_points": user["total_points"],
            "total_points_earned": user["total_points"]
        },
        "activity_breakdown": [dict(a) for a in activity],
        "weekly_activity": [dict(w) for w in weekly],
        "skills": [dict(s) for s in skills],
        "badge_counts": {b["rarity"]: b["count"] for b in badges}
    }


# =========================================================================
# Skills & Discovery Routes
# =========================================================================

@router.get("/skills/", response_model=dict, summary="Get all available skills")
def get_skills(category: str = None, level: str = None, search: str = None, conn=Depends(get_db)):
    """Get all available skills with filtering."""
    cursor = conn.cursor()

    query = "SELECT * FROM skills WHERE 1=1"
    params = []

    if category:
        query += " AND category = ?"
        params.append(category)
    if level:
        query += " AND difficulty_level = ?"
        params.append(level)
    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    query += " ORDER BY category, name"

    rows = cursor.execute(query, params).fetchall()

    # Group by category
    categories = {}
    for row in rows:
        cat = row["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(dict(row))

    return {
        "categories": [{"name": k, "skills": v} for k, v in categories.items()],
        "total": len(categories)
    }


@router.get("/skills/{skill_slug}", response_model=dict, summary="Get skill details")
def get_skill(skill_slug: str, conn=Depends(get_db)):
    """Get detailed skill information."""
    cursor = conn.cursor()
    skill = cursor.execute("SELECT * FROM skills WHERE slug = ?", (skill_slug,)).fetchone()

    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")

    return dict(skill)


@router.post("/skills/{skill_slug}/start", response_model=dict, summary="Start learning a skill")
def start_skill(
    skill_slug: str,
    user_id: int = Body(...),
    target_level: str = Body("intermediate"),
    daily_minutes: int = Body(30),
    conn=Depends(get_db)
):
    """Start learning a new skill - creates roadmap and user_skill entry."""
    cursor = conn.cursor()

    skill = cursor.execute("SELECT * FROM skills WHERE slug = ?", (skill_slug,)).fetchone()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")

    # Check if already learning
    existing = cursor.execute(
        "SELECT * FROM user_skills WHERE user_id = ? AND skill_id = ?",
        (user_id, skill["id"])
    ).fetchone()

    if existing:
        # Reactivate if inactive
        cursor.execute(
            "UPDATE user_skills SET streak_days = streak_days WHERE user_id = ? AND skill_id = ?",
            (user_id, skill["id"])
        )
        conn.commit()
    else:
        # Create user_skill entry
        cursor.execute(
            "INSERT INTO user_skills (user_id, skill_id, current_level, target_level) VALUES (?, ?, ?, ?)",
            (user_id, skill["id"], "beginner", "intermediate")
        )
        conn.commit()

    # Generate roadmap
    roadmap_data = generate_roadmap_internal(skill["name"], "beginner", f"Master {skill['name']}", 30, daily_minutes=30)

    cursor.execute(
        """INSERT INTO roadmaps (user_id, skill_id, skill_name, skill_category, title, description,
            level, target_level, duration_days, daily_minutes, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, skill["id"], skill["name"], skill["category"],
         f"{skill['name']} Mastery Roadmap", f"Master {skill['name']} from beginner to intermediate",
         "beginner", "intermediate", 30, 30, True)
    )
    roadmap_id = cursor.lastrowid
    conn.commit()

    # Create daily tasks
    for i in range(1, 31):
        cursor.execute(
            """INSERT INTO daily_tasks (roadmap_id, day_number, task_title, task_type, estimated_minutes, difficulty)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (roadmap_id, i, f"Day {i}: Practice {skill['name']}", "practice", 30, "easy")
        )
    conn.commit()

    return {
        "message": f"Started learning {skill['name']}!",
        "skill": dict(skill),
        "roadmap_id": roadmap_id,
        "daily_minutes": 30
    }


# =========================================================================
# Roadmap Routes
# =========================================================================

@router.post("/roadmaps/", response_model=dict, summary="Generate a custom roadmap")
def create_roadmap(
    user_id: int = Body(...),
    skill: str = Body(...),
    level: str = Body(...),
    goals: str = Body(...),
    days: int = 7,
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Generate a customized daily roadmap using Sarvam AI."""

    roadmap_data = sarvam.generate_roadmap(skill=skill, level=level, goals=goals, days=days)

    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO roadmaps (user_id, skill, level, title, description, is_active) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, skill, level, f"{skill} - {days}-Day Roadmap", goals, True)
    )
    roadmap_id = cursor.lastrowid
    conn.commit()

    # Create daily tasks based on roadmap
    if isinstance(roadmap_data, dict) and "daily_objectives" in roadmap_data:
        for day_obj in roadmap_data["daily_objectives"]:
            cursor.execute(
                "INSERT INTO daily_tasks (roadmap_id, task_title, task_type) VALUES (?, ?, ?)",
                (roadmap_id, day_obj.get("objective", f"Day {day_obj.get('day', 1)} task"), "general")
            )
    else:
        for i in range(days):
            cursor.execute(
                "INSERT INTO daily_tasks (roadmap_id, task_title, task_type) VALUES (?, ?, ?)",
                (roadmap_id, f"Day {i+1}: Practice {skill}", "general")
            )
    conn.commit()

    return {
        "roadmap_id": roadmap_id,
        "roadmap": roadmap_data,
        "message": f"{days}-day roadmap generated for {skill}"
    }


@router.get("/roadmaps/{roadmap_id}", response_model=dict, summary="Get a roadmap")
def get_roadmap(roadmap_id: int, conn=Depends(get_db)):
    """Get a specific roadmap by ID."""
    cursor = conn.cursor()
    roadmap_row = cursor.execute(
        "SELECT * FROM roadmaps WHERE id = ?", (roadmap_id,)
    ).fetchone()

    if not roadmap_row:
        raise HTTPException(status_code=404, detail="Roadmap not found")

    # Get daily tasks
    tasks = cursor.execute(
        "SELECT * FROM daily_tasks WHERE roadmap_id = ? ORDER BY day_number",
        (roadmap_id,)
    ).fetchall()

    roadmap = dict(roadmap_row)
    roadmap["tasks"] = [dict(t) for t in tasks]

    return roadmap


@router.get("/roadmaps/user/{user_id}", response_model=dict, summary="Get user's roadmaps")
def get_user_roadmaps(user_id: int, conn=Depends(get_db)):
    """Get all roadmaps for a user."""
    cursor = conn.cursor()
    rows = cursor.execute(
        "SELECT * FROM roadmaps WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,)
    ).fetchall()

    return {
        "roadmaps": [
            {
                "id": r["id"],
                "user_id": r["user_id"],
                "skill": r["skill"],
                "level": r["level_param"],
                "title": r["title"],
                "description": r["description"],
                "is_active": r["is_active"],
                "created_at": r["created_at"]
            }
            for r in rows
        ]
    }


@router.put("/roadmaps/{roadmap_id}/progress", response_model=dict, summary="Update roadmap progress")
def update_roadmap_progress(
    roadmap_id: int,
    progress_percent: float = Body(...),
    conn=Depends(get_db)
):
    """Update roadmap progress percentage."""
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE roadmaps SET progress_percent = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (progress_percent, roadmap_id)
    )

    # Check if completed
    if progress_percent >= 100:
        cursor.execute(
            "UPDATE roadmaps SET is_active = FALSE, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
            (roadmap_id,)
        )

    conn.commit()

    return {"message": "Progress updated", "progress": progress_percent}


@router.post("/roadmaps/{roadmap_id}/tasks/{task_id}/complete", response_model=dict, summary="Complete a task")
def complete_task(
    roadmap_id: int,
    task_id: int,
    user_id: int = Body(...),
    time_spent: int = Body(30),
    quality_rating: int = Body(None),
    notes: str = Body(None),
    conn=Depends(get_db)
):
    """Mark a task as completed and award XP."""
    cursor = conn.cursor()

    # Get task
    task = cursor.execute(
        "SELECT * FROM daily_tasks WHERE id = ? AND roadmap_id = ?",
        (task_id, roadmap_id)
    ).fetchone()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task["completed"]:
        return {"message": "Task already completed"}

    # Calculate XP
    base_xp = 50
    difficulty_multiplier = {"easy": 1, "medium": 1.5, "hard": 2}.get(task["difficulty"], 1)
    xp_earned = int(base_xp * difficulty_multiplier)

    # Mark task complete
    cursor.execute(
        "UPDATE daily_tasks SET completed = TRUE, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
        (task_id,)
    )

    # Record completion
    cursor.execute(
        """INSERT INTO task_completions (task_id, user_id, time_spent_minutes, quality_rating, notes, xp_earned)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (task_id, 1, time_spent, quality_rating, notes, xp_earned)
    )

    # Update user XP and streak
    cursor.execute("""
        UPDATE users
        SET xp = xp + ?, total_points = total_points + ?,
            xp_to_next_level = xp_to_next_level - ?,
            level = CASE
                WHEN xp + ? >= xp_to_next_level THEN level + 1
                ELSE level
            END,
            xp_to_next_level = CASE
                WHEN xp + ? >= xp_to_next_level THEN xp_to_next_level * 1.5 - (xp + ? - xp_to_next_level)
                ELSE xp_to_next_level - ?
            END
        WHERE id = 1
    """, (xp_earned, xp_earned, xp_earned, xp_earned, xp_earned, xp_earned, xp_earned))

    # Update skill XP
    cursor.execute("""
        UPDATE user_skills
        SET xp = xp + ?, total_practice_minutes = total_practice_minutes + ?,
            last_practiced = CURRENT_TIMESTAMP
        WHERE user_id = 1 AND skill_id = (SELECT skill_id FROM roadmaps WHERE id = ?)
    """, (xp_earned, 30, roadmap_id))

    # Log activity
    cursor.execute(
        "INSERT INTO activity_log (user_id, action_type, action_data, xp_earned) VALUES (?, ?, ?, ?)",
        (1, "task_complete", json.dumps({"task_id": task_id, "roadmap_id": roadmap_id}), 100)
    )

    conn.commit()

    return {
        "message": "Task completed!",
        "xp_earned": xp_earned,
        "task": task["task_title"]
    }


# =========================================================================
# Skills & User Skills Routes
# =========================================================================

@router.get("/skills/", response_model=dict, summary="Get all available skills")
def get_skills(category: str = None, level: str = None, search: str = None, conn=Depends(get_db)):
    """Get all available skills with filtering."""
    cursor = conn.cursor()

    query = "SELECT * FROM skills WHERE 1=1"
    params = []

    if category:
        query += " AND category = ?"
        params.append(category)
    if level:
        query += " AND difficulty_level = ?"
        params.append(level)
    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    query += " ORDER BY category, name"

    rows = cursor.execute(query, params).fetchall()

    # Group by category
    categories = {}
    for row in rows:
        cat = row["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(dict(row))

    return {
        "categories": [{"name": k, "skills": v} for k, v in categories.items()],
        "total": len(categories)
    }


@router.get("/skills/{skill_slug}", response_model=dict, summary="Get skill details")
def get_skill(skill_slug: str, conn=Depends(get_db)):
    """Get detailed skill information."""
    cursor = conn.cursor()
    skill = cursor.execute("SELECT * FROM skills WHERE slug = ?", (skill_slug,)).fetchone()

    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")

    return dict(skill)


@router.post("/skills/{skill_slug}/start", response_model=dict, summary="Start learning a skill")
def start_skill(
    skill_slug: str,
    user_id: int = Body(...),
    target_level: str = Body("intermediate"),
    daily_minutes: int = Body(30),
    conn=Depends(get_db)
):
    """Start learning a new skill - creates roadmap and user_skill entry."""
    cursor = conn.cursor()

    skill = cursor.execute("SELECT * FROM skills WHERE slug = ?", (skill_slug,)).fetchone()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")

    # Check if already learning
    existing = cursor.execute(
        "SELECT * FROM user_skills WHERE user_id = ? AND skill_id = ?",
        (user_id, skill["id"])
    ).fetchone()

    if existing:
        # Reactivate if inactive
        cursor.execute(
            "UPDATE user_skills SET streak_days = streak_days WHERE user_id = ? AND skill_id = ?",
            (user_id, skill["id"])
        )
        conn.commit()
    else:
        # Create user_skill entry
        cursor.execute(
            "INSERT INTO user_skills (user_id, skill_id, current_level, target_level) VALUES (?, ?, ?, ?)",
            (user_id, skill["id"], "beginner", target_level)
        )
        conn.commit()

    # Generate roadmap
    roadmap_data = generate_roadmap_internal(skill["name"], "beginner", f"Master {skill['name']}", 30, daily_minutes=30)

    cursor.execute(
        """INSERT INTO roadmaps (user_id, skill_id, skill_name, skill_category, title, description,
            level, target_level, duration_days, daily_minutes, is_active)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, skill["id"], skill["name"], skill["category"],
         f"{skill['name']} Mastery Roadmap", f"Master {skill['name']} from beginner to {target_level}",
         "beginner", target_level, 30, daily_minutes, True)
    )
    roadmap_id = cursor.lastrowid
    conn.commit()

    # Create daily tasks
    for i in range(1, 31):
        cursor.execute(
            """INSERT INTO daily_tasks (roadmap_id, day_number, task_title, task_type, estimated_minutes, difficulty)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (roadmap_id, i, f"Day {i}: Practice {skill['name']}", "practice", daily_minutes, "easy")
        )
    conn.commit()

    return {
        "message": f"Started learning {skill['name']}!",
        "skill": dict(skill),
        "roadmap_id": roadmap_id,
        "daily_minutes": daily_minutes
    }


@router.get("/user/{user_id}/skills", response_model=dict, summary="Get user's skills")
def get_user_skills(user_id: int, conn=Depends(get_db)):
    """Get user's learning skills with progress."""
    cursor = conn.cursor()

    skills = cursor.execute("""
        SELECT s.*, us.current_level, us.xp, us.total_practice_minutes,
               us.streak_days, us.longest_streak, us.last_practiced
        FROM skills s
        JOIN user_skills us ON s.id = us.skill_id
        WHERE us.user_id = ?
        ORDER BY us.last_practiced DESC NULLS LAST
    """, (user_id,)).fetchall()

    return {"skills": [dict(s) for s in skills]}


@router.post("/user/{user_id}/skills/{skill_id}/practice", response_model=dict, summary="Log practice session")
def log_practice(
    user_id: int,
    skill_id: int,
    minutes: int = Body(...),
    activity_type: str = Body("practice"),
    notes: str = Body(None),
    conn=Depends(get_db)
):
    """Log a practice session for a skill."""
    cursor = conn.cursor()

    xp_earned = minutes * 2  # 2 XP per minute

    cursor.execute("""
        UPDATE user_skills
        SET xp = xp + ?, total_practice_minutes = total_practice_minutes + ?,
            last_practiced = CURRENT_TIMESTAMP,
            streak_days = CASE
                WHEN last_practiced >= date('now', '-1 day') THEN streak_days + 1
                WHEN last_practiced < date('now', '-1 day') THEN 1
                ELSE streak_days
            END,
            longest_streak = CASE
                WHEN streak_days + 1 > longest_streak THEN streak_days + 1
                ELSE longest_streak
            END
        WHERE user_id = ? AND skill_id = ?
    """, (minutes * 2, minutes, user_id, 1))

    # Update user total XP
    cursor.execute(
        "UPDATE users SET xp = xp + ?, total_points = total_points + ? WHERE id = 1",
        (minutes * 2, minutes * 2)
    )

    # Log activity
    cursor.execute(
        "INSERT INTO activity_log (user_id, action_type, action_data, xp_earned) VALUES (?, ?, ?, ?)",
        (1, "practice", json.dumps({"skill_id": 1, "minutes": 30}), 60)
    )

    conn.commit()

    return {"message": "Practice logged!", "xp_earned": 60, "minutes": 30}


# =========================================================================
# Daily Tasks & Check-ins
# =========================================================================

@router.get("/daily-tasks/{user_id}", response_model=dict, summary="Get today's tasks")
def get_daily_tasks(user_id: int, conn=Depends(get_db)):
    """Get today's tasks for a user."""
    cursor = conn.cursor()

    today_name = datetime.now().strftime("%A")

    # Get active roadmap tasks for today
    active_roadmap = cursor.execute(
        "SELECT * FROM roadmaps WHERE user_id = ? AND is_active = TRUE ORDER BY created_at DESC LIMIT 1",
        (user_id,)
    ).fetchone()

    tasks = []
    if active_roadmap:
        today_day = datetime.now().day
        tasks = cursor.execute(
            "SELECT * FROM daily_tasks WHERE roadmap_id = ? AND day_number = ?",
            (active_roadmap["id"], datetime.now().day)
        ).fetchall()

    # Also get timetable entries for today
    today_name = datetime.now().strftime("%A")
    timetable = cursor.execute(
        "SELECT * FROM timetable_entries WHERE user_id = ? AND day_of_week = ? ORDER BY start_time",
        (user_id, today_name)
    ).fetchall()

    return {
        "date": date.today().isoformat(),
        "day_name": today_name,
        "roadmap_tasks": [dict(t) for t in tasks],
        "timetable": [dict(t) for t in timetable]
    }


@router.post("/checkin/", response_model=dict, summary="Daily check-in")
def daily_checkin(
    request: Dict[str, Any] = Body(...),
    conn=Depends(get_db)
):
    """Record a daily check-in."""
    user_id = request.get("user_id", 1)
    mood = request.get("mood", 5)
    reflection = request.get("reflection", "")
    conn=Depends(get_db)

    cursor = conn.cursor()

    user_row = cursor.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()

    if not user_row:
        raise HTTPException(status_code=404, detail="User not found")

    today = date.today()
    last_active = user_row["last_active"]

    # Check if already checked in today
    existing = cursor.execute(
        "SELECT * FROM daily_checkins WHERE user_id = ? AND checkin_date = ?",
        (user_id, today.isoformat())
    ).fetchone()

    if existing:
        return {"message": "Already checked in today!", "already_checked_in": True}

    if last_active:
        if isinstance(last_active, str):
            last_date = datetime.fromisoformat(last_active).date()
        elif hasattr(last_active, 'date'):
            last_date = last_active.date()
        else:
            last_date = last_active
        days_diff = (today - last_date).days
    else:
        days_diff = 999

    if days_diff <= 1:
        new_streak = user_row["streak_days"] + 1 if days_diff == 1 else user_row["streak_days"]
    else:
        new_streak = 1

    points_earned = 5
    bonus = 0
    if days_diff == 1:
        bonus = 2  # streak bonus
    if new_streak % 7 == 0:
        bonus += 10  # weekly bonus
    if new_streak % 30 == 0:
        bonus += 50  # monthly bonus

    total_points = 5 + bonus

    cursor.execute(
        "UPDATE users SET streak_days = ?, longest_streak = CASE WHEN ? > longest_streak THEN ? ELSE longest_streak END, last_active = ?, total_points = total_points + ? WHERE id = ?",
        (new_streak, new_streak, new_streak, datetime.utcnow().isoformat(), 5 + bonus, 1)
    )

    # Record check-in
    cursor.execute(
        """INSERT INTO daily_checkins (user_id, checkin_date, streak_before, streak_after, points_earned, mood_rating, reflection)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (user_id, today.isoformat(), user_row["streak_days"], new_streak, 5 + bonus, 5, "")
    )

    # Log activity
    cursor.execute(
        "INSERT INTO activity_log (user_id, action_type, action_data, xp_earned) VALUES (?, ?, ?, ?)",
        (1, "checkin", json.dumps({"streak": new_streak}), 5)
    )

    # Check for streak badges
    cursor.execute("SELECT * FROM badges WHERE requirement_type = 'streak_days' AND requirement_value = ?", (new_streak,))
    badge = cursor.fetchone()
    if badge:
        cursor.execute(
            "INSERT OR IGNORE INTO user_badges (user_id, badge_id) VALUES (?, ?)",
            (1, badge["id"])
        )

    conn.commit()

    return {
        "message": "Daily check-in recorded!",
        "streak_days": new_streak,
        "total_points": 100 + 5,  # simplified
        "streak_continued": days_diff <= 1,
        "bonus_points": 5 + bonus,
        "new_badges": []
    }


# =========================================================================
# Badge Routes
# =========================================================================

@router.get("/badges/", response_model=dict, summary="Get all badges")
def get_badges(category: str = None, conn=Depends(get_db)):
    """Get all badges with optional filtering."""
    cursor = conn.cursor()

    query = "SELECT * FROM badges WHERE is_secret = FALSE"
    params = []

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY category, requirement_value"

    rows = cursor.execute(query, params).fetchall()

    # Group by category
    categories = {}
    for row in rows:
        cat = row["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(dict(row))

    return {
        "categories": [{"name": k, "badges": v} for k, v in categories.items()]
    }


@router.get("/users/{user_id}/badges", response_model=dict, summary="Get user's badges")
def get_user_badges(user_id: int, conn=Depends(get_db)):
    """Get user's earned badges with progress."""
    cursor = conn.cursor()

    badges = cursor.execute("""
        SELECT b.*, ub.earned_at, ub.progress
        FROM badges b
        LEFT JOIN user_badges ub ON b.id = ub.badge_id AND ub.user_id = ?
        ORDER BY b.category, b.requirement_value
    """, (user_id,)).fetchall()

    earned = [dict(b) for b in badges if b["earned_at"]]
    locked = [dict(b) for b in badges if not b["earned_at"]]

    return {
        "earned": earned,
        "locked": locked,
        "total_earned": len(earned),
        "total_available": len(badges)
    }


@router.post("/badges/check", response_model=dict, summary="Check and award eligible badges")
def check_badges(user_id: int = Body(...), conn=Depends(get_db)):
    """Check and award any newly eligible badges."""
    cursor = conn.cursor()

    user = cursor.execute("SELECT * FROM users WHERE id = ?", (1,)).fetchone()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Get already earned badge IDs
    earned_ids = cursor.execute(
        "SELECT badge_id FROM user_badges WHERE user_id = ?", (1,)
    ).fetchall()
    earned_ids = {row["badge_id"] for row in earned_ids}

    # Check all badges
    badges = cursor.execute("SELECT * FROM badges WHERE is_secret = FALSE").fetchall()
    new_badges = []

    for badge in badges:
        if badge["id"] in earned_ids:
            continue

        earned = False
        progress = 0

        if badge["requirement_type"] == "streak_days":
            streak = cursor.execute("SELECT streak_days FROM users WHERE id = 1").fetchone()["streak_days"]
            progress = min(100, (streak / badge["requirement_value"]) * 100)
            if streak >= badge["requirement_value"]:
                earned = True
        elif badge["requirement_type"] == "tasks":
            # Count completed tasks
            completed = cursor.execute("SELECT COUNT(*) as cnt FROM task_completions WHERE user_id = 1").fetchone()["cnt"]
            progress = min(100, (completed / badge["requirement_value"]) * 100)
            if completed >= badge["requirement_value"]:
                earned = True
        elif badge["requirement_type"] == "xp":
            xp = cursor.execute("SELECT xp FROM users WHERE id = 1").fetchone()["xp"]
            progress = min(100, (xp / badge["requirement_value"]) * 100)
            if xp >= badge["requirement_value"]:
                earned = True
        elif badge["requirement_type"] == "skills_mastered":
            mastered = cursor.execute("SELECT COUNT(*) as cnt FROM user_skills WHERE user_id = 1 AND current_level IN ('advanced', 'master')").fetchone()["cnt"]
            progress = min(100, (mastered / badge["requirement_value"]) * 100)
            if mastered >= badge["requirement_value"]:
                earned = True
        elif badge["requirement_type"] == "social":
            social = cursor.execute("SELECT COUNT(*) as cnt FROM social_posts WHERE user_id = 1").fetchone()["cnt"]
            progress = min(100, (social / badge["requirement_value"]) * 100)
            if social >= badge["requirement_value"]:
                earned = True

        if earned:
            cursor.execute(
                "INSERT INTO user_badges (user_id, badge_id, progress) VALUES (?, ?, ?)",
                (1, badge["id"], 100)
            )
            # Award points
            cursor.execute(
                "UPDATE users SET total_points = total_points + ? WHERE id = 1",
                (badge["points_reward"],)
            )
            new_badges.append({
                "badge": dict(badge),
                "points_awarded": badge["points_reward"]
            })
        elif progress > 0:
            cursor.execute(
                "INSERT OR REPLACE INTO user_badges (user_id, badge_id, progress) VALUES (?, ?, ?)",
                (1, badge["id"], progress)
            )

    conn.commit()

    return {
        "new_badges": new_badges,
        "total_awarded": len(new_badges)
    }


# =========================================================================
# Voucher Routes
# =========================================================================

@router.get("/vouchers/", response_model=dict, summary="Get available vouchers")
def get_vouchers(conn=Depends(get_db)):
    """Get all available vouchers."""
    cursor = conn.cursor()

    vouchers = cursor.execute("""
        SELECT * FROM vouchers WHERE is_active = TRUE AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
        ORDER BY points_cost
    """).fetchall()

    return {"vouchers": [dict(v) for v in vouchers]}


@router.get("/users/{user_id}/vouchers", response_model=dict, summary="Get user's vouchers")
def get_user_vouchers(user_id: int, conn=Depends(get_db)):
    """Get user's vouchers."""
    cursor = conn.cursor()

    vouchers = cursor.execute("""
        SELECT v.*, uv.redeemed_at, uv.code_used
        FROM vouchers v
        JOIN user_vouchers uv ON v.id = uv.voucher_id
        WHERE uv.user_id = ?
    """, (user_id,)).fetchall()

    return {"vouchers": [dict(v) for v in vouchers]}


@router.post("/vouchers/redeem/", response_model=dict, summary="Redeem a voucher")
def redeem_voucher(
    user_id: int = Body(...),
    voucher_id: int = Body(...),
    conn=Depends(get_db)
):
    """Redeem a voucher using points."""
    cursor = conn.cursor()

    voucher = cursor.execute("SELECT * FROM vouchers WHERE id = ? AND is_active = TRUE", (voucher_id,)).fetchone()
    if not voucher:
        raise HTTPException(status_code=404, detail="Voucher not found")

    user = cursor.execute("SELECT total_points FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user["total_points"] < voucher["points_cost"]:
        raise HTTPException(status_code=400, detail="Insufficient points")

    if voucher["used_count"] >= voucher["max_uses"]:
        raise HTTPException(status_code=400, detail="Voucher no longer available")

    # Generate redemption code
    import uuid
    code = f"{voucher['title'][:3].upper()}-{uuid.uuid4().hex[:8].upper()}"

    # Create user voucher
    cursor.execute(
        "INSERT INTO user_vouchers (user_id, voucher_id, code_used) VALUES (?, ?, ?)",
        (user_id, voucher["id"], code)
    )

    # Update voucher usage
    cursor.execute(
        "UPDATE vouchers SET used_count = used_count + 1 WHERE id = ?",
        (voucher_id,)
    )

    # Deduct points
    cursor.execute(
        "UPDATE users SET total_points = total_points - ? WHERE id = ?",
        (voucher["points_cost"], user_id)
    )

    conn.commit()

    return {
        "message": f"Voucher '{voucher['title']}' redeemed successfully!",
        "code": code,
        "points_spent": voucher["points_cost"],
        "remaining_points": 0
    }


# =========================================================================
# Timetable Routes
# =========================================================================

@router.get("/timetable/{user_id}", response_model=dict, summary="Get today's timetable")
def get_timetable(user_id: int, conn=Depends(get_db)):
    """Get today's timetable entries for a user."""
    cursor = conn.cursor()

    from datetime import datetime
    today_name = datetime.now().strftime("%A")

    entries = cursor.execute(
        "SELECT * FROM timetable_entries WHERE user_id = ? AND day_of_week = ? ORDER BY start_time",
        (user_id, today_name)
    ).fetchall()

    return {
        "user_id": user_id,
        "day_of_week": today_name,
        "entries": [dict(e) for e in entries]
    }


@router.post("/timetable/", response_model=dict, summary="Create timetable entry")
def create_timetable_entry(
    user_id: int = Body(...),
    title: str = Body(...),
    description: str = Body(""),
    start_time: str = Body(...),
    end_time: str = Body(...),
    day_of_week: str = Body(...),
    task_type: str = Body("general"),
    color: str = Body("#3b82f6"),
    reminder_minutes: int = Body(15),
    conn=Depends(get_db)
):
    """Create a timetable entry."""
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS timetable_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            day_of_week TEXT NOT NULL,
            task_type TEXT DEFAULT 'general',
            color TEXT DEFAULT '#3b82f6',
            completed BOOLEAN DEFAULT FALSE,
            reminder_enabled BOOLEAN DEFAULT FALSE,
            reminder_minutes_before INTEGER DEFAULT 15,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    cursor.execute(
        "INSERT INTO timetable_entries (user_id, title, description, start_time, end_time, day_of_week, task_type, color, reminder_minutes_before) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user_id, title, description, start_time, end_time, day_of_week, task_type, color, reminder_minutes)
    )
    entry_id = cursor.lastrowid
    conn.commit()

    return {
        "id": entry_id,
        "message": "Timetable entry created successfully"
    }


@router.put("/timetable/{entry_id}/complete/", response_model=dict, summary="Mark timetable entry complete")
def complete_timetable_entry(
    entry_id: int,
    conn=Depends(get_db)
):
    """Mark a timetable entry as completed."""
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE timetable_entries SET completed = TRUE WHERE id = ?",
        (entry_id,)
    )
    conn.commit()

    return {"message": "Timetable entry marked as complete"}


# =========================================================================
# Social / Community Routes
# =========================================================================

@router.post("/social/posts/", response_model=dict, summary="Create social post")
def create_social_post(
    user_id: int = Body(...),
    post_type: str = Body(...),
    title: str = Body(...),
    description: str = Body(""),
    image_url: str = Body(None),
    canvas_data: str = Body(None),
    is_public: bool = Body(True),
    conn=Depends(get_db)
):
    """Create a social post for sharing milestones."""
    cursor = conn.cursor()

    cursor.execute(
        """INSERT INTO social_posts (user_id, post_type, title, description, image_url, canvas_data, is_public)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (user_id, post_type, title, description, image_url, canvas_data, is_public)
    )
    post_id = cursor.lastrowid
    conn.commit()

    # Award points for sharing
    cursor.execute(
        "UPDATE users SET total_points = total_points + 10 WHERE id = ?",
        (user_id,)
    )
    conn.commit()

    return {"post_id": post_id, "message": "Post shared successfully! +10 points"}


@router.get("/social/posts/", response_model=dict, summary="Get community posts")
def get_social_posts(
    limit: int = 20,
    offset: int = 0,
    post_type: str = None,
    conn=Depends(get_db)
):
    """Get community posts with pagination."""
    cursor = conn.cursor()

    query = """
        SELECT sp.*, u.username, u.display_name, u.avatar_url,
               (SELECT COUNT(*) FROM post_likes WHERE post_id = sp.id) as likes_count,
               (SELECT COUNT(*) FROM post_comments WHERE post_id = sp.id) as comments_count
        FROM social_posts sp
        JOIN users u ON sp.user_id = u.id
        WHERE sp.is_public = TRUE
    """
    params = []

    if post_type:
        query += " AND sp.post_type = ?"
        params.append(post_type)

    query += " ORDER BY sp.created_at DESC LIMIT ? OFFSET ?"
    params.extend([20, 0])

    posts = cursor.execute(query, params).fetchall()

    return {"posts": [dict(p) for p in posts]}


@router.post("/social/posts/{post_id}/like", response_model=dict, summary="Like a post")
def like_post(post_id: int, user_id: int = Body(...), conn=Depends(get_db)):
    """Like or unlike a post."""
    cursor = conn.cursor()

    existing = cursor.execute(
        "SELECT * FROM post_likes WHERE post_id = ? AND user_id = ?", (post_id, user_id)
    ).fetchone()

    if existing:
        cursor.execute("DELETE FROM post_likes WHERE post_id = ? AND user_id = ?", (post_id, user_id))
        conn.commit()
        return {"liked": False, "message": "Post unliked"}
    else:
        cursor.execute("INSERT INTO post_likes (post_id, user_id) VALUES (?, ?)", (post_id, user_id))
        conn.commit()
        return {"liked": True, "message": "Post liked"}


@router.post("/social/posts/{post_id}/comment", response_model=dict, summary="Comment on a post")
def comment_post(
    post_id: int,
    user_id: int = Body(...),
    content: str = Body(...),
    conn=Depends(get_db)
):
    """Add a comment to a post."""
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO post_comments (post_id, user_id, content) VALUES (?, ?, ?)",
        (post_id, user_id, content)
    )
    conn.commit()

    return {"message": "Comment added"}


# =========================================================================
# Leaderboard & Community
# =========================================================================

@router.get("/leaderboard/", response_model=dict, summary="Get global leaderboard")
def get_leaderboard(
    type: str = "xp",  # xp, streak, points, level
    limit: int = 50,
    conn=Depends(get_db)
):
    """Get global leaderboard."""
    cursor = conn.cursor()

    if type == "xp":
        order_by = "xp DESC"
    elif type == "streak":
        order_by = "streak_days DESC"
    elif type == "points":
        order_by = "total_points DESC"
    elif type == "level":
        order_by = "level DESC, xp DESC"
    else:
        order_by = "xp DESC"

    users = cursor.execute(f"""
        SELECT id, username, display_name, avatar_url, level, xp, streak_days, total_points
        FROM users
        ORDER BY {order_by}
        LIMIT ?
    """, (limit,)).fetchall()

    return {"leaderboard": [dict(u) for u in users]}


@router.get("/leaderboard/friends/{user_id}", response_model=dict, summary="Get friends leaderboard")
def get_friends_leaderboard(user_id: int, conn=Depends(get_db)):
    """Get leaderboard for user and their friends (simplified - shows top users)."""
    cursor = conn.cursor()

    # For now, just show top 10 + current user
    users = cursor.execute("""
        SELECT id, username, display_name, avatar_url, level, xp, streak_days, total_points
        FROM users
        ORDER BY xp DESC
        LIMIT 10
    """).fetchall()

    # Add current user if not in top 10
    current = cursor.execute("""
        SELECT id, username, display_name, avatar_url, level, xp, streak_days, total_points
        FROM users WHERE id = ?
    """, (user_id,)).fetchone()

    if current and current["id"] not in [u["id"] for u in users]:
        users.append(current)

    return {"leaderboard": [dict(u) for u in users]}


# =========================================================================
# Voice Coach (STT -> LLM -> TTS)
# =========================================================================

@router.post("/voice-coach/", response_model=dict, summary="Ask voice coach")
def voice_coach(
    user_id: int = Body(...),
    text: str = Body(None),  # Text input alternative
    audio_base64: str = Body(None),
    language_code: str = Body("en-IN"),
    skill: str = Body("general"),
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Voice Coach: Text/Audio -> LLM -> TTS pipeline."""

    # If audio provided, do STT first
    if audio_base64:
        stt_result = sarvam.speech_to_text(audio_base64=audio_base64, language_code=language_code)

        if not stt_result["success"]:
            return {"success": False, "error": "STT failed", "detail": stt_result.get("error", "Unknown error")}

        text = stt_result.get("transcribed_text", "")
        if not text:
            return {"success": False, "error": "No speech detected"}

    if not text:
        return {"success": False, "error": "No text or audio provided"}

    # Step 2: Chat completion for answer
    chat_response = sarvam.client.chat.completions(
        model="sarvam-105b",
        messages=[
            {"role": "system", "content": f"You are a helpful Sarvam AI voice coach. Answer concisely and encouragingly."},
            {"role": "user", "content": text}
        ]
    )

    answer_text = chat_response.choices[0].message.content

    # Step 3: Text-to-Speech
    tts_result = sarvam.text_to_speech(text=answer_text, language_code=language_code)

    return {
        "success": True,
        "transcribed_text": text if audio_base64 else text,
        "coach_answer": answer_text,
        "tts_result": tts_result,
        "language_code": language_code
    }


# =========================================================================
# Mini-Test Routes
# =========================================================================

@router.post("/tests/mini/", response_model=dict, summary="Conduct a mini-test")
def conduct_mini_test(
    topic: str = Body(...),
    difficulty: str = Body("medium"),
    num_questions: int = Body(5),
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Generate a mini-test/quiz using Sarvam AI."""

    test_data = sarvam.conduct_mini_test(topic=topic, difficulty=difficulty, num_questions=num_questions)

    cursor = get_db_connection().cursor()
    cursor.execute(
        "INSERT INTO test_scores (user_id, roadmap_id, task_id, score, max_score, percentage, feedback) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (1, None, None, None, None, None, json.dumps(test_data))
    )

    return {
        "test_id": None,
        "test": test_data,
        "message": f"Mini-test on '{topic}' at {difficulty} difficulty generated"
    }


@router.post("/tests/submit/", response_model=dict, summary="Submit test answers")
def submit_test(
    test_id: int = Body(...),
    answers: List[int] = Body(...),
    time_taken: int = Body(0),
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Submit test answers and get analysis."""
    # This would integrate with the test system
    # For now, return mock analysis

    return {
        "score": 4,
        "max_score": 5,
        "percentage": 80,
        "analysis": {
            "weak_areas": ["vocabulary"],
            "recommendations": ["Practice more vocabulary exercises"],
            "next_focus": "vocabulary"
        }
    }


# =========================================================================
# Resources Routes
# =========================================================================

@router.post("/resources/generate/", response_model=dict, summary="Generate skill resources")
def generate_resources(
    skill: str = Body(...),
    level: str = Body(...),
    category: str = Body(...),
    goals: str = Body(...),
    days: int = 7,
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Generate personalized resources for a skill category via Sarvam AI."""

    # Check cache first
    cursor = get_db_connection().cursor()
    skill_row = cursor.execute("SELECT id FROM skills WHERE name = ?", (skill,)).fetchone()

    if skill_row:
        cached = cursor.execute(
            "SELECT resources_json FROM skill_resources_cache WHERE skill_id = ? AND level = ? AND category = ?",
            (skill_row["id"], level, category)
        ).fetchone()

        if cached and cached["resources_json"]:
            return {"resources": json.loads(cached["resources_json"]), "cached": True}

    prompt = f"""
    Generate personalized learning resources for someone learning "{skill}" at "{level}" level.
    Category: {category}
    Goals: {goals}

    Provide:
    1. Daily tasks for {7} days (specific, actionable)
    2. Curated resource recommendations (books, videos, websites)
    3. YouTube search topics/queries
    4. Time estimates per task

    Format as JSON with keys: "daily_tasks", "resources", "youtube_topics", "total_estimated_hours".
    """

    from app.sarvam_services import SarvamServices
    sarvam = SarvamServices()
    response = sarvam.client.chat.completions(
        model="sarvam-105b",
        messages=[
            {"role": "system", "content": "You are a Sarvam AI assistant that generates personalized learning resources."},
            {"role": "user", "content": prompt}
        ]
    )

    resource_text = response.choices[0].message.content
    try:
        parsed = json.loads(resource_text)
    except json.JSONDecodeError:
        parsed = {"raw_resources": resource_text, "skill": skill}

    # Cache the result
    if skill_row:
        cursor = get_db_connection().cursor()
        cursor.execute(
            "INSERT OR REPLACE INTO skill_resources_cache (skill_id, level, category, resources_json, expires_at) VALUES (?, ?, ?, ?, datetime('now', '+7 days'))",
            (skill_row["id"], level, category, json.dumps(parsed))
        )
        conn = get_db_connection()
        conn.commit()

    return {
        "resources": parsed,
        "cached": False,
        "message": f"Resources generated for {skill}"
    }


# =========================================================================
# Translation Routes
# =========================================================================

@router.post("/translate/", response_model=dict, summary="Translate text")
def translate_content(
    content: str = Body(...),
    target_language: str = Body(...),
    source_language: str = Body("en"),
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Translate content using Sarvam Mayura translation."""
    result = sarvam.translate_text(text=content, target_language=target_language, source_language=source_language)
    return result


@router.post("/translate/roadmap/", response_model=dict, summary="Translate a roadmap")
def translate_roadmap_endpoint(
    roadmap_id: int = Body(...),
    target_language: str = Body(...),
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Translate a generated roadmap to an Indian language."""
    cursor = conn.cursor()
    roadmap_row = cursor.execute(
        "SELECT * FROM roadmaps WHERE id = ?", (roadmap_id,)
    ).fetchone()

    if not roadmap_row:
        raise HTTPException(status_code=404, detail="Roadmap not found")

    roadmap_dict = dict(roadmap_row)
    translated = sarvam.translate_roadmap(roadmap=roadmap_dict, target_language=target_language)

    return {
        "roadmap_id": roadmap_id,
        "original_roadmap": roadmap_dict,
        "translated_roadmap": translated,
        "target_language": target_language
    }


# =========================================================================
# Challenge Routes (LeetCode/HackerRank recommendations)
# =========================================================================

@router.post("/challenges/recommend/", response_model=dict, summary="Get challenge recommendations")
def recommend_challenges(
    skill: str = Body(...),
    level: str = Body(...),
    count: int = Body(3),
    solved_count: int = Body(0),
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Get personalized challenge recommendations via Sarvam AI."""

    challenge_data = sarvam.recommend_challenges(skill=skill, level=level, count=count)

    # Adjust difficulty based on solved count
    if solved_count > 5:
        level_for_display = "intermediate"
    elif solved_count > 2:
        level_for_display = "beginner-plus"
    else:
        level_for_display = "beginner"

    return {
        "challenges": challenge_data,
        "adjusted_level": level_for_display,
        "solved_count": solved_count,
        "message": f"Challenge recommendations for {skill}"
    }


# =========================================================================
# Search & Discovery
# =========================================================================

@router.get("/search/", response_model=dict, summary="Search skills, roadmaps, posts")
def search(
    q: str,
    type: str = "all",  # skills, roadmaps, posts, users
    limit: int = 20,
    conn=Depends(get_db)
):
    """Global search across the platform."""
    cursor = get_db_connection().cursor()

    results = {}

    if type in ["all", "skills"]:
        skills = cursor.execute(
            "SELECT * FROM skills WHERE name LIKE ? OR description LIKE ? LIMIT ?",
            (f"%{q}%", f"%{q}%", limit)
        ).fetchall()
        results["skills"] = [dict(s) for s in skills]

    if type in ["all", "posts"]:
        posts = cursor.execute(
            """SELECT sp.*, u.username FROM social_posts sp
               JOIN users u ON sp.user_id = u.id
               WHERE sp.title LIKE ? OR sp.description LIKE ?
               ORDER BY sp.created_at DESC LIMIT ?""",
            (f"%{q}%", f"%{q}%", limit)
        ).fetchall()
        results["posts"] = [dict(p) for p in posts]

    if type in ["all", "skills"]:
        skills = cursor.execute(
            "SELECT * FROM skills WHERE name LIKE ? OR description LIKE ? LIMIT ?",
            (f"%{q}%", f"%{q}%", limit)
        ).fetchall()
        results["skills"] = [dict(s) for s in skills]

    return {"query": q, "results": results}


# =========================================================================
# User Preferences
# =========================================================================

@router.get("/users/{user_id}/preferences", response_model=dict, summary="Get user preferences")
def get_preferences(user_id: int, conn=Depends(get_db)):
    """Get user preferences."""
    cursor = get_db_connection().cursor()

    prefs = cursor.execute(
        "SELECT * FROM user_preferences WHERE user_id = ?", (user_id,)
    ).fetchone()

    if not prefs:
        # Create default preferences
        cursor = get_db_connection().cursor()
        cursor.execute(
            "INSERT INTO user_preferences (user_id) VALUES (?)",
            (user_id,)
        )
        conn = get_db_connection()
        conn.commit()

        prefs = cursor.execute(
            "SELECT * FROM user_preferences WHERE user_id = ?", (user_id,)
        ).fetchone()

    return dict(prefs)


@router.put("/users/{user_id}/preferences", response_model=dict, summary="Update user preferences")
def update_preferences(
    user_id: int,
    theme: str = Body(None),
    language: str = Body(None),
    timezone: str = Body(None),
    email_notifications: bool = Body(None),
    push_notifications: bool = Body(None),
    streak_reminders: bool = Body(None),
    achievement_notifications: bool = Body(None),
    social_notifications: bool = Body(None),
    weekly_digest: bool = Body(None),
    daily_reminder_time: str = Body(None),
    public_profile: bool = Body(None),
    show_streak_publicly: bool = Body(None),
    show_badges_publicly: bool = Body(None),
    auto_play_audio: bool = Body(None),
    reduced_motion: bool = Body(None),
    high_contrast: bool = Body(None),
    font_size: str = Body(None),
    conn=Depends(get_db)
):
    """Update user preferences."""
    cursor = get_db_connection().cursor()

    updates = []
    params = []

    fields = {
        "theme": theme, "language": language, "timezone": timezone,
        "email_notifications": email_notifications, "push_notifications": push_notifications,
        "streak_reminders": streak_reminders, "achievement_notifications": achievement_notifications,
        "social_notifications": social_notifications, "weekly_digest": weekly_digest,
        "daily_reminder_time": daily_reminder_time, "public_profile": public_profile,
        "show_streak_publicly": show_streak_publicly, "show_badges_publicly": show_badges_publicly,
        "auto_play_audio": auto_play_audio, "reduced_motion": reduced_motion,
        "high_contrast": high_contrast, "font_size": font_size
    }

    for key, value in fields.items():
        if value is not None:
            updates.append(f"{key} = ?")
            params.append(value)

    if not updates:
        return {"message": "No fields to update"}

    params.append(user_id)
    params.append(datetime.utcnow().isoformat())

    cursor.execute(
        f"UPDATE user_preferences SET {', '.join(updates)}, updated_at = ? WHERE user_id = ?",
        params
    )

    conn = get_db_connection()
    conn.commit()

    return {"message": "Preferences updated successfully"}


# =========================================================================
# Helper Functions
# =========================================================================

def generate_roadmap_internal(skill: str, level: str, goals: str, days: int = 30, daily_minutes: int = 30) -> dict:
    """Generate a roadmap using Sarvam AI."""
    from app.sarvam_services import SarvamServices
    sarvam = SarvamServices()
    return sarvam.generate_roadmap(skill=skill, level=level, goals=goals, days=days)


# =========================================================================
# Health Check
# =========================================================================

@router.get("/health", response_model=dict, summary="Health check")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}