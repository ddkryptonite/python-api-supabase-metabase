create table public.crypto_snapshots (
    coin_id bigint not null,
    name text not null,
    symbol text not null,
    slug text,
    tags jsonb,
    date_added timestamptz,
    num_market_pairs integer,
    cmc_rank integer,

    currency text not null default 'USD',
    quote_updated_at timestamptz not null,
    fetched_at timestamptz not null,

    price numeric not null,
    market_cap numeric,
    market_cap_dominance numeric,
    fully_diluted_market_cap numeric,

    "%change_1h" numeric,
    "%change_24h" numeric,
    "%change_7d" numeric,
    "%change_30d" numeric,
    "%change_60d" numeric,
    "%change_90d" numeric,

    volume_24h numeric,
    volume_change_24h numeric,
    cex_volume_24h numeric,
    dex_volume_24h numeric,
    volume_to_market_cap_pct numeric,

    circulating_supply numeric,
    total_supply numeric,
    max_supply numeric,

    primary key (coin_id, currency, quote_updated_at)
);

create index crypto_snapshots_time_idx
    on public.crypto_snapshots (quote_updated_at desc);

-- Keep the table private.
-- Your Python script accesses it using the backend secret key.
alter table public.crypto_snapshots enable row level security;

revoke all on public.crypto_snapshots from anon, authenticated;

grant select, insert, update
    on public.crypto_snapshots to service_role;

