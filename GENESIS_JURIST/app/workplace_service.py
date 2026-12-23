"""Stage 02 Workplace domain service (W01–W15, W24–W26).

All operations persist to SQLite and publish canonical events to `EventBus`
(`case.*`, `tool.executed`, `news.discovered`, `factcheck.completed`,
`law.changed`, `document.*`, `research.created`).

Every simulated/mock algorithm is explicitly labeled `mode="mock"`.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import re
import sqlite3
import uuid
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from .contracts import EventEnvelope, utc_now_iso
from .domain import calculate_financials
from .event_bus import EventBus

_RU_HOLIDAYS_DEMO = {
    (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (1, 8),
    (2, 23), (3, 8), (5, 1), (5, 9), (6, 12), (11, 4),
}


def _emit(
    conn: sqlite3.Connection,
    bus: EventBus,
    ev_type: str,
    producer: str,
    object_type: str,
    object_id: str,
    payload: dict[str, Any],
    correlation_id: str | None = None,
) -> dict[str, Any]:
    env = EventEnvelope(
        type=ev_type,
        producer=producer,
        actor_id="author-demo",
        object_type=object_type,
        object_id=object_id,
        correlation_id=correlation_id or f"{object_type}:{object_id}",
        payload=payload,
        demo_flag=True,
    )
    receipt = bus.publish(conn, env)
    return receipt.model_dump()


# --- W01: Answer versions & feedback ---

def save_case_version(
    conn: sqlite3.Connection,
    bus: EventBus,
    case_id: str,
    answer_text: str,
    change_note: str = "",
) -> dict[str, Any]:
    row = conn.execute("SELECT case_id FROM workplace_case WHERE case_id = ?", (case_id,)).fetchone()
    if not row:
        raise ValueError(f"Case {case_id} not found")
    max_ver = conn.execute(
        "SELECT COALESCE(MAX(version_no), 0) FROM case_answer_version WHERE case_id = ?",
        (case_id,),
    ).fetchone()[0]
    ver = int(max_ver) + 1
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO case_answer_version (case_id, version_no, answer_text, author, change_note, created_at)
        VALUES (?, ?, ?, 'author-demo', ?, ?)
        """,
        (case_id, ver, answer_text, change_note or f"Редакция v{ver}", now),
    )
    conn.execute(
        "UPDATE workplace_case SET lawyer_answer = ?, status = 'reviewed', updated_at = ? WHERE case_id = ?",
        (answer_text, now, case_id),
    )
    ev = _emit(
        conn, bus, "case.edited", "W01", "case", case_id,
        {"version_no": ver, "change_note": change_note, "length": len(answer_text)},
    )
    return {"case_id": case_id, "version_no": ver, "updated_at": now, "event": ev}


