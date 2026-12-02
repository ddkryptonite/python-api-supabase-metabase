# Metabase dashboard setup

Connect the Supabase PostgreSQL database in Metabase and sync `public.crypto_snapshots`.

## Reusable latest snapshot question

1. Create a question from `crypto_snapshots`.
2. Summarize by maximum `quote_updated_at`, grouped by `coin_id` and `currency`.
3. Save it as **Latest Quote Times**.
4. Create a second question using that saved question as the source.
5. Inner join `crypto_snapshots` on coin ID, currency and the maximum quote timestamp.
6. Save as **Latest Snapshot per Coin**.

The composite primary key ensures there is at most one matching row per coin, currency and quote timestamp.

## Tabs and cards

**Overview:** Coins Tracked, Latest Quote, Tracked Market Cap, Tracked 24h Volume, Market Cap by Coin, 24h Winners and Losers, Market Cap History and Latest Market Snapshot.

**Price and Performance:** Gainers, Decliners, Average 24h Change, Average 7d Change, Price History, 24h Change History and Performance Comparison across 1h, 24h, 7d, 30d, 60d and 90d.

**Volume and Supply:** Tracked 24h Volume, Centralized Exchange Volume, Decentralized Exchange Volume, Average Volume Change, Volume by Coin, Volume History, Trading Activity Ratio and Supply Breakdown.

Use the latest snapshot question for current values. Use the history table for trends. Historical line charts use quote hour on the X axis, the average metric on the Y axis and symbol as the series.

## Interactive filters

Add filters while editing the dashboard:

* **Coin:** Text or Category, mapped to `symbol`. Enable multiple values and connect it to current and historical cards.
* **History Period:** Date range, mapped to `quote_updated_at` on history cards only.
* **Currency:** Map to `currency`, defaulting to USD.

Leave History Period disconnected from every card built on Latest Snapshot per Coin. A date filter on a latest snapshot does not reconstruct the value at a past date.

Format price and market cap as currency. Format `%change_*` with a percent suffix without multiplying by 100 again. Leave missing maximum supply blank, and avoid summing supplies across different assets.
