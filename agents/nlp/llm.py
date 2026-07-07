import json
from typing import Dict, Any

from config import CLAUDE_KEY, OPENAI_KEY

try:
    from openai import AsyncOpenAI
except ImportError:
    AsyncOpenAI = None


SYSTEM_PROMPT = """
You are an information extraction engine for a logistics platform.

Your ONLY task is to extract shipment information.

STRICT RULES

1. Return ONLY valid JSON.
2. Never explain reasoning.
3. Never return markdown.
4. Never hallucinate values.
5. Unknown values must be null.
6. Do not infer cities, countries, weights or budgets.
7. Preserve user meaning exactly.

Return schema:

{
    "origin": string|null,
    "destination": string|null,
    "weight_kg": number|null,
    "deadline_days": integer|null,
    "budget_usd": number|null,
    "cargo_type": string|null
}
"""


class LLMFallback:

    def __init__(self):
        api_key = CLAUDE_KEY or OPENAI_KEY

        if AsyncOpenAI is None or not api_key:
            self.client = None
        else:
            self.client = AsyncOpenAI(api_key=api_key)

    async def extract(self, query: str) -> Dict[str, Any]:

        if self.client is None:
            return {}

        response = await self.client.chat.completions.create(
            model="gpt-4.1-mini",
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": query
                }
            ]
        )

        content = response.choices[0].message.content

        return json.loads(content)