# Tenant facts — One Consultoria (codes and roles only, no PII)

Observed 2026-11-28→30. Names deliberately omitted: use Vista codes; the owner can map them.

## Brokers / accounts (Vista `corretor` codes)

| Code | Role | Notes |
|---|---|---|
| 16 | **Main broker of the distribution rule** | Receives every client of a deleted/inactivated broker. ~17.7k clients scanned for history. |
| 86 | **Owner** | Target of the 2026-11 cleanup transfers (824 + 3 pilot). |
| 107 | **Lead intake / support** | Receives no-broker leads. Uses the **support** mailbox (`sac@`), not `contato@`. |
| 56 | Retired broker account | Inactivated, then reactivated and renamed into a shared **support** account (classification Administrativo); the owner sets its password/invite. |
| 105 | Retired broker account | Deleted. |
| (old) | A third legacy account of the same departed person | Gone. |

- **24 active brokers** via `listar_corretores`. `listar_usuarios` is capped at 10 rows.
- A departed broker's 8 partnerships were verified intact (main + a partner broker each); the
  API hides the partner.

## Counts (2026-11, for sanity checks)

- Clients ≈ 44k total (KB doc). November: 524 clients created, 488 with a realtor.
- Recent leads: 257 (16–30 Nov), 124 in the last week. 36 November leads had no broker.

## Environment

- UI `https://crmx.novovista.com.br/vista`; API host pattern `<tenant>-rest.vistahost.com.br`
  (see KB doc §1). The key is stored in the repo credential store (provider `vista`) — never here.
