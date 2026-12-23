"""Core domain logic for GigaLegal_Demo_2026.

Adapts mechanics from the local workspace modules:
- Applicability stemming (`snowballstemmer`)
- Deterministic `Decimal` financial calculations
- Multi-channel knowledge extraction (workplace edit, AI interview, publication)
- Shift Object packaging (bitemporal + claim/ground/warrant/rebuttal + diagnostics)
- Versioned Skill compilation, diffing & token budget estimation
- Real DOCX export (`python-docx`)
- Simulated LLM comparison & external API/MCP matching
"""

from __future__ import annotations

import difflib
import io
import json
import re
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

import docx
import snowballstemmer

_STEMMER = snowballstemmer.stemmer("russian")
_WORD_RE = re.compile(r"[а-яА-ЯёЁa-zA-Z0-9]+")


def stem_words(text: str) -> set[str]:
    """Return stemmed Russian/Latin tokens for applicability matching."""
    tokens = [t.lower().replace("ё", "е") for t in _WORD_RE.findall(text or "")]
    if not tokens:
        return set()
    return set(_STEMMER.stemWords(tokens))


def explain_applicability(position: dict[str, Any], query: str) -> dict[str, Any]:
    """Check applicability and return matched/excluded stems for transparency."""
    q_stems = stem_words(query)
    all_terms = position.get("all_terms") or []
    exclude_terms = position.get("exclude_terms") or []

    for phrase in exclude_terms:
        p_stems = stem_words(str(phrase))
        if p_stems and p_stems.issubset(q_stems):
            return {"applies": False, "matched_stems": [], "excluded_by": str(phrase)}

    req_stems: set[str] = set()
    for term in all_terms:
        req_stems.update(stem_words(str(term)))

    overlap = sorted(req_stems.intersection(q_stems))
    threshold = 2 if len(req_stems) >= 2 else 1
    return {
        "applies": bool(req_stems) and len(overlap) >= threshold,
        "matched_stems": overlap,
        "excluded_by": None,
    }


def matches_applicability(position: dict[str, Any], query: str) -> bool:
    return explain_applicability(position, query)["applies"]


def calculate_financials(
    principal_str: str,
    days: int,
    annual_rate_pct_str: str,
    penalty_daily_pct_str: str,
) -> dict[str, str]:
    """Deterministic Decimal calculation of contractual penalty and Art. 395 GK RF interest."""
    principal = Decimal(str(principal_str).replace(",", ".").strip())
    annual_rate = Decimal(str(annual_rate_pct_str).replace(",", ".").strip())
    penalty_daily = Decimal(str(penalty_daily_pct_str).replace(",", ".").strip())
    days_dec = Decimal(int(days))

    q = Decimal("0.01")
    penalty = (principal * (penalty_daily / Decimal("100")) * days_dec).quantize(q, rounding=ROUND_HALF_UP)
    interest_395 = (
        principal * (annual_rate / Decimal("100")) * days_dec / Decimal("365")
    ).quantize(q, rounding=ROUND_HALF_UP)
    combined_forbidden = (penalty + interest_395).quantize(q, rounding=ROUND_HALF_UP)

    return {
        "principal": f"{principal.quantize(q)}",
        "days": str(days),
        "annual_rate_pct": f"{annual_rate.quantize(q)}",
        "penalty_daily_pct": f"{penalty_daily}",
        "contractual_penalty": f"{penalty}",
        "interest_395": f"{interest_395}",
        "combined_if_cumulative": f"{combined_forbidden}",
        "formula_penalty": f"{principal} * {penalty_daily}% * {days} дн. = {penalty} руб.",
        "formula_395": f"{principal} * {annual_rate}% * {days} / 365 = {interest_395} руб.",
    }


