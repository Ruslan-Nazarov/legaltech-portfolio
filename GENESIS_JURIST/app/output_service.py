"""Output Gateway & External Platform service (Stage 06: G03, X01-X04).

Handles:
- Expert package lifecycle: draft -> compiled -> approved -> published
- Pre-compilation checks: confirmation, actuality, conditions/limitations, client fact exclusion, privacy scan
- Deterministic checksum (SHA-256) and unified diff between two releases
- Strict draft/client-data isolation for external REST/MCP/UI queries
- Synthetic external comparison (question -> base answer -> package applied -> refined answer -> used elements + version -> log)
- Sanitized external feedback routed back through read-only input gateway (G01/G04)
"""

from __future__ import annotations

import difflib
import hashlib
import json
import re
import sqlite3
import uuid
from typing import Any

from .contracts import EventEnvelope, utc_now_iso
from .db import utc_now
from .event_bus import EventBus

PRODUCT_KINDS = (
    "skill",
    "prompt",
    "expert_rule",
    "assistant",
    "teaching_tool",
    "expert_package",
    "rest_bundle",
    "mcp_bundle",
)

PACKAGE_STATUSES = ("draft", "compiled", "approved", "published", "deprecated")

PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("INN", re.compile(r"\b\d{10}(?:\d{2})?\b")),
    ("PHONE", re.compile(r"(?:\+7|8)[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}")),
    ("EMAIL", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")),
    ("ORG_LITERAL", re.compile(r"ООО\s*«[^»]+»")),
    ("PERSON_MARKER", re.compile(r"Сергей\s+Волков|Алексей\s+Соколов")),
    ("CONTRACT_LITERAL", re.compile(r"контракт[а-я]*\s*№\s*\d{5,}")),
]

DEFAULT_PERMISSIONS = {
    "rest_read": True,
    "mcp_read": True,
    "client_facts_excluded": True,
    "archive_access": False,
    "interview_access": False,
    "direct_collector_edit": False,
}


def scan_privacy_and_sanitize(text: str) -> dict[str, Any]:
    """Scan text for synthetic PII/client-fact markers and return sanitized copy."""
    findings: list[dict[str, str]] = []
    sanitized = text or ""
    for kind, pattern in PII_PATTERNS:
        for match in pattern.findall(sanitized):
            findings.append({"type": kind, "match": str(match)})
        if kind == "INN":
            sanitized = pattern.sub("[ИНН_СКРЫТ]", sanitized)
        elif kind == "PHONE":
            sanitized = pattern.sub("[ТЕЛЕФОН_СКРЫТ]", sanitized)
        elif kind == "EMAIL":
            sanitized = pattern.sub("[EMAIL_СКРЫТ]", sanitized)
        elif kind == "ORG_LITERAL":
            sanitized = pattern.sub("[ОРГАНИЗАЦИЯ_СКРЫТА]", sanitized)
        elif kind == "PERSON_MARKER":
            sanitized = pattern.sub("[ФИО_СКРЫТО]", sanitized)
        elif kind == "CONTRACT_LITERAL":
            sanitized = pattern.sub("[КОНТРАКТ_СКРЫТ]", sanitized)
    return {
        "passed": len(findings) == 0,
        "findings": findings,
        "sanitized_text": sanitized,
    }


