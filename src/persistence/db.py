"""Persistencia local en SQLite (Constitución Principio III: todo queda local).

Tablas: user_profiles, generated_portfolios, price_cache, schema_version.
Ningún dato del perfil sale de la máquina.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from src.common.domain import DecisionTrace
from src.config import REPO_ROOT, get_config

SCHEMA_VERSION = 1

# Permite a los tests aislar la base de datos sin tocar la del usuario.
DB_PATH_ENV = "ROBOADVISOR_DB_PATH"


def _resolve(path_str: str) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else REPO_ROOT / p


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    if db_path is None:
        env_path = os.environ.get(DB_PATH_ENV)
        db_path = Path(env_path) if env_path else _resolve(get_config().persistence.db_path)
    db_path = Path(db_path)
    if str(db_path) != ":memory:":
        db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    init_schema(conn)
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS user_profiles (
            response_id TEXT PRIMARY KEY,
            answers_json TEXT NOT NULL,
            profile TEXT NOT NULL,
            score INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS generated_portfolios (
            trace_id TEXT PRIMARY KEY,
            response_id TEXT NOT NULL,
            profile TEXT NOT NULL,
            portfolio_json TEXT NOT NULL,
            metrics_json TEXT,
            explanation_id TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS price_cache (
            ticker TEXT PRIMARY KEY,
            series_json TEXT NOT NULL,
            as_of TEXT NOT NULL,
            fetched_at TEXT NOT NULL,
            source TEXT NOT NULL
        );
        """
    )
    row = conn.execute("SELECT version FROM schema_version LIMIT 1").fetchone()
    if row is None:
        conn.execute("INSERT INTO schema_version (version) VALUES (?)", (SCHEMA_VERSION,))
    conn.commit()


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def save_profile(
    conn: sqlite3.Connection,
    response_id: str,
    answers: dict[str, str],
    profile: str,
    score: int,
) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO user_profiles "
        "(response_id, answers_json, profile, score, created_at) VALUES (?, ?, ?, ?, ?)",
        (response_id, json.dumps(answers), profile, score, _now_iso()),
    )
    conn.commit()


def save_trace(conn: sqlite3.Connection, trace: DecisionTrace) -> None:
    """Persiste una traza de decisión (Principio V: reconstruible)."""
    portfolio_json = json.dumps(
        {"profile": trace.profile.value, "allocations": trace.portfolio.allocations}
    )
    metrics_json = None
    if trace.metrics is not None:
        m = trace.metrics
        metrics_json = json.dumps(
            {
                "expected_return_annual": m.expected_return_annual,
                "volatility_annual": m.volatility_annual,
                "max_drawdown": m.max_drawdown,
                "correlations": m.correlations,
                "window_years": m.window_years,
                "as_of": m.as_of.isoformat(),
                "warnings": m.warnings,
            }
        )
    conn.execute(
        "INSERT OR REPLACE INTO generated_portfolios "
        "(trace_id, response_id, profile, portfolio_json, metrics_json, explanation_id, "
        "created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            trace.trace_id,
            trace.response_id,
            trace.profile.value,
            portfolio_json,
            metrics_json,
            trace.explanation_id,
            _now_iso(),
        ),
    )
    conn.commit()


def load_trace_row(conn: sqlite3.Connection, trace_id: str) -> dict | None:
    row = conn.execute(
        "SELECT * FROM generated_portfolios WHERE trace_id = ?", (trace_id,)
    ).fetchone()
    return dict(row) if row else None