def add_feedback(
    conn: sqlite3.Connection,
    bus: EventBus,
    target_type: str,
    target_id: str,
    source: str,
    comment: str,
    case_id: str | None = None,
) -> dict[str, Any]:
    fid = f"FB-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO case_feedback (feedback_id, case_id, target_type, target_id, source, comment, reaction, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 'recorded', ?)
        """,
        (fid, case_id, target_type, target_id, source, comment, now),
    )
    ev = _emit(
        conn, bus, "case.feedback_recorded", "W23", target_type, target_id,
        {"feedback_id": fid, "case_id": case_id, "source": source},
    )
    return {"feedback_id": fid, "created_at": now, "event": ev}


# --- W02: Situation parser (10 levels) ---

def parse_situation(
    conn: sqlite3.Connection,
    bus: EventBus,
    input_text: str,
    case_id: str | None = None,
) -> dict[str, Any]:
    low = input_text.lower()
    has_oss = "осс" in low or "собран" in low
    has_radiator = "радиатор" in low or "кран" in low or "залив" in low
    has_44fz = "44-фз" in low or "783" in low or "контракт" in low

    levels = [
        {"n": 1, "title": "Фактические обстоятельства", "value": input_text[:240] + ("..." if len(input_text) > 240 else "")},
        {"n": 2, "title": "Общественные отношения", "value": "Закупки по госконтракту" if has_44fz else "Жилищно-коммунальные / имущественные отношения в МКД"},
        {"n": 3, "title": "Субъекты и интересы", "value": "Заказчик и поставщик (44-ФЗ)" if has_44fz else "Собственники, УО, надзорный орган (ГЖИ)"},
        {"n": 4, "title": "Правоотношения", "value": "Обязательственно-контрактные" if has_44fz else "Смешанное обязательственно-организационное правоотношение"},
        {"n": 5, "title": "Права и обязанности", "value": "Проверка полного исполнения и списания неустойки" if has_44fz else "Проверка полномочий ОСС, содержания общего имущества и добросовестности сторон"},
        {"n": 6, "title": "Противоречия", "value": "Шов нормы: граница общего и личного имущества без кранов" if has_radiator else ("Императивное списание vs удержание" if has_44fz else "Общая норма ГК РФ (ст. 426) vs специальный режим ЖК РФ (ст. 162)")},
        {"n": 7, "title": "Применимое регулирование", "value": "ПП РФ № 783; 44-ФЗ" if has_44fz else ("ст. 14 ГК РФ; п. 6 ПП РФ № 491" if has_radiator else "ст. 162, 156 ЖК РФ; ст. 9, 426 ГК РФ")},
        {"n": 8, "title": "Недостающие сведения (пробелы)", "value": "Подтверждение акта осмотра / отсутствия самовольной замены" if has_radiator else ("Наличие протокола ОСС" if not has_oss else "Дата вступления решения ОСС в силу")},
        {"n": 9, "title": "Альтернативные квалификации", "value": "Основная (профиль эксперта) vs базовая (шаблон LLM без оговорок)"},
        {"n": 10, "title": "Направления исследования", "value": "Сверить с правовой базой, запустить расчёт и верификатор, передать в исследование при коллизии"},
    ]
    gaps = [levels[7]["value"]]
    alternatives = ["Позиция эксперта с учётом специальных норм и оговорок", "Упрощённая базовая квалификация (требует проверки)"]
    parse_id = f"PRS-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO situation_parse (parse_id, case_id, input_text, levels_json, gaps_json, alternatives_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            parse_id,
            case_id,
            input_text,
            json.dumps(levels, ensure_ascii=False),
            json.dumps(gaps, ensure_ascii=False),
            json.dumps(alternatives, ensure_ascii=False),
            now,
        ),
    )
    ev = _emit(
        conn, bus, "case.parsed", "W02", "case", case_id or parse_id,
        {"parse_id": parse_id, "levels_count": len(levels), "gaps": gaps, "mode": "partial"},
    )
    return {
        "parse_id": parse_id,
        "case_id": case_id,
        "mode": "partial",
        "levels": levels,
        "gaps": gaps,
        "alternatives": alternatives,
        "event": ev,
    }


# --- W04: Research tasks ---

def create_research_task(
    conn: sqlite3.Connection,
    bus: EventBus,
    problem: str,
    source_type: str = "manual",
    source_id: str | None = None,
    case_id: str | None = None,
    hypotheses: list[str] | None = None,
    evidence: list[str] | None = None,
    alternatives: list[str] | None = None,
    conclusion: str = "",
) -> dict[str, Any]:
    task_id = f"RES-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    hyp = hypotheses or ["Специальная норма имеет приоритет над общей", "Требуется проверка фактического основания"]
    evid = evidence or ["Синтетический корпус: требуется уточнение первичных документов"]
    alt = alternatives or ["Альтернативная квалификация через общие положения ГК РФ"]
    conn.execute(
        """
        INSERT INTO research_task (
            task_id, case_id, source_type, source_id, problem,
            hypotheses_json, evidence_json, alternatives_json, conclusion,
            status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?, ?)
        """,
        (
            task_id, case_id, source_type, source_id, problem,
            json.dumps(hyp, ensure_ascii=False),
            json.dumps(evid, ensure_ascii=False),
            json.dumps(alt, ensure_ascii=False),
            conclusion, now, now,
        ),
    )
    ev = _emit(
        conn, bus, "research.created", "W04", "research_task", task_id,
        {"source_type": source_type, "source_id": source_id, "case_id": case_id},
    )
    return {
        "task_id": task_id,
        "case_id": case_id,
        "source_type": source_type,
        "source_id": source_id,
        "problem": problem,
        "hypotheses": hyp,
        "evidence": evid,
        "alternatives": alt,
        "conclusion": conclusion,
        "status": "open",
        "event": ev,
    }


# --- W05: Verifier (mocked live check against synthetic corpus) ---

def verify_references(
    conn: sqlite3.Connection,
    bus: EventBus,
    references: list[str],
    case_id: str | None = None,
) -> dict[str, Any]:
    docs = conn.execute("SELECT doc_id, ref_code, edition_date, status FROM legal_document").fetchall()
    items = []
    for ref in references:
        matched = next(
            (d for d in docs if ref.lower()[:8] in d["ref_code"].lower() or d["ref_code"].lower()[:8] in ref.lower()),
            None,
        )
        items.append({
            "ref": ref,
            "requisites_ok": bool(matched),
            "edition_date": matched["edition_date"] if matched else None,
            "applicability": "synthetic_match" if matched else "needs_manual_check",
            "argumentation_check": "mock_ok" if matched else "unverified",
            "matched_doc_id": matched["doc_id"] if matched else None,
        })
    overall = "verified_synthetic" if all(i["requisites_ok"] for i in items) and items else "partial_or_unverified"
    rid = f"VER-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    summary = f"Проверено ссылок: {len(items)} (синтетический корпус, mode=mock — не live-портал)."
    conn.execute(
        """
        INSERT INTO verification_report (report_id, case_id, references_json, overall_status, mode, summary, created_at)
        VALUES (?, ?, ?, ?, 'mock', ?, ?)
        """,
        (rid, case_id, json.dumps(items, ensure_ascii=False), overall, summary, now),
    )
    ev = _emit(
        conn, bus, "tool.executed", "W05", "verification_report", rid,
        {"tool": "verifier", "case_id": case_id, "overall_status": overall, "mode": "mock"},
    )
    return {"report_id": rid, "overall_status": overall, "mode": "mock", "summary": summary, "items": items, "event": ev}


# --- W06: News feed with deduplication ---

def ingest_news_article(
    conn: sqlite3.Connection,
    bus: EventBus,
    title: str,
    source_name: str,
    branch: str,
    summary: str,
    importance: str = "medium",
    claim_to_check: str | None = None,
    linked_case_id: str | None = None,
) -> dict[str, Any]:
    content_hash = hashlib.sha256(f"{title.strip().lower()}".encode("utf-8")).hexdigest()[:24]
    existing = conn.execute("SELECT article_id, event_id FROM news_article WHERE content_hash = ?", (content_hash,)).fetchone()
    if existing:
        return {"duplicate": True, "article_id": existing["article_id"], "event_id": existing["event_id"]}

    aid = f"NEWS-{uuid.uuid4().hex[:6].upper()}"
    ev_id = f"NEV-{uuid.uuid4().hex[:6].upper()}"
    cluster = "mkd-public" if "мкд" in title.lower() else ("soi-pp92" if "сои" in title.lower() else "general")
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO news_article (
            article_id, event_id, content_hash, title, source_name, branch,
            cluster_key, importance, published_at, summary, claim_to_check,
            linked_case_id, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?)
        """,
        (aid, ev_id, content_hash, title, source_name, branch, cluster, importance, now[:10], summary, claim_to_check, linked_case_id, now),
    )
    ev = _emit(
        conn, bus, "news.discovered", "W06", "news_article", aid,
        {"event_id": ev_id, "cluster_key": cluster, "importance": importance, "duplicate": False},
    )
    return {"duplicate": False, "article_id": aid, "event_id": ev_id, "cluster_key": cluster, "event": ev}


