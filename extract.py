import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# Read .env from the same folder as this script.
BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env", override=True)

CMC_URL = (
    "https://pro-api.coinmarketcap.com"
    "/v3/cryptocurrency/listings/latest"
)


def required(name):
    """Read a required credential without printing it."""
    value = os.getenv(name, "").strip()

    if not value or value.lower().startswith(
        ("your_", "paste_", "https://your-project")
    ):
        raise ValueError(
            f"Set {name} in {BASE / '.env'} and save the file."
        )

    return value


def safe_error(error):
    """Remove known credentials from error messages."""
    message = str(error)

    for name in ("CMC_API_KEY", "SUPABASE_SECRET_KEY"):
        secret = os.getenv(name, "").strip()
        if secret:
            message = message.replace(secret, "[REDACTED]")

    return message


def extract():
    """Request the top 10 coins by market cap in USD."""
    api_key = required("CMC_API_KEY")

    retries = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        respect_retry_after_header=False,
        raise_on_status=False,
    )

    with requests.Session() as session:
        session.mount(
            "https://",
            HTTPAdapter(max_retries=retries),
        )

        response = session.get(
            CMC_URL,
            headers={
                "X-CMC_PRO_API_KEY": api_key,
                "Accept": "application/json",
            },
            params={
                "start": 1,
                "limit": 10,
                "convert": "USD",
                "sort": "market_cap",
                "sort_dir": "desc",
            },
            timeout=(10, 30),
        )

    try:
        payload = response.json()
    except ValueError:
        raise RuntimeError(
            f"CoinMarketCap returned HTTP {response.status_code} "
            "with a non-JSON response."
        ) from None

    if not isinstance(payload, dict):
        raise RuntimeError(
            "CoinMarketCap returned an unexpected response format."
        )

    status = payload.get("status") or {}
    if not isinstance(status, dict):
        raise RuntimeError("Invalid CoinMarketCap status format.")

    # Accept both numeric 0 and text "0" as success.
    code = str(status.get("error_code", "0")).strip()
    message = status.get("error_message") or "No explanation supplied."

    if not response.ok or code != "0":
        hints = {
            401: "Check your CoinMarketCap API key.",
            403: "Check your API plan and endpoint permissions.",
            429: "Your rate limit or credit quota may be exhausted.",
        }
        hint = hints.get(
            response.status_code,
            "Check the CoinMarketCap error message.",
        )
        raise RuntimeError(
            f"CoinMarketCap HTTP {response.status_code}, "
            f"API code {code}: {message} {hint}"
        )

    coins = payload.get("data")
    if not isinstance(coins, list) or not coins:
        raise RuntimeError(
            "CoinMarketCap returned no cryptocurrency listings."
        )

    return coins


def usd_quote(coin):
    """Support both current list and older dictionary quote formats."""
    quotes = coin.get("quote")

    if isinstance(quotes, dict):
        quote = quotes.get("USD")
        if isinstance(quote, dict):
            return quote

    if isinstance(quotes, list):
        for quote in quotes:
            if not isinstance(quote, dict):
                continue

            symbol = str(quote.get("symbol", "")).upper()
            currency_id = str(quote.get("id", ""))

            if symbol == "USD" or currency_id == "2781":
                return quote

    raise ValueError(
        f"No USD quote found for {coin.get('symbol', 'unknown coin')}."
    )


def number(value, field, required_value=False):
    """Convert numeric strings and reject invalid numbers."""
    if value is None:
        if required_value:
            raise ValueError(f"Missing required numeric field: {field}")
        return None

    if isinstance(value, bool):
        raise ValueError(f"Invalid numeric value for {field}.")

    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid numeric value for {field}.") from None

    if not math.isfinite(result):
        raise ValueError(f"Non-finite numeric value for {field}.")

    return result


def timestamp(value):
    """Validate and normalize quote timestamps to UTC."""
    if not isinstance(value, str) or not value:
        raise ValueError("Missing or invalid quote timestamp.")

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"Invalid quote timestamp: {value}") from None

    if parsed.tzinfo is None:
        raise ValueError("Quote timestamp has no timezone.")

    return parsed.astimezone(timezone.utc).isoformat()