def compute_package_checksum(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


def parse_package_row(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    d["selected_position_ids"] = json.loads(d.pop("selected_position_ids_json", "[]"))
    d["selected_principle_ids"] = json.loads(d.pop("selected_principle_ids_json", "[]"))
    d["selected_method_ids"] = json.loads(d.pop("selected_method_ids_json", "[]"))
    d["conditions"] = json.loads(d.pop("conditions_json", "[]"))
    d["limitations"] = json.loads(d.pop("limitations_json", "[]"))
    d["provenance"] = json.loads(d.pop("provenance_json", "[]"))
    d["permissions"] = json.loads(d.pop("permissions_json", "{}"))
    d["privacy_report"] = json.loads(d.pop("privacy_report_json", "{}"))
    d["confirmation_check_passed"] = bool(d.get("confirmation_check_passed"))
    d["actuality_check_passed"] = bool(d.get("actuality_check_passed"))
    d["conditions_check_passed"] = bool(d.get("conditions_check_passed"))
    d["client_facts_excluded"] = bool(d.get("client_facts_excluded"))
    d["privacy_check_passed"] = bool(d.get("privacy_check_passed"))
    return d


def _fetch_profile_objects(conn: sqlite3.Connection, object_ids: list[str]) -> list[dict[str, Any]]:
    if not object_ids:
        return []
    placeholders = ",".join("?" for _ in object_ids)
    rows = conn.execute(
        f"""
        SELECT object_id, object_kind, title, summary, confirmation_status, actuality_status,
               current_version, source_ref, origin_kind
        FROM profile_object
        WHERE object_id IN ({placeholders})
        ORDER BY object_id
        """,
        tuple(object_ids),
    ).fetchall()
    return [dict(r) for r in rows]


def _render_package_markdown(
    pkg: dict[str, Any],
    positions: list[dict[str, Any]],
    principles: list[dict[str, Any]],
    methods: list[dict[str, Any]],
) -> str:
    lines = [
        f"# Экспертный пакет: {pkg['title']}",
        f"- **ID:** `{pkg['package_id']}`",
        f"- **Автор:** {pkg['author_label']}",
        f"- **Версия:** `{pkg['version']}`",
        f"- **Тип продукта:** `{pkg['product_kind']}`",
        f"- **Область:** {pkg['domain_scope']}",
        f"- **Статус:** `{pkg['status']}`",
        f"- **Дата сборки:** {pkg['updated_at']}",
        f"- **Checksum:** `{pkg['checksum']}`",
        "",
        "## Позиции",
    ]
    for p in positions:
        lines.append(f"- **`{p['object_id']}` (v{p['current_version']}):** {p['title']} — {p['summary']}")
    if not positions:
        lines.append("- _(не выбраны)_")

    lines.append("")
    lines.append("## Принципы")
    for p in principles:
        lines.append(f"- **`{p['object_id']}` (v{p['current_version']}):** {p['title']} — {p['summary']}")
    if not principles:
        lines.append("- _(не выбраны)_")

    lines.append("")
    lines.append("## Методы и операции")
    for m in methods:
        lines.append(f"- **`{m['object_id']}` (v{m['current_version']}):** {m['title']} — {m['summary']}")
    if not methods:
        lines.append("- _(не выбраны)_")

    lines.append("")
    lines.append("## Условия применения")
    for c in pkg["conditions"]:
        lines.append(f"- {c}")

    lines.append("")
    lines.append("## Ограничения")
    for lim in pkg["limitations"]:
        lines.append(f"- {lim}")

    lines.append("")
    lines.append("## Происхождение (разрешённые ссылки)")
    for ref in pkg["provenance"]:
        lines.append(f"- `{ref.get('ref_id', '')}` ({ref.get('kind', 'source')}): {ref.get('label', '')}")

    return "\n".join(lines) + "\n"


def _evaluate_package_checks(
    conn: sqlite3.Connection,
    pos_ids: list[str],
    prin_ids: list[str],
    meth_ids: list[str],
    conditions: list[str],
    limitations: list[str],
    extra_texts: list[str] | None = None,
) -> dict[str, Any]:
    all_ids = list(dict.fromkeys([*pos_ids, *prin_ids, *meth_ids]))
    objs = _fetch_profile_objects(conn, all_ids)
    found_ids = {o["object_id"] for o in objs}
    missing_ids = [oid for oid in all_ids if oid not in found_ids]

    unconfirmed = [
        o["object_id"] for o in objs if o.get("confirmation_status") != "confirmed"
    ]
    outdated = [
        o["object_id"] for o in objs if o.get("actuality_status") in ("superseded", "deprecated")
    ]
    confirmation_passed = bool(objs) and len(unconfirmed) == 0 and len(missing_ids) == 0
    actuality_passed = bool(objs) and len(outdated) == 0
    conditions_passed = len([c for c in conditions if c.strip()]) > 0 and len([l for l in limitations if l.strip()]) > 0

    corpus_parts = [*(o["title"] + " " + o["summary"] for o in objs), *conditions, *limitations]
    if extra_texts:
        corpus_parts.extend(extra_texts)
    privacy = scan_privacy_and_sanitize("\n".join(corpus_parts))

    reasons: list[str] = []
    if not objs:
        reasons.append("Не выбрано ни одного элемента из профиля.")
    if missing_ids:
        reasons.append(f"Отсутствуют объекты: {', '.join(missing_ids)}")
    if unconfirmed:
        reasons.append(f"Есть неподтверждённые элементы: {', '.join(unconfirmed)}")
    if outdated:
        reasons.append(f"Есть устаревшие элементы: {', '.join(outdated)}")
    if not conditions_passed:
        reasons.append("Требуются непустые условия применения и ограничения.")
    if not privacy["passed"]:
        reasons.append(f"Обнаружены признаки клиентских данных/ПДн ({len(privacy['findings'])}).")

    return {
        "objects": objs,
        "confirmation_check_passed": confirmation_passed,
        "actuality_check_passed": actuality_passed,
        "conditions_check_passed": conditions_passed,
        "client_facts_excluded": privacy["passed"],
        "privacy_check_passed": privacy["passed"],
        "privacy_report": privacy,
        "unconfirmed_ids": unconfirmed,
        "outdated_ids": outdated,
        "missing_ids": missing_ids,
        "all_passed": confirmation_passed and actuality_passed and conditions_passed and privacy["passed"],
        "reasons": reasons,
    }


def _emit_event(
    conn: sqlite3.Connection,
    event_bus: EventBus,
    event_type: str,
    producer: str,
    object_type: str,
    object_id: str,
    payload: dict[str, Any],
    correlation_id: str | None = None,
) -> dict[str, Any]:
    now = utc_now_iso()
    env = EventEnvelope(
        type=event_type,
        occurred_at=now,
        recorded_at=now,
        producer=producer,
        actor_id="demo-author",
        object_type=object_type,
        object_id=object_id,
        correlation_id=correlation_id or f"output:{object_id}",
        payload=payload,
        demo_flag=True,
    )
    receipt = event_bus.publish(conn, env)
    return receipt.model_dump()


def create_draft_package(
    conn: sqlite3.Connection,
    *,
    profile_id: str,
    product_kind: str,
    title: str,
    author_label: str,
    version: str,
    domain_scope: str,
    selected_position_ids: list[str],
    selected_principle_ids: list[str],
    selected_method_ids: list[str],
    conditions: list[str],
    limitations: list[str],
    changelog: str = "",
    parent_package_id: str | None = None,
    package_id: str | None = None,
) -> dict[str, Any]:
    if product_kind not in PRODUCT_KINDS:
        raise ValueError(f"Unsupported product_kind: {product_kind}")

    now = utc_now()
    pkg_id = package_id or f"PKG-{version.upper().replace('.', '_')}-{uuid.uuid4().hex[:6].upper()}"
    checks = _evaluate_package_checks(
        conn,
        selected_position_ids,
        selected_principle_ids,
        selected_method_ids,
        conditions,
        limitations,
        extra_texts=[title, domain_scope, changelog],
    )
    provenance = [
        {
            "ref_id": f"{o['object_id']}@v{o['current_version']}",
            "kind": o["object_kind"],
            "label": o["title"],
            "source_ref": o.get("source_ref") or "profile_object",
            "allowed_link": f"#/profile/object/{o['object_id']}",
        }
        for o in checks["objects"]
    ]
    permissions = dict(DEFAULT_PERMISSIONS)
    checksum = compute_package_checksum(
        {
            "package_id": pkg_id,
            "version": version,
            "product_kind": product_kind,
            "positions": sorted(selected_position_ids),
            "principles": sorted(selected_principle_ids),
            "methods": sorted(selected_method_ids),
            "conditions": conditions,
            "limitations": limitations,
        }
    )

    conn.execute(
        """
        INSERT INTO expert_package (
            package_id, profile_id, product_kind, title, author_label, version, domain_scope,
            selected_position_ids_json, selected_principle_ids_json, selected_method_ids_json,
            conditions_json, limitations_json, provenance_json, permissions_json,
            status, confirmation_check_passed, actuality_check_passed, conditions_check_passed,
            client_facts_excluded, privacy_check_passed, privacy_report_json,
            compiled_markdown, checksum, approved_by, approved_at, published_at,
            parent_package_id, changelog, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'draft', ?, ?, ?, ?, ?, ?, '', ?, NULL, NULL, NULL, ?, ?, ?, ?)
        """,
        (
            pkg_id,
            profile_id,
            product_kind,
            title,
            author_label,
            version,
            domain_scope,
            json.dumps(selected_position_ids, ensure_ascii=False),
            json.dumps(selected_principle_ids, ensure_ascii=False),
            json.dumps(selected_method_ids, ensure_ascii=False),
            json.dumps(conditions, ensure_ascii=False),
            json.dumps(limitations, ensure_ascii=False),
            json.dumps(provenance, ensure_ascii=False),
            json.dumps(permissions, ensure_ascii=False),
            int(checks["confirmation_check_passed"]),
            int(checks["actuality_check_passed"]),
            int(checks["conditions_check_passed"]),
            int(checks["client_facts_excluded"]),
            int(checks["privacy_check_passed"]),
            json.dumps(checks["privacy_report"], ensure_ascii=False),
            checksum,
            parent_package_id,
            changelog,
            now,
            now,
        ),
    )
    row = conn.execute("SELECT * FROM expert_package WHERE package_id = ?", (pkg_id,)).fetchone()
    return {"package": parse_package_row(row), "checks": {k: v for k, v in checks.items() if k != "objects"}}


def compile_package(
    conn: sqlite3.Connection,
    event_bus: EventBus,
    package_id: str,
) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM expert_package WHERE package_id = ?", (package_id,)).fetchone()
    if not row:
        raise KeyError(f"Package {package_id} not found")
    pkg = parse_package_row(row)

    checks = _evaluate_package_checks(
        conn,
        pkg["selected_position_ids"],
        pkg["selected_principle_ids"],
        pkg["selected_method_ids"],
        pkg["conditions"],
        pkg["limitations"],
        extra_texts=[pkg["title"], pkg["domain_scope"], pkg["changelog"]],
    )
    if not checks["all_passed"]:
        conn.execute(
            """
            UPDATE expert_package
            SET confirmation_check_passed = ?, actuality_check_passed = ?, conditions_check_passed = ?,
                client_facts_excluded = ?, privacy_check_passed = ?, privacy_report_json = ?, updated_at = ?
            WHERE package_id = ?
            """,
            (
                int(checks["confirmation_check_passed"]),
                int(checks["actuality_check_passed"]),
                int(checks["conditions_check_passed"]),
                int(checks["client_facts_excluded"]),
                int(checks["privacy_check_passed"]),
                json.dumps(checks["privacy_report"], ensure_ascii=False),
                utc_now(),
                package_id,
            ),
        )
        raise ValueError("; ".join(checks["reasons"]))

    obj_map = {o["object_id"]: o for o in checks["objects"]}
    positions = [obj_map[i] for i in pkg["selected_position_ids"] if i in obj_map]
    principles = [obj_map[i] for i in pkg["selected_principle_ids"] if i in obj_map]
    methods = [obj_map[i] for i in pkg["selected_method_ids"] if i in obj_map]

    now = utc_now()
    pkg["status"] = "compiled"
    pkg["updated_at"] = now
    md = _render_package_markdown(pkg, positions, principles, methods)
    checksum = compute_package_checksum(
        {
            "package_id": pkg["package_id"],
            "version": pkg["version"],
            "markdown": md,
        }
    )

    conn.execute(
        """
        UPDATE expert_package
        SET status = 'compiled',
            confirmation_check_passed = 1,
            actuality_check_passed = 1,
            conditions_check_passed = 1,
            client_facts_excluded = 1,
            privacy_check_passed = 1,
            privacy_report_json = ?,
            compiled_markdown = ?,
            checksum = ?,
            updated_at = ?
        WHERE package_id = ?
        """,
        (
            json.dumps(checks["privacy_report"], ensure_ascii=False),
            md,
            checksum,
            now,
            package_id,
        ),
    )

    receipt = _emit_event(
        conn,
        event_bus,
        event_type="package.compiled",
        producer="G03",
        object_type="expert_package",
        object_id=package_id,
        payload={
            "package_id": package_id,
            "version": pkg["version"],
            "product_kind": pkg["product_kind"],
            "checksum": checksum,
            "elements_count": len(checks["objects"]),
        },
    )
    updated = conn.execute("SELECT * FROM expert_package WHERE package_id = ?", (package_id,)).fetchone()
    return {"package": parse_package_row(updated), "event": receipt}


def approve_package(
    conn: sqlite3.Connection,
    package_id: str,
    author_id: str,
) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM expert_package WHERE package_id = ?", (package_id,)).fetchone()
    if not row:
        raise KeyError(f"Package {package_id} not found")
    pkg = parse_package_row(row)
    if pkg["status"] not in ("compiled", "approved"):
        raise ValueError("Утверждать можно только скомпилированный пакет (status='compiled').")
    if not author_id or author_id.strip().lower() in ("collector", "ai", "bot"):
        raise PermissionError("Прямое утверждение собирателем или ИИ запрещено; требуется автор.")

    now = utc_now()
    conn.execute(
        """
        UPDATE expert_package
        SET status = 'approved', approved_by = ?, approved_at = ?, updated_at = ?
        WHERE package_id = ?
        """,
        (author_id.strip(), now, now, package_id),
    )
    updated = conn.execute("SELECT * FROM expert_package WHERE package_id = ?", (package_id,)).fetchone()
    return {"package": parse_package_row(updated)}


def publish_package(
    conn: sqlite3.Connection,
    event_bus: EventBus,
    package_id: str,
    published_by: str,
) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM expert_package WHERE package_id = ?", (package_id,)).fetchone()
    if not row:
        raise KeyError(f"Package {package_id} not found")
    pkg = parse_package_row(row)
    if pkg["status"] != "approved" or not pkg.get("approved_by"):
        raise ValueError("Публикация возможна только после компиляции и утверждения автором (status='approved').")
    if not pkg["confirmation_check_passed"] or not pkg["privacy_check_passed"]:
        raise ValueError("Пакет не прошёл проверки подтверждения или конфиденциальности.")

    now = utc_now()
    conn.execute(
        """
        UPDATE expert_package
        SET status = 'published', published_at = ?, updated_at = ?
        WHERE package_id = ?
        """,
        (now, now, package_id),
    )
    receipt = _emit_event(
        conn,
        event_bus,
        event_type="package.published",
        producer="G03",
        object_type="expert_package",
        object_id=package_id,
        payload={
            "package_id": package_id,
            "version": pkg["version"],
            "product_kind": pkg["product_kind"],
            "approved_by": pkg["approved_by"],
            "published_by": published_by,
            "checksum": pkg["checksum"],
        },
    )
    updated = conn.execute("SELECT * FROM expert_package WHERE package_id = ?", (package_id,)).fetchone()
    return {"package": parse_package_row(updated), "event": receipt}


def compute_packages_diff(
    conn: sqlite3.Connection,
    from_package_id: str,
    to_package_id: str,
) -> dict[str, Any]:
    r1 = conn.execute("SELECT * FROM expert_package WHERE package_id = ?", (from_package_id,)).fetchone()
    r2 = conn.execute("SELECT * FROM expert_package WHERE package_id = ?", (to_package_id,)).fetchone()
    if not r1 or not r2:
        raise KeyError("Один или оба пакета не найдены.")
    p1 = parse_package_row(r1)
    p2 = parse_package_row(r2)
    diff_lines = list(
        difflib.unified_diff(
            (p1["compiled_markdown"] or "").splitlines(keepends=True),
            (p2["compiled_markdown"] or "").splitlines(keepends=True),
            fromfile=f"{p1['package_id']} ({p1['version']})",
            tofile=f"{p2['package_id']} ({p2['version']})",
        )
    )
    return {
        "from_package": {"package_id": p1["package_id"], "version": p1["version"], "checksum": p1["checksum"]},
        "to_package": {"package_id": p2["package_id"], "version": p2["version"], "checksum": p2["checksum"]},
        "added_positions": sorted(set(p2["selected_position_ids"]) - set(p1["selected_position_ids"])),
        "removed_positions": sorted(set(p1["selected_position_ids"]) - set(p2["selected_position_ids"])),
        "added_principles": sorted(set(p2["selected_principle_ids"]) - set(p1["selected_principle_ids"])),
        "added_methods": sorted(set(p2["selected_method_ids"]) - set(p1["selected_method_ids"])),
        "unified_diff": "".join(diff_lines) or "(Изменений в тексте пакета нет)",
    }


def _synthesize_external_comparison(
    query: str,
    pkg: dict[str, Any],
    objects: list[dict[str, Any]],
) -> tuple[str, str, list[dict[str, Any]]]:
    q_low = (query or "").lower()
    if "мкд" in q_low or "426" in q_low or "публичн" in q_low:
        base = (
            "Базовый ответ (без пакета, симуляция): Договор управления МКД может рассматриваться как "
            "публичный договор по ст. 426 ГК РФ, требующий одинаковых условий для всех обратившихся."
        )
        refined = (
            f"Уточнённый ответ с пакетом {pkg['package_id']} ({pkg['version']}, симуляция): "
            "Проверьте наличие действующего решения ОСС (ст. 162 ЖК РФ). "
            "Договор управления МКД квалифицируется не как публичный (ст. 426 ГК РФ), а как договор "
            "с условиями, утверждёнными ОСС конкретного дома, с учётом автономии воли (ст. 9 ГК РФ) "
            "и принципа добросовестности."
        )
    elif "радиатор" in q_low or "кран" in q_low or "залив" in q_low:
        base = (
            "Базовый ответ (без пакета, симуляция): За радиатор внутри квартиры отвечает собственник помещения."
        )
        refined = (
            f"Уточнённый ответ с пакетом {pkg['package_id']} ({pkg['version']}, симуляция): "
            "Сработал метод «шва нормы»: до вывода обязательны диагностические вопросы — "
            "чей интерес защищается, было ли первое отключающее устройство (акт осмотра) и "
            "имела ли место самовольная замена прибора (ст. 14 ГК РФ, п. 6 ПП РФ № 491)."
        )
    elif "сои" in q_low or "одпу" in q_low:
        base = (
            "Базовый ответ (без пакета, симуляция): При наличии ОДПУ начисления распределяются по фактическим показаниям."
        )
        refined = (
            f"Уточнённый ответ с пакетом {pkg['package_id']} ({pkg['version']}, симуляция): "
            "Без решения ОСС ежемесячное начисление КР на СОИ ограничено нормативом (ч. 9.2 ст. 156 ЖК РФ), "
            "а корректировка проводится в рамках годового перерасчёта по ПП РФ № 92."
        )
    else:
        base = (
            "Базовый ответ (без пакета, симуляция): Общий справочный ответ без учёта авторского профиля и ограничений."
        )
        titles = "; ".join(o["title"] for o in objects[:3]) or "опубликованные элементы"
        refined = (
            f"Уточнённый ответ с пакетом {pkg['package_id']} ({pkg['version']}, симуляция): "
            f"Применены подтверждённые элементы ({titles}). Проверьте условия применимости и ограничения пакета."
        )

    used_elements = [
        {
            "object_id": o["object_id"],
            "object_kind": o["object_kind"],
            "title": o["title"],
            "version": f"v{o['current_version']}",
            "allowed_link": f"#/profile/object/{o['object_id']}",
        }
        for o in objects
    ]
    return base, refined, used_elements


def execute_external_package_query(
    conn: sqlite3.Connection,
    event_bus: EventBus,
    *,
    package_id: str,
    query: str,
    client_name: str = "External-Platform-Demo",
    transport: str = "EXTERNAL_UI",
    endpoint: str = "/api/v1/output/external/query",
) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM expert_package WHERE package_id = ?", (package_id,)).fetchone()
    req_id = f"EXT-{uuid.uuid4().hex[:10].upper()}"
    now = utc_now()

    if not row:
        conn.execute(
            """
            INSERT INTO external_request_log (
                request_id, transport, endpoint, client_name, package_id, package_version,
                query_text, base_answer, refined_answer, used_elements_json, http_status,
                blocked_reason, is_synthetic_comparison, created_at
            ) VALUES (?, ?, ?, ?, ?, NULL, ?, '', '', '[]', 404, 'package_not_found', 1, ?)
            """,
            (req_id, transport, endpoint, client_name, package_id, query, now),
        )
        raise KeyError(f"Package {package_id} not found")

    pkg = parse_package_row(row)
    if pkg["status"] != "published":
        reason = f"Доступ запрещён: пакет {package_id} имеет статус '{pkg['status']}' (не опубликован)."
        conn.execute(
            """
            INSERT INTO external_request_log (
                request_id, transport, endpoint, client_name, package_id, package_version,
                query_text, base_answer, refined_answer, used_elements_json, http_status,
                blocked_reason, is_synthetic_comparison, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, '', '', '[]', 403, ?, 1, ?)
            """,
            (req_id, transport, endpoint, client_name, package_id, pkg["version"], query, reason, now),
        )
        raise PermissionError(reason)

    all_ids = [
        *pkg["selected_position_ids"],
        *pkg["selected_principle_ids"],
        *pkg["selected_method_ids"],
    ]
    objects = _fetch_profile_objects(conn, all_ids)
    base_ans, refined_ans, used_elements = _synthesize_external_comparison(query, pkg, objects)

    conn.execute(
        """
        INSERT INTO external_request_log (
            request_id, transport, endpoint, client_name, package_id, package_version,
            query_text, base_answer, refined_answer, used_elements_json, http_status,
            blocked_reason, is_synthetic_comparison, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 200, NULL, 1, ?)
        """,
        (
            req_id,
            transport,
            endpoint,
            client_name,
            package_id,
            pkg["version"],
            query,
            base_ans,
            refined_ans,
            json.dumps(used_elements, ensure_ascii=False),
            now,
        ),
    )
    receipt = _emit_event(
        conn,
        event_bus,
        event_type="external.request_completed",
        producer="X01" if transport != "MCP" else "X02",
        object_type="external_request",
        object_id=req_id,
        payload={
            "request_id": req_id,
            "transport": transport,
            "package_id": package_id,
            "package_version": pkg["version"],
            "used_count": len(used_elements),
            "is_synthetic_comparison": True,
        },
    )
    return {
        "request_id": req_id,
        "package_id": package_id,
        "package_version": pkg["version"],
        "checksum": pkg["checksum"],
        "query": query,
        "base_answer": base_ans,
        "refined_answer": refined_ans,
        "used_elements": used_elements,
        "provenance_links": pkg["provenance"],
        "conditions": pkg["conditions"],
        "limitations": pkg["limitations"],
        "is_synthetic_comparison": True,
        "disclaimer": "Синтетическое сравнение для демонстрации механики; не является доказательством эффективности.",
        "event": receipt,
        "created_at": now,
    }


def submit_external_feedback(
    conn: sqlite3.Connection,
    *,
    request_id: str | None,
    package_id: str | None,
    package_version: str | None,
    client_label: str,
    kind: str,
    text: str,
) -> dict[str, Any]:
    fb_id = f"FB-EXT-{uuid.uuid4().hex[:8].upper()}"
    scan = scan_privacy_and_sanitize(text)
    now = utc_now()
    conn.execute(
        """
        INSERT INTO external_feedback_submission (
            feedback_id, request_id, package_id, package_version, client_label,
            kind, sanitized_text, pii_redacted, routed_to_gateway, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'G01_READONLY_IN', 'queued_for_author', ?)
        """,
        (
            fb_id,
            request_id,
            package_id,
            package_version,
            client_label,
            kind,
            scan["sanitized_text"],
            1 if not scan["passed"] else 0,
            now,
        ),
    )
    row = conn.execute(
        "SELECT * FROM external_feedback_submission WHERE feedback_id = ?", (fb_id,)
    ).fetchone()
    return dict(row)