def extract_candidate_from_edit(
    case_id: str,
    case_title: str,
    base_answer: str,
    lawyer_answer: str,
) -> dict[str, Any]:
    """Extract a structured candidate expert position from the lawyer's edit."""
    diff_lines = [
        line
        for line in difflib.ndiff(base_answer.splitlines(), lawyer_answer.splitlines())
        if line.startswith("+ ") or line.startswith("- ")
    ]
    diff_summary = "\n".join(diff_lines[:10]) if diff_lines else "Правка зафиксирована экспертом."

    lowered = (case_title + " " + lawyer_answer).lower()
    if "управлен" in lowered and "мкд" in lowered:
        return {
            "title": "Договор управления МКД: непубличный характер (сдвиг А → Б)",
            "rule_text": (
                "Договор управления МКД не является публичным договором (ст. 426 ГК РФ): его условия "
                "утверждаются решением ОСС (ст. 162 ЖК РФ). При оценке отказа УО применяются свобода "
                "договора (ст. 9 ГК РФ) и принцип добросовестности."
            ),
            "legal_basis": "ст. 162 ЖК РФ; ст. 426 ГК РФ; ст. 9 ГК РФ; практика ВС РФ",
            "all_terms": ["мкд", "договор", "управлен", "публичн", "осс"],
            "exclude_terms": [],
            "diff_summary": diff_summary,
            "source_case_id": case_id,
            "claim": "Договор управления МКД не является публичным в смысле ст. 426 ГК РФ.",
            "ground": "ст. 162 ЖК РФ; ст. 426 ГК РФ; ст. 9 ГК РФ",
            "warrant": "Добросовестность и автономия воли сторон (ст. 9 ГК РФ).",
            "rebuttal": "УО не вправе отказывать собственнику, уже подчиняющемуся действующему решению ОСС.",
        }

    if "радиатор" in lowered or "запорн" in lowered or "кран" in lowered:
        return {
            "title": "Радиатор без запорных кранов: диагностический «шов нормы»",
            "rule_text": (
                "При отсутствии первого отключающего устройства на ответвлении к радиатору ИИ обязан "
                "сначала задать диагностические вопросы об интересе клиента, акте осмотра и факте "
                "самовольной замены прибора (ст. 14 ГК РФ, добросовестность, п. 6 ПП РФ № 491)."
            ),
            "legal_basis": "ст. 14 ГК РФ; п. 6 ПП РФ № 491; акты Минстроя России",
            "all_terms": ["радиатор", "отоплен", "кран", "залив", "запорн"],
            "exclude_terms": [],
            "diff_summary": diff_summary,
            "source_case_id": case_id,
            "claim": "Без запорных кранов квалификация радиатора зависит от интереса клиента и доказательств.",
            "ground": "ст. 14 ГК РФ; п. 6 ПП РФ № 491; акты Минстроя России",
            "warrant": "Добросовестность и соразмерность защиты прав (ст. 14 ГК РФ).",
            "rebuttal": "При подтверждённой самовольной замене прибора риск переходит на собственника.",
        }

    if "783" in lowered or "44-фз" in lowered or "списан" in lowered:
        return {
            "title": "Императивное списание неустойки по ПП РФ № 783 при полном исполнении",
            "rule_text": lawyer_answer.strip(),
            "legal_basis": "ПП РФ от 04.07.2018 № 783; ч. 42.1 ст. 112 Закона № 44-ФЗ",
            "all_terms": ["44-фз", "неустойк", "списан", "783"],
            "exclude_terms": ["контракт расторгнут неисполнением"],
            "diff_summary": diff_summary,
            "source_case_id": case_id,
        }

    if "395" in lowered or "неустойк" in lowered:
        return {
            "title": "Запрет двойного взыскания неустойки и процентов по п. 4 ст. 395 ГК РФ",
            "rule_text": (
                "При наличии в договоре неустойки за просрочку денежного обязательства одновременное "
                "взыскание процентов по ст. 395 ГК РФ за тот же период запрещено (п. 4 ст. 395 ГК РФ), "
                "если только договором прямо не предусмотрен штрафной характер неустойки "
                "(п. 42 Постановления Пленума ВС РФ от 24.03.2016 № 7)."
            ),
            "legal_basis": "п. 4 ст. 395 ГК РФ; ст. 330 ГК РФ; п. 42 ПП ВС РФ № 7 от 24.03.2016",
            "all_terms": ["неустойк", "395", "просрочк", "процент"],
            "exclude_terms": ["штрафная неустойка прямо предусмотрена"],
            "diff_summary": diff_summary,
            "source_case_id": case_id,
        }

    if "сои" in lowered or "одпу" in lowered or "156" in lowered:
        return {
            "title": "Лимит начисления КР на СОИ без решения ОСС",
            "rule_text": (
                "При отсутствии решения ОСС об оплате по фактическому ОДПУ ежемесячное начисление КР на СОИ "
                "не может превышать норматив (ч. 9.2 ст. 156 ЖК РФ); корректировка проводится по итогам года по ПП РФ № 92."
            ),
            "legal_basis": "ч. 9.2 ст. 156 ЖК РФ; ПП РФ от 03.02.2022 № 92",
            "all_terms": ["сои", "одпу", "норматив", "осс"],
            "exclude_terms": [],
            "diff_summary": diff_summary,
            "source_case_id": case_id,
        }

    return {
        "title": f"Экспертная позиция из кейса {case_id}: {case_title[:60]}",
        "rule_text": lawyer_answer.strip(),
        "legal_basis": "Сформулировано экспертом по результатам проверки",
        "all_terms": sorted(list(stem_words(case_title)))[:5],
        "exclude_terms": [],
        "diff_summary": diff_summary,
        "source_case_id": case_id,
    }


