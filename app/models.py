"""
SQLite database models for the Sarvam AI Skill-Learning Platform.

Models cover:
- Users, Skills, Custom Roadmaps
- Daily Tasks, Test Scores
- Generated Posters/Media, Badges, Vouchers
"""

import sqlite3
import json
import os
from datetime import datetime, date
from typing import Optional, List, Dict, Any


class Database:
    """Handles all SQLite database operations."""

    def __init__(self, db_path: str = "sarvam_platform.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        """Create all database tables if they don't exist."""
        cursor = self.conn.cursor()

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
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS roadmaps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                skill_id INTEGER,
                title TEXT NOT NULL,
                description TEXT,
                level TEXT DEFAULT 'beginner',
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (skill_id) REFERENCES skills(id)
            )
        """)

        # Daily tasks
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roadmap_id INTEGER NOT NULL,
                task_title TEXT NOT NULL,
                task_description TEXT,
                task_type TEXT DEFAULT 'general',  -- 'quiz', 'practice', 'creation', 'voice'
                completed BOOLEAN DEFAULT FALSE,
                completed_at TIMESTAMP,
                score INTEGER,
                test_result JSON,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (roadmap_id) REFERENCES roadmaps(id)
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
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (roadmap_id) REFERENCES roadmaps(id),
                FOREIGN KEY (task_id) REFERENCES daily_tasks(id)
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
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (badge_id) REFERENCES badges(id)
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
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # Social posters/media
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS social_posters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                poster_type TEXT NOT NULL,  -- 'fitness', 'cooking', 'coding', 'general'
                canvas_data JSON,  # HTML5 Canvas data/parameters
                image_url TEXT,
                shared_on TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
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
                rating INTEGER,  # User self-rating 1-5
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (task_id) REFERENCES daily_tasks(id)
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
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        self.conn.commit()
        print(f"Database initialized: {self.db_path}")