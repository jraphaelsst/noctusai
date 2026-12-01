# Vista UI map (Loft CRM)

UI: `https://crmx.novovista.com.br/vista`. Everything here was observed 2026-11-28→30 during the
One cleanup; the UI can change — re-verify a selector before a big batch (do it on 1 record).
Not exhaustive: only the surfaces the operator used. Add as you learn.

## Clientes → Pesquisar

- Entry: menu **Clientes → Pesquisar**.
- **Status** multi-select: Ativo / Inativado / Já alugou / Já comprou. Default = Ativo only —
  widen it when auditing, or inactive clients are invisible. [observado]
- **Código** search: input `name="eHh4eHh4eGNsaS5DT0RJR09fQw7abc87abc8"` (base64-ish of
  `xxxxxxxcli.CODIGO_C` with `=` encoded as `7abc8`). [observado]
- Result grid rows carry a class `cli-<base64("xxxxxxx"+code)>` where `=` is encoded `7abc8`;
  decode to recover the client code. Selected rows get class `imovel_selecionado`. [observado]
- **Row selection:** click the row's **first `td`**. Clicking the checkbox does NOT check it. [observado]
- **Selection persists across searches.** Clear it with the checkbox menu → **"Desmarcar todos"**
  between batches or the next transfer will carry the previous batch. [observado]
- Results toolbar **arrow menu** → **"Repassar clientes a outro corretor"** (the bulk transfer).
  Flow in `operations.md` §1.

## Repassar confirmation screen

- Lists **"Corretores afetados"** (co-brokers of the selected clients) with an **"Ignorar"** toggle
  per co-broker and the number of **negócios** that will change. [observado]
- **"Ignorar" keeps that co-broker on the client; the client still moves to the target.** After
  confirming, the target is added and the ignored co-broker stays linked (2026-12-01: 25 clients
  repassed, 25/25 had the target, 11 kept their ignored co-brokers). Clicking Ignorar flips the
  row label to "Ignorado". JS `.click()` on the toggle did not register; a real (coordinate) click
  did. [observado]
- The header's negócios count can be non-zero while every listed broker row says "Nenhum
  negócio": the negócios still move with the clients (16 moved in the 2026-12-01 run). [observado]

## Client record

- Open a client by code; **wait for it to load** before clicking (early clicks left a stuck
  overlay and a "Leave site?" dialog). [observado]
- **Corretores panel**: "+" → "Corretor" adds a partner broker. If already linked the UI says
  "Corretor já está Associado". [observado]
- History tab shows "X substituído por Y" lines written by Repassar. [observado]

## Users / brokers (administration)

- Vista user accounts carry a classification (e.g. Administrativo) and can be inactivated,
  reactivated, renamed, deleted. **Deleting or inactivating moves all that user's clients to
  the main broker of the distribution rule** — see `operations.md` §5. The exact menu path was
  not recorded; record it the next time it is walked (open question Q5).
