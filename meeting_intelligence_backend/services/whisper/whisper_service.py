"""
Whisper Speech-to-Text Service using Groq's Whisper API
Provides timestamped segments (id, start, end, text, language).
"""

import os
import logging
from pathlib import Path
from django.conf import settings

logger = logging.getLogger(__name__)

class WhisperService:
    @staticmethod
    def transcribe(audio_file_path: str) -> dict:
        """
        Transcribes the given audio file using Groq's Whisper API.
        Returns a dict with:
        - text: complete raw text
        - language: detected language
        - duration: duration in seconds
        - segments: list of dicts { id, start, end, text }
        """
        groq_api_key = getattr(settings, "GROQ_API_KEY", "").strip()
        model = getattr(settings, "WHISPER_MODEL", "whisper-large-v3")

        if not groq_api_key:
            logger.error("GROQ_API_KEY is not configured. Whisper transcription cannot proceed.")
            raise ValueError("GROQ_API_KEY is not configured for Whisper transcription.")

        try:
            from groq import Groq
            client = Groq(api_key=groq_api_key)

            with open(audio_file_path, "rb") as file:
                file_bytes = file.read()
                filename = Path(audio_file_path).name

                logger.info(f"Submitting audio ({len(file_bytes)} bytes) to Groq Whisper model {model}...")
                response = client.audio.transcriptions.create(
                    file=(filename, file_bytes),
                    model=model,
                    response_format="verbose_json",
                    temperature=0.0
                )

                # Format response
                raw_segments = getattr(response, "segments", []) or []
                segments = []
                for idx, seg in enumerate(raw_segments):
                    segments.append({
                        "id": idx + 1,
                        "start": round(getattr(seg, "start", 0.0) if hasattr(seg, "start") else seg.get("start", 0.0), 2),
                        "end": round(getattr(seg, "end", 0.0) if hasattr(seg, "end") else seg.get("end", 0.0), 2),
                        "text": getattr(seg, "text", "") if hasattr(seg, "text") else seg.get("text", "").strip()
                    })

                full_text = getattr(response, "text", "") if hasattr(response, "text") else str(response)
                language = getattr(response, "language", "en") if hasattr(response, "language") else "en"
                duration = getattr(response, "duration", 0.0) if hasattr(response, "duration") else 0.0

                return {
                    "text": full_text,
                    "language": language,
                    "duration": duration,
                    "segments": segments
                }

        except Exception as e:
            logger.error(f"Groq Whisper transcription failed: {e}")
            raise RuntimeError(f"Groq Whisper transcription failed: {e}")
