"""
API Routes for the Sarvam AI Skill-Learning Platform.

All endpoints related to Sarvam AI integrations, user management,
roadmaps, tasks, badges, vouchers, and social posters.
"""

import json
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Body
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


@router.post("/users/", response_model=dict, summary="Create a new user")
def create_user(
    username: str = Body(...),
    email: str = Body(...),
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
        "INSERT INTO users (username, email, skill_area) VALUES (?, ?, ?)",
        (username, email, skill_area)
    )
    user_id = cursor.lastrowid
    conn.commit()

    return {
        "id": user_id,
        "username": username,
        "skill_area": skill_area,
        "streak_days": 0,
        "total_points": 0,
        "level": 1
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
        SELECT b.* FROM badges b
        JOIN user_badges ub ON b.id = ub.badge_id
        WHERE ub.user_id = ?
    """, (user_id,)).fetchall()

    # Get vouchers
    vouchers = cursor.execute(
        "SELECT * FROM vouchers WHERE user_id = ?", (user_id,)
    ).fetchall()

    return {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "skill_area": user["skill_area"],
        "streak_days": user["streak_days"],
        "total_points": user["total_points"],
        "level": user["level"],
        "last_active": user["last_active"],
        "earned_badges": [
            {"id": b["id"], "name": b["name"], "description": b["description"]}
            for b in earned_badges
        ],
        "vouchers": [
            {"id": v["id"], "title": v["title"], "cost_points": v["cost_points"], "redeemed": v["redeemed"]}
            for v in vouchers
        ]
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

    return {
        "id": roadmap_row["id"],
        "user_id": roadmap_row["user_id"],
        "skill": roadmap_row["skill"],
        "level": roadmap_row["level_param"],
        "title": roadmap_row["title"],
        "description": roadmap_row["description"],
        "is_active": roadmap_row["is_active"],
        "created_at": roadmap_row["created_at"]
    }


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


# =========================================================================
# Mini-Test Routes
# =========================================================================

@router.post("/tests/mini/", response_model=dict, summary="Conduct a mini-test")
def conduct_mini_test(
    topic: str,
    difficulty: str = "medium",
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Conduct a mini-test/quiz using Sarvam AI."""

    test_data = sarvam.conduct_mini_test(topic=topic, difficulty=difficulty)

    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO test_scores (user_id, score, max_score, percentage, feedback) VALUES (?, ?, ?, ?, ?)",
        (1, None, None, None, json.dumps(test_data))
    )
    conn.commit()

    return {
        "test_data": test_data,
        "message": f"Mini-test on '{topic}' at {difficulty} difficulty generated"
    }


@router.post("/tests/analyze/", response_model=dict, summary="Analyze test scores")
def analyze_scores(
    user_id: int,
    scores: List[dict],
    skill: str,
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Analyze test scores and adapt future lessons."""

    analysis = sarvam.analyze_test_scores(scores=scores, skill=skill)

    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO test_scores (user_id, score, max_score, percentage, feedback) VALUES (?, ?, ?, ?, ?)",
        (user_id, 0, 0, 0, json.dumps(analysis))
    )
    conn.commit()

    return {
        "analysis": analysis,
        "message": "Test scores analyzed and adaptive recommendations generated"
    }


# =========================================================================
# Social Poster / Canvas Routes
# =========================================================================

@router.post("/posters/", response_model=dict, summary="Generate a social poster")
def generate_poster(
    user_id: int,
    poster_type: str,
    canvas_data: Dict[str, Any],
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Generate a social media poster using HTML5 Canvas and Sarvam AI."""

    caption_data = sarvam.write_social_caption(
        theme=poster_type,
        skill=canvas_data.get("skill", "my skill"),
        streak=canvas_data.get("streak", 0)
    )

    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO social_posters (user_id, title, description, poster_type, canvas_data) VALUES (?, ?, ?, ?, ?)",
        (user_id, f"{poster_type.title()} Milestone", canvas_data.get("description", ""),
         poster_type, json.dumps(canvas_data))
    )
    poster_id = cursor.lastrowid
    conn.commit()

    return {
        "poster_id": poster_id,
        "caption_options": caption_data,
        "poster_type": poster_type,
        "message": "Social poster generated with AI caption"
    }


@router.get("/posters/{poster_id}", response_model=dict, summary="Get a poster")
def get_poster(poster_id: int, conn=Depends(get_db)):
    """Get a specific poster by ID."""
    cursor = conn.cursor()
    poster_row = cursor.execute(
        "SELECT * FROM social_posters WHERE id = ?", (poster_id,)
    ).fetchone()

    if not poster_row:
        raise HTTPException(status_code=404, detail="Poster not found")

    return {
        "id": poster_row["id"],
        "user_id": poster_row["user_id"],
        "title": poster_row["title"],
        "poster_type": poster_row["poster_type"],
        "canvas_data": poster_row["canvas_data"],
        "image_url": poster_row["image_url"],
        "shared_on": poster_row["shared_on"],
        "created_at": poster_row["created_at"]
    }


