
"""
Meeting Processing Pipeline Coordinator

Orchestrates:
Media Extraction -> Whisper Transcription -> Speaker Detection
-> Meeting Analysis -> Action Items Generation

Only saves data derived from actual meeting audio and AI responses.
Never generates demo transcripts, fixed speaker names, or fixed deadlines.
"""

import os
import logging
from datetime import datetime
from bson import ObjectId
from pathlib import Path

from services.storage.mongo import get_collection
from services.media.ffmpeg_service import FFmpegService
from services.whisper.whisper_service import WhisperService
from services.groq.conversation_service import ConversationAnalysisService
from services.groq.analysis_service import MeetingAnalysisService

logger = logging.getLogger(__name__)


class PipelineProcessor:

    @staticmethod
    def process_meeting(meeting_id: str, auto_name_speakers: bool = True):

        meetings_col = get_collection("meetings")
        jobs_col = get_collection("processing_jobs")
        segments_col = get_collection("transcript_segments")
        speakers_col = get_collection("speakers")
        analysis_col = get_collection("meeting_analysis")
        actions_col = get_collection("action_items")
        users_col = get_collection("users")

        meeting = meetings_col.find_one({"_id": meeting_id})

        if not meeting:
            logger.error("Meeting %s not found.", meeting_id)
            return

        job = jobs_col.find_one({"meetingId": meeting_id})

        if not job:
            job = {
                "_id": str(ObjectId()),
                "meetingId": meeting_id,
                "userId": meeting.get("userId"),
                "status": "processing",
                "currentStage": "EXTRACTING_AUDIO",
                "progress": 15,
                "startedAt": datetime.utcnow().isoformat(),
                "completedAt": None,
                "error": None
            }
            jobs_col.insert_one(job)

        current_failure_stage = "processing"

        def update_job(stage, progress, status="processing", error=None):
            jobs_col.update_one(
                {"meetingId": meeting_id},
                {
                    "$set": {
                        "currentStage": stage,
                        "progress": progress,
                        "status": status,
                        "error": error,
                        "updatedAt": datetime.utcnow().isoformat()
                    }
                }
            )

            meeting_updates = {"status": status.lower()}

            if status.lower() == "processing":
                meeting_updates.update({
                    "failureStage": None,
                    "failureReason": None,
                    "failedAt": None
                })

            meetings_col.update_one(
                {"_id": meeting_id},
                {"$set": meeting_updates}
            )

        try:
            # 1. AUDIO EXTRACTION

            current_failure_stage = "audio_extraction"
            update_job("EXTRACTING_AUDIO", 20)

            file_path = meeting.get("filePath")

            if not file_path or not os.path.isfile(file_path):
                raise RuntimeError(
                    "The original meeting audio/video file is missing."
                )

            audio_path = file_path
            ext = Path(file_path).suffix.lower()

            if ext in [".mp4", ".mov", ".mkv", ".webm", ".avi"]:
                audio_path = FFmpegService.extract_audio(file_path)

            if not audio_path or not os.path.isfile(audio_path):
                raise RuntimeError("Audio extraction did not produce a valid file.")

            # 2. WHISPER TRANSCRIPTION

            current_failure_stage = "transcription"
            update_job("TRANSCRIBING", 45)

            transcription = WhisperService.transcribe(audio_path)

            raw_segments = transcription.get("segments") or []

            if not raw_segments:
                raise RuntimeError(
                    "Whisper did not return any transcript segments."
                )

            full_raw_text = transcription.get("text", "").strip()

            if not full_raw_text:
                full_raw_text = " ".join(
                    seg.get("text", "").strip()
                    for seg in raw_segments
                    if seg.get("text")
                )

            if not full_raw_text:
                raise RuntimeError("The transcription contains no actual text.")

            language = transcription.get("language")
            duration = transcription.get("duration")

            if not duration:
                duration = max(
                    (float(seg.get("end", 0)) for seg in raw_segments),
                    default=0
                )

            if not duration:
                raise RuntimeError(
                    "A valid meeting duration could not be determined."
                )

            # 3. SPEAKER DETECTION

            current_failure_stage = "speaker_detection"
            update_job("ANALYZING_CONVERSATION", 65)

            turn_analysis = ConversationAnalysisService.detect_speakers(
                raw_segments
            )

            detected_speakers = turn_analysis.get("speakers") or []

            turn_assignments = {
                item["id"]: item["speaker"]
                for item in turn_analysis.get("turnAssignments", [])
                if item.get("id") is not None and item.get("speaker")
            }

            # Prepare speaker records using neutral labels.
            speaker_map = {}
            speaker_documents = []

            for idx, speaker in enumerate(detected_speakers, 1):

                label = speaker.get("label")

                if not label:
                    continue

                display_name = f"Speaker {idx}"

                speaker_doc = {
                    "_id": str(ObjectId()),
                    "meetingId": meeting_id,
                    "label": label,
                    "name": display_name,
                    "role": speaker.get("inferredRole") or "Participant"
                }

                speaker_documents.append(speaker_doc)
                speaker_map[label] = speaker_doc

            # Prepare transcript records.
            segment_documents = []
            formatted_transcript_lines = []

            for seg in raw_segments:

                text = (seg.get("text") or "").strip()

                if not text:
                    continue

                segment_id = str(ObjectId())

                seg_label = turn_assignments.get(seg.get("id"))
                speaker_info = speaker_map.get(seg_label, {})

                speaker_name = speaker_info.get("name")
                speaker_id = speaker_info.get("_id")

                segment_doc = {
                    "_id": segment_id,
                    "meetingId": meeting_id,
                    "segmentNumber": seg.get("id"),
                    "startTime": seg.get("start"),
                    "endTime": seg.get("end"),
                    "text": text,
                    "speakerId": speaker_id,
                    "speakerLabel": seg_label,
                    "speakerName": speaker_name
                }

                segment_documents.append(segment_doc)

                # Never invent a speaker attribution.
                if speaker_name:
                    formatted_transcript_lines.append(
                        f"{speaker_name}: {text}"
                    )
                else:
                    formatted_transcript_lines.append(text)

            if not segment_documents:
                raise RuntimeError("No valid transcript segments were produced.")

            full_transcript_text = "\n".join(
                formatted_transcript_lines
            )

            # 4. MEETING INTELLIGENCE ANALYSIS

            current_failure_stage = "analysis"
            update_job("GENERATING_ANALYSIS", 85)

            meeting_title = meeting.get("title") or ""

            analysis_data = MeetingAnalysisService.analyze_meeting(
                meeting_title=meeting_title,
                transcript_text=full_transcript_text
            )

            if not analysis_data or not analysis_data.get("summary"):
                raise RuntimeError(
                    "AI analysis did not return a valid meeting summary."
                )

            # Prepare analysis document.
            analysis_doc = {
                "meetingId": meeting_id,
                "summary": analysis_data.get("summary", ""),
                "keyPoints": analysis_data.get("keyPoints", []),
                "topics": analysis_data.get("topics", []),
                "decisions": analysis_data.get("decisions", []),
                "finalDecision": analysis_data.get("finalDecision", ""),
                "actionItems": analysis_data.get("actionItems", []),
                "deadlines": analysis_data.get("deadlines", []),
                "questions": analysis_data.get("questions", []),
                "unresolvedIssues": analysis_data.get("unresolvedIssues", []),
                "risks": analysis_data.get("risks", []),
                "updatedAt": datetime.utcnow().isoformat()
            }

            # 5. SAVE ACTUAL RESULTS

            speakers_col.delete_many({"meetingId": meeting_id})
            segments_col.delete_many({"meetingId": meeting_id})

            if speaker_documents:
                speakers_col.insert_many(speaker_documents)

            segments_col.insert_many(segment_documents)

            analysis_col.update_one(
                {"meetingId": meeting_id},
                {"$set": analysis_doc},
                upsert=True
            )

            # Save actual AI-generated action items.
            actions_col.delete_many({"meetingId": meeting_id})

            for item in analysis_data.get("actionItems", []):

                if not item.get("task"):
                    continue

                action_doc = {
                    "_id": str(ObjectId()),
                    "meetingId": meeting_id,
                    "meetingTitle": meeting_title,
                    "userId": meeting.get("userId"),
                    "task": item.get("task"),
                    "assignee": item.get("assignee"),
                    "deadline": item.get("deadline"),
                    "isInferred": item.get("isInferred", False),
                    "status": item.get("status", "pending"),
                    "createdAt": datetime.utcnow().isoformat(),
                    "updatedAt": datetime.utcnow().isoformat()
                }

                # Save calendarDate only when AI actually provides it.
                if item.get("calendarDate"):
                    action_doc["calendarDate"] = item["calendarDate"]

                actions_col.insert_one(action_doc)

            # 6. MARK COMPLETE

            meeting_updates = {
                "status": "completed",
                "duration": duration,
                "speakerCount": len(speaker_documents),
                "completedAt": datetime.utcnow().isoformat(),
                "failureStage": None,
                "failureReason": None,
                "failedAt": None
            }

            if language:
                meeting_updates["language"] = language

            meetings_col.update_one(
                {"_id": meeting_id},
                {"$set": meeting_updates}
            )

            jobs_col.update_one(
                {"meetingId": meeting_id},
                {
                    "$set": {
                        "status": "completed",
                        "currentStage": "COMPLETED",
                        "progress": 100,
                        "completedAt": datetime.utcnow().isoformat(),
                        "error": None
                    }
                }
            )

            # Update user statistics.
            if meeting.get("userId"):
                users_col.update_one(
                    {"_id": meeting.get("userId")},
                    {
                        "$inc": {
                            "totalMinutesProcessed": int(duration // 60)
                        }
                    }
                )

            logger.info(
                "Pipeline successfully completed for meeting %s",
                meeting_id
            )

        except Exception as e:

            logger.exception(
                "Pipeline execution error for meeting %s: %s",
                meeting_id,
                e
            )

            failed_at = datetime.utcnow().isoformat()
            failure_reason = str(e) or "An unknown processing error occurred."

            update_job(
                "FAILED",
                100,
                status="failed",
                error=failure_reason
            )

            meetings_col.update_one(
                {"_id": meeting_id},
                {
                    "$set": {
                        "status": "failed",
                        "failureStage": current_failure_stage,
                        "failureReason": failure_reason,
                        "failedAt": failed_at
                    }
                }
            )