# --- W07: Factchecker ---

def run_factcheck(
    conn: sqlite3.Connection,
    bus: EventBus,
    material_title: str,
    claims: list[str],
    article_id: str | None = None,
    primary_sources: list[str] | None = None,
) -> dict[str, Any]:
    fc_id = f"FC-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    sources = primary_sources or ["ст. 162 ЖК РФ (синтетический корпус)", "ст. 9 ГК РФ (синтетический корпус)"]
    claim_items = [
        {"claim": c, "status": "needs_caveat" if "полностью" in c.lower() or "всегда" in c.lower() else "supported_synthetic"}
        for c in (claims or [material_title])
    ]
    verdict = "partially_inaccurate" if any(i["status"] == "needs_caveat" for i in claim_items) else "consistent_synthetic"
    evidence = ["Сверено с синтетической базой legal_document (не является live-исследованием)."]
    counter_evidence = ["Обобщения вида «полностью/всегда» требуют проверки исключений и оговорок."] if verdict == "partially_inaccurate" else []
    hypotheses = ["Требуется уточнить границы применимости в конкретном деле."]
    conclusion = "Вердикт сформирован детерминированным шаблоном (mode=mock). Рекомендуется создать исследовательскую задачу."
    conn.execute(
        """
        INSERT INTO factcheck_report (
            factcheck_id, article_id, material_title, version_no, verdict,
            claims_json, primary_sources_json, independence_note, evidence_json,
            counter_evidence_json, hypotheses_json, conclusion, mode, created_at
        ) VALUES (?, ?, ?, 1, ?, ?, ?, 'Синтетический демо-режим (независимость источников не проверялась вживую)', ?, ?, ?, ?, 'mock', ?)
        """,
        (
            fc_id, article_id, material_title, verdict,
            json.dumps(claim_items, ensure_ascii=False),
            json.dumps(sources, ensure_ascii=False),
            json.dumps(evidence, ensure_ascii=False),
            json.dumps(counter_evidence, ensure_ascii=False),
            json.dumps(hypotheses, ensure_ascii=False),
            conclusion, now,
        ),
    )
    if article_id:
        conn.execute("UPDATE news_article SET status = 'factchecked' WHERE article_id = ?", (article_id,))
    ev = _emit(
        conn, bus, "factcheck.completed", "W07", "factcheck_report", fc_id,
        {"article_id": article_id, "verdict": verdict, "claims_count": len(claim_items), "mode": "mock"},
    )
    return {
        "factcheck_id": fc_id,
        "article_id": article_id,
        "verdict": verdict,
        "claims": claim_items,
        "primary_sources": sources,
        "evidence": evidence,
        "counter_evidence": counter_evidence,
        "hypotheses": hypotheses,
        "conclusion": conclusion,
        "mode": "mock",
        "event": ev,
    }


