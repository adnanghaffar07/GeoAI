"""Read-only: how big are the databases and tables, for choosing a server size.

Run: scripts\\db-size-check.bat. Log: backend\\db-size-check.log
Only SELECT queries on system catalogs. Nothing is changed.
"""
import os

import psycopg

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOG = os.path.join(ROOT, "backend", "db-size-check.log")
_log = []


def out(m=""):
    print(m)
    _log.append(str(m))


def mb(n):
    return "%.1f MB" % (float(n) / 1048576.0)


def main():
    url = os.environ.get("FORECAST_DATABASE_URL")
    if not url:
        out("Set FORECAST_DATABASE_URL first (the .bat does this).")
        return
    with psycopg.connect(url, autocommit=True) as conn:
        out("=== every database on the server ===")
        total = 0
        for name, size in conn.execute(
                "SELECT datname, pg_database_size(datname) FROM pg_database WHERE NOT datistemplate ORDER BY 2 DESC"):
            total += size
            out("  %-28s %s" % (name, mb(size)))
        out("  %-28s %s" % ("TOTAL", mb(total)))

        out("")
        out("=== schemas in the 'forecast' database (one per area), size with indexes ===")
        rows = conn.execute("""
            SELECT n.nspname, COALESCE(SUM(pg_total_relation_size(c.oid)), 0), COUNT(*)
            FROM pg_namespace n JOIN pg_class c ON c.relnamespace = n.oid AND c.relkind IN ('r', 'm')
            WHERE n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast') AND n.nspname NOT LIKE 'pg_temp%%'
            GROUP BY n.nspname ORDER BY 2 DESC""").fetchall()
        for name, size, n in rows:
            out("  %-28s %-12s %d tables" % (name, mb(size), n))

        out("")
        out("=== 12 biggest tables ===")
        for schema, name, size, est in conn.execute("""
            SELECT n.nspname, c.relname, pg_total_relation_size(c.oid), c.reltuples::bigint
            FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relkind = 'r' AND n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
            ORDER BY 3 DESC LIMIT 12"""):
            out("  %-34s %-12s about %d rows" % (schema + "." + name, mb(size), est))

        out("")
        v = conn.execute("SHOW server_version").fetchone()[0]
        try:
            p = conn.execute("SELECT postgis_full_version()").fetchone()[0][:90]
        except Exception:
            p = "PostGIS not in the forecast database"
        out("server version: %s | %s" % (v, p))
    out("")
    out("Done. Paste this back, or send backend\\db-size-check.log")


if __name__ == "__main__":
    try:
        main()
    finally:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "w", encoding="utf-8") as f:
            f.write("\n".join(_log) + "\n")
