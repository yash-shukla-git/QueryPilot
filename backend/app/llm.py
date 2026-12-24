import json

from google import genai
from google.genai import types

from .config import EMBED_DIM, EMBED_MODEL, GEMINI_API_KEY, GEN_MODEL

client = genai.Client(api_key=GEMINI_API_KEY)


def embed(texts, task_type):
    res = client.models.embed_content(
        model=EMBED_MODEL,
        contents=texts,
        config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=EMBED_DIM),
    )
    return [e.values for e in res.embeddings]


def generate_json(prompt):
    res = client.models.generate_content(
        model=GEN_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json"),
    )
    return json.loads(res.text)
