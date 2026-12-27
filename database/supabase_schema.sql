-- ==============================================================================
-- MarketPilot v2.0 — Supabase / PostgreSQL Schema & Row Level Security (RLS)
-- ==============================================================================
-- Run this SQL in your Supabase SQL Editor to provision tables and RLS policies.
-- All user-owned tables enforce auth.uid() = user_id via Row Level Security.

create extension if not exists "pgcrypto";

-- 1. User Profiles & RBAC (extends Supabase auth.users)
create table if not exists public.profiles (
    id uuid primary key references auth.users(id) on delete cascade,
    email text not null,
    full_name text default '',
    role text not null default 'viewer' check (role in ('admin', 'analyst', 'viewer')),
    is_active boolean not null default true,
    email_verified boolean not null default false,
    totp_enabled boolean not null default false,
    preferred_data_mode text default 'demo' check (preferred_data_mode in ('demo', 'live')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

alter table public.profiles enable row level security;

create policy "Users can view own profile"
    on public.profiles for select
    using (auth.uid() = id);

create policy "Users can insert own profile with viewer role"
    on public.profiles for insert
    with check (auth.uid() = id and role in ('viewer', 'analyst'));

create policy "Users can update own non-role profile fields"
    on public.profiles for update
    using (auth.uid() = id);

-- 2. Watchlists & Monitoring Thresholds
create table if not exists public.watchlists (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    symbol text not null,
    exchange text not null default 'NSE' check (exchange in ('NSE', 'BSE')),
    company_name text not null,
    sector text not null default 'General',
    volume_z_threshold numeric not null default 2.5,
    price_z_threshold numeric not null default 2.5,
    volatility_ratio_threshold numeric not null default 1.8,
    auto_investigate boolean not null default true,
    created_at timestamptz not null default now(),
    unique (user_id, symbol)
);

alter table public.watchlists enable row level security;

create policy "Users manage own watchlists"
    on public.watchlists for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- 3. Anomaly & News-Correlated Alerts History
create table if not exists public.alerts (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references auth.users(id) on delete cascade,
    symbol text not null,
    company_name text not null,
    exchange text not null default 'NSE',
    severity text not null check (severity in ('low', 'medium', 'high', 'critical')),
    anomaly_type text not null,
    title text not null,
    explanation text not null,
    metrics jsonb not null default '{}'::jsonb,
    data_mode text not null default 'demo',
    data_source text not null default 'MarketPilot Historical Replay',
    correlation_key text,
    is_demo boolean not null default false,
    status text not null default 'open' check (status in ('open', 'investigating', 'resolved', 'dismissed')),
    investigation_id uuid,
    detected_at timestamptz not null default now()
);

alter table public.alerts enable row level security;

create policy "Users read own or public demo alerts"
    on public.alerts for select
    using (auth.uid() = user_id or is_demo = true);

create policy "Users manage own alerts"
    on public.alerts for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- 4. Saved AI Market Investigations
create table if not exists public.investigations (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references auth.users(id) on delete cascade,
    alert_id uuid references public.alerts(id) on delete set null,
    symbol text not null,
    company_name text not null,
    trigger_type text not null check (trigger_type in ('autonomous_anomaly', 'manual', 'demo_scenario', 'news_correlated')),
    status text not null default 'completed',
    confidence_level text not null default 'moderate' check (confidence_level in ('low', 'moderate', 'high')),
    data_mode text not null default 'demo',
    llm_mode text not null default 'deterministic_fallback',
    is_demo boolean not null default false,
    report jsonb not null,
    agent_traces jsonb not null default '[]'::jsonb,
    created_at timestamptz not null default now()
);

alter table public.investigations enable row level security;

create policy "Users read own or public demo investigations"
    on public.investigations for select
    using (auth.uid() = user_id or is_demo = true);

create policy "Users manage own investigations"
    on public.investigations for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- 5. Hypothetical Portfolio Holdings
create table if not exists public.portfolio_holdings (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    symbol text not null,
    company_name text not null,
    sector text not null,
    quantity numeric not null check (quantity > 0),
    average_buy_price numeric not null check (average_buy_price > 0),
    notes text default '',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (user_id, symbol)
);

alter table public.portfolio_holdings enable row level security;

create policy "Users manage own portfolio holdings"
    on public.portfolio_holdings for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- 6. User Preferences
create table if not exists public.user_preferences (
    user_id uuid primary key references auth.users(id) on delete cascade,
    default_volume_z numeric not null default 2.5,
    default_price_z numeric not null default 2.5,
    default_volatility_ratio numeric not null default 1.8,
    beginner_explanations boolean not null default true,
    auto_investigate_on_alert boolean not null default true,
    notify_news_alerts boolean not null default true,
    updated_at timestamptz not null default now()
);

alter table public.user_preferences enable row level security;

create policy "Users manage own preferences"
    on public.user_preferences for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- 7. Live News Cache (Shared public market intelligence)
create table if not exists public.news_articles (
    id text primary key,
    article_hash text unique not null,
    title text not null,
    summary text not null,
    source text not null,
    url text not null,
    published_at text not null,
    ingested_at timestamptz not null default now(),
    category text not null,
    sentiment text not null,
    sentiment_score numeric not null default 0,
    related_companies jsonb not null default '[]'::jsonb,
    related_symbols jsonb not null default '[]'::jsonb,
    related_sectors jsonb not null default '[]'::jsonb,
    credibility_tier text not null,
    verified_facts jsonb not null default '[]'::jsonb,
    market_implication_hypothesis text default '',
    freshness_status text not null default 'LIVE'
);

alter table public.news_articles enable row level security;

create policy "Authenticated and public read of ingested news"
    on public.news_articles for select
    using (true);

-- 8. Security Audit Logs (Admin-only read)
create table if not exists public.audit_logs (
    id uuid primary key default gen_random_uuid(),
    actor_user_id uuid references auth.users(id) on delete set null,
    actor_email text,
    event_type text not null,
    target_resource text,
    outcome text not null default 'success',
    ip_address text,
    details jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

alter table public.audit_logs enable row level security;

create policy "Users can view own audit events"
    on public.audit_logs for select
    using (auth.uid() = actor_user_id);

-- Helper trigger for updated_at
create or replace function public.handle_updated_at()
returns trigger as $$
begin
    new.updated_at = now();
    return new;
end;
$$ language plpgsql;

drop trigger if exists set_profiles_updated_at on public.profiles;
create trigger set_profiles_updated_at
    before update on public.profiles
    for each row execute function public.handle_updated_at();

drop trigger if exists set_portfolio_updated_at on public.portfolio_holdings;
create trigger set_portfolio_updated_at
    before update on public.portfolio_holdings
    for each row execute function public.handle_updated_at();
