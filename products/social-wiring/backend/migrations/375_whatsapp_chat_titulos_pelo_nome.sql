-- ============================================================================
-- Migration 375 · social_wiring: WhatsApp chat titles = the person's name, else the phone (never an id)
-- ============================================================================
-- WHY: prod chats carried digit titles equal to the JID local part: phone digits (@s.whatsapp.net) and LID digits (@lid,
-- not a phone). The code now settles the title as name-else-phone on ingest (whatsapp_chat_store); this is the one-shot,
-- idempotent data half for the chats that already exist. It only touches UNRESOLVED 1:1 titles (NULL, '', the JID, or
-- bare digits / +digits); a real name is never overwritten and groups / broadcast / newsletter are never touched.
-- Sources (already stored): julia_contatos.nome / telefone_e164 for the same (connection, chat), and the email-marketing
-- contacts row linked by phone or by LID (whatsapp_lids). A chat with no name and no phone keeps NULL (the API shows a
-- plain label, never the LID digits). Re-running changes nothing. Applied through migrate_product at deploy.
SET search_path = social_wiring, public;

WITH alvo AS (
    SELECT c.connection_id, c.chat_id,
           regexp_replace(c.chat_id, '@(c\.us|s\.whatsapp\.net)$', '') AS jid_digitos,
           (c.chat_id LIKE '%@lid') AS e_lid
      FROM social_wiring.whatsapp_chats c
     WHERE (c.chat_id LIKE '%@c.us' OR c.chat_id LIKE '%@s.whatsapp.net' OR c.chat_id LIKE '%@lid')
       AND (c.title IS NULL OR btrim(c.title) = '' OR c.title = c.chat_id OR btrim(c.title) ~ '^\+?[0-9]+$')
), fonte AS (
    SELECT a.connection_id, a.chat_id,
           -- the person's name: julia contato, else the linked contacts row (never an id-looking value)
           COALESCE(
               NULLIF(btrim(jc.nome) , ''),
               NULLIF(btrim(ct.nome), '')
           ) AS nome,
           COALESCE(
               NULLIF(regexp_replace(COALESCE(jc.telefone_e164, ''), '[^0-9]', '', 'g'), ''),
               NULLIF(ct.whatsapp_phone, ''),
               CASE WHEN a.e_lid THEN NULL ELSE a.jid_digitos END
           ) AS fone
      FROM alvo a
      LEFT JOIN social_wiring.julia_contatos jc
             ON jc.connection_id = a.connection_id AND jc.chat_id = a.chat_id
      LEFT JOIN social_wiring.contacts ct
             ON ct.org_id = (SELECT org_id FROM social_wiring.whatsapp_chats w
                              WHERE w.connection_id = a.connection_id AND w.chat_id = a.chat_id)
            AND ((NOT a.e_lid AND ct.whatsapp_phone = a.jid_digitos) OR a.chat_id = ANY(ct.whatsapp_lids))
), novo AS (
    SELECT connection_id, chat_id,
           CASE
               WHEN nome IS NOT NULL AND nome !~ '^\+?[0-9]+$' THEN nome
               WHEN fone ~ '^[0-9]+$' THEN '+' || fone
           END AS titulo
      FROM fonte
)
UPDATE social_wiring.whatsapp_chats w
   SET title = n.titulo, updated_at = now()
  FROM (SELECT DISTINCT ON (connection_id, chat_id) connection_id, chat_id, titulo
          FROM novo WHERE titulo IS NOT NULL
         ORDER BY connection_id, chat_id, (titulo LIKE '+%') ASC) n
 WHERE w.connection_id = n.connection_id AND w.chat_id = n.chat_id
   AND w.title IS DISTINCT FROM n.titulo;

-- An @lid chat whose title is still the LID digits and that nothing above could resolve: clear it (the id is never a title).
UPDATE social_wiring.whatsapp_chats
   SET title = NULL, updated_at = now()
 WHERE chat_id LIKE '%@lid'
   AND title IS NOT NULL
   AND (title = chat_id OR btrim(title) ~ '^\+?[0-9]+$')
   AND regexp_replace(title, '^\+', '') = regexp_replace(chat_id, '@lid$', '');
