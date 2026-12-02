import anthropic
from app.core.config import settings
from app.schemas.extraction import ExtractedVisit


class ClaudeExtractor:
    def __init__(self):
        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY not configured")
        self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def extract(self, transcript: str, language: str | None = None) -> ExtractedVisit:
        system_prompt = self._get_system_prompt()
        user_prompt = self._get_user_prompt(transcript, language)

        response = await self.client.messages.create(
            model=settings.llm_model,
            max_tokens=2048,
            temperature=0,
            system=system_prompt,
            tools=[{
                "name": "extract_visit",
                "description": "Extract structured visit data from transcript",
                "input_schema": ExtractedVisit.model_json_schema(),
            }],
            tool_choice={"type": "tool", "name": "extract_visit"},
            messages=[{"role": "user", "content": user_prompt}],
        )

        tool_use = next((block for block in response.content if block.type == "tool_use"), None)
        if not tool_use:
            raise ValueError("No tool use in response")

        return ExtractedVisit.model_validate(
            tool_use.input, context={"transcript": transcript}
        )

    def _get_system_prompt(self) -> str:
        return """You are a medical data extraction assistant for ASHA workers in India.
Extract structured visit data from voice transcripts.

Rules:
- Never invent values. Return null when unsure.
- Set beneficiary_type only when explicitly stated in the transcript. Never infer PREGNANT_WOMAN from iron/IFA tablets, anaemia, BP, dizziness or other medicines; leave it null for the worker to confirm.
- Convert spoken number words to digits (e.g., "seventh month" -> 28 weeks).
- Keep names in original script plus transliteration.
- BP format: "140 by 90" -> systolic: 140, diastolic: 90.
- Vaccines: map common names (Penta1, Penta-1, pentavalent 1 -> Penta1).
- Symptoms: normalize to standard terms (dizziness, headache, swelling, etc.).
- Next visit: if relative ("Friday", "after 3 days"), put in relative field.
- Confidence: 0.0-1.0 per field based on clarity in transcript."""

    def _get_user_prompt(self, transcript: str, language: str | None) -> str:
        lang_hint = f"Language: {language}. " if language else ""
        return f"""{lang_hint}Transcript: "{transcript}"

Extract the visit information using the extract_visit tool."""