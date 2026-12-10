"""Create this project's database on an existing local PostgreSQL server."""

import psycopg
from psycopg import sql


def main():
    name = "ecommerce_intelligence_portfolio"
    with psycopg.connect("dbname=postgres", autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (name,)
        ).fetchone()
        if not exists:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
            print(f"Created database: {name}")
        else:
            print(f"Database already exists: {name}")


if __name__ == "__main__":
    main()