# --- W08: Law monitoring change → linked items → research task ---

def register_law_change(
    conn: sqlite3.Connection,
    bus: EventBus,
    title: str,
    effective_date: str,
    transitional_note: str,
    linked_case_ids: list[str],
    linked_position_ids: list[str],
    linked_skill_ids: list[str],
    doc_id: str | None = None,
) -> dict[str, Any]:
    change_id = f"LAW-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    research = create_research_task(
        conn, bus,
        problem=f"Оценить влияние изменения НПА «{title}» (с {effective_date})",
        source_type="law_change",
        source_id=change_id,
        case_id=linked_case_ids[0] if linked_case_ids else None,
        hypotheses=[transitional_note, "Проверить необходимость пересмотра связанных позиций (needs_review)"],
    )
    conn.execute(
        """
        INSERT INTO law_change (
            change_id, doc_id, title, effective_date, transitional_note,
            linked_case_ids_json, linked_position_ids_json, linked_skill_ids_json,
            research_task_id, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'flagged', ?)
        """,
        (
            change_id, doc_id, title, effective_date, transitional_note,
            json.dumps(linked_case_ids, ensure_ascii=False),
            json.dumps(linked_position_ids, ensure_ascii=False),
            json.dumps(linked_skill_ids, ensure_ascii=False),
            research["task_id"], now,
        ),
    )
    ev = _emit(
        conn, bus, "law.changed", "W08", "law_change", change_id,
        {
            "effective_date": effective_date,
            "linked_position_ids": linked_position_ids,
            "research_task_id": research["task_id"],
        },
    )
    return {
        "change_id": change_id,
        "title": title,
        "effective_date": effective_date,
        "research_task_id": research["task_id"],
        "event": ev,
    }


