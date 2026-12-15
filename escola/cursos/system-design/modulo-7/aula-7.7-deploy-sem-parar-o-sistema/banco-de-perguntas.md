# Banco de perguntas — Aula 7.7 — Deploy sem parar o sistema

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- A maior parte das quedas vem de mudanças; janela de manutenção gasta o orçamento → §1; aula 7.3 §2
- Imagem de container construída uma vez; CI e CD → §2, A6
- Rolling, blue-green, canário (com rollback automático) → §3
- Checagem de prontidão e drenagem → A1; aula 7.2 A6
- Modo comum aplicado a deploy: réplicas da mesma imagem caem juntas → §4; aula 7.2 §4
- Duas versões convivem durante o rollout; expandir e contrair → §5, A3
- Feature flag: deploy ≠ lançamento → §5, A4
- Configuração também é deploy → §7
- Métricas DORA → §7, A5

### Números e contas
- Orçamento de 99,9% ≈ 43 min/mês; uma janela de horas estoura → §1; aula 7.3 §2
- Pedidos na fatia = pedidos/s × fatia × tempo; erros esperados = pedidos × taxa → §4, A2
- Taxa de mudanças com falha = deploys com problema ÷ total → A5
- Padrões do Kubernetes: prazo de encerramento de 30 s; `maxUnavailable`/`maxSurge` 25% → A1

### Como fazer
- Esteira: push → testes → build → imagem → registro → teste → produção → §2
- Conferir a imagem única pelo digest (`sha256:…`, `docker inspect`, registro) → A6
- Segredos no cofre do CI/nuvem, nunca na imagem nem no arquivo do pipeline → A6
- Os seis passos de um renomear de coluna, com preenchimento em lotes → A3
- Flag grudenta: hash do id do usuário → número de 0 a 99 → A4
- Tratar `SIGTERM` e drenar → A1

### Julgamento
- Quando blue-green (troca instantânea, custo de dois ambientes) × rolling × canário → §3
- Canário em sistema pequeno precisa de mais tempo ou fatia maior → §4, A2
- Contrair só quando não há mais volta → §5, A3
- Entregas pequenas e frequentes × grandes e raras (opinião nossa + DORA) → §7
- Flags velhas viram dívida; dono e data → §6, A4

### Crenças erradas (com o caso que a refuta)
- "Tenho réplicas, um deploy ruim não derruba" → mesma imagem = modo comum (§4)
- "Passou na checagem de saúde, está bom" → defeito que só aparece com pedidos reais depois de minutos (§3, §4)
- "1% de canário já protege" → 10 pedidos/s × 1% = 30 pedidos em 5 min (§4, A2)
- "Renomear coluna é uma migração só" → a v1 que ainda roda quebra, e o rollback também (§5, §9)
- "Construir a imagem em cada ambiente dá no mesmo" → o que foi testado não é o que roda (§9, A6)
- "Mudar uma variável no painel não é deploy" → pula canário e rollback, em todos os servidores ao mesmo tempo (§7)
- "Entregar menos vezes é mais seguro" → mudança grande, difícil de achar o que quebrou (§7)

### Casos reais
- Lojas de aplicativo: lançamento em fases (Apple: 7 dias para atualizações automáticas; Google Play: por porcentagem) → §3
- Google SRE (2016), cap. 1: cerca de 70% das quedas vêm de mudanças em sistema em produção → §1 (narrado sem o número)
- *Accelerate* (2018): as quatro métricas DORA → §7, A5

### Ligações
- Vem de: aula 7.2 (balanceador, checagem de saúde, modo comum), aula 7.3 (orçamento de erro), aula 7.6 (métricas que decidem o canário) → §1, §3, §4
- Vai para: a próxima aula (quebrar de propósito) e o módulo 9 (evolução de esquema) — só citados, sem pergunta
- Confunde-se com: deploy × lançamento; CI × CD; rolling × canário (os dois são graduais; só o canário compara)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que entregar é o momento mais perigoso e por que réplicas não protegem contra um deploy ruim.
- **O2** diferenciar rolling, blue-green, canário e feature flag; deploy × lançamento; CI × CD.
- **O3** calcular o orçamento gasto por uma janela de manutenção, os pedidos e erros que um canário observa, e a taxa de mudanças com falha.
- **O4** decidir a estratégia de entrega e escrever as fases de uma mudança de banco compatível com rollback.
- **O5** encontrar e conferir: o digest da imagem, a prontidão e a drenagem, onde ficam os segredos.
- **O6** interpretar os sinais de um canário e o histórico de entregas.
- **O7** criticar um pipeline, uma migração ou uma mudança de configuração (de colega ou de IA).

