# E10 · Testes e homologação <projeto_id>

> Modelo v0.1 · responsável: `consultor-de-erp` prepara; usuários-chave executam; owner colhe o aceite.
> Entrada: critérios de aceite e conjunto rotulado de E5; fatias em produção de E9. Para agentes de IA, o roteiro de avaliação é o da skill `noc-iterate`.

## 1. Critérios de entrada e saída

| Campo | Instrução | Valor |
|---|---|---|
| entrada | o que precisa estar pronto para começar (fatias em produção, dados de teste carregados, usuários criados) | |
| saída | o que encerra a homologação (ex.: todos os CA "Must" passam; 0 defeitos bloqueantes; ≥ X% do conjunto rotulado certo) | |
| ambiente | onde se testa (produção com org de teste, dados reais mascarados, …) | |

## 2. Plano de testes por critério de aceite

_Uma linha por CA de E5. O teste automatizado vem do `noctus.dev.ac_matrix`; o caso manual é o que o usuário-chave faz na tela._

| CA | Processo (→ catálogo E5) | Teste automatizado (arquivo::teste) | Caso manual (passos curtos) | Casos do conjunto rotulado | Resultado esperado |
|---|---|---|---|---|---|
| CA-01 | | | | | |

## 3. Roteiro de aceite do cliente

_O que o usuário-chave faz, na ordem do trabalho real dele, em até 1 hora. Linguagem de quem usa, sem termo técnico._

| # | Papel | Faz (passo) | Deve ver | Passou? (s/n) | Observação |
|---|---|---|---|---|---|
| 1 | | | | | |

## 4. Execuções

| Data | Quem (papel) | Escopo da rodada | Passou / total | Defeitos abertos |
|---|---|---|---|---|
| | | | | |

## 5. Defeitos

_Gravidade: **bloqueia** (não dá para operar) · **contorna** (opera com desvio combinado) · **melhoria** (vai para o registro de mudança ou de achados)._

| # | Data | CA | Descrição | Gravidade | Status (aberto · corrigido · aceito com ressalva) | Commit |
|---|---|---|---|---|---|---|
| DF-01 | | | | | | |

## 6. Termo de aceite

| Campo | Valor |
|---|---|
| projeto | `<projeto_id>` |
| escopo homologado | _lista dos RF e CA cobertos_ |
| resultado | _passa no conjunto rotulado: X de Y casos (Z%)_ |
| ressalvas | _defeitos "contorna" aceitos, com prazo de correção_ |
| declaração | "O sistema está bom o suficiente para operarmos com segurança, com as ressalvas acima." |
| quem assina | _papel do decisor e do usuário-chave de cada área_ |
| data | |
| onde está a assinatura | _caminho na pasta privada; nunca no repositório para cliente_ |

---

## Portão de saída E10

- [ ] todo CA "Must" tem teste automatizado ou caso manual, e passou
- [ ] o conjunto rotulado de E5 rodou inteiro; o resultado está no termo
- [ ] nenhum defeito "bloqueia" aberto
- [ ] todo defeito "contorna" tem prazo e dono
- [ ] termo de aceite assinado pelo decisor
- [ ] dossiê: E10 em "saída aprovada"; rastreio com teste e commit de cada CA
