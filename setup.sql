-- Co-op HQ storage. Safe to run again: your data stays, and only the newest link keeps working.
create table if not exists public.hq_docs (path text primary key, data jsonb, v bigint not null);
create index if not exists hq_docs_v on public.hq_docs (v);
create table if not exists public.hq_meta (id int primary key check (id = 1), v bigint not null, h text not null);
insert into public.hq_meta (id, v, h) values (1, 1, '__HASH__') on conflict (id) do update set h = excluded.h;

-- No one can touch the tables directly. The two functions below check the private key first.
alter table public.hq_docs enable row level security;
alter table public.hq_meta enable row level security;
revoke all on public.hq_docs, public.hq_meta from public, anon, authenticated;

create or replace function public.hq_rekey(k text, h text)
returns void language plpgsql security definer set search_path = '' as $$
begin
  update public.hq_meta set h = hq_rekey.h
    where id = 1 and hq_meta.h = encode(sha256(convert_to(k, 'UTF8')), 'hex') and hq_rekey.h ~ '^[0-9a-f]{64}$';
  if not found then raise exception 'hq key not accepted' using errcode = '42501'; end if;
end $$;

revoke all on function public.hq_rekey(text, text) from public;
grant execute on function public.hq_rekey(text, text) to anon, authenticated;

-- Password sign-in. One password, no email. Sessions are random keys; only their hashes are stored.
alter table public.hq_meta add column if not exists p text;
alter table public.hq_meta add column if not exists fails int not null default 0;
alter table public.hq_meta add column if not exists until timestamptz;
create table if not exists public.hq_keys (h text primary key, exp timestamptz, made timestamptz not null default now());
alter table public.hq_keys enable row level security;
revoke all on public.hq_keys from public, anon, authenticated;

create or replace function public.hq_ok(k text) returns boolean language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.hq_meta where id = 1 and h = encode(sha256(convert_to(k, 'UTF8')), 'hex'))
      or exists (select 1 from public.hq_keys where h = encode(sha256(convert_to(k, 'UTF8')), 'hex') and (exp is null or exp > now()))
$$;

create or replace function public.hq_sync(k text, since bigint default 0, ops jsonb default '[]')
returns jsonb language plpgsql security definer set search_path = '' as $$
declare o jsonb; e jsonb; cur jsonb; n bigint; key text[];
begin
  if public.hq_ok(k) is not true then raise exception 'hq key not accepted' using errcode = '42501'; end if;
  if jsonb_array_length(ops) > 0 then
    update public.hq_meta set v = v + 1 where id = 1 returning v into n;
    for o in select * from jsonb_array_elements(ops) loop
      if o ? 'x' then cur := null;
      else
        select data into cur from public.hq_docs where path = o->>'path';
        cur := coalesce(cur, '{}'::jsonb);
        if o ? 's' then cur := cur || (o->'s');
        else
          for e in select * from jsonb_array_elements(coalesce(o->'p', '[]')) loop
            key := array(select jsonb_array_elements_text(e->0));
            if array_length(key, 1) = 2 and jsonb_typeof(cur->key[1]) is distinct from 'object' then
              cur := jsonb_set(cur, key[1:1], '{}');
            end if;
            cur := jsonb_set(cur, key, e->1);
          end loop;
          for e in select * from jsonb_array_elements(coalesce(o->'d', '[]')) loop
            cur := cur #- array(select jsonb_array_elements_text(e));
          end loop;
        end if;
      end if;
      insert into public.hq_docs as d (path, data, v) values (o->>'path', cur, n)
        on conflict (path) do update set data = excluded.data, v = excluded.v;
    end loop;
  end if;
  return (select jsonb_build_object('v', m.v, 'pw', m.p is not null,
    'n', (select count(*) from public.hq_docs where data is not null),
    'docs', coalesce((select jsonb_agg(jsonb_build_object('path', path, 'data', data)) from public.hq_docs where hq_docs.v > since), '[]'))
    from public.hq_meta m where m.id = 1);
end $$;

-- Ten wrong tries lock sign-in for 15 minutes. Devices already signed in are not affected.
create or replace function public.hq_login(p text, keep boolean default false)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare m public.hq_meta; s text;
begin
  select * into m from public.hq_meta where id = 1 for update;
  if m.p is null then return jsonb_build_object('none', true); end if;
  if m.until > now() then return jsonb_build_object('wait', ceil(extract(epoch from m.until - now()) / 60)); end if;
  if m.p <> encode(sha256(convert_to(hq_login.p, 'UTF8')), 'hex') then
    update public.hq_meta set fails = case when m.fails >= 9 then 0 else m.fails + 1 end,
      until = case when m.fails >= 9 then now() + interval '15 minutes' end where id = 1;
    return jsonb_build_object('wrong', true);
  end if;
  update public.hq_meta set fails = 0, until = null where id = 1;
  delete from public.hq_keys where exp < now();
  s := replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');
  insert into public.hq_keys (h, exp) values (encode(sha256(convert_to(s, 'UTF8')), 'hex'), case when keep then null else now() + interval '6 hours' end);
  return jsonb_build_object('k', s);
end $$;

-- A new password signs out every other device that used the old one.
create or replace function public.hq_password(k text, p text)
returns void language plpgsql security definer set search_path = '' as $$
begin
  if public.hq_ok(k) is not true or hq_password.p !~ '^[0-9a-f]{64}$' then raise exception 'hq key not accepted' using errcode = '42501'; end if;
  update public.hq_meta set p = encode(sha256(convert_to(hq_password.p, 'UTF8')), 'hex'), fails = 0, until = null where id = 1;
  delete from public.hq_keys where h <> encode(sha256(convert_to(k, 'UTF8')), 'hex');
end $$;

create or replace function public.hq_logout(k text)
returns void language sql security definer set search_path = '' as $$
  delete from public.hq_keys where h = encode(sha256(convert_to(k, 'UTF8')), 'hex')
$$;

revoke all on function public.hq_ok(text), public.hq_sync(text, bigint, jsonb), public.hq_login(text, boolean), public.hq_password(text, text), public.hq_logout(text) from public, anon, authenticated;
grant execute on function public.hq_sync(text, bigint, jsonb), public.hq_login(text, boolean), public.hq_password(text, text), public.hq_logout(text) to anon, authenticated;
notify pgrst, 'reload schema';