## Banco de perguntas

**P1 · O1 · explicar · → §1, §4**
Explique por que "temos quatro servidores atrás do balanceador" não protege contra um deploy ruim, mas protege contra a queda de uma máquina.
- *Gabarito:* a queda de máquina é independente: uma cai, as outras seguem. Um defeito da versão nova está nas quatro, porque todas rodam a mesma imagem: é modo comum. Se você troca as quatro, elas caem juntas pelo mesmo motivo. Contra isso, a defesa é trocar poucas de cada vez e saber voltar.
- *Erro típico:* "o balanceador tira as quebradas do ar". Se todas estão quebradas, não sobra nenhuma.

**P2 · O3 · calcular · → §1; aula 7.3 §2**
Um sistema com SLO de 99,95% ao mês (≈ 30 dias) faz uma janela de manutenção de 1 hora por mês. Quanto do orçamento a janela gasta?
- *Gabarito:* 30 × 24 × 60 = 43.200 min; 0,05% disso ≈ 21,6 min de orçamento. A janela de 60 min gasta ~2,8 vezes o orçamento do mês inteiro.
- *Erro típico:* usar o orçamento de 99,9% (~43 min) e concluir que "quase cabe".

**P3 · O2 · diferenciar · → §3**
Rolling, blue-green e canário são todos "sem parar". Diferencie os três pelo que acontece se a versão nova estiver ruim.
- *Gabarito:* rolling: parte das instâncias já está na versão ruim até alguém parar a troca; voltar é outro rolling. Blue-green: todo o tráfego vira de uma vez para a nova, e voltar é virar a chave de volta (rápido, mas todos foram afetados até virar). Canário: só a fatia pequena viu a ruim; a comparação com a velha detecta e a régua volta a zero, de preferência sozinha.
- *Erro típico:* "o rolling já é um canário". O rolling não compara versões; só troca aos poucos.

**P4 · O2 · diferenciar · → §5**
Qual a diferença entre deploy e lançamento? Dê uma situação em que separar os dois resolve um problema real.
- *Gabarito:* deploy é colocar o código em produção; lançamento é ligar o recurso para as pessoas. A feature flag separa os dois. Situação: o código fica pronto na segunda e o anúncio é na sexta; ou um recurso arriscado é ligado para 5% e desligado sem deploy se der errado.
- *Erro típico:* "flag é só para teste A/B". O uso central é desacoplar entrega de lançamento e ter um desligar sem deploy.

**P5 · O3 · calcular · → §4, A2**
Uma API recebe 8 pedidos/s. O canário fica com 2% por 10 minutos. Quantos pedidos a versão nova atende? Com taxa de erro normal de 1%, quantos erros você esperaria? Dá para confiar?
- *Gabarito:* 8 × 0,02 × 600 = 96 pedidos; ~1 erro esperado. Uma versão que dobrasse os erros daria ~2: indistinguível do acaso. Precisa de muito mais tempo ou de uma fatia maior.
- *Erro típico:* esquecer de converter minutos em segundos (8 × 0,02 × 10 = 1,6 pedidos) ou achar que "zero erro no canário" prova algo com tão poucos pedidos.

**P6 · O3 · calcular · → A5**
No trimestre, o time fez 90 deploys; 9 causaram rollback e 3 causaram correção urgente. Qual a taxa de mudanças com falha? E qual a frequência de deploy por semana (13 semanas)?
- *Gabarito:* (9 + 3) ÷ 90 ≈ 13%. Frequência: 90 ÷ 13 ≈ 7 por semana.
- *Erro típico:* contar só os rollbacks (10%). Correção urgente também é mudança com falha.

**P7 · O4 · decidir · → §5, A3** *(teste da aula, 2)*
A v2 renomeia `nome` para `nome_completo` numa única migração, aplicada antes do rollout. O que quebra durante o rollout e no rollback? Escreva as fases certas.
- *Gabarito:* durante o rollout, a v1 ainda rodando procura `nome` e não acha; no rollback, a v1 volta e `nome` não existe. Fases: adicionar `nome_completo` → gravar nas duas → preencher em lotes → v2 lê a nova → parar de gravar na velha → remover `nome` só quando não houver volta.
- *Erro típico:* "aplico a migração depois do rollout". Durante a troca, a v2 já rodando não acha `nome_completo`; o problema só muda de lado.

