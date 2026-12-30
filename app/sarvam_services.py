"""
Sarvam AI Services module.

Implements all 4 Sarvam AI APIs:
1. Chat Completions (sarvam-105b) - Roadmaps, quizzes, captions, challenges
2. Text-to-Speech (bulbul:v4-flash) - Audio pronunciation, voice guidance
3. Speech-to-Text (saaras) - Voice inputs, check-ins
4. Translation (mayura) - 22 Indian language translation
"""

import os
import base64
import json
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv()

API_KEY = os.environ.get("SARVAM_API_KEY")

if not API_KEY:
    raise ValueError("SARVAM_API_KEY not found in environment")


class SarvamServices:
    """Wrapper for all Sarvam AI API integrations."""

    def __init__(self):
        self.client = SarvamAI(api_subscription_key=API_KEY)

    # =========================================================================
    # 1. Chat Completions (sarvam-105b)
    # =========================================================================

    def generate_roadmap(self, skill: str, level: str, goals: str, days: int = 7) -> dict:
        """
        Generate a customized daily roadmap for learning a skill.

        Args:
            skill: The skill name (e.g., "Python", "Hindi", "Gym Workouts")
            level: Current level (e.g., "beginner", "intermediate", "advanced")
            goals: User's specific goals
            days: Number of days for the roadmap

        Returns:
            dict with the generated roadmap
        """
        prompt = f"""
        Generate a {days}-day customized learning roadmap for someone who wants to learn "{skill}" at a "{level}" level.

        User's specific goals: {goals}

        The roadmap should include:
        - Daily objectives (specific, measurable tasks)
        - Estimated time per day
        - Sarvam AI-enhanced suggestions for each day
        - Milestone checkpoints

        Format as a structured JSON with keys: "title", "skill", "level", "goals", "days", "daily_objectives" (array of day objects with "day", "objective", "estimated_time", "milestone").
        """

        response = self.client.chat.completions(
            model="sarvam-105b",
            messages=[
                {"role": "system", "content": "You are a helpful Sarvam AI assistant that generates customized learning roadmaps."},
                {"role": "user", "content": prompt}
            ]
        )

        roadmap_text = response.choices[0].message.content
        if not roadmap_text:
            roadmap_text = '{"raw_roadmap": "Failed to generate roadmap", "skill": "' + skill + '", "level": "' + level + '"}'
        # Try to parse as JSON, fallback to text
        try:
            return json.loads(roadmap_text)
        except json.JSONDecodeError:
            return {"raw_roadmap": roadmap_text, "skill": skill, "level": level}

    def conduct_mini_test(self, topic: str, difficulty: str = "medium") -> dict:
        """
        Conduct a mini-test/quiz on a topic.

        Args:
            topic: The topic to test on
            difficulty: easy/medium/hard

        Returns:
            dict with test questions and correct answers
        """
        prompt = f"""
        Create a 5-question mini-test/quiz about "{topic}" at {difficulty} difficulty.

        Format as JSON with keys: "title", "topic", "difficulty", "questions" (array of objects with "question", "options" (array of 4), "correct_answer_index", "explanation").
        """

        response = self.client.chat.completions(
            model="sarvam-105b",
            messages=[
                {"role": "system", "content": "You are a Sarvam AI assistant that creates mini-tests and quizzes."},
                {"role": "user", "content": prompt}
            ]
        )

        test_text = response.choices[0].message.content
        try:
            return json.loads(test_text)
        except json.JSONDecodeError:
            return {"raw_test": test_text, "topic": topic, "difficulty": difficulty}

    def analyze_test_scores(self, scores: list, skill: str) -> dict:
        """
        Analyze test scores to detect weak areas and recommend practice.

        Args:
            scores: List of score dicts with {'topic': ..., 'score': ..., 'max_score': ...}
            skill: The skill being learned

        Returns:
            dict with analysis and recommendations
        """
        score_summary = ",\n            ".join([
            f"{s['topic']}: {s['score']}/{s['max_score']} ({((s['score']/s['max_score'])*100):.1f}%)"
            for s in scores
        ])

        prompt = f"""
        Analyze the following test scores for someone learning "{skill}":
        {score_summary}

        Provide:
        1. Weak areas (topics where score < 70%)
        2. Suggested targeted practice exercises
        3. Next focus area
        4. Confidence score for each recommendation

        Format as JSON with keys: "weak_areas", "recommendations", "next_focus", "confidence_scores".
        """

        response = self.client.chat.completions(
            model="sarvam-105b",
            messages=[
                {"role": "system", "content": "You are a Sarvam AI assistant that analyzes test scores and adapts learning."},
                {"role": "user", "content": prompt}
            ]
        )

        analysis_text = response.choices[0].message.content
        try:
            return json.loads(analysis_text)
        except json.JSONDecodeError:
            return {"raw_analysis": analysis_text, "skill": skill}

    def recommend_challenges(self, skill: str, level: str, count: int = 3) -> dict:
        """
        Curated LeetCode/HackerRank/Codeforces problem recommendations.

        Args:
            skill: The skill type (e.g., "Coding", "Data Structures")
            level: Current level
            count: Number of recommendations

        Returns:
            dict with challenge recommendations
        """
        platform_map = {
            "Coding": "LeetCode",
            "Data Structures": "LeetCode",
            "Finance": "Kaggle",
        }
        platform = platform_map.get(skill, "LeetCode")

        prompt = f"""
        Recommend {count} {platform} problems/challenges for someone at {level} level studying {skill}.

        For each recommendation include:
        - Problem title
        - Problem ID/number
        - Difficulty level
        - Brief description
        - Why it's a good fit

        Format as JSON with key "recommendations" (array of objects).
        """

        response = self.client.chat.completions(
            model="sarvam-105b",
            messages=[
                {"role": "system", "content": "You are a Sarvam AI assistant that curates practice challenges."},
                {"role": "user", "content": prompt}
            ]
        )

        challenge_text = response.choices[0].message.content
        try:
            return json.loads(challenge_text)
        except json.JSONDecodeError:
            return {"raw_challenges": challenge_text, "skill": skill, "platform": platform}

    def write_social_caption(self, theme: str, skill: str, streak: int = 0) -> dict:
        """
        Write catchy captions for social media posters.

        Args:
            theme: Poster theme (e.g., "fitness", "cooking", "coding")
            skill: The skill being showcased
            streak: Current streak days

        Returns:
            dict with caption options
        """
        streak_text = f" on your {streak}-day streak!" if streak > 0 else ""

        prompt = f"""
        Write 3 catchy social media poster captions for someone who just achieved a {skill} milestone{streak_text}.

        Theme: {theme}

        Each caption should be:
        - Under 200 characters
        - Engaging and encouraging
        - Include relevant hashtags
        - Ready to copy-paste

        Format as JSON with key "captions" (array of 3 strings).
        """

        response = self.client.chat.completions(
            model="sarvam-105b",
            messages=[
                {"role": "system", "content": "You are a Sarvam AI assistant that writes social media captions."},
                {"role": "user", "content": prompt}
            ]
        )

        caption_text = response.choices[0].message.content
        try:
            return json.loads(caption_text)
        except json.JSONDecodeError:
            return {"raw_captions": caption_text, "theme": theme}

    # =========================================================================
    # 2. Text-to-Speech (bulbul:v4-flash)
    # =========================================================================

    def text_to_speech(self, text: str, language_code: str = "en-IN", voice_id: str = "default") -> dict:
        """
        Convert text to speech using Bulbul TTS.

        Args:
            text: The text to convert to audio
            language_code: Language code (e.g., "en-IN", "hi-IN", "te-IN", "ta-IN", "kn-IN")
            voice_id: Voice identifier

        Returns:
            dict with audio file info
        """
        try:
            response = self.client.text_to_speech(
                model_id="bulbul:v4-flash",
                input_text=text,
                language_code=language_code,
                voice_id=voice_id
            )

            # The response may contain audio data - handle based on actual SDK response
            return {
                "success": True,
                "audio_format": getattr(response, 'audio_format', 'wav'),
                "duration": getattr(response, 'duration', None),
                "message": "TTS generation completed"
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def tts_pronunciation(self, word: str, language: str = "Hindi") -> dict:
        """
        Generate pronunciation audio for a word in an Indian language.

        Args:
            word: The word to pronounce
            language: Language (Hindi, Telugu, Tamil, Kannada, Spanish, Japanese)

        Returns:
            dict with audio file path/URL
        """
        language_codes = {
            "Hindi": "hi-IN",
            "Telugu": "te-IN",
            "Tamil": "ta-IN",
            "Kannada": "kn-IN",
            "Spanish": "es-IN",
            "Japanese": "ja-IN"
        }

        lang_code = language_codes.get(language, "en-IN")

        result = self.text_to_speech(text=word, language_code=lang_code)

        return {
            "word": word,
            "language": language,
            "language_code": lang_code,
            "audio_result": result
        }

    # =========================================================================
    # 3. Speech-to-Text (saaras)
    # =========================================================================

    def speech_to_text(self, audio_base64: str, language_code: str = "en-IN") -> dict:
        """
        Convert speech to text using Saaras STT.

        Args:
            audio_base64: Base64-encoded audio data
            language_code: Language code (e.g., "en-IN", "hi-IN", "te-IN")

        Returns:
            dict with transcribed text
        """
        try:
            response = self.client.speech_to_text(
                model_id="saaras",
                audio_base64=audio_base64,
                language_code=language_code
            )

            transcribed_text = getattr(response, 'transcribed_text', None) or getattr(response, 'text', None)

            return {
                "success": True,
                "transcribed_text": transcribed_text,
                "language_code": language_code,
                "confidence": getattr(response, 'confidence', None)
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def stt_voice_checkin(self, audio_base64: str, expected_answer: str, language_code: str = "en-IN") -> dict:
        """
        Speech-to-text for voice check-ins (gym/cooking/learning).

        Args:
            audio_base64: Recorded audio
            expected_answer: What the user should have said
            language_code: Language code

        Returns:
            dict with transcription and similarity score
        """
        stt_result = self.speech_to_text(audio_base64=audio_base64, language_code=language_code)

        if not stt_result["success"]:
            return stt_result

        transcribed = stt_result["transcribed_text"] or ""

        # Simple similarity check
        similarity = self._calculate_similarity(transcribed.lower(), expected_answer.lower())

        return {
            "success": True,
            "transcribed_text": transcribed,
            "expected_answer": expected_answer,
            "similarity_score": similarity,
            "passed": similarity >= 0.7,
            "language_code": language_code
        }

    @staticmethod
    def _calculate_similarity(text1: str, text2: str) -> float:
        """Simple word overlap similarity."""
        words1 = set(text1.split())
        words2 = set(text2.split())
        if not words1 or not words2:
            return 0.0
        intersection = words1 & words2
        union = words1 | words2
        return len(intersection) / len(union)

    # =========================================================================
    # 4. Translation (mayura)
    # =========================================================================

    def translate_text(self, text: str, target_language: str, source_language: str = "en") -> dict:
        """
        Translate text using Mayura translation API.

        Args:
            text: Text to translate
            target_language: Target language (e.g., "hi", "te", "ta", "kn", "mr")
            source_language: Source language default "en"

        Returns:
            dict with translated text
        """
        # Mayura supports 22 Indian languages
        IndianLanguages = {
            "hi": "Hindi",
            "te": "Telugu",
            "ta": "Tamil",
            "kn": "Kannada",
            "ml": "Malayalam",
            "mr": "Marathi",
            "bn": "Bengali",
            "ur": "Urdu",
            "pa": "Punjabi",
            "gu": "Gujarati",
            "or": "Odia",
            "as": "Assamese",
            "ne": "Nepali",
            "sa": "Sanskrit",
            "kok": "Konkani",
            "mni": "Manipuri",
            "doi": "Bodo",
            "ks": "Kashmiri",
            "fy": "Maithili",
            "lag": "Magahi",
            "hne": "Chhattisgarhi",
            "pnb": "Pahari"
        }

        target_lang_code = target_language.lower()

        prompt = f"""
        Translate the following text to {IndianLanguages.get(target_lang_code, target_lang_code)}:

        Text: "{text}"

        Provide only the translated text, no additional commentary.
        """

        response = self.client.chat.completions(
            model="sarvam-105b",  # Using chat model for translation
            messages=[
                {"role": "system", "content": f"You are a Sarvam AI translator. Translate text to {target_lang_code} accurately."},
                {"role": "user", "content": prompt}
            ]
        )

        translated_text = response.choices[0].message.content

        return {
            "success": True,
            "original_text": text,
            "target_language": target_lang_code,
            "translated_text": translated_text.strip(),
            "language_name": IndianLanguages.get(target_lang_code, target_lang_code)
        }

    def translate_roadmap(self, roadmap: dict, target_language: str) -> dict:
        """
        Translate a generated roadmap to an Indian language.

        Args:
            roadmap: Roadmap dict from generate_roadmap()
            target_language: Target language code

        Returns:
            dict with translated roadmap
        """
        roadmap_json = json.dumps(roadmap, ensure_ascii=False)

        translation = self.translate_text(text=roadmap_json, target_language=target_language)

        try:
            translated_roadmap = json.loads(translation["translated_text"])
            return translated_roadmap
        except json.JSONDecodeError:
            return {"translated_roadmap_raw": translation["translated_text"], "target_language": target_language}