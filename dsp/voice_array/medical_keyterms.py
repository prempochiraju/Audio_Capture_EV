from __future__ import annotations

from pathlib import Path


DEFAULT_MEDICAL_KEYTERMS = (
    "911",
    "AED",
    "albuterol",
    "altered mental status",
    "aspirin",
    "bradycardia",
    "cardiac arrest",
    "chest pain",
    "CPR",
    "diastolic",
    "epinephrine",
    "Glasgow Coma Scale",
    "hypoglycemia",
    "hypotension",
    "hypertension",
    "intravenous",
    "IV access",
    "milligrams",
    "micrograms",
    "myocardial infarction",
    "naloxone",
    "nitroglycerin",
    "oxygen saturation",
    "respiratory distress",
    "seizure",
    "SpO2",
    "stroke alert",
    "systolic",
    "tachycardia",
    "tourniquet",
)


def load_keyterms(path: Path | None = None) -> list[str]:
    keyterms = list(DEFAULT_MEDICAL_KEYTERMS)
    if path is None:
        return keyterms

    for line in path.read_text(encoding="utf-8").splitlines():
        term = line.strip()
        if term and not term.startswith("#"):
            keyterms.append(term)
    return dedupe_keyterms(keyterms)


def dedupe_keyterms(keyterms: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for keyterm in keyterms:
        normalized = keyterm.strip()
        if not normalized:
            continue
        lookup = normalized.casefold()
        if lookup in seen:
            continue
        seen.add(lookup)
        result.append(normalized)
    return result

