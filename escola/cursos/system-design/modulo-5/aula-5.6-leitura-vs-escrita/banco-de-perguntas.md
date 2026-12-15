# Banco de perguntas — Aula 5.6 — Leitura vs escrita (o caso Twitter)

Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha da aula 5.6 em `../../GRADE.md` ("decidir se o trabalho é feito na leitura ou na escrita, a partir da proporção e da distribuição") e com a ficha do módulo. Ponteiros: `→ §n` = seção do `roteiro.md`; `→ An` = parte rotulada da seção narrada "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### 1. Conceitos
- trabalhar na leitura × trabalhar na escrita (pré-calcular) → §2
- fan-out → §2, §3
- proporção leitura : escrita → §2, §5
- distribuição e caso extremo (usuário-estrela) → §3
- solução híbrida → §3, A3
- caixa como dado derivado → §2, A4 (base: aula 0.2)
- usuário inativo e o desperdício de entregar para ele → §4, A2
- pré-calcular × cache → A4
- estatísticas do banco por tabela → §5, A1

### 2. Números e contas
- Twitter, nov. 2012 (DDIA cap. 1): ~4,6 mil postagens/s (mais de 12 mil no pico), ~300 mil leituras/s (≈ 65:1), ~75 seguidores em média → ~345 mil entregas/s, contas com mais de 30 milhões de seguidores, meta de 5 s → §3
- entregas/s = escritas/s × seguidores médios → §3, A2
- tempo do caso extremo = seguidores ÷ entregas/s → A2
- espaço = entregas/dia × tamanho do item (só o identificador) → A2
- corte = entregas/s × meta de tempo → A3
- proporções de referência: encurtador 10:1, ingressos 100:1 → §5 (encurtador também na aula 5.5 §3)

### 3. Como fazer
- medir a proporção no banco (`pg_stat_user_tables`; no MySQL, `performance_schema.table_io_waits_summary_by_table`) e ler o resultado com os três cuidados → A1
- medir a proporção na API (log de acesso, método por rota) → A1 (métodos: aula 2.2 §3)
- fazer as três contas do fan-out antes de escolher → A2
- pedir à IA a conta com a média e com o extremo → §7

### 4. Julgamento
- a proporção escolhe o lado; a distribuição cria a exceção → §2, §3
- leituras parecidas com escritas: comece pelo simples (trabalhar na leitura) e meça → §2
- meça por tabela, não só pelo sistema → §5
- pule os inativos → §4
- o corte da saída híbrida sai da conta de tempo, não de palpite → A3
- não existe lado grátis → §4

### 5. Crenças erradas (com o caso que refuta)
- "a maioria dos sistemas escreve mais do que lê" → encurtador 10:1, ingressos 100:1, Twitter ~65:1 (§3, §5)
- "pré-calcular na escrita é sempre melhor" → conta de 30 milhões de seguidores; espaço; atraso; inativos (§3, §4)
- "a média de seguidores basta para dimensionar" → a média de 75 esconde contas de 30 milhões (§3)
- "o banco mostra a proporção real" → leituras servidas pelo cache não chegam ao banco (A1)
- "pré-calcular é só um cache" → momentos opostos: antes da leitura × depois da leitura (A4)

### 6. Casos reais
- Twitter, números publicados de nov. 2012 (DDIA cap. 1), saída híbrida → §3
- caixas mantidas só para contas ativas (apresentações públicas da engenharia do Twitter, 2013) → §4
- proporções do encurtador e da venda de ingressos (enunciados de entrevista) → §5

### 7. Ligações
- vem de: a balança da aula 0.4 (troca leitura × escrita); dado derivado da aula 0.2; proporção como pergunta 3 da prancheta (aula 5.1 §2); guardanapo (aula 5.5); índice (aula 3.4); métodos HTTP (aula 2.2 §3)
- vai para: custo do espaço (aula 5.7); cache (módulo 6, aula 6.6); hot spots e o "cliente gigante" (módulo 11, aula 11.6); CQRS como escada (módulo 13, aula 13.6)
- confunde-se com: cache (A4); proporção × distribuição (§3)

