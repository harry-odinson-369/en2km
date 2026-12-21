from google import genai
from google.genai import types
import os
import json
import time
from pathlib import Path

API_KEY = os.getenv("GAI_API_KEY")
MODEL = "gemini-4-hydrogen"

TRANSCRIBE_PROMPT_TEXT = """Watch and listen to this movie clip carefully. For each spoken line:
1. Identify the speaker (e.g., Speaker 1 - Young Man, Speaker 2 - Older Woman).
2. Provide the exact timestamp (SS.SS).
3. Describe their emotional delivery and vocal style (e.g., [Angry, shouting], [Soft, sad whisper], [Sarcastic]).
4. Translate the English line into natural spoken Khmer matching that exact emotion.

RESPONSE ONLY FOLLOWING THIS JSON ARRAY FORMAT:
[
   {
       index: INDEX NUMBER
       start_sec: SS.SS (SECONDS FORMAT),
       end_sec: SS.SS (SECONDS FORMAT),
       duration_sec: SS.SS (SECONDS FORMAT),
       control: DELIVERY TEXT,
       text: ENGLISH TEXT,
       target: KHMER TEXT,
   }
]
"""

TRANSLATION_PROMPT_TEXT = """Translate each entry's `text` into natural spoken Khmer dubbing dialogue and put the Khmer translation in `target`. Response only valid JSON in the exact input format with all other fields unchanged.

Dubbing & Conversational Guidelines
- **Speaker & Relationship Awareness:** Track turn-taking and power dynamics across consecutive lines:
  - Royal/court scenes (e.g., monarch, heir, advisor): use respectful/royal pronouns where appropriate (e.g., បពិត្រព្រះមហាក្សត្រ, ព្រះអង្គ, យើង) while keeping rhythm natural.
  - Street/shop/banter scenes (e.g., blacksmith/repairman, noble/dragon): use natural, punchy spoken Khmer (e.g., ខ្ញុំ, ឯង, នាង) matching each character's attitude (sarcasm, annoyance, urgency, flirtation).
- **Natural Spoken Flow:** Avoid stiff literal/bookish phrasing. Use idiomatic Khmer particles and contractions that sound good read aloud.
"""

client = genai.Client(api_key=API_KEY)


def translate(text: str):
    response = client.models.generate_content(
        model=MODEL,
        contents=[TRANSLATION_PROMPT_TEXT + f'\n"{text}"'],
        config=types.GenerateContentConfig(
            service_tier=types.ServiceTier.FLEX,
            thinking_config=types.ThinkingConfig(
                thinking_level=types.ThinkingLevel.LOW,
            ),
        ),
    )
    result = response.text
    if result is None:
        return None
    return json.loads(result)


def transcribe(file: str | Path):
    video_file = client.files.upload(file=file)
    while video_file.state.name == "PROCESSING":  # type: ignore
        time.sleep(2)
        video_file = client.files.get(name=video_file.name)  # type: ignore
    if video_file.state.name == "FAILED":  # type: ignore
        raise RuntimeError("Video processing failed.")
    response = client.models.generate_content(
        model=MODEL,
        contents=[video_file, TRANSCRIBE_PROMPT_TEXT],
        config=types.GenerateContentConfig(
            service_tier=types.ServiceTier.FLEX,
            thinking_config=types.ThinkingConfig(
                thinking_level=types.ThinkingLevel.LOW,
            ),
        ),
    )
    text = response.text
    client.files.delete(name=video_file.name)  # type: ignore
    if text is None:
        return None
    return json.loads(text)
