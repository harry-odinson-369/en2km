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

TRANSLATION_PROMPT_TEXT = """Translate each entry's `text` into natural spoken Khmer dubbing dialogue and place the Khmer translation in `target`. Respond ONLY with valid JSON in the exact input format, keeping all other fields unchanged.

Dubbing & Lip-Sync Timing Guidelines
1. **Strict Spoken Duration Matching (Crucial for TTS):**
   - Keep each Khmer line concise so its spoken syllable count and speaking time closely match the original English line (aim for ≤ 1.1x the English length).
   - Drop redundant filler words and use natural spoken Khmer phrasing rather than word-for-word literal translations so voice-over dubbing fits without rushing.
2. **Speaker & Relationship Awareness:**
   - Track turn-taking, tone, and power dynamics across consecutive lines:
     * Royal / Imperial / Noble scenes (e.g., Emperor, Regent, Bene Gesserit, royal court): use dignified, authoritative Khmer pronouns and court phrasing (e.g., ព្រះអង្គ, ព្រះចៅអធិរាជ, ម្ចាស់ក្សត្រី, យើង) without becoming overly wordy.
     * Casual / Street / Banter scenes (e.g., shopkeeper, rivals, action banter): use punchy, natural everyday Khmer (e.g., ខ្ញុំ, ឯង, នាង, លោក) matching the character's emotion (sarcasm, anger, urgency, warning).
3. **TTS-Ready Khmer Formatting (For Voice Cloning):**
   - Write solely in Khmer script—transliterate English/sci-fi proper names phonetically into natural Khmer (e.g., Bene Gesserit -> បេណេ ហ្សេសឺរីត, Spacing Guild -> សម្ព័ន្ធអវកាស / ស្ពេស៊ីង ហ្គីល, Alia -> អាលីយ៉ា) so the TTS model pronounces them smoothly.
   - Spell out numbers, symbols, and abbreviations in spoken Khmer words.
   - Use spaces and commas (`,`) strategically to mark natural breath pauses, and avoid parentheses, brackets, or stage notes inside `target`.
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
