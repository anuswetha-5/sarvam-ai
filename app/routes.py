"""
API Routes for the Sarvam AI Skill-Learning Platform.

All endpoints related to Sarvam AI integrations, user management,
roadmaps, tasks, badges, vouchers, and social posters.
"""

import json
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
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
    username: str,
    email: str,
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
    user_id: int,
    skill: str,
    level: str,
    goals: str,
    days: int = 7,
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Generate a customized daily roadmap using Sarvam AI."""

    # Generate roadmap using Sarvam AI
    roadmap_data = sarvam.generate_roadmap(skill=skill, level=level, goals=goals, days=days)

    # Save roadmap to database
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO roadmaps (user_id, skill, level_param, title, description, is_active) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, skill, level, f"{skill} - {days}-Day Roadmap", goals, True)
    )
    roadmap_id = cursor.lastrowid
    conn.commit()

    # Create daily tasks based on roadmap (simple placeholder)
    # In a full implementation, we'd parse roadmap_data to create tasks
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

    # Save test to database
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO test_scores (user_id, roadmap_id, task_id, score, max_score, percentage, feedback) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (1, None, None, None, None, None, json.dumps(test_data))
    )
    conn.commit()

    return {
        "test_data": test_data,
        "message": f"Mini-test on '{topic}' at {difficulty} difficulty generated"
    }


@router.post("/tests/analyze/", response_model=dict, summary="Analyze test scores")
def analyze_scores(
    user_id: int,
    scores: list,
    skill: str,
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Analyze test scores and adapt future lessons."""

    analysis = sarvam.analyze_test_scores(scores=scores, skill=skill)

    # Save analysis to database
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
    poster_type: str,  # 'fitness', 'cooking', 'coding', 'general'
    canvas_data: Dict[str, Any],
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Generate a social media poster using HTML5 Canvas and Sarvam AI."""

    # Generate caption using Sarvam AI
    caption_data = sarvam.write_social_caption(
        theme=poster_type,
        skill=canvas_data.get("skill", "my skill"),
        streak=canvas_data.get("streak", 0)
    )

    # Create poster record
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
    text: str,
    language: str = "Hindi",
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Generate pronunciation audio using Sarvam TTS."""

    result = sarvam.tts_pronunciation(word=text, language=language)

    # Save voice log
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO voice_logs (user_id, audio_url, transcript) VALUES (?, ?, ?)",
        (user_id, f"audio_{user_id}.wav", text)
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

    # Save voice log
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
    content: str,
    target_language: str,
    source_language: str = "en",
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Translate content using Sarvam Mayura translation."""

    result = sarvam.translate_text(text=content, target_language=target_language, source_language=source_language)

    # Save translation log if needed
    # ...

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
    target_language: str,
    conn=Depends(get_db),
    sarvam=Depends(get_sarvam_services)
):
    """Translate a generated roadmap to an Indian language."""

    # Get the roadmap
    cursor = conn.cursor()
    roadmap_row = cursor.execute(
        "SELECT * FROM roadmaps WHERE id = ?", (roadmap_id,)
    ).fetchone()

    if not roadmap_row:
        raise HTTPException(status_code=404, detail="Roadmap not found")

    # Translate the roadmap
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

    # Check if badge exists
    badge_row = cursor.execute(
        "SELECT * FROM badges WHERE name = ?", (badge_name,)
    ).fetchone()

    if not badge_row:
        raise HTTPException(status_code=404, detail=f"Badge '{badge_name}' not found")

    # Check if already earned
    already_earned = cursor.execute(
        "SELECT id FROM user_badges WHERE user_id = ? AND badge_id = ?",
        (user_id, badge_row["id"])
    ).fetchone()

    if already_earned:
        return {"message": f"Badge '{badge_name}' already earned"}

    # Award the badge
    cursor.execute(
        "INSERT INTO user_badges (user_id, badge_id) VALUES (?, ?)",
        (user_id, badge_row["id"])
    )

    # Update user streak/points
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
    user_id: int,
    voucher_title: str,
    cost_points: int,
    conn=Depends(get_db)
):
    """Redeem a voucher using earned points."""

    cursor = conn.cursor()

    # Check user points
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

    # Create voucher record
    cursor.execute(
        "INSERT INTO vouchers (user_id, title, description, cost_points, redeemed) VALUES (?, ?, ?, ?, ?)",
        (user_id, voucher_title, f"Redeemed voucher: {voucher_title}", cost_points, True)
    )

    # Deduct points
    cursor.execute(
        "UPDATE users SET total_points = total_points - cost_points WHERE id = ?",
        (user_id,)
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
    user_id: int,
    conn=Depends(get_db)
):
    """Record a daily streak check-in."""
    cursor = conn.cursor()

    # Get current user data
    user_row = cursor.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()

    if not user_row:
        raise HTTPException(status_code=404, detail="User not found")

    from datetime import datetime, date
    today = date.today()
    last_active = user_row["last_active"]

    # Check if last active was yesterday or earlier
    if last_active:
        last_date = last_active.date() if hasattr(last_active, 'date') else last_active
        days_diff = (today - last_date).days
    else:
        days_diff = 999  # First time

    # Update streak
    if days_diff <= 1:
        # User checked in within 1-2 days - maintain or increment streak
        new_streak = user_row["streak_days"] + 1 if days_diff == 1 else user_row["streak_days"]
    else:
        # Streak broken, reset to 1
        new_streak = 1

    # Update user in database
    cursor.execute(
        "UPDATE users SET streak_days = ?, last_active = ?, total_points = total_points + 5 WHERE id = ?",
        (new_streak, datetime.utcnow().isoformat(), user_id)
    )
    conn.commit()

    # Award points for consistency
    total_points = user_row["total_points"] + 5

    # Check for badge upgrades (simplified - check streak milestones)
    # 3-day, 7-day, 30-day badges
    streak_badges = ["3-Day Streak", "7-Day Streak", "30-Day Streak"]
    earned_badge_names = [b["name"] for b in cursor.execute(
        "SELECT name FROM badges WHERE category = 'streak'"
    ).fetchall()]

    new_badges = [b for b in streak_badges if b not in earned_badge_names and new_streak >= int(b.split("-")[1].strip())]

    # Award new badges
    for badge_name in new_badges:
        # Check if badge exists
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
        "bonus_points": 5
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

    # Check streak-based badges
    streak_badges = cursor.execute("""
        SELECT b.* FROM badges b
        JOIN user_badges ub ON b.id = ub.badge_id
        WHERE ub.user_id = ? AND b.category = 'streak'
    """, (user_id,)).fetchall()

    earned_badge_ids = [b["id"] for b in streak_badges]

    # Check for pending streak badges
    all_streak_badges = cursor.execute(
        "SELECT * FROM badges WHERE category = 'streak'"
    ).fetchall()

    pending_badges = []
    for badge in all_streak_badges:
        if badge["id"] not in earned_badge_ids:
            # Check if user has met the requirement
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