# --- W09: Expanded calculators ---

def run_calculator(
    conn: sqlite3.Connection,
    bus: EventBus,
    calc_type: str,
    params: dict[str, Any],
    case_id: str | None = None,
) -> dict[str, Any]:
    mode = "real"
    algo_ver = "2.0"
    source_note = "Детерминированный алгоритм (синтетический демо-справочник)"

    if calc_type == "penalty_395":
        result = calculate_financials(
            principal_str=str(params.get("principal", "1500000.00")),
            days=int(params.get("days", 45)),
            annual_rate_pct_str=str(params.get("annual_rate_pct", "21.00")),
            penalty_daily_pct_str=str(params.get("penalty_daily_pct", "0.10")),
        )
        explanation = f"Расчёт неустойки и ст. 395 ГК РФ через Decimal (ROUND_HALF_UP)."
        source_note = "ст. 330, ст. 395 ГК РФ"
    elif calc_type == "deadline_calendar":
        start = date.fromisoformat(str(params.get("start_date", "2026-12-01")))
        days = int(params.get("days", 10))
        end = start + timedelta(days=days)
        result = {"start_date": start.isoformat(), "days": days, "end_date": end.isoformat(), "kind": "calendar"}
        explanation = f"{start.isoformat()} + {days} календарных дн. = {end.isoformat()}."
        source_note = "ст. 191–194 ГК РФ (базовый алгоритм)"
    elif calc_type == "deadline_working":
        start = date.fromisoformat(str(params.get("start_date", "2026-12-01")))
        target = int(params.get("days", 10))
        cur = start
        counted = 0
        while counted < target:
            cur += timedelta(days=1)
            if cur.weekday() < 5 and (cur.month, cur.day) not in _RU_HOLIDAYS_DEMO:
                counted += 1
        result = {"start_date": start.isoformat(), "working_days": target, "end_date": cur.isoformat(), "kind": "working_demo"}
        explanation = f"Отсчёт {target} рабочих дней с учётом упрощённого демо-календаря праздников."
        mode = "partial"
        source_note = "Упрощённый календарь РФ (без переносов выходных Правительством)"
    elif calc_type == "deadline_procedural":
        start = date.fromisoformat(str(params.get("start_date", "2026-12-01")))
        days = int(params.get("days", 30))
        end = start + timedelta(days=days)
        while end.weekday() >= 5 or (end.month, end.day) in _RU_HOLIDAYS_DEMO:
            end += timedelta(days=1)
        result = {"start_date": start.isoformat(), "days": days, "end_date": end.isoformat(), "kind": "procedural_demo"}
        explanation = "Процессуальный срок с переносом окончания с выходного/праздника на ближайший рабочий день (упрощённо)."
        mode = "mock"
        source_note = "ст. 108 ГПК РФ / ст. 114 АПК РФ (демо-симуляция)"
    elif calc_type == "limitation":
        start = date.fromisoformat(str(params.get("start_date", "2024-01-15")))
        years = int(params.get("years", 3))
        end = start.replace(year=start.year + years)
        result = {"start_date": start.isoformat(), "years": years, "end_date": end.isoformat()}
        explanation = f"Общий/указанный срок исковой давности: {years} г. от {start.isoformat()}."
        source_note = "ст. 196, 200 ГК РФ (базовый расчёт без учёта приостановления/перерыва)"
    elif calc_type == "oss_quorum":
        total_area = Decimal(str(params.get("total_area", "10000")))
        voted_area = Decimal(str(params.get("voted_area", "5200")))
        pct = (voted_area * Decimal("100") / total_area).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if total_area > 0 else Decimal("0.00")
        has_quorum = pct > Decimal("50.00")
        result = {"total_area": str(total_area), "voted_area": str(voted_area), "share_pct": str(pct), "quorum_reached": has_quorum}
        explanation = f"Доля проголосовавших: {pct}% ({'кворум есть' if has_quorum else 'кворума нет'})."
        source_note = "ч. 3 ст. 45 ЖК РФ"
    elif calc_type == "zhkh_soi":
        norm = Decimal(str(params.get("norm_volume", "120")))
        odpu = Decimal(str(params.get("odpu_volume", "155")))
        tariff = Decimal(str(params.get("tariff", "5.50")))
        has_oss = bool(params.get("has_oss_decision", False))
        bill_vol = odpu if has_oss else min(norm, odpu)
        monthly = (bill_vol * tariff).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        excess = max(Decimal("0"), odpu - norm)
        result = {"billed_volume": str(bill_vol), "monthly_charge": str(monthly), "excess_for_annual_adjust": str(excess)}
        explanation = "Ежемесячное начисление по ОДПУ при решении ОСС, иначе ограничено нормативом."
        mode = "mock"
        source_note = "ч. 9.2 ст. 156 ЖК РФ; ПП РФ № 92 (упрощённая модель)"
    else:
        raise ValueError(f"Unknown calc_type: {calc_type}")

    run_id = f"CALC-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO calc_run (run_id, case_id, calc_type, algorithm_version, mode, input_json, result_json, explanation, source_note, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (run_id, case_id, calc_type, algo_ver, mode, json.dumps(params, ensure_ascii=False), json.dumps(result, ensure_ascii=False), explanation, source_note, now),
    )
    ev = _emit(
        conn, bus, "tool.executed", "W09", "calc_run", run_id,
        {"tool": "calculator", "calc_type": calc_type, "mode": mode, "case_id": case_id},
    )
    return {
        "run_id": run_id,
        "calc_type": calc_type,
        "algorithm_version": algo_ver,
        "mode": mode,
        "result": result,
        "explanation": explanation,
        "source_note": source_note,
        "event": ev,
    }


