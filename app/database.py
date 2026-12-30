"""
Database module for Sarvam AI Skill-Learning Platform.

Sets up SQLite database with all tables and provides dependency injection
for FastAPI routes.
"""

import sqlite3
from sqlite3 import Connection
from typing import Generator, Optional


def get_db_connection(db_path: str = "sarvam_platform.db") -> Connection:
    """Get a new database connection."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = "sarvam_platform.db") -> None:
    """Initialize the database with all required tables."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            skill_area TEXT NOT NULL DEFAULT 'general',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            streak_days INTEGER DEFAULT 0,
            total_points INTEGER DEFAULT 0,
            level INTEGER DEFAULT 1
        )
    """)

    # Skills table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            difficulty_level TEXT DEFAULT 'beginner',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Custom roadmaps
    cursor.execute("DROP TABLE IF EXISTS roadmaps")
    cursor.execute("""
        CREATE TABLE roadmaps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            skill TEXT,
            skill_id INTEGER,
            title TEXT NOT NULL,
            description TEXT,
            level TEXT DEFAULT 'beginner',
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE SET NULL
        )
    """)

    # Daily tasks
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roadmap_id INTEGER NOT NULL,
            task_title TEXT NOT NULL,
            task_description TEXT,
            task_type TEXT DEFAULT 'general',
            completed BOOLEAN DEFAULT FALSE,
            completed_at TIMESTAMP,
            score INTEGER,
            test_result JSON,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (roadmap_id) REFERENCES roadmaps(id) ON DELETE CASCADE
        )
    """)

    # Test scores
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS test_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            roadmap_id INTEGER,
            task_id INTEGER,
            score INTEGER,
            max_score INTEGER,
            percentage REAL,
            taken_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            feedback JSON,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (roadmap_id) REFERENCES roadmaps(id) ON DELETE SET NULL,
            FOREIGN KEY (task_id) REFERENCES daily_tasks(id) ON DELETE SET NULL
        )
    """)

    # Badges
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS badges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            category TEXT NOT NULL,
            required_streak INTEGER DEFAULT 0,
            required_score INTEGER DEFAULT 0,
            required_tasks INTEGER DEFAULT 0,
            icon TEXT,
            color TEXT DEFAULT "#3b82f6"
        )
    """)

    # User badges (junction table)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_badges (
            user_id INTEGER NOT NULL,
            badge_id INTEGER NOT NULL,
            earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, badge_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (badge_id) REFERENCES badges(id) ON DELETE CASCADE
        )
    """)

    # Vouchers/rewards
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vouchers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            cost_points INTEGER DEFAULT 0,
            redeemed BOOLEAN DEFAULT FALSE,
            redeemed_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Social posters/media
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS social_posters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            poster_type TEXT NOT NULL,
            canvas_data JSON,
            image_url TEXT,
            shared_on TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Voice logs/check-ins
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS voice_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            audio_url TEXT NOT NULL,
            transcript TEXT,
            task_id INTEGER,
            rating INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (task_id) REFERENCES daily_tasks(id) ON DELETE SET NULL
        )
    """)

    # Sarvam API usage logs
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS api_usage_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            api_endpoint TEXT NOT NULL,
            model_name TEXT,
            tokens_used INTEGER,
            response_summary TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        )
    """)

    conn.commit()
    conn.close()
    print(f"Database initialized successfully at {db_path}")


def get_db() -> Generator[sqlite3.Connection, None, None]:
    """
    FastAPI dependency that provides a database connection per request.

    Yields a connection that is automatically closed after the request.
    """
    import os
    db_path = os.environ.get("DATABASE_URL", "sarvam_platform.db")
    conn = get_db_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()