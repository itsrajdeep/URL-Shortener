import os
import random
import string
from datetime import datetime, timedelta, timezone

import psycopg


# Configuration
NUM_URLS = 100_000
NUM_CLICKS = 1_000_000
CLICK_BATCH_SIZE = 20_000
RANDOM_SEED = 42

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/urlshortener",
)

BASE62 = string.digits + string.ascii_lowercase + string.ascii_uppercase
rng = random.Random(RANDOM_SEED)


def base62_encode(number: int) -> str:
    """Convert a non-negative integer to a Base62 string."""
    if number == 0:
        return "0"

    result = []

    while number:
        number, remainder = divmod(number, 62)
        result.append(BASE62[remainder])

    return "".join(reversed(result))


def generate_short_codes(count: int, existing_codes: set[str]) -> list[str]:
    """Generate unique codes without colliding with existing URLs."""
    codes = []
    number = 0

    while len(codes) < count:
        code = base62_encode(number)
        number += 1

        if code not in existing_codes:
            codes.append(code)
            existing_codes.add(code)

    return codes


def find_click_timestamp_column(conn) -> str | None:
    """Detect a supported timestamp column in the clicks table."""
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'clicks'
        """
    ).fetchall()

    columns = {row[0] for row in rows}

    for candidate in ("clicked_at", "created_at", "click_time", "timestamp"):
        if candidate in columns:
            return candidate

    return None


def seed_database():
    print("Connecting to PostgreSQL...")

    with psycopg.connect(DATABASE_URL) as conn:
        # Confirm that the expected tables exist.
        tables = conn.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = current_schema()
              AND table_name IN ('urls', 'clicks')
            """
        ).fetchall()

        if {row[0] for row in tables} != {"urls", "clicks"}:
            raise RuntimeError(
                "Expected urls and clicks tables. "
                "Run your existing schema migration first."
            )

        # Load existing codes to avoid UNIQUE constraint violations.
        existing_codes = {
            row[0]
            for row in conn.execute(
                "SELECT short_code FROM urls"
            ).fetchall()
        }

        print(f"Existing URLs: {len(existing_codes):,}")

        codes = generate_short_codes(NUM_URLS, existing_codes)

        print(f"Generated {len(codes):,} new short codes.")

        # Bulk-load URLs. created_at and optional expires_at
        # are omitted so their database defaults can apply.
        with conn.cursor() as cur:
            with cur.copy(
                """
                COPY urls (short_code, original_url)
                FROM STDIN
                """
            ) as copy:
                for code in codes:
                    original_url = (
                        f"https://example.com/page/{code}"
                    )
                    copy.write_row((code, original_url))

        print(f"Inserted {NUM_URLS:,} URLs.")

        # Detect the timestamp column without assuming its name.
        timestamp_column = find_click_timestamp_column(conn)

        if timestamp_column:
            # Column names come only from the fixed allowlist above.
            copy_sql = (
                f"COPY clicks (short_code, {timestamp_column}) "
                "FROM STDIN"
            )
        else:
            # Let the database assign its timestamp default, if any.
            copy_sql = "COPY clicks (short_code) FROM STDIN"

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        start = now - timedelta(days=30)

        inserted = 0

        # Generate and insert clicks in bounded-size batches.
        with conn.cursor() as cur:
            with cur.copy(copy_sql) as copy:
                for batch_start in range(
                    0, NUM_CLICKS, CLICK_BATCH_SIZE
                ):
                    batch_end = min(
                        batch_start + CLICK_BATCH_SIZE,
                        NUM_CLICKS,
                    )

                    for _ in range(batch_start, batch_end):
                        code = rng.choice(codes)

                        if timestamp_column:
                            seconds = rng.randint(
                                0, 30 * 24 * 60 * 60
                            )
                            clicked_at = start + timedelta(
                                seconds=seconds
                            )
                            copy.write_row((code, clicked_at))
                        else:
                            copy.write_row((code,))

                    inserted = batch_end
                    print(
                        f"Prepared {inserted:,}/{NUM_CLICKS:,} clicks"
                    )

        # Refresh the sequence if the table uses SERIAL for its ID.
        conn.execute(
            """
            SELECT setval(
                pg_get_serial_sequence('urls', 'id'),
                COALESCE((SELECT MAX(id) FROM urls), 1),
                EXISTS (SELECT 1 FROM urls)
            )
            """
        )

        print("\nSeeding completed successfully!")
        print(f"New URLs:   {NUM_URLS:,}")
        print(f"New clicks: {NUM_CLICKS:,}")

    # The connection context commits on success and rolls back
    # if an exception occurs.


if __name__ == "__main__":
    seed_database()
