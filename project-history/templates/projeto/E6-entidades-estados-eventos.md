# E6 · Entidades, estados e eventos <projeto_id>

> Modelo v0.1 · responsável: `product-architect` (alocação, entidades); `architect` ratifica camada, armazenamento, seams e E1/E2.
> Base: `KNOWLEDGE-BASE/CONTEXT/PATTERNS/architect/event-oriented-architecture.md` (EOA) e `measurement-by-design.md`. Entrada: RF e métrica de sucesso de E5.

## 1. Alocação (função → casa)

_Uma linha por função do escopo. A tabela de alocação do `product-architect` pode substituir esta; então aponte para ela._

| # | Função (→ RF) | Órgão ou capacidade | Camada (L0 · L1 · L2 · L3 · CP) | Status (existe · estender por seam · novo) | Quem carrega |
|---|---|---|---|---|---|
| | | | | | |

## 2. Entidades

_Tudo que alguém vai querer contar, filtrar ou cronometrar é uma linha numa tabela própria (measurement-by-design §2.1). Lista de entidades dentro de `jsonb` não vale._

| Entidade | Lida de qual RF | Onde mora (tabela · arquivo · fornecedor) | Dono (órgão ou produto) | Nível de acesso (`platform` · `org` · `service` · `public`) | Registro (E1 · E2 · nenhum) e porquê |
|---|---|---|---|---|---|
| | | | | | |

_E2 (event-sourced) só se passar no teste da EOA §4: dinheiro ou registro legal, "o que era verdade em T", escritores concorrentes, ou a intenção vale mais que o valor. Senão, E1. "Nenhum" só para configuração pura._

## 3. Estados e eventos

_Uma tabela por entidade com ciclo de vida. Evento no passado, com nome da intenção de negócio (`proposta_aceita`, nunca `row_updated`). Toda transição tem evento._

### Entidade: <nome>

Estados: `<estado_1>` → `<estado_2>` → … (desenhe as voltas e os finais)

| De | Para | Evento (passado, intenção) | Comando que causa | Quem emite (ator · política · agente) | Dados do evento (sem dado pessoal) |
|---|---|---|---|---|---|
| — | | `<entidade>_criada` | | | |
| | | | | | |

**Resultado final como enum:** _valores do `CHECK` (ex.: `ganho` · `perdido`) e a coluna `*_motivo` separada._

## 4. Eventos que cruzam fronteira

_Só os que outro módulo ou produto consome. Vão por outbox, depois do commit; o consumidor é idempotente (EOA §3a)._

| Evento de integração | Produtor → consumidor | Seam ou contrato | Versão |
|---|---|---|---|
| | | | |

## 5. Métricas habilitadas

_Cada métrica de E5 sai de eventos nomeados, calculada em **um** lugar (view, função ou projeção)._

| Métrica (→ E5) | Definição | Eventos que usa | Onde é calculada (um lugar) | Grão (dia · semana · mês) |
|---|---|---|---|---|
| | | | | |

## 6. Variantes

| O que muda por org/cliente | Mecanismo (configuração datada · pacote · `module_enablement`) |
|---|---|
| | |

_Nunca `if org == …`, nunca fork, nunca "por produto X"._

---

## Portão de saída E6

- [ ] toda função do escopo tem uma casa (seção 1), nenhuma "por produto X"
- [ ] toda entidade tem dono, nível de acesso e a escolha E1/E2 com o motivo
- [ ] toda mudança de estado tem um evento no passado com nome de intenção
- [ ] todo resultado final é enum, com motivo em coluna separada
- [ ] nenhum dado pessoal no corpo dos eventos (só ids)
- [ ] toda métrica de sucesso de E5 sai de eventos nomeados, calculada num lugar só
- [ ] `architect` ratificou camadas, seams e E1/E2 (data e caminho no dossiê)