def extract_from_interview(question: str, answer: str) -> dict[str, Any]:
    """Structure an expert answer from an AI-guided profile interview."""
    terms = sorted(list(stem_words(question + " " + answer)))[:6]
    return {
        "title": f"Позиция из интервью: {question[:65].rstrip('?')}?",
        "rule_text": answer.strip(),
        "legal_basis": "Сформулировано в ходе экспертного интервью (контур РФ)",
        "all_terms": terms or ["договор", "мкд"],
        "exclude_terms": [],
        "diff_summary": f"Вопрос интервью: {question}",
    }


def extract_from_publication(pub_title: str, excerpt: str) -> dict[str, Any]:
    """Structure an expert position from an author's publication/article excerpt."""
    terms = sorted(list(stem_words(pub_title + " " + excerpt)))[:6]
    return {
        "title": f"Методика из публикации: {pub_title[:60]}",
        "rule_text": excerpt.strip(),
        "legal_basis": f"Авторская публикация: «{pub_title}»",
        "all_terms": terms or ["публикац", "методик"],
        "exclude_terms": [],
        "diff_summary": f"Источник: публикация «{pub_title}»",
    }


def build_skill_markdown(
    profile_title: str,
    version: str,
    positions: list[dict[str, Any]],
) -> tuple[str, int]:
    """Compile confirmed positions into a portable SKILL.md and estimate token load."""
    lines = [
        "---",
        f"name: {profile_title}",
        f"version: {version}",
        "mode: expert-knowledge-layer",
        "jurisdiction: RU",
        "---",
        "",
        f"# {profile_title} ({version})",
        "",
        "## Инструкция для внешней платформы (GigaChat / LLM)",
        "1. Перед формированием вывода проверь применимость каждой подтверждённой позиции ниже.",
        "2. Запрещено выдумывать расчёты — используй детерминированный `Decimal`-калькулятор.",
        "3. При наличии диагностических вопросов задай их клиенту *до* финального ответа.",
        "4. Приоритет имеют позиции со статусом `confirmed` и `temporal: current`.",
        "",
        "## Подтверждённые экспертные позиции",
    ]
    for pos in positions:
        terms = ", ".join(pos.get("all_terms") or [])
        excl = ", ".join(pos.get("exclude_terms") or []) or "нет"
        lines.extend(
            [
                f"### [{pos['position_id']}] {pos['title']}",
                f"- **Правило:** {pos['rule_text']}",
                f"- **Правовое основание:** {pos['legal_basis']}",
                f"- **Триггеры применимости:** `{terms}` | **Исключения:** `{excl}`",
            ]
        )
        if pos.get("warrant"):
            lines.append(f"- **Мост (принцип права):** {pos['warrant']}")
        if pos.get("rebuttal"):
            lines.append(f"- **Оговорка / шов нормы:** {pos['rebuttal']}")
        if pos.get("valid_time") or pos.get("recorded_time"):
            lines.append(
                f"- **Даты:** valid_time=`{pos.get('valid_time') or '-'}` | recorded_time=`{pos.get('recorded_time') or '-'}`"
            )
        lines.append("")

    md = "\n".join(lines).strip() + "\n"
    token_estimate = max(50, int(len(md) * 0.42))
    return md, token_estimate