**P8 · O4 · decidir · → §5, A4** *(teste da aula, 3)*
O checkout novo está pronto na segunda; o marketing anuncia na sexta. Como entregar hoje sem ninguém ver, ligar na sexta e desligar se der problema no sábado?
- *Gabarito:* deploy hoje com o checkout atrás de uma flag desligada; na sexta, ligar aos poucos (5%, grudento por usuário, depois mais); sábado, se der problema, desligar a flag, sem deploy. Depois de estável, apagar a flag e o código velho.
- *Erro típico:* "segurar o deploy até sexta". Junta a entrega arriscada com o anúncio e tira o desligar rápido.

**P9 · O4 · decidir · → §3, §4, A2**
Uma loja pequena (3 pedidos/s) e um app com 5.000 pedidos/s vão adotar canário. Que diferença de desenho você recomenda para cada um?
- *Gabarito:* no app grande, 1% por alguns minutos já dá milhares de pedidos: dá para começar pequeno e subir rápido. Na loja pequena, 1% quase não vê pedidos; use fatia maior (ou o blue-green com volta rápida) e observe por mais tempo, contando os erros esperados antes de decidir.
- *Erro típico:* copiar o "1% por 5 minutos" de quem tem tráfego enorme.

**P10 · O5 · achar · → A6**
Como você confere se a imagem que está em produção é a mesma que passou nos testes? E onde devem estar a senha do banco e a chave da API de pagamento?
- *Gabarito:* comparar o digest (`sha256:…`) da imagem no ambiente de teste e na produção (no registro ou com `docker inspect`); etiqueta como `v42` pode ser movida, o digest não. Os segredos ficam no cofre do serviço de CI ou da nuvem e entram como variáveis na hora de rodar, nunca na imagem ou no arquivo do pipeline.
- *Erro típico:* conferir pela etiqueta `latest`, que pode apontar para outra imagem.

**P11 · O5 · achar · → A1; aula 7.2 A6**
Durante todo rolling update, alguns clientes recebem erro 502 por poucos segundos. A checagem de prontidão está certa. Onde você procura o problema?
- *Gabarito:* na saída das instâncias velhas: provavelmente o app morre na hora ao receber o `SIGTERM`, derrubando os pedidos em curso, ou é desligado antes de o balanceador parar de mandar tráfego. É preciso drenar: parar de receber pedidos novos, terminar os em curso dentro do prazo de encerramento, e só então sair.
- *Erro típico:* aumentar o número de instâncias. O erro acontece em cada instância desligada, independente de quantas há.

**P12 · O6 · interpretar · → §3, §4, A2**
Painel do canário, 20 minutos, fatia de 10%: v1 com erro de 0,4% e p99 de 300 ms; v2 com erro de 0,4% e p99 de 1.100 ms. A régua automática só olha a taxa de erro e mandou subir para 50%. O que você faz?
- *Gabarito:* parar a subida e voltar a v2 para zero (ou segurar): a latência quase quadruplicou, o que o usuário sente, mesmo sem mais erros. A régua deveria comparar latência e erros (os sinais da aula 7.6).
- *Erro típico:* "sem erro a mais, está aprovado". Lentidão também é falha para quem espera.

**P13 · O7 · refutar · → §7**
Um colega diz: "configuração não é código; troco a variável direto no painel dos servidores, é mais rápido". Responda com o risco concreto.
- *Gabarito:* a troca vale para todos os servidores ao mesmo tempo: pula o canário (ninguém compara antes de todos verem) e o rollback (não há versão anterior registrada para voltar). Mudança de configuração é deploy e passa pela mesma esteira.
- *Erro típico:* "se der errado, é só trocar de volta". Sem registro, ninguém sabe qual era o valor anterior nem quando mudou.

**P14 · O7 · refutar · → §9, §2, A6**
A IA escreveu um pipeline com três tarefas: "build e deploy em teste", "build e deploy em homologação", "build e deploy em produção". Ela diz que está "completo". O que está errado?
- *Gabarito:* a imagem é construída de novo em cada ambiente: o que foi testado não é o que vai para a produção (dependências podem mudar entre um build e outro). O certo é construir uma vez, guardar no registro e promover o mesmo digest.
- *Erro típico:* "o código é o mesmo, então a imagem é a mesma". Versões de pacotes e da imagem base podem mudar entre builds.

