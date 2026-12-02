-- Latest saved snapshot for each tracked coin and currency.
select distinct on (coin_id, currency)
    symbol, name, currency, price, market_cap, volume_24h,
    "%change_1h", "%change_24h", "%change_7d",
    "%change_30d", "%change_60d", "%change_90d",
    volume_to_market_cap_pct, circulating_supply, total_supply,
    max_supply, quote_updated_at
from public.crypto_snapshots
where currency = 'USD'
order by coin_id, currency, quote_updated_at desc;

-- Hourly history: averaging avoids summing repeated market observations.
select date_trunc('hour', quote_updated_at) as quote_hour,
    symbol, currency, avg(price) as average_price,
    avg(market_cap) as average_market_cap,
    avg(volume_24h) as average_volume_24h
from public.crypto_snapshots
where currency = 'USD'
group by 1, 2, 3
order by 1, 2;

-- Current tracked totals, rather than sums over the full history.
with latest as (
    select distinct on (coin_id, currency) *
    from public.crypto_snapshots
    where currency = 'USD'
    order by coin_id, currency, quote_updated_at desc
)
select count(*) as coins_tracked, sum(market_cap) as tracked_market_cap,
    sum(volume_24h) as tracked_volume_24h,
    count(*) filter (where "%change_24h" > 0) as gainers,
    count(*) filter (where "%change_24h" < 0) as decliners,
    max(quote_updated_at) as latest_quote
from latest;
