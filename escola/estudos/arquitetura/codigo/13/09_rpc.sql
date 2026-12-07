-- Uma função = uma transação. É assim que se faz "tudo ou nada" quando o acesso ao banco é por HTTP (PostgREST).
create extension if not exists btree_gist;
drop table if exists visita_evento, visita_rpc;
create table visita_rpc (
  id bigint generated always as identity primary key,
  chave text not null unique,                       -- idempotência: o cliente manda a mesma em toda tentativa
  corretor_id int not null, cliente text not null,
  inicio timestamptz not null, fim timestamptz not null check (fim > inicio),
  status text not null default 'marcada',
  constraint sem_sobreposicao exclude using gist (corretor_id with =, tstzrange(inicio, fim) with &&)
    where (status = 'marcada'));
create table visita_evento (
  id bigint generated always as identity primary key,
  visita_id bigint not null references visita_rpc(id),
  tipo text not null, em timestamptz not null default now());

create or replace function marcar_visita(p_chave text, p_corretor int, p_cliente text, p_ini timestamptz, p_fim timestamptz)
returns jsonb language plpgsql as $$
declare v_id bigint; v visita_rpc;
begin
  insert into visita_rpc (chave, corretor_id, cliente, inicio, fim)
  values (p_chave, p_corretor, p_cliente, p_ini, p_fim)
  on conflict do nothing returning id into v_id;   -- vale para a chave e para o horário

  if v_id is null then
    select * into v from visita_rpc where chave = p_chave;
    if not found then
      return jsonb_build_object('status', 'ocupado');
    elsif (v.corretor_id, v.cliente, v.inicio, v.fim) is distinct from (p_corretor, p_cliente, p_ini, p_fim) then
      return jsonb_build_object('status', 'chave_reusada');   -- mesma chave, pedido diferente: erro de quem chamou
    end if;
    return jsonb_build_object('status', 'repetida', 'id', v.id);
  end if;

  insert into visita_evento (visita_id, tipo) values (v_id, 'visita_marcada');   -- mesma transação
  return jsonb_build_object('status', 'marcada', 'id', v_id);
end $$;

\echo '--- primeira vez, repetição da mesma chamada, outra pessoa num horário sobreposto, chave reusada'
select marcar_visita('k1', 1, 'Ana',   '2027-03-01 10:00', '2027-03-01 11:00');
select marcar_visita('k1', 1, 'Ana',   '2027-03-01 10:00', '2027-03-01 11:00');
select marcar_visita('k2', 1, 'Bruno', '2027-03-01 10:30', '2027-03-01 11:30');
select marcar_visita('k1', 1, 'Ana',   '2027-03-01 15:00', '2027-03-01 16:00');
select (select count(*) from visita_rpc) as visitas, (select count(*) from visita_evento) as eventos;

\echo '--- se o evento falha, a visita também não fica'
alter table visita_evento add constraint quebra check (tipo <> 'visita_marcada') not valid;
select marcar_visita('k3', 2, 'Caio', '2027-03-01 10:00', '2027-03-01 11:00');
select count(*) as visitas_do_caio from visita_rpc where cliente = 'Caio';
