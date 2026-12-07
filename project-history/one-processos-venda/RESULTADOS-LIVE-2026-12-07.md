# Live test results, rev6 in production (2026-12-07)

Prod 2480b8cd3, ONE org, through the real UI as the owner. 35 cases registered (TESTE 01-34 plus 12B and 25B; scenario 30 ran on case 22), all kept (owner decision).
Most fields were filled by a page script driving the real form controls; case 01's registration and field typing were also done by hand.

## What passed
- 35 of 35 registrations; about 0.6-0.9 s each. Triple click on "Registrar": one case (29).
- Negotiations of 2, 4, 6, 10, 12, 14 and 20 rounds; same side twice; seller raises.
- Three proposals on one property: accepting 18 closed 17 and 19; a second accept on that property is refused in words (33).
- Cancel (21), cancel + reopen (22), refuse (16, 20), give up (15), credit refused then approved (06), certificate finding (07), contract sent back 3x with 4 versions (08).
- Files: PDF and JPG stored; .exe and 51 MB refused in words. Sum that does not close refused (28). Names with accents/HTML shown as text (26). Two tabs: no loss (30). Financeiro saved (22).
- Phone-code dialog opens on "Aprovar o contrato".

## NOT tested (blocked): contract approval and everything after it (signature, registry, keys, invoice, closing)
The owner's account has no active authenticator, so cases 01-05 and 08 stop at "Aprovar o contrato". No sale reached "encerrado". The registry-demand half of 07 and "cancelled in registry" of 22 are also pending. Opening stored files, the corretor view, a late deadline and changing the responsible were not exercised.

## Defects
| # | Sev | Defect | Evidence |
|---|---|---|---|
| L1 | high | Counter-proposal that switches financed <-> cash is refused ("A forma de pagamento não combina com o saldo informado.") unless the user ALSO fills a second, duplicate "Forma de pagamento (se quiser)". | case 12 |
| L2 | high | A date the field itself marks as invalid is silently dropped: `DateField` emits '' and the form submits without it. | case 27 saved, past validity typed |
| L3 | high | List reads fold one stream per case: ~2-3 s with 31 cases, the new case absent meanwhile; breaker logged 6,001 Supabase calls in 300 s. (`lista-projection`) | case 34, 10:17:53Z |
| L4 | high | No sanity warning on value: digits fill cents first (typing 400000 gives R$ 4.000,00), and R$ 1 on a R$ 600k property saves silently. | 25 |
| L5 | med | Steps pressed inside "Etapas" (and the contract upload there) give no confirmation: the component unmounts. | 01 |
| L6 | med | Refused / gave up / outbid all read "Este processo foi cancelado" + "Motivo do cancelamento:" (empty when outbid). | 15-20 |
| L7 | med | "Todos" hides the closed ones. | list |
| L8 | med | After acceptance nobody is responsible and there is no deadline ("sem prazo marcado"), and no UI to set either. | 09-14 |
| L9 | med | "Esperando o pagamento do sinal" comes first even when the down payment is due at signature. | 01, 08 |
| L10 | low | Search is accent-sensitive ("jose d" does not find "José D'Ávila"). | 26 |
| L11 | low | Empty file: "O valor não pode ser negativo em tamanho_bytes." | 31 |
| L12 | low | History uses button verbs for past events ("Cancelar a venda"). | 22 |
| L13 | low | "Atualizado pelo Gilson." is hard-coded in Financeiro. | code |
| L14 | low | Acting-org banner is translucent over scrolled content. | screenshot |
| L15 | low | `processo_indice.terminal` stays false for a "desistida" case. | 15 |
| L16 | med | Logged out, returning from the login page within 60 s: grey skeleton up to 1 min (`reentry.ts` in-flight stamp defers the same tab). | seed |
| L17 | info | Opening a second tab asks a multi-org user for the org again and resets the first tab. | owner only |

## Questions for the owner
- Today the deed / bank contract can be marked signed before the purchase contract is approved (case 02, 03). Should it be blocked?

## Properties now held by an accepted test case (a real proposal on them cannot be accepted)
ONE8349 (01), ONE10750 (02), ONE7656 (03), ONE11184 (04), ONE5928 (05), ONE9613 (06), ONE6670 (07), CA1573 (08), ONE11187 (09),
ONE11200 (10), ONE10091 (11), ONE9016 (12), ONE10906 (12B), ONE9557 (13), TE1184 (14), ONE9818 (18), ONE8380 (22), ONE10138 (31).
To free one: open the case, "Outras opções", "Cancelar a venda".
