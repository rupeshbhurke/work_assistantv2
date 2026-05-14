from __future__ import annotations

import sys


def doctor() -> None:
    import asyncio

    from workassistant.config import get_settings
    from workassistant.utils.logging import configure_logging

    configure_logging()

    settings = get_settings()
    print("WorkAssistant Doctor")
    print("=" * 40)

    errors = []

    # Check settings
    if not settings.openai_api_key:
        errors.append("OPENAI_API_KEY is not set")
    else:
        print(f"  [OK] OPENAI_API_KEY is set ({settings.openai_api_key[:8]}...)")

    if not settings.primary_project_root:
        errors.append("PRIMARY_PROJECT_ROOT is not set")
    else:
        import os
        if os.path.isdir(settings.primary_project_root):
            print(f"  [OK] PRIMARY_PROJECT_ROOT exists: {settings.primary_project_root}")
        else:
            errors.append(f"PRIMARY_PROJECT_ROOT does not exist: {settings.primary_project_root}")

    print(f"  [OK] Database URL: {settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}")

    # Check DB connection
    async def check_db():
        try:
            from workassistant.database import engine
            async with engine.connect() as conn:
                from sqlalchemy import text
                await conn.execute(text("SELECT 1"))
            print("  [OK] Database connection OK")
        except Exception as e:
            errors.append(f"Database connection failed: {e}")

    asyncio.run(check_db())

    if errors:
        print("\nErrors found:")
        for err in errors:
            print(f"  [ERR] {err}")
        sys.exit(1)
    else:
        print("\nAll checks passed.")


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python -m workassistant.cli <command>")
        print("Commands: doctor")
        sys.exit(1)

    command = sys.argv[1]
    if command == "doctor":
        doctor()
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
