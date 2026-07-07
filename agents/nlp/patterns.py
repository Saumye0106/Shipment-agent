import re
from typing import Optional, Dict


class RegexExtractor:

    WEIGHT_PATTERNS = [
        r"(\d+(?:\.\d+)?)\s*kg",
        r"(\d+(?:\.\d+)?)\s*kilograms?",
        r"(\d+(?:\.\d+)?)\s*tonnes?",
        r"(\d+(?:\.\d+)?)\s*tons?",
        r"(\d+(?:\.\d+)?)\s*g",
    ]

    BUDGET_PATTERNS = [
        r"\$([\d,]+(?:\.\d+)?)",
        r"usd\s*([\d,]+(?:\.\d+)?)",
        r"([\d,]+(?:\.\d+)?)\s*dollars?",
        r"₹\s*([\d,]+(?:\.\d+)?)",
        r"inr\s*([\d,]+(?:\.\d+)?)",
    ]

    CARGO_PATTERNS = [
        r"electronics",
        r"machinery",
        r"medical equipment",
        r"textiles",
        r"food",
        r"furniture",
        r"chemicals",
        r"laptops",
        r"batteries",
        r"automobile parts",
    ]

    def extract_weight(self, text: str) -> Optional[float]:
        text = text.lower()

        for pattern in self.WEIGHT_PATTERNS:
            match = re.search(pattern, text)

            if match:
                value = float(match.group(1))

                if "g" in pattern and "kg" not in pattern:
                    value /= 1000

                elif "ton" in pattern or "tonne" in pattern:
                    value *= 1000

                return round(value, 2)

        return None

    def extract_budget(self, text: str) -> Optional[float]:
        text = text.lower()

        for pattern in self.BUDGET_PATTERNS:
            match = re.search(pattern, text)

            if match:
                return float(match.group(1).replace(",", ""))

        return None

    def extract_cargo(self, text: str) -> Optional[str]:
        text = text.lower()

        for cargo in self.CARGO_PATTERNS:
            if cargo in text:
                return cargo

        cargo_match = re.search(
            r"(?:cargo|shipment|transport)\s+(?:of\s+)?([a-zA-Z\s]+)",
            text
        )

        if cargo_match:
            return cargo_match.group(1).strip()

        return None

    def extract(self, text: str) -> Dict:
        return {
            "weight_kg": self.extract_weight(text),
            "budget_usd": self.extract_budget(text),
            "cargo_type": self.extract_cargo(text),
        }