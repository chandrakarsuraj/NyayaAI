
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup


def clean_text(value: str | None) -> str | None:
    if not value:
        return None

    value = re.sub(r"\s+", " ", value)
    return value.strip(" \t\n:-") or None


def extract_pattern(
    text: str,
    pattern: str,
    flags=re.IGNORECASE | re.DOTALL,
) -> str | None:
    match = re.search(pattern, text, flags)
    return clean_text(match.group(1)) if match else None


def extract_judges(text: str) -> list[str]:
    coram = extract_pattern(
        text,
        r"Coram\s*:\s*(.*?)(?=Issue\s+for\s+Consideration|Decision\s+Date|Case\s+No|$)",
    )

    if not coram:
        return []

    return [
        judge.strip()
        for judge in re.split(r"\s*,\s*", coram)
        if judge.strip()
    ]


def parse_date(value: str | None) -> date | None:
    if not value:
        return None

    for fmt in ("%d-%m-%Y", "%d/%m/%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    return None


def parse_metadata(record: dict[str, Any]) -> dict[str, Any]:
    raw_html = record.get("raw_html", "")

    soup = BeautifulSoup(raw_html, "html.parser")

    # Extract visible text from HTML
    text = clean_text(soup.get_text(separator=" ", strip=True)) or ""

    # Extract case title
    case_title = extract_pattern(
        text,
        r"^(.*?)\s*-\s*\[\d{4}\]\s*\d+\s*S\.C\.R\.\s*\d+",
    )

    # Fallback: extract title from the button's accessible label
    if not case_title:
        button = soup.find("button")
        if button:
            case_title = clean_text(
                button.get("aria-label") or button.get_text()
            )
            if case_title:
                case_title = re.sub(
                    r"\s*pdf\s*$", "", case_title, flags=re.IGNORECASE
                )

    scr_citation = extract_pattern(
        text,
        r"(\[\d{4}\]\s*\d+\s*S\.C\.R\.\s*\d+)",
    )

    decision_date_text = extract_pattern(
        text,
        r"Decision\s+Date\s*:\s*(\d{2}[-/]\d{2}[-/]\d{4})",
    )

    case_number = extract_pattern(
        text,
        r"Case\s+No\s*:\s*(.*?)(?=Disposal\s+Nature|Bench\s*:|$)",
    )

    disposal_nature = extract_pattern(
        text,
        r"Disposal\s+Nature\s*:\s*(.*?)(?=Bench\s*:|$)",
    )

    bench_text = extract_pattern(
        text,
        r"Bench\s*:\s*(\d+)\s+Judges?",
    )

    legal_issue = extract_pattern(
        text,
        r"Issue\s+for\s+Consideration\s*(.*?)(?=Decision\s+Date|Case\s+No|$)",
    )

    return {
        "neutral_citation": record.get("nc_display"),
        "citation_year": (
            int(record["citation_year"])
            if record.get("citation_year")
            else None
        ),
        "case_title": case_title,
        "scr_citation": scr_citation,
        "case_number": case_number,
        "court": "Supreme Court of India",
        "decision_date": parse_date(decision_date_text),
        "judges": extract_judges(text),
        "bench_strength": int(bench_text) if bench_text else None,
        "subject": None,
        "legal_issue": legal_issue,
        "disposal_nature": disposal_nature,
        "source_path": record.get("path"),
    }


def parse_metadata_file(file_path: str | Path) -> dict[str, Any]:
    with open(file_path, "r", encoding="utf-8") as file:
        record = json.load(file)

    return parse_metadata(record)


