-- DEMS database schema (PostgreSQL / Supabase).
-- Safe to re-run: it only creates what is missing.

create table if not exists users (
    id            serial primary key,
    username      text not null unique,
    password_hash text not null,
    created_at    timestamptz not null default now()
);

create table if not exists incidents (
    id          serial primary key,
    title       text not null,
    category    text not null check (category in
                ('Wildfires', 'Severe Storms', 'Volcanoes', 'Floods', 'Sea and Lake Ice', 'Earthquakes')),
    severity    text not null default 'Medium' check (severity in ('Low', 'Medium', 'High', 'Critical')),
    status      text not null default 'Active' check (status in ('Active', 'Contained', 'Resolved')),
    latitude    double precision not null check (latitude between -90 and 90),
    longitude   double precision not null check (longitude between -180 and 180),
    occurred_on date not null default current_date,
    created_at  timestamptz not null default now()
);

create table if not exists volunteers (
    id          serial primary key,
    name        text not null,
    phone       text,
    skill       text,
    -- null = available; set = deployed to that incident
    incident_id integer references incidents (id) on delete set null,
    created_at  timestamptz not null default now()
);

create table if not exists resources (
    id       serial primary key,
    name     text not null unique,
    quantity integer not null default 0 check (quantity >= 0),
    unit     text not null default 'units'
);

create table if not exists audit_logs (
    id         serial primary key,
    username   text not null,
    action     text not null,
    details    text not null default '',
    created_at timestamptz not null default now()
);

-- Supabase publishes every table in "public" through its auto-generated REST API.
-- Row level security with no policies closes that door; only our backend
-- (which connects as the table owner) can read and write.
alter table users      enable row level security;
alter table incidents  enable row level security;
alter table volunteers enable row level security;
alter table resources  enable row level security;
alter table audit_logs enable row level security;
