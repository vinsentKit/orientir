#!/usr/bin/env python3
"""ИС «Ориентир»: поддержка выбора направления подготовки.

Учебный расчёт. Пороговые баллы карточек не являются официальными
цифрами приёмной кампании какого-либо университета.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WEIGHTS = {
    "ege": 0.35,
    "interests": 0.25,
    "form": 0.15,
    "budget": 0.15,
    "career": 0.10,
}

BUDGET_PARTIAL = 0.4


def load_json(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def coverage(wanted: list[str], offered: list[str]) -> float:
    if not wanted:
        return 1.0
    offered_set = set(offered)
    matched = sum(1 for item in wanted if item in offered_set)
    return matched / len(wanted)


def evaluate(applicant: dict, direction: dict) -> dict:
    """Вернуть разложение оценки либо причину исключения."""
    reasons = []
    ege_parts = []
    for exam in direction["exams"]:
        subject = exam["subject"]
        score = applicant["scores"].get(subject)
        if score is None:
            reasons.append(f"нет результата по предмету «{subject}»")
            continue
        if score < exam["minimum"]:
            reasons.append(
                f"балл по предмету «{subject}» ({score}) ниже минимума {exam['minimum']}"
            )
            continue
        ege_parts.append(min(1.0, score / exam["target"]))

    if reasons:
        return {
            "code": direction["code"],
            "name": direction["name"],
            "profile": direction["profile"],
            "excluded": True,
            "reasons": reasons,
        }

    ege = sum(ege_parts) / len(ege_parts)
    interests = coverage(applicant["interests"], direction["interests"])
    form = 1.0 if applicant["form"] in direction["forms"] else 0.0
    if not applicant["budget_required"] or direction["budget_places"]:
        budget = 1.0
    else:
        budget = BUDGET_PARTIAL
    career = coverage(applicant["careers"], direction["careers"])

    parts = {
        "ege": ege,
        "interests": interests,
        "form": form,
        "budget": budget,
        "career": career,
    }
    total = sum(WEIGHTS[key] * value for key, value in parts.items())
    return {
        "code": direction["code"],
        "name": direction["name"],
        "profile": direction["profile"],
        "excluded": False,
        "parts": parts,
        "weighted": {key: WEIGHTS[key] * value for key, value in parts.items()},
        "score": round(total * 100, 2),
    }


def rank(applicant: dict, directions: list[dict]) -> tuple[list[dict], list[dict]]:
    accepted = []
    excluded = []
    for direction in directions:
        result = evaluate(applicant, direction)
        if result["excluded"]:
            excluded.append(result)
        else:
            accepted.append(result)
    accepted.sort(key=lambda item: (-item["score"], item["code"]))
    return accepted, excluded


def format_report(applicant: dict, accepted: list[dict], excluded: list[dict]) -> str:
    scores = ", ".join(f"{name} {value}" for name, value in applicant["scores"].items())
    lines = [
        "ИС «Ориентир». Рекомендация по выбору направления подготовки",
        f"Анкета: {applicant['label']} ({applicant['id']})",
        f"Баллы ЕГЭ: {scores}",
        "Интересы: " + "; ".join(applicant["interests"]),
        f"Форма обучения: {applicant['form']}",
        "Бюджетное место: " + ("обязательно" if applicant["budget_required"] else "не обязательно"),
        "Карьерный трек: " + "; ".join(applicant["careers"]),
        "",
        "Подходящие направления (по убыванию интегральной оценки):",
    ]
    if not accepted:
        lines.append("  нет направлений, прошедших пороговые ограничения")
    for index, item in enumerate(accepted, start=1):
        lines.append(
            f"{index}. {item['code']} {item['name']} — {item['profile']}: {item['score']:.2f}"
        )
        for key, title in (
            ("ege", "ЕГЭ"),
            ("interests", "интересы"),
            ("form", "форма"),
            ("budget", "бюджет"),
            ("career", "карьера"),
        ):
            lines.append(
                f"   {title}: {item['parts'][key]:.4f} × {WEIGHTS[key]:.2f} "
                f"= {item['weighted'][key]:.4f}"
            )
    lines.append("")
    lines.append("Исключённые направления:")
    if not excluded:
        lines.append("  нет")
    for item in excluded:
        lines.append(f"- {item['code']} {item['name']}: " + "; ".join(item["reasons"]))
    lines.append("")
    lines.append(
        "Ограничение расчёта: карточки и пороги учебные, решение абитуриента "
        "система не подменяет."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="ИС «Ориентир»")
    parser.add_argument(
        "--applicant",
        type=Path,
        default=root / "data" / "applicant_example.json",
    )
    parser.add_argument(
        "--directions",
        type=Path,
        default=root / "data" / "directions.json",
    )
    args = parser.parse_args(argv)
    applicant = load_json(args.applicant)
    directions = load_json(args.directions)
    accepted, excluded = rank(applicant, directions)
    print(format_report(applicant, accepted, excluded))
    return 0


if __name__ == "__main__":
    sys.exit(main())