def transform(coins):
    """Create records matching the crypto_snapshots table."""
    fetched_at = datetime.now(timezone.utc).isoformat()
    rows = []

    for coin in coins:
        if not isinstance(coin, dict):
            raise ValueError("A cryptocurrency listing is not an object.")

        quote = usd_quote(coin)

        for field in ("id", "name", "symbol"):
            if coin.get(field) is None:
                raise ValueError(f"A listing is missing {field}.")

        row = {
            "coin_id": int(coin["id"]),
            "name": coin["name"],
            "symbol": coin["symbol"],
            "cmc_rank": (
                int(coin["cmc_rank"])
                if coin.get("cmc_rank") is not None
                else None
            ),
            "currency": "USD",
            "quote_updated_at": timestamp(quote.get("last_updated")),
            "fetched_at": fetched_at,
            "price": number(
                quote.get("price"), "price", required_value=True
            ),
        }

        for field in (
            "market_cap",
            "market_cap_dominance",
            "fully_diluted_market_cap",
            "volume_24h",
            "volume_change_24h",
            "cex_volume_24h",
            "dex_volume_24h",
            "percent_change_1h",
            "percent_change_24h",
            "percent_change_7d",
            "percent_change_30d",
            "percent_change_60d",
            "percent_change_90d",
        ):
            row[field] = number(quote.get(field), field)

        for field in (
            "circulating_supply",
            "total_supply",
            "max_supply",
        ):
            row[field] = number(coin.get(field), field)

        row.update({
            "slug": coin.get("slug"),
            "tags": coin.get("tags") or [],
            "date_added": timestamp(coin["date_added"]) if coin.get("date_added") else None,
            "num_market_pairs": int(coin["num_market_pairs"]) if coin.get("num_market_pairs") is not None else None,
        })
        row["volume_to_market_cap_pct"] = (
            row["volume_24h"] / row["market_cap"] * 100
            if row["volume_24h"] is not None and row["market_cap"] and row["market_cap"] > 0
            else None
        )
        for period in ("1h", "24h", "7d", "30d", "60d", "90d"):
            row[f"%change_{period}"] = row.pop(f"percent_change_{period}")
        rows.append(row)

    return rows


def supabase_settings():
    url = required("SUPABASE_URL").rstrip("/")
    key = required("SUPABASE_SECRET_KEY")

    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError(
            "SUPABASE_URL must be your HTTPS project URL."
        )

    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise ValueError(
            "Use the Supabase project base URL, without extra paths."
        )

    if key.startswith("sb_publishable_"):
        raise ValueError(
            "Use a backend Supabase secret key, not a publishable key."
        )

    return url, key


def load(rows):
    """Save new quotes while skipping previously stored quotes."""
    from supabase import create_client

    url, key = supabase_settings()
    client = create_client(url, key)

    client.table("crypto_snapshots").upsert(
        rows,
        on_conflict="coin_id,currency,quote_updated_at",
        ignore_duplicates=True,
    ).execute()


def main():
    parser = argparse.ArgumentParser(
        description="Extract CoinMarketCap data and optionally load Supabase."
    )
    parser.add_argument(
        "--load",
        action="store_true",
        help="Save the extracted records to Supabase.",
    )
    args = parser.parse_args()

    stage = "configuration"

    try:
        required("CMC_API_KEY")
        if args.load:
            supabase_settings()

        stage = "CoinMarketCap extraction"
        coins = extract()

        stage = "data transformation"
        rows = transform(coins)

        stage = "saving the local preview"
        preview = BASE / "preview.json"
        preview.write_text(
            json.dumps(rows, indent=2, allow_nan=False),
            encoding="utf-8",
        )

        print(f"\nExtracted {len(rows)} coins:")
        for row in rows:
            print(f"  {row['symbol']:8} ${row['price']:,.4f}")

        print(f"\nPreview saved to: {preview}")

        if args.load:
            stage = "Supabase loading"
            load(rows)
            print(
                "\nSupabase load succeeded. New quotes were saved; "
                "existing identical quotes were skipped."
            )
        else:
            print(
                "\nPreview only. Nothing was written to Supabase."
                "\nRun with --load when your table is ready."
            )

        return 0

    except requests.exceptions.Timeout:
        print(
            f"\nFAILED during {stage}: request timed out. "
            "Check your connection and try again.",
            file=sys.stderr,
        )

    except requests.exceptions.ConnectionError as error:
        print(
            f"\nFAILED during {stage}: connection problem.\n"
            f"{safe_error(error)}",
            file=sys.stderr,
        )

    except Exception as error:
        print(
            f"\nFAILED during {stage} "
            f"({type(error).__name__}):\n{safe_error(error)}",
            file=sys.stderr,
        )

        if stage == "Supabase loading":
            print(
                "\nCheck the project URL and backend secret key."
                "\nRun schema.sql once in that project's SQL Editor."
                "\nThe table must be named public.crypto_snapshots."
                "\nYour extracted data is still in preview.json.",
                file=sys.stderr,
            )

    return 1


if __name__ == "__main__":
    sys.exit(main())