# --- W11: Text buffer / normalizer ---

def run_buffer_cleanup(
    conn: sqlite3.Connection,
    bus: EventBus,
    original_text: str,
    profile_name: str = "standard",
) -> dict[str, Any]:
    cleaned = original_text.replace("\r\n", "\n")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"-\n([а-яА-ЯёЁa-zA-Z])", r"\1", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    if profile_name == "legal_requisites":
        cleaned = re.sub(r"\bст\.\s+(\d+)", r"ст. \1", cleaned)
    diff = "\n".join(difflib.unified_diff(
        original_text.splitlines(), cleaned.splitlines(),
        fromfile="original", tofile="cleaned", lineterm="",
    )) or "Изменений не требуется."
    bid = f"BUF-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO buffer_run (buffer_id, profile_name, original_text, cleaned_text, diff_text, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (bid, profile_name, original_text, cleaned, diff, now),
    )
    ev = _emit(
        conn, bus, "tool.executed", "W11", "buffer_run", bid,
        {"tool": "buffer", "profile_name": profile_name},
    )
    return {"buffer_id": bid, "profile_name": profile_name, "original_text": original_text, "cleaned_text": cleaned, "diff_text": diff, "event": ev}


# --- W12 / W13 / W14: Documents ---

def save_workspace_document(
    conn: sqlite3.Connection,
    bus: EventBus,
    title: str,
    body_text: str,
    doc_kind: str = "document",
    provenance: str = "author:workspace",
    author: str = "Эксперт №1",
    doc_id: str | None = None,
    links: list[str] | None = None,
    collector_allowed: bool = True,
) -> dict[str, Any]:
    now = utc_now_iso()
    if doc_id:
        existing = conn.execute("SELECT version_no FROM workspace_document WHERE doc_id = ?", (doc_id,)).fetchone()
        ver = int(existing["version_no"]) + 1 if existing else 1
        if existing:
            conn.execute(
                """
                UPDATE workspace_document
                SET title = ?, body_text = ?, version_no = ?, links_json = ?, collector_allowed = ?, updated_at = ?
                WHERE doc_id = ?
                """,
                (title, body_text, ver, json.dumps(links or [], ensure_ascii=False), 1 if collector_allowed else 0, now, doc_id),
            )
            action = "document.updated"
        else:
            conn.execute(
                """
                INSERT INTO workspace_document (doc_id, doc_kind, title, provenance, author, version_no, body_text, links_json, collector_allowed, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
                """,
                (doc_id, doc_kind, title, provenance, author, body_text, json.dumps(links or [], ensure_ascii=False), 1 if collector_allowed else 0, now, now),
            )
            action = "document.created"
    else:
        doc_id = f"DOCW-{uuid.uuid4().hex[:6].upper()}"
        ver = 1
        conn.execute(
            """
            INSERT INTO workspace_document (doc_id, doc_kind, title, provenance, author, version_no, body_text, links_json, collector_allowed, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
            """,
            (doc_id, doc_kind, title, provenance, author, body_text, json.dumps(links or [], ensure_ascii=False), 1 if collector_allowed else 0, now, now),
        )
        action = "document.created"

    ev = _emit(
        conn, bus, action, "W12", "workspace_document", doc_id,
        {"doc_kind": doc_kind, "version_no": ver, "collector_allowed": collector_allowed},
    )
    return {"doc_id": doc_id, "version_no": ver, "action": action, "event": ev}


