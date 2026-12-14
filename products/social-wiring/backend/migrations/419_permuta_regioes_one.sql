-- 419 -- One Consultoria's place gazetteer (Granja Viana and surroundings; NOT Goiania).
--
-- Rows are DATA for one org; the seed scorer holds no region list. A no-op when
-- the org row does not exist (fresh/dev databases). Idempotent (upsert by chave).
-- Owner list 2026-12-11: Granja Viana, Cotia, Butanta, Rodovia Raposo Tavares
-- km 18 to km 30, Jandira, Barueri, Alphaville.
-- Prerequisite: 418.

SET search_path = social_wiring, public;

INSERT INTO social_wiring.permuta_regioes (org_id, chave, nome, aliases, cidades, km_min, km_max)
SELECT o.id, v.chave, v.nome, v.aliases, v.cidades, v.km_min, v.km_max
  FROM public.organizations o
 CROSS JOIN (VALUES
    ('granja_viana', 'Granja Viana',
        ARRAY['granja viana','granja vianna','miolo granja viana']::text[], ARRAY[]::text[], NULL::int, NULL::int),
    ('cotia', 'Cotia',
        ARRAY['cotia']::text[], ARRAY['cotia']::text[], NULL::int, NULL::int),
    ('butanta', 'Butanta',
        ARRAY['butanta']::text[], ARRAY[]::text[], NULL::int, NULL::int),
    ('raposo_tavares_km_18_30', 'Rodovia Raposo Tavares km 18 a 30',
        ARRAY['raposo tavares','rodovia raposo tavares','raposo']::text[], ARRAY[]::text[], 18, 30),
    ('jandira', 'Jandira',
        ARRAY['jandira']::text[], ARRAY['jandira']::text[], NULL::int, NULL::int),
    ('barueri', 'Barueri',
        ARRAY['barueri']::text[], ARRAY['barueri']::text[], NULL::int, NULL::int),
    ('alphaville', 'Alphaville',
        ARRAY['alphaville','alpha ville']::text[], ARRAY[]::text[], NULL::int, NULL::int)
 ) AS v(chave, nome, aliases, cidades, km_min, km_max)
 WHERE o.id = 'fd169d29-4d0a-4b04-9a5e-25e69407614d'::uuid
ON CONFLICT (org_id, chave) DO UPDATE
   SET nome = EXCLUDED.nome, aliases = EXCLUDED.aliases, cidades = EXCLUDED.cidades,
       km_min = EXCLUDED.km_min, km_max = EXCLUDED.km_max;
