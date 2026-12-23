"""Idempotent seed data for Stage 06: Output Gateway & External Platform."""

from __future__ import annotations

import json
import sqlite3

from .db import utc_now
from .output_service import (
    DEFAULT_PERMISSIONS,
    _fetch_profile_objects,
    _render_package_markdown,
    compute_package_checksum,
)


def seed_output_data(conn: sqlite3.Connection) -> None:
    existing = conn.execute("SELECT COUNT(*) FROM expert_package").fetchone()[0]
    if existing > 0:
        return

    now = utc_now()
    seed_specs = [
        {
            "package_id": "PKG-ZHKH-1.0",
            "profile_id": "expert-civil-zhkh",
            "product_kind": "expert_package",
            "title": "Экспертный пакет ЖКХ: базовый выпуск (v1.0)",
            "author_label": "Эксперт №1 (Синтетический профиль)",
            "version": "v1.0",
            "domain_scope": "ЖКХ и гражданско-правовая практика РФ",
            "positions": ["PO-POS-SOI", "PO-POS-MKD"],
            "principles": ["PO-PRIN-PROP"],
            "methods": ["PO-OPER-OSS"],
            "conditions": [
                "Применяется к спорам по управлению МКД и начислению КР на СОИ в РФ.",
                "Требуется предварительная проверка наличия решения ОСС.",
            ],
            "limitations": [
                "Не заменяет индивидуальную правовую консультацию.",
                "Клиентская фактура и ПДн исключены из пакета.",
            ],
            "status": "published",
            "approved_by": "expert-civil-zhkh",
            "approved_at": "2026-05-10T10:00:00Z",
            "published_at": "2026-05-10T10:05:00Z",
            "parent_package_id": None,
            "changelog": "Первичная публикация базового набора подтверждённых позиций.",
        },
        {
            "package_id": "PKG-ZHKH-1.1",
            "profile_id": "expert-civil-zhkh",
            "product_kind": "expert_package",
            "title": "Экспертный пакет ЖКХ: расширенный выпуск с «швом нормы» (v1.1)",
            "author_label": "Эксперт №1 (Синтетический профиль)",
            "version": "v1.1",
            "domain_scope": "ЖКХ и гражданско-правовая практика РФ",
            "positions": ["PO-POS-SOI", "PO-POS-MKD", "PO-POS-RAD"],
            "principles": ["PO-PRIN-PROP", "PO-PRIN-GOODFAITH"],
            "methods": ["PO-OPER-OSS", "PO-METH-SEAM", "PO-DIAG-RAD"],
            "conditions": [
                "Применяется к спорам по управлению МКД, КР на СОИ и заливу из-за радиаторов отопления в РФ.",
                "Перед ответом по радиатору без кранов обязателен блок диагностических вопросов.",
                "Требуется проверка наличия решения ОСС перед применением ст. 426 ГК РФ.",
            ],
            "limitations": [
                "Не заменяет индивидуальную правовую консультацию.",
                "Не включает неподтверждённые гипотезы ИИ и клиентские архивы.",
                "Синтетический демонстрационный выпуск.",
            ],
            "status": "published",
            "approved_by": "expert-civil-zhkh",
            "approved_at": "2026-05-20T12:00:00Z",
            "published_at": "2026-05-20T12:10:00Z",
            "parent_package_id": "PKG-ZHKH-1.0",
            "changelog": "Добавлена позиция PO-POS-RAD, принцип добросовестности и метод «шва нормы» с диагностикой.",
        },
        {
            "package_id": "PKG-ZHKH-DRAFT-01",
            "profile_id": "expert-civil-zhkh",
            "product_kind": "skill",
            "title": "Черновик скилла: проверка прямых договоров РСО (не опубликован)",
            "author_label": "Эксперт №1 (Синтетический профиль)",
            "version": "v1.2-draft",
            "domain_scope": "ЖКХ (черновая гипотеза)",
            "positions": ["PO-POS-MKD", "PO-HYP-001"],
            "principles": ["PO-PRIN-GOODFAITH"],
            "methods": ["PO-OPER-OSS"],
            "conditions": [
                "Черновик: не для внешнего использования.",
            ],
            "limitations": [
                "Содержит неподтверждённую гипотезу PO-HYP-001.",
            ],
            "status": "draft",
            "approved_by": None,
            "approved_at": None,
            "published_at": None,
            "parent_package_id": "PKG-ZHKH-1.1",
            "changelog": "Рабочий черновик для проверки запрета публикации неподтверждённой гипотезы.",
        },
    ]

    for spec in seed_specs:
        all_ids = [*spec["positions"], *spec["principles"], *spec["methods"]]
        objs = _fetch_profile_objects(conn, all_ids)
        obj_map = {o["object_id"]: o for o in objs}
        pos_objs = [obj_map[i] for i in spec["positions"] if i in obj_map]
        prin_objs = [obj_map[i] for i in spec["principles"] if i in obj_map]
        meth_objs = [obj_map[i] for i in spec["methods"] if i in obj_map]

        confirmed_ok = all(o["confirmation_status"] == "confirmed" for o in objs) and bool(objs)
        actuality_ok = all(o["actuality_status"] not in ("superseded", "deprecated") for o in objs) and bool(objs)
        provenance = [
            {
                "ref_id": f"{o['object_id']}@v{o['current_version']}",
                "kind": o["object_kind"],
                "label": o["title"],
                "source_ref": o.get("source_ref") or "profile_object",
                "allowed_link": f"#/profile/object/{o['object_id']}",
            }
            for o in objs
        ]
        temp_pkg = {
            "package_id": spec["package_id"],
            "title": spec["title"],
            "author_label": spec["author_label"],
            "version": spec["version"],
            "product_kind": spec["product_kind"],
            "domain_scope": spec["domain_scope"],
            "status": spec["status"],
            "updated_at": spec["published_at"] or now,
            "checksum": "pending",
            "conditions": spec["conditions"],
            "limitations": spec["limitations"],
            "provenance": provenance,
        }
        md = _render_package_markdown(temp_pkg, pos_objs, prin_objs, meth_objs) if spec["status"] == "published" else ""
        checksum = compute_package_checksum(
            {
                "package_id": spec["package_id"],
                "version": spec["version"],
                "positions": sorted(spec["positions"]),
                "principles": sorted(spec["principles"]),
                "methods": sorted(spec["methods"]),
                "markdown": md,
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
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                spec["package_id"],
                spec["profile_id"],
                spec["product_kind"],
                spec["title"],
                spec["author_label"],
                spec["version"],
                spec["domain_scope"],
                json.dumps(spec["positions"], ensure_ascii=False),
                json.dumps(spec["principles"], ensure_ascii=False),
                json.dumps(spec["methods"], ensure_ascii=False),
                json.dumps(spec["conditions"], ensure_ascii=False),
                json.dumps(spec["limitations"], ensure_ascii=False),
                json.dumps(provenance, ensure_ascii=False),
                json.dumps(DEFAULT_PERMISSIONS, ensure_ascii=False),
                spec["status"],
                int(confirmed_ok),
                int(actuality_ok),
                json.dumps({"passed": True, "findings": [], "sanitized_text": ""}, ensure_ascii=False),
                md,
                checksum,
                spec["approved_by"],
                spec["approved_at"],
                spec["published_at"],
                spec["parent_package_id"],
                spec["changelog"],
                now,
                spec["published_at"] or now,
            ),
        )
