"""Zero-dependency MCP (JSON-RPC 2.0 over stdio) server & in-process tool dispatcher.

Exposes read-only tools over the synthetic GigaLegal_Demo_2026 SQLite database:
- ping
- list_profiles
- search_legal_positions
- fetch_rule
- fetch_shift
- check_applicability
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from .db import DEFAULT_DB_PATH, connect, utc_now
from .domain import matches_applicability, serialize_position_row, serialize_shift_row

TOOLS_SPEC = [
    {
        "name": "ping",
        "description": "Проверка доступности MCP-шлюза экспертных профилей.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "list_profiles",
        "description": "Список доступных авторских экспертных профилей и их актуальных версий.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "search_legal_positions",
        "description": "Поиск подтверждённых экспертных позиций, применимых к запросу.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Юридический вопрос или ключевые термины"},
                "profile_id": {"type": "string", "description": "Идентификатор профиля (по умолчанию expert-civil-zhkh)"},
                "include_needs_review": {"type": "boolean", "default": False},
            },
            "required": ["query"],
        },
    },
    {
        "name": "fetch_rule",
        "description": "Получить полную карточку экспертной позиции по position_id.",
        "inputSchema": {
            "type": "object",
            "properties": {"position_id": {"type": "string"}},
            "required": ["position_id"],
        },
    },
    {
        "name": "fetch_shift",
        "description": "Получить объект сдвига (Shift Object) с двухвременными датами, структурой аргументации и диагностическими вопросами.",
        "inputSchema": {
            "type": "object",
            "properties": {"shift_id": {"type": "string", "description": "Идентификатор сдвига, например SHIFT-101 или SHIFT-103"}},
            "required": ["shift_id"],
        },
    },
    {
        "name": "check_applicability",
        "description": "Проверить применимость конкретной позиции к тексту вопроса.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "position_id": {"type": "string"},
                "query": {"type": "string"},
            },
            "required": ["position_id", "query"],
        },
    },
    {
        "name": "list_published_packages",
        "description": "Список исключительно опубликованных экспертных пакетов (черновики скрыты).",
        "inputSchema": {
            "type": "object",
            "properties": {"profile_id": {"type": "string"}},
            "required": [],
        },
    },
    {
        "name": "fetch_published_principles",
        "description": "Просмотр подтверждённых принципов из опубликованных экспертных пакетов (Read-Only).",
        "inputSchema": {
            "type": "object",
            "properties": {"package_id": {"type": "string"}},
            "required": [],
        },
    },
    {
        "name": "fetch_published_methods",
        "description": "Просмотр подтверждённых методов и операций из опубликованных экспертных пакетов (Read-Only).",
        "inputSchema": {
            "type": "object",
            "properties": {"package_id": {"type": "string"}},
            "required": [],
        },
    },
    {
        "name": "list_package_versions",
        "description": "Версии и checksum опубликованных экспертных пакетов (без черновиков и клиентских данных).",
        "inputSchema": {
            "type": "object",
            "properties": {"profile_id": {"type": "string"}},
            "required": [],
        },
    },
]


def call_mcp_tool(
    tool_name: str,
    arguments: dict[str, Any] | None = None,
    db_path: Path = DEFAULT_DB_PATH,
    log_usage: bool = True,
) -> dict[str, Any]:
    """Execute an MCP tool against the demo SQLite database."""
    args = arguments or {}
    conn = connect(db_path)
    try:
        if tool_name == "ping":
            return {
                "status": "ok",
                "server": "GigaLegal-Expert-Profile-MCP",
                "protocol": "2025-11-25",
                "mode": "read_only_synthetic_demo",
            }

        if tool_name == "list_profiles":
            rows = conn.execute("SELECT * FROM profile ORDER BY profile_id").fetchall()
            return {"profiles": [dict(r) for r in rows]}

        if tool_name == "search_legal_positions":
            query = str(args.get("query") or "")
            profile_id = str(args.get("profile_id") or "expert-civil-zhkh")
            include_review = bool(args.get("include_needs_review", False))

            statuses = ("confirmed", "needs_review") if include_review else ("confirmed",)
            placeholders = ",".join("?" for _ in statuses)
            rows = conn.execute(
                f"SELECT * FROM position WHERE profile_id = ? AND status IN ({placeholders}) ORDER BY position_id",
                (profile_id, *statuses),
            ).fetchall()

            positions = [serialize_position_row(r) for r in rows]
            matched = [p for p in positions if matches_applicability(p, query)]

            prof = conn.execute("SELECT current_version FROM profile WHERE profile_id = ?", (profile_id,)).fetchone()
            prof_ver = prof["current_version"] if prof else "v1.0"

            if log_usage:
                conn.execute(
                    """
                    INSERT INTO api_usage_log (
                        client_name, transport, endpoint, profile_id, profile_version,
                        matched_positions_json, query_text, created_at
                    ) VALUES (?, 'MCP', 'tools/call:search_legal_positions', ?, ?, ?, ?, ?)
                    """,
                    (
                        "MCP-External-Agent",
                        profile_id,
                        prof_ver,
                        json.dumps([m["position_id"] for m in matched]),
                        query,
                        utc_now(),
                    ),
                )
                conn.commit()

            return {
                "profile_id": profile_id,
                "profile_version": prof_ver,
                "query": query,
                "matched_count": len(matched),
                "positions": matched,
            }

        if tool_name == "fetch_rule":
            pid = str(args.get("position_id") or "")
            row = conn.execute("SELECT * FROM position WHERE position_id = ?", (pid,)).fetchone()
            if not row:
                return {"error": f"Position {pid} not found"}
            return {"position": serialize_position_row(row)}

        if tool_name == "fetch_shift":
            sid = str(args.get("shift_id") or "")
            row = conn.execute("SELECT * FROM shift_object WHERE shift_id = ?", (sid,)).fetchone()
            if not row:
                return {"error": f"Shift {sid} not found"}
            shift = serialize_shift_row(row)
            if log_usage:
                prof = conn.execute(
                    "SELECT current_version FROM profile WHERE profile_id = ?",
                    (shift["profile_id"],),
                ).fetchone()
                prof_ver = prof["current_version"] if prof else "v1.0"
                conn.execute(
                    """
                    INSERT INTO api_usage_log (
                        client_name, transport, endpoint, profile_id, profile_version,
                        matched_positions_json, query_text, created_at
                    ) VALUES (?, 'MCP', 'tools/call:fetch_shift', ?, ?, ?, ?, ?)
                    """,
                    (
                        "MCP-External-Agent",
                        shift["profile_id"],
                        prof_ver,
                        json.dumps([shift["shift_id"]]),
                        shift["title"],
                        utc_now(),
                    ),
                )
                conn.commit()
            return {"shift": shift}

        if tool_name == "check_applicability":
            pid = str(args.get("position_id") or "")
            query = str(args.get("query") or "")
            row = conn.execute("SELECT * FROM position WHERE position_id = ?", (pid,)).fetchone()
            if not row:
                return {"error": f"Position {pid} not found"}
            pos = serialize_position_row(row)
            return {
                "position_id": pid,
                "applies": matches_applicability(pos, query),
                "status": pos["status"],
                "all_terms": pos["all_terms"],
                "exclude_terms": pos["exclude_terms"],
            }

        if tool_name == "list_published_packages":
            profile_id = args.get("profile_id")
            if profile_id:
                rows = conn.execute(
                    """
                    SELECT package_id, profile_id, product_kind, title, author_label, version,
                           domain_scope, status, checksum, published_at, approved_by
                    FROM expert_package
                    WHERE profile_id = ? AND status = 'published'
                    ORDER BY published_at DESC
                    """,
                    (str(profile_id),),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT package_id, profile_id, product_kind, title, author_label, version,
                           domain_scope, status, checksum, published_at, approved_by
                    FROM expert_package
                    WHERE status = 'published'
                    ORDER BY published_at DESC
                    """
                ).fetchall()
            return {
                "mode": "read_only_published_only",
                "drafts_exposed": False,
                "packages": [dict(r) for r in rows],
            }

        if tool_name in ("fetch_published_principles", "fetch_published_methods"):
            pkg_id = args.get("package_id")
            if pkg_id:
                pkg_row = conn.execute(
                    "SELECT package_id, status, selected_principle_ids_json, selected_method_ids_json FROM expert_package WHERE package_id = ?",
                    (str(pkg_id),),
                ).fetchone()
                if not pkg_row:
                    return {"error": f"Package {pkg_id} not found"}
                if pkg_row["status"] != "published":
                    return {
                        "error": f"access_denied: package {pkg_id} is '{pkg_row['status']}' (drafts are not accessible via MCP)"
                    }
                key = "selected_principle_ids_json" if tool_name == "fetch_published_principles" else "selected_method_ids_json"
                ids = json.loads(pkg_row[key])
            else:
                pkg_rows = conn.execute(
                    "SELECT selected_principle_ids_json, selected_method_ids_json FROM expert_package WHERE status = 'published'"
                ).fetchall()
                key = "selected_principle_ids_json" if tool_name == "fetch_published_principles" else "selected_method_ids_json"
                seen: set[str] = set()
                ids = []
                for pr in pkg_rows:
                    for item_id in json.loads(pr[key]):
                        if item_id not in seen:
                            seen.add(item_id)
                            ids.append(item_id)
            if not ids:
                return {"items": []}
            ph = ",".join("?" for _ in ids)
            rows = conn.execute(
                f"""
                SELECT object_id, object_kind, title, summary, current_version, confirmation_status, source_ref
                FROM profile_object
                WHERE object_id IN ({ph}) AND confirmation_status = 'confirmed'
                ORDER BY object_id
                """,
                tuple(ids),
            ).fetchall()
            return {"mode": "read_only_published_only", "items": [dict(r) for r in rows]}

        if tool_name == "list_package_versions":
            profile_id = args.get("profile_id")
            if profile_id:
                rows = conn.execute(
                    """
                    SELECT package_id, version, product_kind, status, checksum, parent_package_id,
                           published_at, approved_by, changelog
                    FROM expert_package
                    WHERE profile_id = ? AND status = 'published'
                    ORDER BY published_at ASC
                    """,
                    (str(profile_id),),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT package_id, version, product_kind, status, checksum, parent_package_id,
                           published_at, approved_by, changelog
                    FROM expert_package
                    WHERE status = 'published'
                    ORDER BY published_at ASC
                    """
                ).fetchall()
            return {"versions": [dict(r) for r in rows], "drafts_exposed": False}

        if tool_name in ("fetch_archive", "fetch_interview", "read_client_archive", "list_interviews", "raw_cases"):
            return {
                "error": f"access_denied: '{tool_name}' is blocked; MCP provides read-only access only to published expert artifacts, never to client archives or interviews."
            }

        return {"error": f"Unknown tool: {tool_name}"}
    finally:
        conn.close()


def handle_jsonrpc_message(msg: dict[str, Any], db_path: Path = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    """Handle one MCP JSON-RPC 2.0 message."""
    method = msg.get("method")
    msg_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        result = {
            "protocolVersion": "2025-11-25",
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "GigaLegal-Expert-Profile-MCP", "version": "1.0.0-demo"},
        }
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS_SPEC}}

    if method == "tools/call":
        name = params.get("name", "")
        arguments = params.get("arguments") or {}
        payload = call_mcp_tool(name, arguments, db_path=db_path)
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                "isError": "error" in payload,
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def run_stdio_server(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Run MCP stdio loop."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle_jsonrpc_message(msg, db_path=db_path)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    run_stdio_server()
