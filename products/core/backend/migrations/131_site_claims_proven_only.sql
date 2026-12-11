-- Site copy: only proven claims (owner rule 2026-12-10; audit NOC-2026-001).
-- 'agents' is not proven to serve real leads in production: take it off the public catalog until it is.
-- 'social-wiring' keeps its description minus the unproven WhatsApp-AI promise (the chapter page labels it "em teste").
SET search_path = public, public;
SET lock_timeout = '5s';

UPDATE public.products SET exibir_no_site = false, destaque_no_site = NULL WHERE slug = 'agents' AND exibir_no_site;

UPDATE public.products
   SET descricao_publica = 'Para imobiliárias: leads, funil, imóveis e contratos num só lugar.'
 WHERE slug = 'social-wiring';
