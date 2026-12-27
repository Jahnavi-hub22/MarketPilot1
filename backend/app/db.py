from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

from app.config import get_settings


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 260_000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    # Support both v1 (120k) & v2 (260k) hashes smoothly if existing rows exist
    for iters in (260_000, 120_000):
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iters).hex()
        if secrets.compare_digest(actual, expected_hex):
            return True
    return False


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class LocalDatabase:
    """SQLite persistence layer with Supabase-compatible schema, RBAC, 2FA, sessions, audit logs & live news cache."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._migrate_existing_columns()
        self._seed_defaults()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    full_name TEXT DEFAULT '',
                    role TEXT NOT NULL DEFAULT 'viewer',
                    is_demo INTEGER NOT NULL DEFAULT 0,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    email_verified INTEGER NOT NULL DEFAULT 0,
                    totp_secret TEXT,
                    totp_pending_secret TEXT,
                    totp_enabled INTEGER NOT NULL DEFAULT 0,
                    dashboard_preferences_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT
                );

                CREATE TABLE IF NOT EXISTS user_sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    jti TEXT UNIQUE NOT NULL,
                    remember_me INTEGER NOT NULL DEFAULT 0,
                    ip_address TEXT DEFAULT 'unknown',
                    user_agent TEXT DEFAULT 'unknown',
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    revoked_at TEXT
                );

                CREATE TABLE IF NOT EXISTS email_verification_tokens (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    token_hash TEXT UNIQUE NOT NULL,
                    expires_at TEXT NOT NULL,
                    used_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS password_reset_tokens (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    token_hash TEXT UNIQUE NOT NULL,
                    expires_at TEXT NOT NULL,
                    used_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS two_factor_recovery_codes (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    code_hash TEXT NOT NULL,
                    used_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_logs (
                    id TEXT PRIMARY KEY,
                    actor_user_id TEXT,
                    actor_email TEXT,
                    event_type TEXT NOT NULL,
                    target_resource TEXT,
                    outcome TEXT NOT NULL DEFAULT 'success',
                    ip_address TEXT,
                    details_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS watchlists (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    company_name TEXT NOT NULL,
                    exchange TEXT NOT NULL DEFAULT 'NSE',
                    sector TEXT NOT NULL,
                    volume_z_threshold REAL NOT NULL DEFAULT 2.5,
                    price_z_threshold REAL NOT NULL DEFAULT 2.5,
                    volatility_ratio_threshold REAL NOT NULL DEFAULT 1.8,
                    auto_investigate INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, symbol)
                );

                CREATE TABLE IF NOT EXISTS alerts (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    symbol TEXT NOT NULL,
                    company_name TEXT NOT NULL,
                    exchange TEXT NOT NULL DEFAULT 'NSE',
                    sector TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    anomaly_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    explanation TEXT NOT NULL,
                    metrics_json TEXT NOT NULL,
                    data_mode TEXT NOT NULL,
                    data_source TEXT NOT NULL,
                    is_demo INTEGER NOT NULL DEFAULT 0,
                    correlation_key TEXT,
                    status TEXT NOT NULL DEFAULT 'open',
                    investigation_id TEXT,
                    detected_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS investigations (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    alert_id TEXT,
                    symbol TEXT NOT NULL,
                    company_name TEXT NOT NULL,
                    sector TEXT NOT NULL,
                    trigger_type TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'completed',
                    confidence_level TEXT NOT NULL,
                    data_mode TEXT NOT NULL,
                    llm_mode TEXT NOT NULL,
                    is_demo INTEGER NOT NULL DEFAULT 0,
                    report_json TEXT NOT NULL,
                    agent_traces_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS portfolio_holdings (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    company_name TEXT NOT NULL,
                    sector TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    average_buy_price REAL NOT NULL,
                    notes TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, symbol)
                );

                CREATE TABLE IF NOT EXISTS user_preferences (
                    user_id TEXT PRIMARY KEY,
                    volume_z_threshold REAL NOT NULL DEFAULT 2.5,
                    price_z_threshold REAL NOT NULL DEFAULT 2.5,
                    volatility_ratio_threshold REAL NOT NULL DEFAULT 1.8,
                    auto_investigate INTEGER NOT NULL DEFAULT 1,
                    notify_news_alerts INTEGER NOT NULL DEFAULT 1,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS news_articles (
                    id TEXT PRIMARY KEY,
                    article_hash TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    source TEXT NOT NULL,
                    url TEXT NOT NULL,
                    published_at TEXT NOT NULL,
                    ingested_at TEXT NOT NULL,
                    category TEXT NOT NULL,
                    sentiment TEXT NOT NULL,
                    sentiment_score REAL NOT NULL DEFAULT 0,
                    related_companies_json TEXT NOT NULL DEFAULT '[]',
                    related_symbols_json TEXT NOT NULL DEFAULT '[]',
                    related_sectors_json TEXT NOT NULL DEFAULT '[]',
                    credibility_tier TEXT NOT NULL,
                    verified_facts_json TEXT NOT NULL DEFAULT '[]',
                    market_implication_hypothesis TEXT DEFAULT '',
                    analysis_mode TEXT NOT NULL DEFAULT 'deterministic_nlp',
                    freshness_status TEXT NOT NULL DEFAULT 'LIVE'
                );

                CREATE TABLE IF NOT EXISTS news_source_health (
                    source_id TEXT PRIMARY KEY,
                    source_name TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    url TEXT NOT NULL,
                    status TEXT NOT NULL,
                    articles_fetched INTEGER NOT NULL DEFAULT 0,
                    last_attempt_at TEXT,
                    last_success_at TEXT,
                    error_message TEXT
                );
                """
            )

    def _migrate_existing_columns(self) -> None:
        """Safely adds v2 columns if upgrading an existing v1 SQLite database."""
        migrations = [
            ("users", "is_demo", "INTEGER NOT NULL DEFAULT 0"),
            ("users", "is_active", "INTEGER NOT NULL DEFAULT 1"),
            ("users", "email_verified", "INTEGER NOT NULL DEFAULT 0"),
            ("users", "totp_secret", "TEXT"),
            ("users", "totp_pending_secret", "TEXT"),
            ("users", "totp_enabled", "INTEGER NOT NULL DEFAULT 0"),
            ("users", "dashboard_preferences_json", "TEXT NOT NULL DEFAULT '{}'"),
            ("users", "updated_at", "TEXT"),
            ("alerts", "is_demo", "INTEGER NOT NULL DEFAULT 0"),
            ("alerts", "correlation_key", "TEXT"),
            ("investigations", "is_demo", "INTEGER NOT NULL DEFAULT 0"),
            ("user_preferences", "notify_news_alerts", "INTEGER NOT NULL DEFAULT 1"),
        ]
        with self.connect() as conn:
            for table, col, col_def in migrations:
                cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
                if col not in cols:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")

    def _seed_defaults(self) -> None:
        settings = get_settings()
        demo_user_id = "demo-user-001"
        now = utc_now_iso()
        with self.connect() as conn:
            # 1. Non-privileged Demo Sandbox identity (distinct from real registered users)
            existing_demo = conn.execute("SELECT id FROM users WHERE id = ?", (demo_user_id,)).fetchone()
            if not existing_demo:
                conn.execute(
                    """INSERT INTO users
                    (id, email, password_hash, full_name, role, is_demo, is_active, email_verified, totp_enabled, created_at, updated_at)
                    VALUES (?, ?, ?, ?, 'demo', 1, 1, 1, 0, ?, ?)""",
                    (
                        demo_user_id,
                        "demo@marketpilot.in",
                        hash_password(secrets.token_hex(24)),
                        "Demo Sandbox Visitor",
                        now,
                        now,
                    ),
                )
            else:
                # Ensure demo user never holds elevated role
                conn.execute(
                    "UPDATE users SET role = 'demo', is_demo = 1 WHERE id = ?",
                    (demo_user_id,),
                )

            # 2. Bootstrap Admin account (only if no real admin exists)
            admin_cnt = conn.execute(
                "SELECT COUNT(*) AS cnt FROM users WHERE role = 'admin' AND is_demo = 0"
            ).fetchone()["cnt"]
            if admin_cnt == 0:
                admin_id = "admin-user-001"
                existing_admin = conn.execute(
                    "SELECT id FROM users WHERE email = ?", (settings.bootstrap_admin_email.lower(),)
                ).fetchone()
                if not existing_admin:
                    conn.execute(
                        """INSERT INTO users
                        (id, email, password_hash, full_name, role, is_demo, is_active, email_verified, totp_enabled, created_at, updated_at)
                        VALUES (?, ?, ?, ?, 'admin', 0, 1, 1, 0, ?, ?)""",
                        (
                            admin_id,
                            settings.bootstrap_admin_email.lower(),
                            hash_password(settings.bootstrap_admin_password),
                            "Platform Administrator",
                            now,
                            now,
                        ),
                    )
                    conn.execute(
                        """INSERT OR IGNORE INTO user_preferences
                        (user_id, volume_z_threshold, price_z_threshold, volatility_ratio_threshold, auto_investigate, notify_news_alerts, updated_at)
                        VALUES (?, 2.5, 2.5, 1.8, 1, 1, ?)""",
                        (admin_id, now),
                    )

            # 3. Demo sandbox watchlist & hypothetical portfolio
            wl_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM watchlists WHERE user_id = ?", (demo_user_id,)
            ).fetchone()["cnt"]
            if wl_count == 0:
                default_wl = [
                    ("HDFCBANK", "HDFC Bank Ltd", "NSE", "Banking & Financial Services", 2.4, 2.2, 1.75),
                    ("INFY", "Infosys Ltd", "NSE", "Information Technology", 2.3, 2.2, 1.7),
                    ("RELIANCE", "Reliance Industries Ltd", "NSE", "Energy & Conglomerates", 2.5, 2.5, 1.8),
                    ("TCS", "Tata Consultancy Services Ltd", "NSE", "Information Technology", 2.5, 2.5, 1.8),
                    ("TATAMOTORS", "Tata Motors Ltd", "NSE", "Automobiles", 2.5, 2.5, 1.8),
                    ("CDSL", "Central Depository Services (India) Ltd", "NSE", "Capital Markets", 2.3, 2.3, 1.75),
                ]
                for sym, name, exch, sec, vz, pz, vr in default_wl:
                    conn.execute(
                        """INSERT INTO watchlists
                        (id, user_id, symbol, company_name, exchange, sector, volume_z_threshold, price_z_threshold, volatility_ratio_threshold, auto_investigate, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)""",
                        (str(uuid.uuid4()), demo_user_id, sym, name, exch, sec, vz, pz, vr, now),
                    )

            port_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM portfolio_holdings WHERE user_id = ?", (demo_user_id,)
            ).fetchone()["cnt"]
            if port_count == 0:
                default_holdings = [
                    ("HDFCBANK", "HDFC Bank Ltd", "Banking & Financial Services", 35, 1520.0, "Demo banking allocation"),
                    ("INFY", "Infosys Ltd", "Information Technology", 25, 1465.0, "Demo IT exposure"),
                    ("RELIANCE", "Reliance Industries Ltd", "Energy & Conglomerates", 20, 1265.0, "Demo conglomerate"),
                    ("CDSL", "Central Depository Services (India) Ltd", "Capital Markets", 30, 1180.0, "Demo capital markets"),
                ]
                for sym, name, sec, qty, avg_p, notes in default_holdings:
                    conn.execute(
                        """INSERT INTO portfolio_holdings
                        (id, user_id, symbol, company_name, sector, quantity, average_buy_price, notes, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (str(uuid.uuid4()), demo_user_id, sym, name, sec, qty, avg_p, notes, now),
                    )

            pref = conn.execute(
                "SELECT user_id FROM user_preferences WHERE user_id = ?", (demo_user_id,)
            ).fetchone()
            if not pref:
                conn.execute(
                    """INSERT INTO user_preferences
                    (user_id, volume_z_threshold, price_z_threshold, volatility_ratio_threshold, auto_investigate, notify_news_alerts, updated_at)
                    VALUES (?, 2.5, 2.5, 1.8, 1, 1, ?)""",
                    (demo_user_id, now),
                )

    def _normalize_user_row(self, row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        d["is_demo"] = bool(d.get("is_demo", 0))
        d["is_active"] = bool(d.get("is_active", 1))
        d["email_verified"] = bool(d.get("email_verified", 0))
        d["totp_enabled"] = bool(d.get("totp_enabled", 0))
        raw_prefs = d.get("dashboard_preferences_json") or "{}"
        try:
            d["dashboard_preferences"] = json.loads(raw_prefs)
        except Exception:
            d["dashboard_preferences"] = {}
        # Map legacy role names safely if upgrading existing v1 DB
        if d.get("role") in ("retail_investor", "student", "researcher"):
            d["role"] = "analyst"
        return d

    # --- Users ---
    def create_user(
        self,
        email: str,
        password: str,
        full_name: str,
        role: str = "analyst",
        email_verified: bool = False,
    ) -> dict[str, Any]:
        safe_role = role if role in ("analyst", "viewer") else "viewer"
        user_id = str(uuid.uuid4())
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO users
                (id, email, password_hash, full_name, role, is_demo, is_active, email_verified, totp_enabled, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 0, 1, ?, 0, ?, ?)""",
                (
                    user_id,
                    email.lower().strip(),
                    hash_password(password),
                    full_name.strip(),
                    safe_role,
                    1 if email_verified else 0,
                    now,
                    now,
                ),
            )
            conn.execute(
                """INSERT INTO user_preferences
                (user_id, volume_z_threshold, price_z_threshold, volatility_ratio_threshold, auto_investigate, notify_news_alerts, updated_at)
                VALUES (?, 2.5, 2.5, 1.8, 1, 1, ?)""",
                (user_id, now),
            )
            # Starter watchlist for individual workspace
            for sym, name, exch, sec in [
                ("HDFCBANK", "HDFC Bank Ltd", "NSE", "Banking & Financial Services"),
                ("INFY", "Infosys Ltd", "NSE", "Information Technology"),
                ("RELIANCE", "Reliance Industries Ltd", "NSE", "Energy & Conglomerates"),
            ]:
                conn.execute(
                    """INSERT INTO watchlists
                    (id, user_id, symbol, company_name, exchange, sector, volume_z_threshold, price_z_threshold, volatility_ratio_threshold, auto_investigate, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, 2.5, 2.5, 1.8, 1, ?)""",
                    (str(uuid.uuid4()), user_id, sym, name, exch, sec, now),
                )
        return self.get_user_by_id(user_id)  # type: ignore[return-value]

    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower().strip(),)).fetchone()
            return self._normalize_user_row(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return self._normalize_user_row(row) if row else None

    def list_users(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
            return [self._normalize_user_row(r) for r in rows]

    def update_user_role(self, user_id: str, role: str) -> Optional[dict[str, Any]]:
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                "UPDATE users SET role = ?, updated_at = ? WHERE id = ? AND is_demo = 0",
                (role, now, user_id),
            )
        return self.get_user_by_id(user_id)

    def update_user_status(self, user_id: str, is_active: bool) -> Optional[dict[str, Any]]:
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                "UPDATE users SET is_active = ?, updated_at = ? WHERE id = ? AND is_demo = 0",
                (1 if is_active else 0, now, user_id),
            )
            if not is_active:
                conn.execute("UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL", (now, user_id))
        return self.get_user_by_id(user_id)

    def update_user_profile_fields(self, user_id: str, full_name: str, dashboard_preferences: dict[str, Any]) -> Optional[dict[str, Any]]:
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                "UPDATE users SET full_name = ?, dashboard_preferences_json = ?, updated_at = ? WHERE id = ?",
                (full_name.strip(), json.dumps(dashboard_preferences), now, user_id),
            )
        return self.get_user_by_id(user_id)

    def update_user_password(self, user_id: str, new_password: str) -> None:
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
                (hash_password(new_password), now, user_id),
            )

    def mark_email_verified(self, user_id: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE users SET email_verified = 1, updated_at = ? WHERE id = ?",
                (utc_now_iso(), user_id),
            )

    # --- 2FA & Recovery Codes ---
    def set_pending_totp(self, user_id: str, secret: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE users SET totp_pending_secret = ?, updated_at = ? WHERE id = ?",
                (secret, utc_now_iso(), user_id),
            )

    def activate_totp(self, user_id: str, secret: str, raw_recovery_codes: list[str]) -> None:
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                "UPDATE users SET totp_secret = ?, totp_pending_secret = NULL, totp_enabled = 1, updated_at = ? WHERE id = ?",
                (secret, now, user_id),
            )
            conn.execute("DELETE FROM two_factor_recovery_codes WHERE user_id = ?", (user_id,))
            for code in raw_recovery_codes:
                conn.execute(
                    "INSERT INTO two_factor_recovery_codes (id, user_id, code_hash, created_at) VALUES (?, ?, ?, ?)",
                    (str(uuid.uuid4()), user_id, hash_token(code.upper().strip()), now),
                )

    def disable_totp(self, user_id: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE users SET totp_secret = NULL, totp_pending_secret = NULL, totp_enabled = 0, updated_at = ? WHERE id = ?",
                (utc_now_iso(), user_id),
            )
            conn.execute("DELETE FROM two_factor_recovery_codes WHERE user_id = ?", (user_id,))

    def consume_recovery_code(self, user_id: str, code: str) -> bool:
        code_h = hash_token(code.upper().strip())
        now = utc_now_iso()
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id FROM two_factor_recovery_codes WHERE user_id = ? AND code_hash = ? AND used_at IS NULL",
                (user_id, code_h),
            ).fetchone()
            if not row:
                return False
            conn.execute("UPDATE two_factor_recovery_codes SET used_at = ? WHERE id = ?", (now, row["id"]))
            return True

    def count_unused_recovery_codes(self, user_id: str) -> int:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM two_factor_recovery_codes WHERE user_id = ? AND used_at IS NULL",
                (user_id,),
            ).fetchone()
            return int(row["cnt"]) if row else 0

    # --- Email Verification & Password Reset Tokens ---
    def create_email_verification_token(self, user_id: str, raw_token: str, expires_at: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM email_verification_tokens WHERE user_id = ? AND used_at IS NULL", (user_id,))
            conn.execute(
                "INSERT INTO email_verification_tokens (id, user_id, token_hash, expires_at, created_at) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), user_id, hash_token(raw_token), expires_at, utc_now_iso()),
            )

    def consume_email_verification_token(self, raw_token: str) -> Optional[str]:
        now = utc_now_iso()
        th = hash_token(raw_token)
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM email_verification_tokens WHERE token_hash = ? AND used_at IS NULL",
                (th,),
            ).fetchone()
            if not row:
                return None
            if row["expires_at"] < now:
                return None
            conn.execute("UPDATE email_verification_tokens SET used_at = ? WHERE id = ?", (now, row["id"]))
            conn.execute("UPDATE users SET email_verified = 1, updated_at = ? WHERE id = ?", (now, row["user_id"]))
            return row["user_id"]

    def create_password_reset_token(self, user_id: str, raw_token: str, expires_at: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM password_reset_tokens WHERE user_id = ? AND used_at IS NULL", (user_id,))
            conn.execute(
                "INSERT INTO password_reset_tokens (id, user_id, token_hash, expires_at, created_at) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), user_id, hash_token(raw_token), expires_at, utc_now_iso()),
            )

    def consume_password_reset_token(self, raw_token: str) -> Optional[str]:
        now = utc_now_iso()
        th = hash_token(raw_token)
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM password_reset_tokens WHERE token_hash = ? AND used_at IS NULL",
                (th,),
            ).fetchone()
            if not row or row["expires_at"] < now:
                return None
            conn.execute("UPDATE password_reset_tokens SET used_at = ? WHERE id = ?", (now, row["id"]))
            return row["user_id"]

    # --- Sessions ---
    def create_session(
        self,
        user_id: str,
        jti: str,
        remember_me: bool,
        expires_at: str,
        ip_address: str = "unknown",
        user_agent: str = "unknown",
    ) -> str:
        sid = str(uuid.uuid4())
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO user_sessions (id, user_id, jti, remember_me, ip_address, user_agent, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (sid, user_id, jti, 1 if remember_me else 0, ip_address, user_agent[:200], utc_now_iso(), expires_at),
            )
        return sid

    def is_session_valid(self, jti: str) -> bool:
        now = utc_now_iso()
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, expires_at, revoked_at FROM user_sessions WHERE jti = ?",
                (jti,),
            ).fetchone()
            if not row or row["revoked_at"] is not None:
                return False
            return str(row["expires_at"]) > now

    def list_user_sessions(self, user_id: str) -> list[dict[str, Any]]:
        now = utc_now_iso()
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT * FROM user_sessions
                WHERE user_id = ? AND revoked_at IS NULL AND expires_at > ?
                ORDER BY created_at DESC""",
                (user_id, now),
            ).fetchall()
            return [{**dict(r), "remember_me": bool(r["remember_me"])} for r in rows]

    def revoke_session_by_jti(self, jti: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE user_sessions SET revoked_at = ? WHERE jti = ?", (utc_now_iso(), jti))

    def revoke_session_by_id(self, user_id: str, session_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE user_sessions SET revoked_at = ? WHERE id = ? AND user_id = ? AND revoked_at IS NULL",
                (utc_now_iso(), session_id, user_id),
            )
            return cur.rowcount > 0

    def revoke_all_user_sessions(self, user_id: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL",
                (utc_now_iso(), user_id),
            )

    # --- Audit Logs ---
    def log_audit_event(
        self,
        event_type: str,
        actor_user_id: Optional[str] = None,
        actor_email: Optional[str] = None,
        target_resource: Optional[str] = None,
        outcome: str = "success",
        ip_address: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO audit_logs
                (id, actor_user_id, actor_email, event_type, target_resource, outcome, ip_address, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(uuid.uuid4()),
                    actor_user_id,
                    actor_email,
                    event_type,
                    target_resource,
                    outcome,
                    ip_address,
                    json.dumps(details or {}),
                    utc_now_iso(),
                ),
            )

    def list_audit_logs(self, user_id: Optional[str] = None, limit: int = 100) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if user_id:
                rows = conn.execute(
                    "SELECT * FROM audit_logs WHERE actor_user_id = ? ORDER BY created_at DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["details"] = json.loads(d.pop("details_json") or "{}")
                out.append(d)
            return out

    # --- Watchlists ---
    def list_watchlist(self, user_id: str) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM watchlists WHERE user_id = ? ORDER BY created_at ASC", (user_id,)
            ).fetchall()
            return [{**dict(r), "auto_investigate": bool(r["auto_investigate"])} for r in rows]

    def upsert_watchlist_item(self, user_id: str, item: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT id FROM watchlists WHERE user_id = ? AND symbol = ?", (user_id, item["symbol"])
            ).fetchone()
            if existing:
                conn.execute(
                    """UPDATE watchlists SET volume_z_threshold = ?, price_z_threshold = ?,
                    volatility_ratio_threshold = ?, auto_investigate = ? WHERE id = ?""",
                    (
                        item["volume_z_threshold"],
                        item["price_z_threshold"],
                        item["volatility_ratio_threshold"],
                        1 if item["auto_investigate"] else 0,
                        existing["id"],
                    ),
                )
                row_id = existing["id"]
            else:
                row_id = str(uuid.uuid4())
                conn.execute(
                    """INSERT INTO watchlists
                    (id, user_id, symbol, company_name, exchange, sector, volume_z_threshold, price_z_threshold, volatility_ratio_threshold, auto_investigate, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        row_id,
                        user_id,
                        item["symbol"],
                        item["company_name"],
                        item.get("exchange", "NSE"),
                        item["sector"],
                        item["volume_z_threshold"],
                        item["price_z_threshold"],
                        item["volatility_ratio_threshold"],
                        1 if item["auto_investigate"] else 0,
                        now,
                    ),
                )
            row = conn.execute("SELECT * FROM watchlists WHERE id = ?", (row_id,)).fetchone()
            return {**dict(row), "auto_investigate": bool(row["auto_investigate"])}

    def delete_watchlist_item(self, user_id: str, symbol: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "DELETE FROM watchlists WHERE user_id = ? AND symbol = ?", (user_id, symbol.upper())
            )
            return cur.rowcount > 0

    # --- Preferences ---
    def get_preferences(self, user_id: str) -> dict[str, Any]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM user_preferences WHERE user_id = ?", (user_id,)).fetchone()
            if not row:
                return {
                    "volume_z_threshold": 2.5,
                    "price_z_threshold": 2.5,
                    "volatility_ratio_threshold": 1.8,
                    "auto_investigate": True,
                    "notify_news_alerts": True,
                }
            return {
                "volume_z_threshold": row["volume_z_threshold"],
                "price_z_threshold": row["price_z_threshold"],
                "volatility_ratio_threshold": row["volatility_ratio_threshold"],
                "auto_investigate": bool(row["auto_investigate"]),
                "notify_news_alerts": bool(row["notify_news_alerts"] if "notify_news_alerts" in row.keys() else 1),
            }

    def save_preferences(self, user_id: str, prefs: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO user_preferences
                (user_id, volume_z_threshold, price_z_threshold, volatility_ratio_threshold, auto_investigate, notify_news_alerts, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    volume_z_threshold = excluded.volume_z_threshold,
                    price_z_threshold = excluded.price_z_threshold,
                    volatility_ratio_threshold = excluded.volatility_ratio_threshold,
                    auto_investigate = excluded.auto_investigate,
                    notify_news_alerts = excluded.notify_news_alerts,
                    updated_at = excluded.updated_at""",
                (
                    user_id,
                    prefs["volume_z_threshold"],
                    prefs["price_z_threshold"],
                    prefs["volatility_ratio_threshold"],
                    1 if prefs["auto_investigate"] else 0,
                    1 if prefs.get("notify_news_alerts", True) else 0,
                    now,
                ),
            )
        return prefs

    # --- Alerts (Strict Workspace Isolation) ---
    def save_alert(self, alert: dict[str, Any], user_id: Optional[str] = None) -> dict[str, Any]:
        is_demo = bool(alert.get("is_demo", False)) or (user_id == "demo-user-001")
        corr_key = alert.get("correlation_key")
        with self.connect() as conn:
            if corr_key:
                existing = conn.execute(
                    "SELECT id FROM alerts WHERE correlation_key = ? AND (user_id = ? OR (user_id IS NULL AND ? IS NULL))",
                    (corr_key, user_id, user_id),
                ).fetchone()
                if existing:
                    return alert
            conn.execute(
                """INSERT OR REPLACE INTO alerts
                (id, user_id, symbol, company_name, exchange, sector, severity, anomaly_type, title, explanation,
                metrics_json, data_mode, data_source, is_demo, correlation_key, status, investigation_id, detected_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    alert["id"],
                    user_id,
                    alert["symbol"],
                    alert["company_name"],
                    alert.get("exchange", "NSE"),
                    alert["sector"],
                    alert["severity"],
                    alert["anomaly_type"],
                    alert["title"],
                    alert["explanation"],
                    json.dumps(alert["metrics"]),
                    alert["data_mode"],
                    alert["data_source"],
                    1 if is_demo else 0,
                    corr_key,
                    alert.get("status", "open"),
                    alert.get("investigation_id"),
                    alert["detected_at"],
                ),
            )
        return alert

    def list_alerts(self, user_id: str, include_demo: bool = False, limit: int = 50) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if user_id == "demo-user-001":
                rows = conn.execute(
                    "SELECT * FROM alerts WHERE user_id = ? OR is_demo = 1 ORDER BY detected_at DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
            elif include_demo:
                rows = conn.execute(
                    "SELECT * FROM alerts WHERE user_id = ? OR is_demo = 1 ORDER BY detected_at DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM alerts WHERE user_id = ? ORDER BY detected_at DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["metrics"] = json.loads(d.pop("metrics_json"))
                d["is_demo"] = bool(d.get("is_demo", 0))
                out.append(d)
            return out

    def update_alert_investigation(self, alert_id: str, investigation_id: str, status: str = "investigating") -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE alerts SET investigation_id = ?, status = ? WHERE id = ?",
                (investigation_id, status, alert_id),
            )

    def update_alert_status(self, alert_id: str, status: str, user_id: str, is_admin: bool = False) -> bool:
        with self.connect() as conn:
            if is_admin:
                cur = conn.execute("UPDATE alerts SET status = ? WHERE id = ?", (status, alert_id))
            else:
                cur = conn.execute(
                    "UPDATE alerts SET status = ? WHERE id = ? AND user_id = ?",
                    (status, alert_id, user_id),
                )
            return cur.rowcount > 0

    # --- Investigations (Strict Workspace Isolation) ---
    def save_investigation(self, inv: dict[str, Any], user_id: Optional[str] = None) -> dict[str, Any]:
        is_demo = bool(inv.get("is_demo", False)) or (user_id == "demo-user-001")
        with self.connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO investigations
                (id, user_id, alert_id, symbol, company_name, sector, trigger_type, status, confidence_level,
                data_mode, llm_mode, is_demo, report_json, agent_traces_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    inv["id"],
                    user_id,
                    inv.get("alert_id"),
                    inv["symbol"],
                    inv["company_name"],
                    inv["sector"],
                    inv["trigger_type"],
                    inv.get("status", "completed"),
                    inv["confidence_level"],
                    inv["data_mode"],
                    inv["llm_mode"],
                    1 if is_demo else 0,
                    json.dumps(inv["report"]),
                    json.dumps(inv["agent_traces"]),
                    inv["created_at"],
                ),
            )
        return inv

    def list_investigations(self, user_id: str, include_demo: bool = False, limit: int = 30) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if user_id == "demo-user-001" or include_demo:
                rows = conn.execute(
                    "SELECT * FROM investigations WHERE user_id = ? OR is_demo = 1 ORDER BY created_at DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM investigations WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["is_demo"] = bool(d.get("is_demo", 0))
                d["report"] = json.loads(d.pop("report_json"))
                d["agent_traces"] = json.loads(d.pop("agent_traces_json"))
                out.append(d)
            return out

    def get_investigation(self, inv_id: str, user_id: Optional[str] = None, is_admin: bool = False) -> Optional[dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM investigations WHERE id = ?", (inv_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["is_demo"] = bool(d.get("is_demo", 0))
            if not is_admin and user_id is not None:
                if not d["is_demo"] and d.get("user_id") != user_id:
                    return None
            d["report"] = json.loads(d.pop("report_json"))
            d["agent_traces"] = json.loads(d.pop("agent_traces_json"))
            return d

    # --- Portfolio ---
    def list_portfolio(self, user_id: str) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM portfolio_holdings WHERE user_id = ? ORDER BY created_at ASC", (user_id,)
            ).fetchall()
            return [dict(r) for r in rows]

    def upsert_portfolio_holding(self, user_id: str, holding: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT id FROM portfolio_holdings WHERE user_id = ? AND symbol = ?",
                (user_id, holding["symbol"]),
            ).fetchone()
            if existing:
                conn.execute(
                    """UPDATE portfolio_holdings SET quantity = ?, average_buy_price = ?, notes = ?
                    WHERE id = ?""",
                    (holding["quantity"], holding["average_buy_price"], holding.get("notes", ""), existing["id"]),
                )
                row_id = existing["id"]
            else:
                row_id = str(uuid.uuid4())
                conn.execute(
                    """INSERT INTO portfolio_holdings
                    (id, user_id, symbol, company_name, sector, quantity, average_buy_price, notes, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        row_id,
                        user_id,
                        holding["symbol"],
                        holding["company_name"],
                        holding["sector"],
                        holding["quantity"],
                        holding["average_buy_price"],
                        holding.get("notes", ""),
                        now,
                    ),
                )
            row = conn.execute("SELECT * FROM portfolio_holdings WHERE id = ?", (row_id,)).fetchone()
            return dict(row)

    def delete_portfolio_holding(self, user_id: str, symbol: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "DELETE FROM portfolio_holdings WHERE user_id = ? AND symbol = ?", (user_id, symbol.upper())
            )
            return cur.rowcount > 0

    # --- Live News Cache & Source Health ---
    def upsert_news_articles(self, articles: list[dict[str, Any]]) -> int:
        inserted = 0
        with self.connect() as conn:
            for a in articles:
                existing = conn.execute(
                    "SELECT id FROM news_articles WHERE article_hash = ?", (a["article_hash"],)
                ).fetchone()
                if existing:
                    continue
                conn.execute(
                    """INSERT INTO news_articles
                    (id, article_hash, title, summary, source, url, published_at, ingested_at, category,
                    sentiment, sentiment_score, related_companies_json, related_symbols_json, related_sectors_json,
                    credibility_tier, verified_facts_json, market_implication_hypothesis, analysis_mode, freshness_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        a["id"],
                        a["article_hash"],
                        a["title"],
                        a["summary"],
                        a["source"],
                        a["url"],
                        a["published_at"],
                        a.get("ingested_at") or utc_now_iso(),
                        a["category"],
                        a["sentiment"],
                        a["sentiment_score"],
                        json.dumps(a.get("related_companies", [])),
                        json.dumps(a.get("related_symbols", [])),
                        json.dumps(a.get("related_sectors", [])),
                        a["credibility_tier"],
                        json.dumps(a.get("verified_facts", [])),
                        a.get("market_implication_hypothesis", ""),
                        a.get("analysis_mode", "deterministic_nlp"),
                        a.get("freshness_status", "LIVE"),
                    ),
                )
                inserted += 1
        return inserted

    def list_cached_news(self, limit: int = 120) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM news_articles ORDER BY ingested_at DESC LIMIT ?", (limit,)
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["related_companies"] = json.loads(d.pop("related_companies_json") or "[]")
                d["related_symbols"] = json.loads(d.pop("related_symbols_json") or "[]")
                d["related_sectors"] = json.loads(d.pop("related_sectors_json") or "[]")
                d["verified_facts"] = json.loads(d.pop("verified_facts_json") or "[]")
                d["is_simulated_or_historical"] = False
                out.append(d)
            return out

    def save_source_health(self, statuses: list[dict[str, Any]]) -> None:
        with self.connect() as conn:
            for st in statuses:
                conn.execute(
                    """INSERT INTO news_source_health
                    (source_id, source_name, source_type, url, status, articles_fetched, last_attempt_at, last_success_at, error_message)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(source_id) DO UPDATE SET
                        status = excluded.status,
                        articles_fetched = excluded.articles_fetched,
                        last_attempt_at = excluded.last_attempt_at,
                        last_success_at = COALESCE(excluded.last_success_at, news_source_health.last_success_at),
                        error_message = excluded.error_message""",
                    (
                        st["source_id"],
                        st["source_name"],
                        st["source_type"],
                        st["url"],
                        st["status"],
                        st.get("articles_fetched", 0),
                        st.get("last_attempt_at"),
                        st.get("last_success_at"),
                        st.get("error_message"),
                    ),
                )

    def list_source_health(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM news_source_health ORDER BY source_name ASC").fetchall()
            return [dict(r) for r in rows]


_db_instance: Optional[LocalDatabase] = None


def get_db() -> LocalDatabase:
    global _db_instance
    if _db_instance is None:
        _db_instance = LocalDatabase(get_settings().sqlite_db_path)
    return _db_instance
