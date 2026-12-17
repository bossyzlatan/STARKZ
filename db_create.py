#!/usr/bin/env python3
"""
Database creation script for STARKZ CHK bot.
Run this on your Linux machine to create all required tables.
Usage: 
  python3 db_create.py          # Create all tables
  python3 db_create.py verify   # Verify tables exist and show structure
"""

import sys
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

# ─── DATABASE CONFIG ───
# Matches database.py DB_CONFIG
DB_CONFIG = {
    "host":     "127.0.0.1",
    "database": "botdb",
    "user":     "botuser",
    "password": "botpass",
    "port":     5432,
    "keepalives":          1,
    "keepalives_idle":     30,
    "keepalives_interval": 10,
    "keepalives_count":    5,
    "options":  "-c statement_timeout=30000",
}


def get_conn():
    """Create a new database connection."""
    return psycopg2.connect(**DB_CONFIG)


def execute_sql(cursor, sql, description):
    """Execute SQL with error handling."""
    try:
        cursor.execute(sql)
        print(f"  ✓ {description}")
        return True
    except Exception as e:
        print(f"  ✗ {description}: {e}")
        return False


def create_tables():
    """Create all tables required by the bot."""
    
    conn = get_conn()
    cursor = conn.cursor()
    
    print("=" * 60)
    print("Creating database schema for STARKZ CHK bot...")
    print("=" * 60)
    
    # ─── users table ───
    print("\n📋 Creating users table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS users (
            user_id    BIGINT PRIMARY KEY,
            username   TEXT,
            first_name TEXT,
            credits    INTEGER DEFAULT 0,
            cc_checked INTEGER DEFAULT 0,
            cc_charged INTEGER DEFAULT 0,
            cc_charged_lifetime  INTEGER DEFAULT 0,
            cc_approved_lifetime INTEGER DEFAULT 0,
            cc_declined_lifetime INTEGER DEFAULT 0,
            joined_at  TIMESTAMP
        )
    """, "users table")
    
    # ─── proxies table (user-specific) ───
    print("\n📋 Creating proxies table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS proxies (
            id       SERIAL PRIMARY KEY,
            user_id  BIGINT NOT NULL,
            proxy    TEXT NOT NULL,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """, "proxies table")
    
    # ─── gate_status table ───
    print("\n📋 Creating gate_status table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS gate_status (
            gate       TEXT PRIMARY KEY,
            is_enabled BOOLEAN DEFAULT TRUE,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """, "gate_status table")
    
    # ─── whitter_links table ───
    print("\n📋 Creating whitter_links table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS whitter_links (
            id         SERIAL PRIMARY KEY,
            url        TEXT UNIQUE NOT NULL,
            created_by BIGINT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """, "whitter_links table")
    
    # ─── receipts table ───
    print("\n📋 Creating receipts table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS receipts (
            id           SERIAL PRIMARY KEY,
            receipt_id   TEXT UNIQUE,
            user_id      BIGINT,
            plan         TEXT,
            amount_paid  REAL,
            purchased_on TIMESTAMP,
            expires_on   TIMESTAMP
        )
    """, "receipts table")
    
    # ─── codes table ───
    print("\n📋 Creating codes table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS codes (
            code       TEXT PRIMARY KEY,
            credits    INTEGER,
            claimed_by BIGINT,
            claimed_at TIMESTAMP,
            plan_name  TEXT,
            duration_seconds BIGINT,
            created_by BIGINT,
            expires_at TIMESTAMP
        )
    """, "codes table")
    
    # ─── global_proxies table ───
    print("\n📋 Creating global_proxies table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS global_proxies (
            id             SERIAL PRIMARY KEY,
            proxy          TEXT UNIQUE NOT NULL,
            status         TEXT DEFAULT 'active',
            fail_count     INTEGER DEFAULT 0,
            success_count  INTEGER DEFAULT 0,
            cooldown_until TIMESTAMP,
            last_used      TIMESTAMP,
            created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """, "global_proxies table")
    
    # ─── whop_proxies table ───
    print("\n📋 Creating whop_proxies table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS whop_proxies (
            id             SERIAL PRIMARY KEY,
            proxy          TEXT UNIQUE NOT NULL,
            status         TEXT DEFAULT 'active',
            fail_count     INTEGER DEFAULT 0,
            success_count  INTEGER DEFAULT 0,
            cooldown_until TIMESTAMP,
            last_used      TIMESTAMP,
            created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """, "whop_proxies table")
    
    # ─── banned_users table ───
    print("\n📋 Creating banned_users table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS banned_users (
            user_id    BIGINT PRIMARY KEY,
            reason     TEXT,
            banned_by  BIGINT,
            banned_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """, "banned_users table")
    
    # ─── privacy_settings table ───
    print("\n📋 Creating privacy_settings table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS privacy_settings (
            user_id     BIGINT PRIMARY KEY,
            hide_name   BOOLEAN DEFAULT FALSE,
            updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """, "privacy_settings table")
    
    # ─── feedback table ───
    print("\n📋 Creating feedback table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS feedback (
            id          SERIAL PRIMARY KEY,
            user_id     BIGINT NOT NULL,
            message     TEXT NOT NULL,
            status      TEXT DEFAULT 'pending',
            admin_id    BIGINT,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            reviewed_at TIMESTAMP
        )
    """, "feedback table")
    
    # ─── hit_log table (for stats) ───
    print("\n📋 Creating hit_log table...")
    execute_sql(cursor, """
        CREATE TABLE IF NOT EXISTS hit_log (
            id          BIGSERIAL PRIMARY KEY,
            user_id     BIGINT,
            gate        TEXT,
            card        TEXT,
            status      TEXT,
            response    TEXT,
            price       TEXT,
            currency    TEXT,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """, "hit_log table")
    
    # ─── Indexes for performance ───
    print("\n📋 Creating indexes...")
    
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_users_credits ON users(credits)", "users credits index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_users_premium ON users(cc_charged_lifetime)", "users premium index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_proxies_user ON proxies(user_id)", "proxies user index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_receipts_user ON receipts(user_id)", "receipts user index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_receipts_plan ON receipts(plan)", "receipts plan index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_codes_claimed ON codes(claimed_by)", "codes claimed index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_global_proxies_status ON global_proxies(status)", "global_proxies status index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_whop_proxies_status ON whop_proxies(status)", "whop_proxies status index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_feedback_status ON feedback(status)", "feedback status index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_hit_log_user ON hit_log(user_id)", "hit_log user index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_hit_log_gate ON hit_log(gate)", "hit_log gate index")
    execute_sql(cursor, "CREATE INDEX IF NOT EXISTS idx_hit_log_created ON hit_log(created_at)", "hit_log created index")
    
    # ─── Initialize default gate statuses ───
    print("\n📋 Initializing default gate statuses...")
    default_gates = [
        'st', 'sh', 'sp', 'pg', 'hc', 'pf', 'vbv', 'ft', 'bl', 'pp',
        'at', 'pw', 'rz', 'pyu', 'py', 'nmi', 'nmi2', 'sk', 'chk',
        'ch', 'cl', 'b3', 'mst', 'msh', 'msk', 'mchk', 'mrz', 'mpp', 'mb3'
    ]
    
    for gate in default_gates:
        execute_sql(cursor, f"""
            INSERT INTO gate_status (gate, is_enabled)
            VALUES ('{gate}', TRUE)
            ON CONFLICT (gate) DO NOTHING
        """, f"gate {gate}")
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print("\n" + "=" * 60)
    print("✅ Database schema created successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Add your working proxies: python3 fix_proxies.py")
    print("2. Start the bot: python3 main.py")
    print("=" * 60)


def verify_tables():
    """Verify all tables exist and show their structure."""
    conn = get_conn()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    print("\n📋 Verifying tables...")
    print("-" * 60)
    
    tables = [
        'users', 'proxies', 'gate_status', 'whitter_links',
        'receipts', 'codes', 'global_proxies', 'whop_proxies',
        'banned_users', 'privacy_settings', 'feedback', 'hit_log'
    ]
    
    for table in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
            count = cursor.fetchone()['count']
            cursor.execute(f"""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_name = '{table}'
                ORDER BY ordinal_position
            """)
            columns = cursor.fetchall()
            print(f"\n  {table} ({count} rows):")
            for col in columns:
                nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
                default = f" DEFAULT {col['column_default']}" if col['column_default'] else ""
                print(f"    - {col['column_name']}: {col['data_type']} {nullable}{default}")
        except Exception as e:
            print(f"  {table}: ERROR - {e}")
    
    cursor.close()
    conn.close()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "verify":
        verify_tables()
    else:
        create_tables()