def compute_release_diff(prev_md: str | None, new_md: str) -> str:
    """Compute human-readable unified diff between two skill releases."""
    if not prev_md:
        return "Первый релиз профиля."
    diff = list(
        difflib.unified_diff(
            prev_md.splitlines(),
            new_md.splitlines(),
            fromfile="previous",
            tofile="current",
            lineterm="",
            n=1,
        )
    )
    return "\n".join(diff[:48]) if diff else "Изменений в тексте правил нет."


def render_case_docx(case_row: dict[str, Any], references: list[dict[str, Any]]) -> bytes:
    """Render a synthetic legal consultation DOCX in memory using python-docx."""
    doc = docx.Document()
    doc.add_heading(f"Юридическое заключение ({case_row['case_id']})", level=1)
    doc.add_paragraph(f"Тема: {case_row['title']}")
    doc.add_paragraph(f"Категория: {case_row['category']} · Данные: синтетические (обезличено)")

    doc.add_heading("1. Суть обращения (после фильтра ПДн)", level=2)
    doc.add_paragraph(case_row["sanitized_text"])

    doc.add_heading("2. Итоговый ответ юриста", level=2)
    doc.add_paragraph(case_row["lawyer_answer"])

    doc.add_heading("3. Проверенные правовые источники (РФ)", level=2)
    for r in references:
        doc.add_paragraph(f"• {r['ref']} ({r.get('source_url', '')})", style="List Bullet")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def run_playground_comparison(
    query: str,
    confirmed_positions: list[dict[str, Any]],
    profile_version: str,
) -> dict[str, Any]:
    """Simulate Base LLM vs Expert-Profile-augmented LLM on a query."""
    matched_with_trace = []
    for p in confirmed_positions:
        exp = explain_applicability(p, query)
        if exp["applies"]:
            matched_with_trace.append({**p, "matched_stems": exp["matched_stems"]})

    q_low = query.lower()
    if "мкд" in q_low and ("публичн" in q_low or "управлен" in q_low):
        base_answer = (
            "[Симуляция базовой LLM] Договор управления МКД является публичным договором по ст. 426 ГК РФ. "
            "Управляющая организация обязана заключить его с каждым обратившимся на одинаковых условиях."
        )
    elif "радиатор" in q_low or "кран" in q_low or "запорн" in q_low:
        base_answer = (
            "[Симуляция базовой LLM] Если радиатор расположен внутри квартиры, ответственность за его состояние "
            "и последствия залива несёт собственник помещения."
        )
    elif "44-фз" in q_low or "783" in q_low or "заказчик" in q_low:
        base_answer = (
            "[Симуляция базовой LLM] При нарушении срока поставки заказчик вправе начислить и удержать неустойку. "
            "Вопрос её списания решается заказчиком по собственному усмотрению."
        )
    elif "сои" in q_low or "одпу" in q_low:
        base_answer = (
            "[Симуляция базовой LLM] При наличии общедомового прибора учёта (ОДПУ) начисление платы за коммунальные "
            "ресурсы на содержание общего имущества производится по фактическим показаниям прибора учёта."
        )
    else:
        base_answer = (
            "[Симуляция базовой LLM] Для ответа на ваш вопрос необходимо проанализировать условия договора и "
            "применимые нормы законодательства Российской Федерации, а также актуальную судебную практику ВС РФ."
        )

    if matched_with_trace:
        rules_block = "\n".join(
            f"• [{m['position_id']}] {m['title']} (основы: {', '.join(m['matched_stems'])}):\n"
            f"  {m['rule_text']}\n"
            f"  Основание: {m['legal_basis']}"
            for m in matched_with_trace
        )
        expert_answer = (
            f"[Симуляция LLM с профилем {profile_version}]\n\n"
            f"Активированы подтверждённые позиции ({len(matched_with_trace)}):\n{rules_block}\n\n"
            "Итоговый вывод сформирован с учётом подтверждённых правил и оговорок профиля."
        )
    else:
        expert_answer = (
            f"[Симуляция LLM с профилем {profile_version}]\n\n"
            "Подтверждённых позиций под данный запрос не найдено (или они переведены в needs_review). "
            "Требуется проверка юристом."
        )

    return {
        "query": query,
        "profile_version": profile_version,
        "base_llm_answer": base_answer,
        "expert_llm_answer": expert_answer,
        "matched_positions": matched_with_trace,
    }


