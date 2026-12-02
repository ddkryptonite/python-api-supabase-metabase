# Python API, Supabase and Metabase

A market data pipeline by **Daniel Dogbey** that extracts CoinMarketCap API listings with Python, preserves quote history in Supabase PostgreSQL, and supports interactive Metabase dashboards.

`CoinMarketCap API → Python extraction and transformation → Supabase PostgreSQL → Metabase`

## What this project demonstrates

* API integration with retries and response validation.
* Flattening list and dictionary quote formats into analytical records.
* Historical snapshots with duplicate protection on coin, currency and quote timestamp.
* Latest snapshot analysis alongside historical price, volume and market cap trends.
* Dashboard filters that distinguish current values from period history.

## Setup

```powershell
git clone https://github.com/ddkryptonite/python-api-supabase-metabase.git
cd python-api-supabase-metabase
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Fill in `.env` locally. The Supabase secret key is for the Python backend; it is not the database password used by Metabase. Credentials and generated previews are excluded from Git.

Run `schema.sql` once in a new Supabase project's SQL Editor. It creates `public.crypto_snapshots`, its composite primary key and timestamp index, and enables row level security. For an existing table, compare its columns before changing it; this file is not an automatic migration.

Preview an extraction, then load it when the table is ready:

```powershell
.\.venv\Scripts\python.exe extract.py
.\.venv\Scripts\python.exe extract.py --load
```

Each run fetches the top 10 listings by market cap in USD. Repeated quotes are skipped, while new timestamps preserve history. `preview.json` holds the latest local preview.

## Metabase dashboard

Connect Metabase to Supabase using its PostgreSQL connection details and SSL. A database account limited to reading the analytical table is suitable for reporting. The Supabase API secret is not a PostgreSQL password.

The dashboard built in this project has three tabs:

| Tab | Focus |
| --- | --- |
| Overview | Tracked coins, latest quotes, market cap, volume and snapshot detail |
| Price and Performance | Price history, gainers, decliners and percentage changes |
| Volume and Supply | Trading volume, volume relative to market cap and supply detail |

See [the dashboard setup guide](docs/metabase.md) and [example SQL](sql/dashboard_queries.sql). The repository includes a reproducible setup guide rather than a Metabase dashboard export. Dashboard screenshots are not included.

## Scheduling

Run `extract.py --load` from your scheduler with the virtual environment's Python executable. A 15 minute interval was used as the starting recommendation in the project: 96 requests per day before retries. Choose an interval that fits your API plan and freshness needs. Scheduling is external to this script.

## Files

| File | Purpose |
| --- | --- |
| `extract.py` | API extraction, transformation, preview and optional database loading |
| `schema.sql` | Supabase table and access setup |
| `.env.example` | Configuration names without credentials |
| `sql/dashboard_queries.sql` | Latest snapshot and history queries |
| `docs/metabase.md` | Dashboard layout and filter rules |

## Validation and scope

This published package reconstructs the expanded extractor and schema from the project's development chat, including the later quote format and percentage column fixes. Offline checks cover both quote response formats, required values, UTC timestamps and expanded metrics. Publishing does not run paid API requests or write to a live database.

Market cap and 24 hour volume must not be summed over repeated historical snapshots. Stored percentage changes already use percentage units. These dashboards describe the selected tracked assets, not the whole market.

[Portfolio](https://dataenginesconsult.com) · [GitHub profile](https://github.com/ddkryptonite)
