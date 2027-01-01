from google import genai
from google.genai import types
import os
import json
import time
from pathlib import Path
from src.models.transcribe import Transcribe
from typing import Any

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

TRANSLATION_PROMPT_TEXT = """Translate each entry's [text] into natural spoken Khmer dubbing dialogue and place the Khmer translation in [target]. Respond ONLY with valid JSON in the exact input format, keeping all other fields unchanged.

Dubbing & Lip-Sync Timing Guidelines
1. **Duration-Aware Syllable Budgeting (Use [duration_sec]):**
   - Check each entry's [duration_sec] before translating so the spoken Khmer fits the actor's exact lip-sync window without rushing or dragging:
     * Ultra-short lines ([duration_sec] ≤ 0.8s, e.g., "Hey, stand down.", "You like it?", "I don't know."): limit to 2-5 spoken Khmer syllables max (e.g., "ឈប់សិន!", "ពេញចិត្តទេ?", "មិនដឹងទេ").
     * Medium lines (0.8s-2.5s): keep the spoken syllable count ≤ 1.05x the original English line by dropping redundant pronouns or filler words.
     * Long lines (> 2.5s): match the natural rhythm and breath pauses of the original sentence without adding extra explanation.
2. **Speaker & Relationship Awareness:**
   - Track turn-taking, tone, and power dynamics across consecutive lines:
     * Royal / Imperial / Noble scenes (e.g., Emperor, Regent, Bene Gesserit, royal court): use dignified, authoritative Khmer pronouns and court phrasing (e.g., ព្រះអង្គ, ព្រះចៅអធិរាជ, ម្ចាស់ក្សត្រី, យើង) while staying concise.
     * Casual / Street / Action / Banter scenes (e.g., heroes, rivals, shopkeepers, soldiers): use punchy, natural everyday Khmer (e.g., ខ្ញុំ, ឯង, នាង, លោក, អាពួកម៉ាក) matching the character's attitude (sarcasm, anger, urgency, warning).
3. **TTS-Ready Khmer Formatting (For Voice Cloning):**
   - Write solely in Khmer script—transliterate English/sci-fi/superhero proper names phonetically into natural Khmer (e.g., Bene Gesserit -> បេណេ ហ្សេសឺរីត, Alia -> អាលីយ៉ា, nanotech -> ណាណូតិច) so the TTS model pronounces them smoothly.
   - Spell out all numbers, symbols, and abbreviations in spoken Khmer words.
   - Use spaces and commas strategically to mark natural breath pauses, and avoid parentheses, brackets, or stage notes inside [target].
"""

client = genai.Client(api_key=API_KEY)


def get_raw_transcribe_format(trans: dict[int, Transcribe], include_target=False):
    dictionary: dict[int, dict[str, Any]] = {}
    for _, v in trans.items():
        dictionary[v.index] = {
            "key": v.video_key,
            "start_sec": v.start_sec,
            "end_sec": v.end_sec,
            "duration_sec": v.duration_sec,
            "text": v.text,
            "target": v.target if include_target else "",
        }
    text = json.dumps(dictionary, ensure_ascii=False, indent=2)
    return text


def get_prompt(trans: str | dict[int, Transcribe]):
    if isinstance(trans, str):
        return f'{TRANSLATION_PROMPT_TEXT}\n"{trans}"'
    raw = get_raw_transcribe_format(trans)
    return f'{TRANSLATION_PROMPT_TEXT}\n"{raw}"'


def translate(trans: str | dict[int, Transcribe]):
    text_content = get_prompt(trans)
    response = client.models.generate_content(
        model=MODEL,
        contents=[text_content],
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
