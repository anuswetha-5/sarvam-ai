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

    # Users table - enhanced
    cursor.execute("DROP TABLE IF EXISTS users")
    cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            display_name TEXT,
            avatar_url TEXT,
            skill_area TEXT NOT NULL DEFAULT 'general',
            theme TEXT DEFAULT 'dark',
            notifications_enabled BOOLEAN DEFAULT 1,
            daily_goal_minutes INTEGER DEFAULT 30,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            streak_days INTEGER DEFAULT 0,
            longest_streak INTEGER DEFAULT 0,
            total_points INTEGER DEFAULT 0,
            level INTEGER DEFAULT 1,
            xp INTEGER DEFAULT 0,
            xp_to_next_level INTEGER DEFAULT 1000
        )
    """)

    # Skills table - predefined skill categories
    cursor.execute("DROP TABLE IF EXISTS skills")
    cursor.execute("""
        CREATE TABLE skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            slug TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            icon TEXT,
            color TEXT,
            difficulty_level TEXT DEFAULT 'beginner',
            estimated_hours_to_basic INTEGER DEFAULT 50,
            estimated_hours_to_mastery INTEGER DEFAULT 500,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Seed default skills
    default_skills = [
        ('Spanish', 'spanish', 'language', 'Learn Spanish from basics to fluency', '🇪🇸', '#3b82f6', 'beginner', 80, 600),
        ('French', 'french', 'language', 'Learn French from basics to fluency', '🇫🇷', '#3b82f6', 'beginner', 80, 600),
        ('Japanese', 'japanese', 'language', 'Learn Japanese including hiragana, katakana, kanji', '🇯🇵', '#ef4444', 'beginner', 150, 1000),
        ('Korean', 'korean', 'language', 'Learn Korean including hangul', '🇰🇷', '#8b5cf6', 'beginner', 100, 800),
        ('Hindi', 'hindi', 'language', 'Learn Hindi including Devanagari script', '🇮🇳', '#f59e0b', 'beginner', 100, 800),
        ('Chinese (Mandarin)', 'chinese', 'language', 'Learn Mandarin Chinese including pinyin and characters', '🇨🇳', '#ef4444', 'beginner', 200, 1500),
        ('Fitness & Gym', 'fitness', 'fitness', 'Build strength, muscle, and endurance', '💪', '#ef4444', 'beginner', 30, 300),
        ('Yoga & Flexibility', 'yoga', 'fitness', 'Improve flexibility, balance, and mindfulness', '🧘', '#10b981', 'beginner', 20, 200),
        ('Running & Cardio', 'running', 'fitness', 'Build endurance and cardiovascular health', '🏃', '#f59e0b', 'beginner', 15, 150),
        ('Calisthenics', 'calisthenics', 'fitness', 'Master bodyweight exercises and skills', '🤸', '#8b5cf6', 'beginner', 40, 400),
        ('Home Cooking', 'cooking', 'cooking', 'Master everyday cooking techniques', '🍳', '#f59e0b', 'beginner', 20, 200),
        ('Baking & Pastry', 'baking', 'cooking', 'Master the art of baking and pastry', '🍰', '#ec4899', 'beginner', 30, 300),
        ('Meal Prep & Nutrition', 'nutrition', 'cooking', 'Learn healthy meal planning and prep', '🥗', '#10b981', 'beginner', 15, 100),
        ('Web Development', 'webdev', 'technical', 'Build modern web applications', '🌐', '#3b82f6', 'beginner', 100, 800),
        ('Python Programming', 'python', 'technical', 'Master Python from basics to advanced', '🐍', '#3b82f6', 'beginner', 60, 500),
        ('Data Science & ML', 'datascience', 'technical', 'Learn data analysis and machine learning', '📊', '#8b5cf6', 'intermediate', 150, 1000),
        ('Mobile Development', 'mobiledev', 'technical', 'Build iOS and Android apps', '📱', '#ec4899', 'intermediate', 100, 800),
        ('DevOps & Cloud', 'devops', 'technical', 'Master deployment and infrastructure', '☁️', '#6b7280', 'intermediate', 80, 600),
        ('Graphic Design', 'design', 'creative', 'Master visual design principles', '🎨', '#ec4899', 'beginner', 60, 500),
        ('Video Editing', 'videoediting', 'creative', 'Create professional videos', '🎬', '#8b5cf6', 'beginner', 40, 400),
        ('Music Production', 'music', 'creative', 'Produce and compose music', '🎵', '#f59e0b', 'beginner', 80, 600),
        ('Photography', 'photography', 'creative', 'Master digital photography', '📸', '#3b82f6', 'beginner', 30, 300),
        ('Writing & Blogging', 'writing', 'creative', 'Improve writing and build an audience', '✍️', '#10b981', 'beginner', 30, 200),
        ('Public Speaking', 'speaking', 'softskills', 'Master communication and presentations', '🎤', '#ef4444', 'beginner', 20, 150),
        ('Productivity & Time Management', 'productivity', 'softskills', 'Master focus and efficiency', '⚡', '#3b82f6', 'beginner', 15, 100),
        ('Financial Literacy', 'finance', 'softskills', 'Master personal finance and investing', '💰', '#10b981', 'beginner', 20, 150),
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO skills (name, slug, category, description, icon, color, difficulty_level, estimated_hours_to_basic, estimated_hours_to_mastery)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, default_skills)

    # Custom roadmaps
    cursor.execute("DROP TABLE IF EXISTS roadmaps")
    cursor.execute("""
        CREATE TABLE roadmaps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            skill_id INTEGER NOT NULL,
            skill_name TEXT NOT NULL,
            skill_category TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            level TEXT DEFAULT 'beginner',
            target_level TEXT DEFAULT 'intermediate',
            duration_days INTEGER DEFAULT 30,
            daily_minutes INTEGER DEFAULT 30,
            is_active BOOLEAN DEFAULT 1,
            progress_percent REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
        )
    """)

    # Daily tasks - skill-specific
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roadmap_id INTEGER NOT NULL,
            day_number INTEGER NOT NULL,
            task_title TEXT NOT NULL,
            task_description TEXT,
            task_type TEXT DEFAULT 'general', -- 'lesson', 'practice', 'quiz', 'project', 'reflection'
            estimated_minutes INTEGER DEFAULT 30,
            difficulty TEXT DEFAULT 'easy', -- 'easy', 'medium', 'hard'
            resources_json TEXT, -- JSON array of resource URLs
            completed BOOLEAN DEFAULT 0,
            completed_at TIMESTAMP,
            xp_earned INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (roadmap_id) REFERENCES roadmaps(id) ON DELETE CASCADE
        )
    """)

    # User skills - progress tracking
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            skill_id INTEGER NOT NULL,
            current_level TEXT DEFAULT 'beginner',
            xp INTEGER DEFAULT 0,
            total_practice_minutes INTEGER DEFAULT 0,
            streak_days INTEGER DEFAULT 0,
            longest_streak INTEGER DEFAULT 0,
            last_practiced TIMESTAMP,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE,
            UNIQUE(user_id, skill_id)
        )
    """)

    # Daily tasks completion
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS task_completions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            time_spent_minutes INTEGER DEFAULT 0,
            quality_rating INTEGER, -- 1-5
            notes TEXT,
            xp_earned INTEGER DEFAULT 0,
            FOREIGN KEY (task_id) REFERENCES daily_tasks(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Quiz results for adaptive learning
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            skill_id INTEGER,
            topic TEXT,
            difficulty TEXT,
            score INTEGER,
            max_score INTEGER,
            percentage REAL,
            weak_areas TEXT, -- JSON array
            recommendations TEXT, -- JSON
            taken_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE SET NULL
        )
    """)

    # Badges - expanded
    cursor.execute("DROP TABLE IF EXISTS badges")
    cursor.execute("""
        CREATE TABLE badges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            category TEXT NOT NULL, -- 'streak', 'milestone', 'skill', 'social', 'special'
            icon TEXT,
            color TEXT DEFAULT '#3b82f6',
            rarity TEXT DEFAULT 'common', -- 'common', 'rare', 'epic', 'legendary'
            points_reward INTEGER DEFAULT 0,
            requirement_type TEXT, -- 'streak', 'xp', 'tasks', 'streak_days', 'skills_mastered'
            requirement_value INTEGER,
            is_secret BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Seed default badges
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

    # User badges
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_badges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            badge_id INTEGER NOT NULL,
            earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            progress INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (badge_id) REFERENCES badges(id) ON DELETE CASCADE,
            UNIQUE(user_id, badge_id)
        )
    """)

    # Vouchers - expanded
    cursor.execute("DROP TABLE IF EXISTS vouchers")
    cursor.execute("""
        CREATE TABLE vouchers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT DEFAULT 'discount', -- 'discount', 'physical', 'digital', 'experience'
            discount_percent INTEGER,
            points_cost INTEGER DEFAULT 0,
            code TEXT,
            expires_at TIMESTAMP,
            max_uses INTEGER DEFAULT 1,
            used_count INTEGER DEFAULT 0,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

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

    # User vouchers
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_vouchers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            voucher_id INTEGER NOT NULL,
            acquired_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            redeemed_at TIMESTAMP,
            code_used TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (voucher_id) REFERENCES vouchers(id) ON DELETE CASCADE
        )
    """)

    # Daily check-ins
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily_checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            checkin_date DATE NOT NULL,
            checkin_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            streak_before INTEGER,
            streak_after INTEGER,
            points_earned INTEGER DEFAULT 5,
            mood_rating INTEGER, -- 1-5
            reflection TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            UNIQUE(user_id, checkin_date)
        )
    """)

    # Timetable entries
    cursor.execute("DROP TABLE IF EXISTS timetable_entries")
    cursor.execute("""
        CREATE TABLE timetable_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            day_of_week TEXT NOT NULL,
            task_type TEXT DEFAULT 'general',
            color TEXT DEFAULT '#3b82f6',
            completed BOOLEAN DEFAULT 0,
            reminder_enabled BOOLEAN DEFAULT 0,
            reminder_minutes_before INTEGER DEFAULT 15,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Social posts / shared milestones
    cursor.execute("DROP TABLE IF EXISTS social_posts")
    cursor.execute("""
        CREATE TABLE social_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            post_type TEXT NOT NULL, -- 'milestone', 'achievement', 'roadmap_complete', 'badge', 'custom'
            title TEXT NOT NULL,
            description TEXT,
            image_url TEXT,
            canvas_data TEXT, -- JSON for canvas reconstruction
            is_public BOOLEAN DEFAULT 1,
            likes_count INTEGER DEFAULT 0,
            shares_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Post likes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS post_likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES social_posts(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            UNIQUE(post_id, user_id)
        )
    """)

    # Post comments
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS post_comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES social_posts(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # User preferences
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_preferences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            theme TEXT DEFAULT 'dark',
            language TEXT DEFAULT 'en',
            timezone TEXT DEFAULT 'UTC',
            email_notifications BOOLEAN DEFAULT 1,
            push_notifications BOOLEAN DEFAULT 1,
            streak_reminders BOOLEAN DEFAULT 1,
            achievement_notifications BOOLEAN DEFAULT 1,
            social_notifications BOOLEAN DEFAULT 1,
            weekly_digest BOOLEAN DEFAULT 1,
            daily_reminder_time TEXT DEFAULT '09:00',
            public_profile BOOLEAN DEFAULT 1,
            show_streak_publicly BOOLEAN DEFAULT 1,
            show_badges_publicly BOOLEAN DEFAULT 1,
            auto_play_audio BOOLEAN DEFAULT 1,
            reduced_motion BOOLEAN DEFAULT 0,
            high_contrast BOOLEAN DEFAULT 0,
            font_size TEXT DEFAULT 'medium',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # User activity log (for analytics)
    cursor.execute("DROP TABLE IF EXISTS activity_log")
    cursor.execute("""
        CREATE TABLE activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            action_type TEXT NOT NULL,
            action_data TEXT, -- JSON
            xp_earned INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Skill resources cache (to avoid repeated AI calls)
    cursor.execute("DROP TABLE IF EXISTS skill_resources_cache")
    cursor.execute("""
        CREATE TABLE skill_resources_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skill_id INTEGER NOT NULL,
            level TEXT NOT NULL,
            category TEXT NOT NULL,
            resources_json TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE,
            UNIQUE(skill_id, level, category)
        )
    """)

    conn.commit()
    conn.close()
    print("Database initialized successfully")


def get_db_connection(db_path: str = "sarvam_platform.db") -> Connection:
    """Get a new database connection."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def get_db() -> Generator[sqlite3.Connection, None, None]:
    """FastAPI dependency that provides a database connection per request."""
    conn = get_db_connection()
    try:
        init_db()
        yield conn
    finally:
        conn.close()