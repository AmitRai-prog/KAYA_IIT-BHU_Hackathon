"""
Entity Extractors Module for AI-Powered Criminal Network Analysis System
Includes regex extractors for structured IDs (phones, UPIs, vehicles, emails)
and spaCy NER wrapper for unstructured text.
"""

import re
import spacy

# Compile regex patterns
PHONE_PATTERN = re.compile(r'(?:(?:\+91|0091|0)[\s\-]?)?([6-9]\d{9})\b')
UPI_PATTERN = re.compile(r'\b([a-zA-Z0-9.\-_]{2,64}@(?!gmail|yahoo|hotmail|outlook|gov\.|nic\.)[a-zA-Z]{2,32})\b', re.IGNORECASE)
EMAIL_PATTERN = re.compile(r'\b([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)\b', re.IGNORECASE)
VEHICLE_PATTERN = re.compile(r'\b([A-Z]{2}[0-9]{1,2}[A-Z]{1,3}[0-9]{4})\b')

# Honorifics & titles to strip from names
HONORIFICS = [
    r'^Shri\s+', r'^Smt\.?\s+', r'^Mr\.?\s+', r'^Ms\.?\s+', r'^Mrs\.?\s+',
    r'^Dr\.?\s+', r'^Officer\s+', r'^Inspector\s+', r'^Advocate\s+', r'^Dear\s+',
    r'^Sh\.\s+'
]
HONORIFIC_REGEX = re.compile('|'.join(HONORIFICS), re.IGNORECASE)

# Stopwords / False positive words for NER
NON_PERSON_WORDS = {
    "cantt", "sigra", "godowlia", "chowk", "lanka", "fir", "upi", "vpa",
    "cctv", "pulsar", "splendor", "activa", "bajaj", "hero", "atm", "inr",
    "rs", "road", "railway", "delhi", "varanasi", "gurugram", "lucknow",
    "police", "customs", "escrow", "bureau", "helpline", "station", "market",
    "crossing", "hub", "phase", "cyber", "bypass"
}

_nlp_model = None

def get_spacy_model():
    global _nlp_model
    if _nlp_model is None:
        try:
            _nlp_model = spacy.load("en_core_web_sm")
        except Exception:
            # Fallback if package is not linked as shortcut
            import en_core_web_sm
            _nlp_model = en_core_web_sm.load()
    return _nlp_model

def normalize_phone(phone_str: str) -> str:
    """Normalizes phone number to standard Indian +91XXXXXXXXXX format."""
    digits = re.sub(r'\D', '', phone_str)
    if len(digits) == 10:
        return f"+91{digits}"
    elif len(digits) == 12 and digits.startswith("91"):
        return f"+{digits}"
    elif len(digits) == 11 and digits.startswith("0"):
        return f"+91{digits[1:]}"
    return f"+91{digits[-10:]}" if len(digits) >= 10 else phone_str

def normalize_upi(upi_str: str) -> str:
    """Normalizes UPI address to clean lowercase."""
    return upi_str.strip().lower()

def normalize_vehicle(plate_str: str) -> str:
    """Normalizes vehicle plate to clean uppercase alphanumeric."""
    return re.sub(r'[\s\-]', '', plate_str).upper()

def extract_structured_entities(text: str) -> dict:
    """Extracts phones, UPIs, vehicle plates, and emails via regex."""
    extracted = {
        "PHONE": set(),
        "UPI": set(),
        "VEHICLE": set(),
        "EMAIL": set()
    }

    # 1. Phone extraction
    for match in PHONE_PATTERN.finditer(text):
        normalized = normalize_phone(match.group(0))
        extracted["PHONE"].add(normalized)

    # 2. UPI extraction
    for match in UPI_PATTERN.finditer(text):
        raw_upi = match.group(1)
        # Verify it has a valid bank suffix or @ handle
        if not any(raw_upi.lower().endswith(ext) for ext in [".com", ".org", ".net", ".edu"]):
            extracted["UPI"].add(normalize_upi(raw_upi))

    # 3. Vehicle plate extraction
    for match in VEHICLE_PATTERN.finditer(text):
        extracted["VEHICLE"].add(normalize_vehicle(match.group(0)))

    # 4. Email extraction
    for match in EMAIL_PATTERN.finditer(text):
        raw_email = match.group(0).lower()
        # Avoid treating common UPI handles as emails
        if any(raw_email.endswith(ext) for ext in [".com", ".org", ".net", ".in", ".edu"]):
            extracted["EMAIL"].add(raw_email)

    return {k: sorted(list(v)) for k, v in extracted.items()}

def clean_person_name(name: str) -> str:
    """Strips honorifics, titles, and extra punctuation from names."""
    cleaned = HONORIFIC_REGEX.sub('', name).strip()
    cleaned = re.sub(r'["\']', '', cleaned).strip()
    cleaned = re.sub(r'\s+', ' ', cleaned)
    return cleaned

def extract_spacy_entities(text: str) -> dict:
    """Extracts PERSON, GPE, and ORG entities using spaCy NER."""
    nlp = get_spacy_model()
    doc = nlp(text)

    entities = {
        "PERSON": set(),
        "GPE": set(),
        "ORG": set()
    }

    for ent in doc.ents:
        val = ent.text.strip()
        if len(val) < 3:
            continue

        if ent.label_ == "PERSON":
            cleaned = clean_person_name(val)
            if cleaned.lower() not in NON_PERSON_WORDS and len(cleaned) >= 3:
                entities["PERSON"].add(cleaned)
        elif ent.label_ == "GPE":
            cleaned = val.title()
            if cleaned.lower() not in {"fir", "upi", "sms", "cctv"}:
                entities["GPE"].add(cleaned)
        elif ent.label_ == "ORG":
            cleaned = val.strip()
            if cleaned.lower() not in {"fir", "cctv", "sms", "upi", "rs", "inr"}:
                entities["ORG"].add(cleaned)

    return {k: sorted(list(v)) for k, v in entities.items()}

def extract_all_entities(text: str) -> dict:
    """Combines structured regex and spaCy NER extraction."""
    structured = extract_structured_entities(text)
    ner = extract_spacy_entities(text)
    return {**structured, **ner}