# --- W15: Findings ---

def create_finding(
    conn: sqlite3.Connection,
    bus: EventBus,
    title: str,
    body_text: str,
    provenance: str = "manual",
    author: str = "Эксперт №1",
    links: list[str] | None = None,
) -> dict[str, Any]:
    fid = f"FND-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO workspace_finding (finding_id, title, provenance, author, body_text, links_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (fid, title, provenance, author, body_text, json.dumps(links or [], ensure_ascii=False), now),
    )
    ev = _emit(
        conn, bus, "document.finding_recorded", "W15", "workspace_finding", fid,
        {"provenance": provenance},
    )
    return {"finding_id": fid, "created_at": now, "event": ev}


# --- W26: Compare legal document editions ---

def compare_legal_editions(conn: sqlite3.Connection, doc_id: str) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM legal_document WHERE doc_id = ?", (doc_id,)).fetchone()
    if not row:
        raise ValueError(f"Document {doc_id} not found")
    prev = row["previous_text"] or ""
    curr = row["body_text"]
    diff_lines = list(difflib.unified_diff(
        prev.splitlines(), curr.splitlines(),
        fromfile="previous_edition", tofile=f"edition_{row['edition_date']}", lineterm="",
    ))
    return {
        "doc_id": doc_id,
        "ref_code": row["ref_code"],
        "edition_date": row["edition_date"],
        "synthetic_flag": bool(row["synthetic_flag"]),
        "has_previous": bool(prev),
        "diff_text": "\n".join(diff_lines) if diff_lines else "Отличий между редакциями нет.",
    }
