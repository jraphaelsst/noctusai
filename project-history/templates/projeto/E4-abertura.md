# E4 · Abertura do projeto <projeto_id>

> Modelo v0.1 · responsável: tech-lead abre, owner assina, cliente confirma os usuários-chave.
> Entrada: proposta aceita (E3) ou, em projeto interno, a spec ou o pedido do owner. Saída: escopo assinado.

## 1. Identificação

| Campo | Instrução | Valor |
|---|---|---|
| projeto_id | `<ORG>-P<nn>`, o mesmo do dossiê | |
| operação | NoctusAI · One · cliente (código da org, sem nome no repositório) | |
| patrocinador | papel de quem paga ou responde pelo resultado | |
| decisor | papel de quem aprova escopo, go/no-go e aceite | |
| origem | link da proposta aceita (E3), ou da spec e do pedido do owner | |

## 2. Escopo

| Campo | Instrução | Valor |
|---|---|---|
| objetivo | uma frase: o resultado de negócio, com número | |
| escopo_dentro | lista numerada de entregas, copiada da proposta aceita, sem adjetivo | |
| escopo_fora | o que foi pedido ou é esperado e **não** entra, por escrito | |
| produtos_envolvidos | só produtos ativos, lidos do catálogo | |
| premissas | o que tem de ser verdade para o escopo valer (acesso, dados, tempo da equipe) | |
| regras_de_mudanca | "pedido novo entra pelo `mudanca-de-escopo.md`, com trade-off"; o cliente concorda | |

## 3. Linha de base (de E2)

_3 a 5 números do "antes", que E12 vai medir de novo do mesmo jeito. Sem fonte, não entra. Em projeto interno (sem E2 de cliente), a fonte é a ficha do registro de achados (`NOC-aaaa-nnn`, campo "linha de base")._

| Métrica | Valor | Data | Fonte (medido · relatado) | Como medir de novo |
|---|---|---|---|---|
| | | | | |

## 4. Equipe e agentes

| Papel | Quem (papel do cliente ou agente) | Responde por |
|---|---|---|
| decisor | | escopo, go/no-go, aceite |
| usuário-chave por área | um por área do catálogo de processos | conjunto rotulado, homologação |
| tech-lead | orquestrador | despacho, integração, deploy |
| especificação | `consultor-de-erp`, `product-manager`, `product-architect` | E5–E6 |
| adoção | `implantador` | kit de adoção, treino |
| outros | `architect`, `legal-advisor`, `accountant`, … | só os que o projeto usa |

## 5. Calendário

| Marco | Data alvo | Depende de |
|---|---|---|
| início | | |
| E5 fechada (requisitos) | | usuários-chave disponíveis |
| primeira fatia em produção | | E7 |
| homologação (E10) | | conjunto rotulado |
| go-live alvo | | aceite |
| fim do acompanhamento | | 4 semanas depois do go-live, salvo outro combinado |

## 6. Riscos iniciais

| # | Risco | Probabilidade (1–3) | Impacto (1–3) | Resposta | Dono |
|---|---|---|---|---|---|
| R-01 | | | | | |

## 7. Pasta e acessos

| Campo | Instrução | Valor |
|---|---|---|
| pasta_privada | caminho fora do git (cliente) ou `project-history/plans/<projeto>/` (interno) | |
| dados_pessoais | só categorias, com ponteiro para `KNOWLEDGE-BASE/CONTEXT/PATTERNS/security/lgpd.md` | |
| acessos_necessarios | sistemas do cliente, credenciais, ambiente; quem libera | |

---

## Portão de saída E4

- [ ] escopo dentro e fora escritos, sem adjetivo, e assinados pelo decisor
- [ ] linha de base com 3–5 números, cada um com data e fonte
- [ ] um usuário-chave nomeado (por papel) para cada área do escopo
- [ ] regras de mudança aceitas pelo cliente
- [ ] calendário com go-live alvo e fim do acompanhamento
- [ ] riscos com dono
- [ ] dossiê atualizado: E4 em "saída aprovada", com o caminho deste arquivo