def serialize_position_row(row: Any) -> dict[str, Any]:
    keys = row.keys()
    return {
        "position_id": row["position_id"],
        "profile_id": row["profile_id"],
        "title": row["title"],
        "rule_text": row["rule_text"],
        "legal_basis": row["legal_basis"],
        "all_terms": json.loads(row["all_terms_json"]),
        "exclude_terms": json.loads(row["exclude_terms_json"]),
        "status": row["status"],
        "temporal": row["temporal"],
        "version": row["version"],
        "source_channel": row["source_channel"],
        "source_case_id": row["source_case_id"],
        "diff_summary": row["diff_summary"],
        "review_reason": row["review_reason"],
        "valid_time": row["valid_time"] if "valid_time" in keys else None,
        "recorded_time": row["recorded_time"] if "recorded_time" in keys else None,
        "claim": row["claim"] if "claim" in keys else None,
        "ground": row["ground"] if "ground" in keys else None,
        "warrant": row["warrant"] if "warrant" in keys else None,
        "rebuttal": row["rebuttal"] if "rebuttal" in keys else None,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def serialize_shift_row(row: Any) -> dict[str, Any]:
    return {
        "shift_id": row["shift_id"],
        "profile_id": row["profile_id"],
        "case_id": row["case_id"],
        "title": row["title"],
        "shift_kind": row["shift_kind"],
        "valid_time": row["valid_time"],
        "recorded_time": row["recorded_time"],
        "claim": row["claim"],
        "ground": row["ground"],
        "warrant": row["warrant"],
        "rebuttal": row["rebuttal"],
        "diagnostic_questions": json.loads(row["diagnostic_questions_json"]),
        "interrupt_decision": row["interrupt_decision"],
        "affected_nodes_count": row["affected_nodes_count"],
        "linked_position_ids": json.loads(row["linked_position_ids_json"]),
        "status": row["status"],
        "summary": row["summary"],
        "interview_answer": row["interview_answer"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def serialize_event_row(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "profile_id": row["profile_id"],
        "position_id": row["position_id"],
        "event_type": row["event_type"],
        "valid_time": row["valid_time"],
        "recorded_time": row["recorded_time"],
        "payload": json.loads(row["payload_json"]),
        "created_at": row["created_at"],
    }
