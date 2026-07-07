import logging
from typing import Dict, List

try:
    import spacy
except ImportError:
    spacy = None


logger = logging.getLogger(__name__)


class NERExtractor:
    def __init__(self):
        self.nlp = None

        if spacy is None:
            logger.warning("spaCy is not installed; NER will return empty results.")
            return

        try:
            self.nlp = spacy.load("en_core_web_lg")
        except Exception:
            try:
                self.nlp = spacy.load("en_core_web_sm")
            except Exception:
                logger.warning(
                    "No spaCy model found; NER will return empty results."
                )

    def extract(self, text: str) -> Dict[str, List[str]]:

        if self.nlp is None:
            return {
                "places": [],
                "dates": [],
                "organizations": [],
            }

        doc = self.nlp(text)

        places = []
        dates = []
        organizations = []

        for ent in doc.ents:
            if ent.label_ in ["GPE", "LOC", "FAC"]:
                places.append(ent.text)

            elif ent.label_ == "DATE":
                dates.append(ent.text)

            elif ent.label_ == "ORG":
                organizations.append(ent.text)

        return {
            "places": list(dict.fromkeys(places)),
            "dates": list(dict.fromkeys(dates)),
            "organizations": list(dict.fromkeys(organizations)),
        }