### Lacunas que ficaram
- O corte de seguidores que o Twitter usava na saída híbrida não está na fonte da aula; o A3 ensina a tirá-lo da conta e marca o número real como [não verificado].
- A afirmação do §4 ("costumam pular os inativos") conferida no resumo do High Scalability (08/07/2013) da palestra "Timelines at Scale" do Twitter: ativo = entrou nos últimos 30 dias; quem não é ativo não recebe a postagem no cache (https://highscalability.com/the-architecture-twitter-uses-to-deal-with-150m-active-users/). O mesmo texto não dá um corte numérico de seguidores.

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar trabalhar na leitura × trabalhar na escrita e o fan-out, com o caso Twitter;
- **O2** calcular entregas por segundo, o tempo do caso extremo e o espaço de um fan-out;
- **O3** decidir de que lado colocar o trabalho a partir da proporção;
- **O4** achar o caso extremo na distribuição e desenhar a saída híbrida com um corte calculado;
- **O5** medir a proporção (banco ou API) e interpretar o resultado com seus cuidados;
- **O6** criticar uma escolha de lado pelos custos escondidos (espaço, atraso, inativos, crença sem medição);
- **O7** diferenciar pré-calcular de cache.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, com o exemplo das cartas, por que trabalhar na escrita deixa a escrita cara e a leitura barata.
- *Gabarito:* o carteiro leva uma cópia para a caixa de cada destinatário: uma carta vira muitas entregas (fan-out), então escrever custa caro. Em troca, ler é só abrir a própria caixa, sem procurar no meio de todas as cartas.
- *Erro típico:* "porque a escrita grava no disco e a leitura não". O custo vem do número de entregas por escrita, não do tipo de operação.

**P2 · O7 · diferenciar · → A4**
Qual a diferença entre pré-calcular a linha do tempo e colocar a linha do tempo num cache? Diga quem paga o custo em cada caso.
- *Gabarito:* pré-calcular monta o resultado **na escrita**, antes de alguém pedir: cada escrita paga, nenhuma leitura paga. Cache guarda o resultado **depois** de uma leitura: a primeira leitura paga, as seguintes não, e o dado pode ficar velho até expirar. Os dois são dado derivado.
- *Erro típico:* "é a mesma coisa, os dois guardam o resultado". O momento em que o trabalho é feito é o oposto.

**P3 · O2 · calcular · → §3, A2**
Uma rede de fotos recebe 800 postagens por segundo, e cada pessoa tem em média 200 seguidores. Com entrega na escrita, quantas entregas por segundo? E quanto espaço por dia, se cada item da caixa guarda só um identificador de 8 bytes?
- *Gabarito:* 800 × 200 = **160.000 entregas/s**. Por dia: 160.000 × 86.400 ≈ 13,8 bilhões de itens × 8 bytes ≈ **110 GB/dia**.
- *Erro típico:* calcular o espaço com o tamanho da foto em cada caixa. A caixa guarda o identificador; a foto existe uma vez só.

**P4 · O4 · calcular · → A2, A3**
Seu sistema faz 50.000 entregas por segundo e a meta é entregar em até 10 segundos. A partir de quantos seguidores uma conta deve sair da entrega na escrita? Quanto tempo levaria uma postagem de uma conta com 4 milhões de seguidores?
- *Gabarito:* corte = 50.000 × 10 = **500.000 seguidores**. A conta de 4 milhões levaria 4.000.000 ÷ 50.000 = **80 s**, 8 vezes a meta (e travaria a fila das outras nesse tempo): fica fora da entrega e é juntada na leitura.
- *Erro típico:* escolher o corte "de cabeça" (ex.: 1 milhão). O corte sai da conta de tempo.

**P5 · O3 · decidir · → §2, §5**
Um sistema recebe 50.000 leituras de temperatura de sensores por segundo, e um painel é consultado umas 5 vezes por segundo. De que lado você coloca o trabalho?
- *Gabarito:* as escritas dominam (10.000:1 a favor da escrita): mantenha a escrita barata (só acrescentar) e faça o trabalho na leitura. Pré-calcular para cada escrita seria pagar 50.000 vezes por segundo por algo lido 5 vezes.
- *Erro típico:* "pré-calcular deixa o painel rápido, então pré-calcule". O painel é raro; o custo cairia em cada uma das 50.000 escritas.

**P6 · O4 · decidir · → §3**
Uma plataforma de cursos entrega cada aviso do professor na caixa de cada aluno da turma. A média é de 40 alunos por turma, mas um curso aberto tem 200.000 alunos. O que você faz?
- *Gabarito:* entrega na escrita para as turmas comuns (40 entregas, barato) e saída híbrida para a turma gigante: os avisos dela ficam fora da entrega e são buscados quando o aluno abre a caixa. A proporção escolheu o lado; a distribuição criou a exceção.
- *Erro típico:* decidir pela média (40) e entregar para todos. A turma de 200.000 é o "usuário-estrela".

**P7 · O5 · achar · → A1**
Você quer saber a proporção leitura : escrita de cada tabela de um banco PostgreSQL. Onde você olha, quais colunas soma, e como chega no número "da última semana"?
- *Gabarito:* na visão `pg_stat_user_tables`. Leituras: `seq_scan + idx_scan`; escritas: `n_tup_ins + n_tup_upd + n_tup_del`. Como os contadores acumulam desde o último zeramento, salve o resultado hoje, rode de novo em uma semana e subtraia.
- *Erro típico:* ler os contadores uma vez e chamar de "última semana". Eles podem estar acumulando há meses.

**P8 · O5 · interpretar · → A1**
O resultado da consulta às estatísticas, na diferença de uma semana, é este:
| tabela | leituras | linhas escritas |
|---|---:|---:|
| usuarios | 3.000.000 | 2.000 |
| mensagens | 50.000 | 900.000 |
| auditoria | 0 | 1.200.000 |
O que cada linha diz sobre o lado do trabalho, e qual cuidado de leitura vale para `mensagens`?
- *Gabarito:* `usuarios`: leitura pesada (~1.500:1), candidata a pré-calcular ou a cache. `auditoria`: só escrita, mantenha a escrita barata. `mensagens`: parece de escrita, mas leituras contam **varreduras** e escritas contam **linhas**: se cada leitura traz centenas de mensagens, a proporção real pode ser outra. Confirme na API (GET × POST por rota).
- *Erro típico:* tratar os dois números como a mesma unidade e concluir com certeza que `mensagens` "escreve 18 vezes mais".

**P9 · O6 · refutar · → §3, §5**
Um colega diz: "a maioria dos sistemas escreve mais do que lê, então vamos otimizar a escrita". Responda com casos.
- *Gabarito:* a maioria dos sistemas usados por pessoas lê mais: encurtador ~10:1, ingressos ~100:1, Twitter em 2012 ~65:1. Existem os de escrita (sensores, registros de eventos), mas a regra é **medir**, por tabela, e não presumir para nenhum lado.
- *Erro típico:* trocar a crença pela oposta ("todo sistema é de leitura pesada"). A aula ensina medir.

**P10 · O6 · refutar · → §3, §4**
Um colega diz: "trabalhar na escrita é sempre melhor, porque a leitura fica instantânea". Dê três custos que ele esqueceu.
- *Gabarito:* (1) espaço: a mesma postagem existe em muitas caixas; (2) atraso: a entrega leva segundos; (3) o caso extremo: uma conta com 30 milhões de seguidores vira 30 milhões de entregas, fora da meta; e ainda (4) o desperdício com inativos e (5) duas rotas para manter na saída híbrida.
- *Erro típico:* citar só o espaço. O caso extremo é o custo que quebrou o desenho puro no Twitter.

**P11 · O6 · calcular · → §4, A2**
Um app faz 120.000 entregas por segundo. Você mede que 45% dos seguidores não entram há mais de 30 dias. Quanto cai a carga de entrega se você parar de entregar para eles, e o que acontece se um deles voltar?
- *Gabarito:* 120.000 × 0,55 = **66.000 entregas/s** (corte de 54.000/s). Se um inativo voltar, a caixa dele é montada na hora, trabalhando na leitura uma vez.
- *Erro típico:* "ele perde as postagens". Nada se perde: a caixa é dado derivado e se refaz das postagens originais.

**P12 · O3, O4 · diferenciar · → §3**
Qual a diferença entre o que a **proporção** decide e o que a **distribuição** decide? Use o Twitter.
- *Gabarito:* a proporção (~300 mil leituras/s contra ~4,6 mil postagens/s) escolhe o **lado**: trabalhar na escrita. A distribuição (a maioria com ~75 seguidores, algumas contas com mais de 30 milhões) cria a **exceção**: as contas gigantes ficam fora da entrega.
- *Erro típico:* "as duas dizem a mesma coisa". Uma é média de quantidades; a outra é o formato da cauda.

**P13 · O1 · explicar · → §3**
O Twitter tinha só ~4,6 mil postagens por segundo. Explique por que trabalhar na leitura não aguentou.
- *Gabarito:* porque o custo estava na leitura: ~300 mil leituras de linha do tempo por segundo, e cada uma era uma busca cara, juntando as postagens de dezenas de contas seguidas. O número pequeno de postagens não importava; o que pesava era a leitura, 65 vezes mais frequente e cara cada uma.
- *Erro típico:* "porque havia postagens demais". As escritas eram poucas; o problema era o custo de cada leitura vezes a quantidade de leituras.

**P14 · O5, O6 · refutar · → A1**
Um colega diz: "medi no banco: a tabela da vitrine tem só 5 leituras por escrita, então ela não é de leitura pesada". A vitrine já tem cache na frente. Responda.
- *Gabarito:* as leituras servidas pelo cache nunca chegam ao banco, então o banco vê uma fração delas. Para a proporção pedida pelas pessoas, meça na API (requisições GET da vitrine × escritas) ou some os acertos do cache.
- *Erro típico:* aceitar o número do banco como a proporção do sistema. O banco mede o que chega a ele.

**P15 · O5 · interpretar · → §7**
Você pediu à IA a proporção da tabela `postagens` e recebeu: "leituras = n_tup_ins + n_tup_upd = 9.000; escritas = seq_scan + idx_scan = 900.000. A tabela escreve 100 vezes mais do que lê: trabalhe na leitura." O que você faz?
- *Gabarito:* as colunas estão trocadas. `seq_scan` + `idx_scan` contam leituras; `n_tup_ins`, `n_tup_upd` e `n_tup_del` contam linhas escritas (A1). A tabela lê na ordem de 100 vezes mais do que escreve, e a decisão se inverte: pagar na escrita pode valer, depois da conta do caso extremo. E lembre: as unidades não são iguais, e os contadores acumulam desde que foram zerados; a proporção serve para a ordem de grandeza.
- *Erro típico:* aceitar a conclusão porque veio com consulta e número. A consulta é a parte que a IA executa; ler as colunas é a parte que você julga.

### Conferência nos dois sentidos

- **Todo objetivo tem pergunta:** O1: P1, P13 · O2: P3, P4 · O3: P5, P12 · O4: P4, P6, P12 · O5: P7, P8, P14, P15 · O6: P9, P10, P11, P14 · O7: P2.
- **Toda pergunta aponta seção que existe e ensina aquilo:** o "como fazer" de P7, P8 e P14 está no A1 (consulta, colunas, os três cuidados); as contas de P3, P4 e P11 estão no A2 e no A3, com outros números; P11 usa "dado derivado" do §2 e da A4.
- **Todo item do mapa tem seção:** sim; o corte real do Twitter fica em "Lacunas que ficaram" e não é cobrado.
- **Ponteiros para outras aulas:** nenhum nas perguntas; o mapa cita aulas anteriores (0.2, 0.4, 2.2, 3.4, 5.1, 5.5) como base e as posteriores só como ligação.
- **Contagem por tipo:** explicar 2 (P1, P13) · calcular 3 (P3, P4, P11) · achar 1 (P7) · diferenciar 2 (P2, P12) · decidir 2 (P5, P6) · refutar 3 (P9, P10, P14) · interpretar 2 (P8, P15). **Total: 15.**
- **Teste da aula no roteiro:** pergunta 1 mantida (decidir, → §2, §3); perguntas 2 e 3 (que pediam lembrar o caso Twitter) trocadas por uma de interpretar (estatísticas por tabela, → §5, A1) e uma de decidir (inativos, → §4, A2), com números diferentes das do banco.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O7; banco de 14 perguntas. "Para aprofundar" novo: A1 (como medir a proporção no PostgreSQL, no MySQL e na API, com os três cuidados), A2 (as três contas do fan-out), A3 (onde pôr o corte e como a leitura junta os dois lados), A4 (pré-calcular × cache). O exercício 3 pedia a consulta às estatísticas sem que a aula ensinasse onde olhar nem como ler: agora aponta o A1. Teste: duas perguntas de memória trocadas por interpretar e decidir. Narração sem mudança (762 palavras). Números do Twitter conferidos com a ficha (DDIA cap. 1): nenhum erro de precisão encontrado.
- Lacunas que ficaram: o corte real do Twitter [não verificado: o resumo da palestra de 2013 fala de contas grandes como exemplo, sem número de corte].
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- 2026-12-15 — checagem de fatos: 1 confirmado (inativos fora do cache: ativo = últimos 30 dias, resumo de 2013), 0 corrigidos, 1 sem fonte (o corte de seguidores do Twitter, mantido marcado e já dito como não publicado na narração)
- **2026-12-15 (ordem nova da aula):** o Com a IA (§7) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §7 continuam válidos. Pergunta nova P15 (interpretar a saída da IA no IA2, → §7). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