**P15 · O1 · refutar · → §7**
"Entregamos uma vez por trimestre, com tudo bem testado: é mais seguro que entregar todo dia." Responda.
- *Gabarito:* a entrega grande junta centenas de mudanças: quando quebra, é difícil achar qual foi, e voltar atrás desfaz tudo. Entregas pequenas e frequentes quebram menos de uma vez e, quando quebram, você sabe onde olhar. É a nossa experiência e o que as pesquisas DORA mostram.
- *Erro típico:* "testar mais compensa". Teste reduz defeitos, mas não reduz o tamanho do que precisa ser investigado e desfeito.

**P16 · O7 · interpretar · → §9, A3**
A IA propôs esta migração para trocar a coluna `telefone` (texto livre) por `telefone_e164` (formato padronizado), com rolling de 4 instâncias:
`deploy 1: ADD COLUMN telefone_e164; UPDATE clientes SET telefone_e164 = normalizar(telefone);` (2 milhões de linhas) · `deploy 2: v2 lê e grava só telefone_e164; DROP COLUMN telefone`.
Aponte o que quebra e reescreva a sequência.
- *Gabarito:* (1) o `UPDATE` de 2 milhões de linhas numa transação trava a tabela: preencher em lotes (ex.: mil por vez). (2) Entre o deploy 1 e o 2, a v1 continua gravando só em `telefone`: os clientes novos ficam sem `telefone_e164` (faltou "gravar nas duas"). (3) O deploy 2 remove a coluna velha no mesmo passo em que a v2 começa a ler a nova: durante o rolling, as instâncias v1 ainda rodando quebram, e o rollback para a v1 fica impossível. Sequência certa (A3): expandir (adicionar, aceitando vazio) → gravar nas duas → preencher em lotes → ler a nova (gravando nas duas) → parar de gravar na velha → contrair (remover), só depois de dias estável.
- *Erro típico:* consertar só os lotes. O que quebra o rollback é juntar "ler a nova" e "remover a velha" no mesmo deploy.

### Conferência nos dois sentidos

- **Todo objetivo tem pergunta:** O1: P1, P15 · O2: P3, P4 · O3: P2, P5, P6 · O4: P7, P8, P9 · O5: P10, P11 · O6: P12 · O7: P13, P14, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** conta do orçamento → aula 7.3 §2 (anterior); conta do canário → §4 e A2; DORA → A5; fases do renomear → A3; flag grudenta → A4; digest e segredos → A6; `SIGTERM` e drenagem → A1. O teste da aula 1 (réplicas × deploy) corresponde à P1 e P9.
- **Todo item do mapa tem seção:** sim. O número "70%" do SRE está só na ficha; a narração diz "a maior parte", e nenhuma pergunta cobra o número.
- **Contagem por tipo:** explicar 1 (P1) · calcular 3 (P2, P5, P6) · achar 2 (P10, P11) · diferenciar 2 (P3, P4) · decidir 3 (P7, P8, P9) · refutar 3 (P13, P14, P15) · interpretar 2 (P12, P16). **Total: 16.**

## Revisão

- 2026-12-15 (revisão 2): mapa em 7 camadas, objetivos O1–O7 e banco de 15 perguntas. Lacunas viraram leitura: A1 (prontidão e drenagem; padrões do Kubernetes), A2 (conta do canário com erros esperados; regra prática marcada como nossa), A3 (renomear em seis passos, preenchimento em lotes), A4 (flag por porcentagem grudenta, dono e data), A5 (as quatro métricas DORA, medidas), A6 (digest e segredos; o exercício pedia "os segredos ficam fora do arquivo?" sem nenhuma aula ensinar onde eles ficam). Narração sem mudança (839 palavras). Lacunas que ficaram: teste estatístico do canário (só regra prática); orquestração além do Kubernetes; migração de esquema em profundidade (módulo 9).
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§8), com A1–A6 narrados em TELA/NARRAÇÃO (913 palavras, ≈ 5 min 15 s); sem teto de tempo; narração total 1752 palavras (~10,0 min). Ponteiros `→ An` mantidos.
- 2026-12-15 — checagem de fatos: 2 confirmados (~70% das quedas vêm de mudanças, livro de SRE; fases de 7 dias da Apple, com pausa), 0 corrigidos, 0 sem fonte
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P16 (interpretar a migração que a IA propôs, → §9, A3). Total 16.
