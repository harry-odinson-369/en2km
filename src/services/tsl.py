from google import genai
from google.genai import types
import os
import json
import time
from pathlib import Path

API_KEY = os.getenv("GAI_API_KEY")
MODEL = "gemini-4-hydrogen"

PROMPT_TEXT = """Watch and listen to this movie clip carefully. For each spoken line:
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

client = genai.Client(api_key=API_KEY)


def translate(file: str | Path):
    video_file = client.files.upload(file=file)

    while video_file.state.name == "PROCESSING":  # type: ignore
        time.sleep(2)
        video_file = client.files.get(name=video_file.name)  # type: ignore

    if video_file.state.name == "FAILED":  # type: ignore
        raise RuntimeError("Video processing failed.")

    response = client.models.generate_content(
        model=MODEL,
        contents=[video_file, PROMPT_TEXT],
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
