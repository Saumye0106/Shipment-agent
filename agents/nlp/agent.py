from typing import Dict, Optional

try:
    from dateparser.search import search_dates
except ImportError:
    search_dates = None

from orchestrator.models import ShipmentQuery

from .ner import NERExtractor
from .patterns import RegexExtractor
from .llm import LLMFallback


class NLPExtractionAgent:
    """
    Hybrid NLP Extraction Agent

    Pipeline
    --------
    1. spaCy NER
    2. Regex Extraction
    3. Rule-based Mapping
    4. LLM Fallback (only if required)
    5. Pydantic Validation
    """

    def __init__(self):
        self.ner = NERExtractor()
        self.regex = RegexExtractor()
        self.llm = LLMFallback()

    # Public API
    async def extract(self, query: str) -> ShipmentQuery:

        ner_result = self.ner.extract(query)
        regex_result = self.regex.extract(query)

        extracted = self._rule_engine(
            query=query,
            ner=ner_result,
            regex=regex_result,
        )

        if self._needs_llm(extracted):

            llm_result = await self.llm.extract(query)

            for key, value in llm_result.items():
                if extracted.get(key) is None and value is not None:
                    extracted[key] = value

        extracted["raw_query"] = query

        return ShipmentQuery.model_validate(extracted)

    # Rule Engine
    def _rule_engine(
        self,
        query: str,
        ner: Dict,
        regex: Dict,
    ) -> Dict:

        origin = None
        destination = None

        places = ner.get("places", [])

        lower_query = query.lower()
        
        # Origin / Destination
        if len(places) >= 2:

            for i in range(len(places) - 1):

                first = places[i]
                second = places[i + 1]

                first_lower = first.lower()
                second_lower = second.lower()

                if f"from {first_lower}" in lower_query and f"to {second_lower}" in lower_query:
                    origin = first
                    destination = second
                    break

            if origin is None:
                origin = places[0]

            if destination is None and len(places) > 1:
                destination = places[1]

        # Deadline
        deadline_days = self._extract_deadline(query)

        return {
            "origin": origin,
            "destination": destination,
            "weight_kg": regex.get("weight_kg"),
            "budget_usd": regex.get("budget_usd"),
            "cargo_type": regex.get("cargo_type"),
            "deadline_days": deadline_days,
        }
    
    # Deadline Parsing
    def _extract_deadline(self, query: str) -> Optional[int]:

        if search_dates is None:
            return None

        try:

            dates = search_dates(
                query,
                settings={
                    "PREFER_DATES_FROM": "future"
                },
            )

            if not dates:
                return None

            from datetime import datetime

            today = datetime.now()

            parsed = dates[0][1]

            delta = (parsed.date() - today.date()).days

            if delta >= 0:
                return delta

            return None

        except Exception:
            return None

    # Decide whether LLM is required
    def _needs_llm(self, data: Dict) -> bool:

        required_fields = [
            "origin",
            "destination",
            "cargo_type",
        ]

        return any(data.get(field) is None for field in required_fields)