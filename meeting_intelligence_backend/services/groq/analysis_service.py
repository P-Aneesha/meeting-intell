
import json
import logging

from django.conf import settings
from services.groq.usage_service import record_ai_request

logger = logging.getLogger(__name__)


ANALYSIS_SYSTEM_PROMPT = """
You are an AI Meeting Intelligence system.

Analyze the provided meeting transcript and extract structured
information using only evidence present in the transcript.

Return a valid JSON object matching this schema:

{
  "summary": "",
  "keyPoints": [],
  "topics": [],
  "decisions": [],
  "finalDecision": "",
  "actionItems": [
    {
      "task": "",
      "assignee": null,
      "deadline": null,
      "isInferred": false,
      "status": "pending"
    }
  ],
  "deadlines": [
    {
      "item": "",
      "deadline": "",
      "isInferred": false
    }
  ],
  "questions": [
    {
      "question": "",
      "classification": "Answered",
      "answer": ""
    }
  ],
  "unresolvedIssues": [],
  "risks": []
}

RULES:

1. Extract information only from the actual transcript.
2. Never invent meeting topics, participants, decisions, tasks,
   deadlines, risks, or discussion points.
3. Do not use example data or information from other meetings.
4. Distinguish discussions from confirmed decisions.
5. Include action items only when a task or responsibility
   is actually discussed.
6. Use participant names only when explicitly available.
7. If an assignee is not identified, use null.
8. If a deadline is not mentioned, use null.
9. Never generate fixed or assumed dates.
10. Do not convert relative deadlines into calendar dates unless
    the transcript provides enough information.
11. Set isInferred to true only when information is reasonably
    inferred from the transcript.
12. If no final decision exists, return:
    "No definitive final decision was identified."
13. If a category has no relevant information, return an empty
    array.
14. Keep the summary concise and factual.
15. Return JSON only. Do not include Markdown or explanations.
"""


class MeetingAnalysisService:

    @staticmethod
    def analyze_meeting(meeting_title: str, transcript_text: str) -> dict:

        empty_result = {
            "summary": "",
            "keyPoints": [],
            "topics": [],
            "decisions": [],
            "finalDecision": "",
            "actionItems": [],
            "deadlines": [],
            "questions": [],
            "unresolvedIssues": [],
            "risks": []
        }

        if not transcript_text or not transcript_text.strip():
            logger.warning("Empty transcript. Analysis skipped.")
            return empty_result

        groq_api_key = getattr(
            settings,
            "GROQ_API_KEY",
            ""
        ).strip()

        model = getattr(
            settings,
            "GROQ_MODEL",
            "openai/gpt-oss-120b"
        )

        if not groq_api_key:
            logger.warning(
                "GROQ_API_KEY not configured. Analysis skipped."
            )
            return empty_result

        try:
            from groq import Groq

            client = Groq(api_key=groq_api_key)

            user_prompt = (
                f"Meeting Title: {meeting_title or 'Untitled Meeting'}\n\n"
                f"Transcript:\n{transcript_text}\n\n"
                "Extract meeting intelligence using only the transcript."
            )

            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": ANALYSIS_SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0
            )

            content = completion.choices[0].message.content

            if not content:
                return empty_result

            result = json.loads(content)

            if not isinstance(result, dict):
                return empty_result

            for key, default_value in empty_result.items():
                if key not in result or result[key] is None:
                    result[key] = default_value

            record_ai_request("meeting_analysis")

            return result

        except Exception:
            logger.exception("Groq meeting analysis failed.")
            return empty_result