# =========================================================================
# TTS Routes
# =========================================================================

@router.post("/tts/pronounce/", response_model=dict, summary="Text to speech pronunciation")
def tts_pronounce(
    text: str = Body(...),
    language: str = Body(default="Hindi"),
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Generate pronunciation audio using Sarvam TTS."""

    result = sarvam.tts_pronunciation(word=text, language=language)

    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO voice_logs (user_id, audio_url, transcript) VALUES (?, ?, ?)",
        (1, f"audio_1.wav", text)
    )
    conn.commit()

    return {
        "success": result.get("success", False),
        "audio_result": result.get("audio_result", {}),
        "word": result.get("word", text),
        "language": result.get("language", language)
    }


# =========================================================================
# STT Routes
# =========================================================================

@router.post("/stt/checkin/", response_model=dict, summary="Voice check-in via STT")
def voice_checkin(
    user_id: int,
    audio_base64: str,
    expected_answer: str,
    language_code: str = "en-IN",
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Speech-to-text for voice check-ins."""

    result = sarvam.stt_voice_checkin(
        audio_base64=audio_base64,
        expected_answer=expected_answer,
        language_code=language_code
    )

    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO voice_logs (user_id, audio_url, transcript, task_id) VALUES (?, ?, ?, ?)",
        (user_id, f"audio_{user_id}.wav", result.get("transcribed_text", ""), None)
    )
    conn.commit()

    return {
        "success": result.get("success", False),
        "transcribed_text": result.get("transcribed_text", ""),
        "similarity_score": result.get("similarity_score", 0),
        "passed": result.get("passed", False),
        "language_code": result.get("language_code", language_code)
    }


# =========================================================================
# Translation Routes
# =========================================================================

