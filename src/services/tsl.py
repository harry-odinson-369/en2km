import json
from src.models.transcribe import Transcribe
from typing import Any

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