@router.post("/translate/", response_model=dict, summary="Translate text/roadmap")
def translate_content(
    content: str = Body(...),
    target_language: str = Body(...),
    source_language: str = "en",
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Translate content using Sarvam Mayura translation."""

    result = sarvam.translate_text(text=content, target_language=target_language, source_language=source_language)

    return {
        "success": result.get("success", False),
        "original_text": result.get("original_text", content),
        "target_language": result.get("target_language", target_language),
        "translated_text": result.get("translated_text", ""),
        "language_name": result.get("language_name", target_language)
    }


@router.post("/translate/roadmap/", response_model=dict, summary="Translate a roadmap")
def translate_roadmap_endpoint(
    roadmap_id: int,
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
# Badge & Voucher Routes
# =========================================================================

@router.post("/badges/earn/", response_model=dict, summary="Earn a badge")
def earn_badge(
    user_id: int,
    badge_name: str,
    conn=Depends(get_db)
):
    """Record a badge earned by a user."""

    cursor = conn.cursor()

    badge_row = cursor.execute(
        "SELECT * FROM badges WHERE name = ?", (badge_name,)
    ).fetchone()

    if not badge_row:
        raise HTTPException(status_code=404, detail=f"Badge '{badge_name}' not found")

    already_earned = cursor.execute(
        "SELECT id FROM user_badges WHERE user_id = ? AND badge_id = ?",
        (user_id, badge_row["id"])
    ).fetchone()

    if already_earned:
        return {"message": f"Badge '{badge_name}' already earned"}

    cursor.execute(
        "INSERT INTO user_badges (user_id, badge_id) VALUES (?, ?)",
        (user_id, badge_row["id"])
    )

    cursor.execute(
        "UPDATE users SET total_points = total_points + 10, streak_days = greatest(streak_days, 1) WHERE id = ?",
        (user_id,)
    )

    conn.commit()

    return {
        "message": f"Badge '{badge_name}' earned!",
        "badge_name": badge_name,
        "points_earned": 10,
        "new_streak": badge_row["required_streak"] if badge_row["required_streak"] else 1
    }


@router.post("/vouchers/redeem/", response_model=dict, summary="Redeem a voucher")
def redeem_voucher(
    user_id: int = Body(...),
    voucher_title: str = Body(...),
    cost_points: int = Body(...),
    conn=Depends(get_db)
):
    """Redeem a voucher using earned points."""

    cursor = conn.cursor()

    user_row = cursor.execute(
        "SELECT total_points FROM users WHERE id = ?", (user_id,)
    ).fetchone()

    if not user_row:
        raise HTTPException(status_code=404, detail="User not found")

    if user_row["total_points"] < cost_points:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient points. You have {user_row['total_points']}, need {cost_points}"
        )

    cursor.execute(
        "INSERT INTO vouchers (user_id, title, description, cost_points, redeemed) VALUES (?, ?, ?, ?, ?)",
        (user_id, voucher_title, f"Redeemed voucher: {voucher_title}", cost_points, True)
    )

    cursor.execute(
        "UPDATE users SET total_points = total_points - ? WHERE id = ?",
        (cost_points, user_id)
    )

    conn.commit()

    return {
        "message": f"Voucher '{voucher_title}' redeemed successfully!",
        "voucher_title": voucher_title,
        "points_deducted": cost_points,
        "remaining_points": user_row["total_points"] - cost_points
    }


# =========================================================================
# Streak & Progress Routes
# =========================================================================

@router.post("/streak/checkin/", response_model=dict, summary="Daily check-in")
def daily_checkin(
    request: Dict[str, Any] = Body(...),
    conn=Depends(get_db)
):
    """Record a daily streak check-in."""
    user_id = request.get("user_id", 1)
    cursor = conn.cursor()

    user_row = cursor.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()

    if not user_row:
        raise HTTPException(status_code=404, detail="User not found")

    from datetime import datetime, date
    today = date.today()
    last_active = user_row["last_active"]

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

    cursor.execute(
        "UPDATE users SET streak_days = ?, last_active = ?, total_points = total_points + 5 WHERE id = ?",
        (new_streak, datetime.utcnow().isoformat(), user_id)
    )
    conn.commit()

    total_points = user_row["total_points"] + 5

    # Check for streak badges
    streak_badges = ["3-Day Streak", "7-Day Streak", "30-Day Streak"]
    earned_badge_names = [b["name"] for b in cursor.execute(
        "SELECT name FROM badges WHERE category = 'streak'"
    ).fetchall()]

    new_badges = [b for b in streak_badges if b not in earned_badge_names and new_streak >= int(b.split("-")[1].strip())]

    for badge_name in new_badges:
        badge_row = cursor.execute(
            "SELECT * FROM badges WHERE name = ?", (badge_name,)
        ).fetchone()
        if badge_row:
            cursor.execute(
                "INSERT INTO user_badges (user_id, badge_id) VALUES (?, ?)",
                (user_id, badge_row["id"])
            )

    return {
        "message": "Daily check-in recorded!",
        "streak_days": new_streak,
        "total_points": total_points,
        "streak_continued": days_diff <= 1,
        "bonus_points": 5,
        "new_badges": new_badges
    }


@router.get("/streak/status/{user_id}", response_model=dict, summary="Get streak status")
def get_streak_status(
    user_id: int,
    conn=Depends(get_db)
):
    """Get user's current streak and progress."""
    cursor = conn.cursor()
    user_row = cursor.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()

    if not user_row:
        raise HTTPException(status_code=404, detail="User not found")

    streak_badges = cursor.execute("""
        SELECT b.* FROM badges b
        JOIN user_badges ub ON b.id = ub.badge_id
        WHERE ub.user_id = ? AND b.category = 'streak'
    """, (user_id,)).fetchall()

    earned_badge_ids = [b["id"] for b in streak_badges]

    all_streak_badges = cursor.execute(
        "SELECT * FROM badges WHERE category = 'streak'"
    ).fetchall()

    pending_badges = []
    for badge in all_streak_badges:
        if badge["id"] not in earned_badge_ids:
            req_streak = badge["required_streak"] or 0
            user_streak = user_row["streak_days"]
            if user_streak >= req_streak:
                pending_badges.append({
                    "id": badge["id"],
                    "name": badge["name"],
                    "description": badge["description"],
                    "required_streak": req_streak,
                    "met": True
                })
            else:
                pending_badges.append({
                    "id": badge["id"],
                    "name": badge["name"],
                    "description": badge["description"],
                    "required_streak": req_streak,
                    "met": False,
                    "remaining": req_streak - user_streak
                })

    return {
        "user_id": user_id,
        "current_streak": user_row["streak_days"],
        "total_points": user_row["total_points"],
        "level": user_row["level"],
        "pending_streak_badges": pending_badges,
        "next_badge_threshold": max(
            [b["required_streak"] for b in all_streak_badges if b["id"] not in earned_badge_ids]
            or [0]
        )
    }


# =========================================================================
# Resources Routes (personalized skill resources via sarvam-105b)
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

    prompt = f"""
    Generate personalized learning resources for someone learning "{skill}" at "{level}" level.
    Category: {category}
    Goals: {goals}

    Provide:
    1. Daily tasks for {days} days (specific, actionable)
    2. Curated resource recommendations (books, videos, websites)
    3. YouTube search topics/queries
    4. Time estimates per task

    Format as JSON with keys: "daily_tasks", "resources", "youtube_topics", "total_estimated_hours".
    """

    response = sarvam.client.chat.completions(
        model="sarvam-105b",
        messages=[
            {"role": "system", "content": "You are a Sarvam AI assistant that generates personalized learning resources."},
            {"role": "user", "content": prompt}
        ]
    )

    resource_text = response.choices[0].message.content
    if not resource_text:
        resource_text = '{"raw_resources": "Failed to generate resources", "skill": "' + skill + '"}'
    try:
        parsed = json.loads(resource_text)
    except json.JSONDecodeError:
        parsed = {"raw_resources": resource_text, "skill": skill}

    return {
        "skill": skill,
        "level": level,
        "category": category,
        "resources": parsed,
        "message": f"Resources generated for {skill}"
    }


# =========================================================================
# Challenge Routes (LeetCode/HackerRank recommendations)
# =========================================================================

@router.post("/challenges/recommend/", response_model=dict, summary="Get challenge recommendations")
def recommend_challenges(
    skill: str = Body(...),
    level: str = Body(...),
    count: int = 3,
    solved_count: int = 0,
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
# Timetable Routes
# =========================================================================

@router.get("/timetable/{user_id}", response_model=dict, summary="Get today's timetable")
def get_timetable(user_id: int, conn=Depends(get_db)):
    """Get today's timetable entries for a user."""
    cursor = conn.cursor()

    # Check if timetable table exists
    table_exists = cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='timetable_entries'"
    ).fetchone()

    if not table_exists:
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
                completed BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        conn.commit()

    from datetime import datetime
    today_name = datetime.now().strftime("%A")

    entries = cursor.execute(
        "SELECT * FROM timetable_entries WHERE user_id = ? AND day_of_week = ? ORDER BY start_time",
        (user_id, today_name)
    ).fetchall()

    return {
        "user_id": user_id,
        "day_of_week": today_name,
        "entries": [
            {
                "id": e["id"],
                "title": e["title"],
                "description": e["description"],
                "start_time": e["start_time"],
                "end_time": e["end_time"],
                "task_type": e["task_type"],
                "completed": bool(e["completed"])
            }
            for e in entries
        ]
    }


@router.post("/timetable/", response_model=dict, summary="Create timetable entry")
def create_timetable_entry(
    user_id: int,
    title: str,
    description: str,
    start_time: str,
    end_time: str,
    day_of_week: str,
    task_type: str = "general",
    conn=Depends(get_db)
):
    """Create a timetable entry."""
    cursor = conn.cursor()

    # Ensure table exists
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
            completed BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    cursor.execute(
        "INSERT INTO timetable_entries (user_id, title, description, start_time, end_time, day_of_week, task_type) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_id, title, description, start_time, end_time, day_of_week, task_type)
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
# Voice Coach Route (STT -> Chat -> TTS)
# =========================================================================

@router.post("/voice-coach/", response_model=dict, summary="Ask voice coach")
def voice_coach(
    user_id: int,
    audio_base64: str,
    language_code: str = "en-IN",
    skill: str = "general",
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Voice Coach: STT -> Chat -> TTS pipeline."""

    # Step 1: Speech-to-Text
    stt_result = sarvam.speech_to_text(audio_base64=audio_base64, language_code=language_code)

    if not stt_result["success"]:
        return {"success": False, "error": "STT failed", "detail": stt_result.get("error", "Unknown error")}

    transcribed_text = stt_result.get("transcribed_text", "")
    if not transcribed_text:
        return {"success": False, "error": "No speech detected"}

    # Step 2: Chat completion for answer
    chat_response = sarvam.client.chat.completions(
        model="sarvam-105b",
        messages=[
            {"role": "system", "content": f"You are a helpful Sarvam AI voice coach for learning {skill}. Answer concisely and encouragingly."},
            {"role": "user", "content": transcribed_text}
        ]
    )

    answer_text = chat_response.choices[0].message.content

    # Step 3: Text-to-Speech
    tts_result = sarvam.text_to_speech(text=answer_text, language_code=language_code)

    # Save voice log
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO voice_logs (user_id, audio_url, transcript, task_id) VALUES (?, ?, ?, ?)",
        (user_id, f"voice_coach_{user_id}.wav", transcribed_text, None)
    )
    conn.commit()

    return {
        "success": True,
        "transcribed_text": transcribed_text,
        "coach_answer": answer_text,
        "tts_result": tts_result,
        "language_code": language_code
    }