# Banco de perguntas — Aula 6.2 — Por que a média mente: percentis (p50, p95, p99)

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte "#### An" da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- tempo de resposta é uma distribuição, não um número; o formato com cauda → §2
- média: o número que quase ninguém viveu → §2
- percentil; p50 (mediana), p95, p99 → §3
- latência de cauda; quem cai nela (o cliente com mais dados) → §3
- medir do lado de quem espera → §4
- amplificação da cauda → §4, A3
- histograma; percentil aproximado → §5, A1
- omissão coordenada; modelo fechado × aberto (ritmo fixo) → §4, A2
- meta de desempenho com percentil + lugar + janela; meta como contagem → §6, A4

**2. Números e contas**
- percentil pela posição (p % de n, arredondado para cima) → A1
- percentil por faixas de histograma (soma acumulada) → A1
- fração da cauda × volume = pessoas atingidas (1% de 1 milhão = 10 mil) → §3
- 1 − (1 − p)ⁿ → §4, A3
- meta como contagem: soma dos bons ÷ soma dos válidos → §6, A4

**3. Como fazer**
- conferir um percentil ordenando os tempos → A1
- ler o percentil num histograma → A1
- configurar um gerador de ritmo fixo (k6 `constant-arrival-rate`, wrk2 `-R`) e ver se ele manteve a taxa → A2
- juntar servidores: somar histogramas ou contagens, nunca percentis → §4, A1, A4
- escrever a meta no formato percentil + lugar + janela e como contagem → §6, A4

**4. Julgamento**
- escolher o percentil de que o produto precisa, não o mais impressionante → §5
- histograma: aproximado e barato × todos os tempos: exato e caro → §5, A1
- com poucas medidas, o p99 não diz nada → A1
- a conta da amplificação supõe independência → A3

**5. Crenças erradas**
- "a média de 300 ms diz que o app está bem" — o suporte cheio de reclamações com a média boa → §1, §2
- "1% é pouco" — 1% de um milhão de aberturas são 10 mil esperas por dia → §3
- "o p99 de dois servidores é a média dos p99" — pode ser qualquer valor entre os dois, conforme o volume de cada um → §4
- "o tempo que o servidor mede é o que o usuário sente" — fila de entrada e rede ficam de fora → §4
- "o teste de carga mostrou cauda boa, então a cauda é boa" — a trava de 3 s com o gerador que espera → §4
- "se cada serviço é lento só 1% das vezes, a tela também" — 100 serviços: 63% → §4, A3

**6. Casos reais**
- app de delivery: média boa e reclamações de abertura lenta (cena ilustrativa, sem número oficial) → §1
- Dean e Barroso, "The Tail at Scale" (CACM, 2013): a amplificação da cauda em sistemas com muitos servidores (fonte interna; a conta da aula é a deles, com números nossos) → §4

**7. Ligações**
- vem de: aula 6.1 §3 (Little fala de médias, não da cauda), aula 6.1 §4 (taxa de erro), aula 5.4 §4 (p99 dentro da meta no teste de carga)
- vai para: 6.3 (gargalo), 7.3 (metas de confiabilidade, contagem de eventos bons)
- confunde-se com: média × mediana; percentil × porcentagem de erro; histograma × lista de tempos

**Lacunas encontradas e o que foi feito:** o exercício pedia "confira um percentil ordenando os tempos" sem ensinar o método → A1; pedia ritmo fixo sem ensinar como configurar → A2; a conta da amplificação aparecia só com n = 100 → A3; a meta como contagem tinha exemplo, mas não o passo de somar numeradores e denominadores separadamente → A4. Precisão: a TELA do §4 dizia "três cartões" e mostra quatro (corrigido).

## Objetivos

Ao final, o aluno consegue…
- **O1** · explicar por que a média esconde a cauda e o que dizem p50, p95 e p99
- **O2** · calcular percentis a partir de uma lista de tempos e de um histograma, e quantas pessoas caem na cauda
- **O3** · calcular e explicar a amplificação da cauda quando uma tela depende de muitos serviços
- **O4** · diferenciar o tempo medido no servidor do tempo sentido pelo cliente e decidir onde medir
- **O5** · juntar medidas de vários servidores do jeito certo e criticar a média de percentis
- **O6** · reconhecer a omissão coordenada e configurar um teste em ritmo fixo
- **O7** · escrever uma meta de desempenho com percentil, lugar e janela, e reescrevê-la como contagem

## Banco de perguntas

**P1 · O1 · explicar · → §3** *(teste da aula, pergunta 1)*
O p95 de uma rota é 800 ms. O que essa frase diz, em palavras?
- *Gabarito:* 95% dos pedidos dessa rota terminaram em até 800 ms, e 5% demoraram mais.
- *Erro típico:* "a rota leva 800 ms em média" ou "95% dos pedidos levam 800 ms". Percentil é um limite, não uma média nem um valor típico.

**P2 · O1 · calcular · → §2, A1**
Dez pedidos: nove levaram 100 ms e um levou 5 s. Calcule a média e o p50. Qual dos dois algum usuário viveu?
- *Gabarito:* média = (9 × 100 + 5.000) ÷ 10 = **590 ms**; p50 (posição 5 de 10) = **100 ms**. Ninguém esperou 590 ms: nove esperaram 100 ms e um esperou 5 s. A média mistura os dois num número que quase ninguém viveu.
- *Erro típico:* achar que a média é "o tempo típico". Um único pedido lento puxa a média para longe de todos.

**P3 · O2 · calcular · → A1**
Um teste gravou 20 tempos (ms): 25, 1500, 18, 40, 12, 85, 30, 22, 400, 15, 50, 28, 120, 35, 15, 60, 20, 42, 31, 25. Calcule o p50, o p95 e a média pelo método da posição. O que chama atenção?
- *Gabarito:* em ordem: 12, 15, 15, 18, 20, 22, 25, 25, 28, 30, 31, 35, 40, 42, 50, 60, 85, 120, 400, 1500. p50 = 10º = **30 ms**; p95 = 19º = **400 ms**; média = 2.573 ÷ 20 ≈ **129 ms**. A média fica acima de 18 dos 20 tempos (o p90, 18º, é 120 ms): dois pedidos lentos a arrastaram. Com 20 medidas, o p99 seria só o mais lento (A1).
- *Erro típico:* calcular sem ordenar, ou pegar a 95ª posição de uma lista de 20.

**P4 · O2 · interpretar · → A1**
O histograma de uma rota em 1 hora (2.000 pedidos): até 50 ms, 1.200; até 100 ms, 1.700; até 200 ms, 1.900; até 500 ms, 1.970; até 1 s, 1.990; acima de 1 s, 10. Em que faixa estão o p95 e o p99? Por que a ferramenta mostra um número exato dentro da faixa?
- *Gabarito:* p95 = 1.900º pedido → faixa **100–200 ms** (é o último dela). p99 = 1.980º → faixa **500 ms–1 s**. A ferramenta estima um valor dentro da faixa (supondo os pedidos espalhados por igual), então o número é aproximado; o erro depende da largura da faixa.
- *Erro típico:* ler a faixa com mais pedidos (até 50 ms) como "o p95", ou não fazer a soma acumulada.

**P5 · O2 · calcular · → §3**
O p99 da abertura do app é 3 s, e o app tem 2 milhões de aberturas por semana. Quantas aberturas por semana levam mais de 3 s?
- *Gabarito:* 1% de 2.000.000 = **20.000 por semana**, umas 2.900 por dia. "Um por cento" vira milhares de pessoas.
- *Erro típico:* "1% é desprezível". O percentil fala de fração; o impacto é fração × volume.

**P6 · O5 · refutar · → §4, A1** *(teste da aula, pergunta 3)*
Dois servidores têm p99 de 1 s e de 3 s. Um colega diz que o p99 do conjunto é 2 s. Por que ele não pode dizer isso?
- *Gabarito:* percentil não se soma nem se divide: o p99 do conjunto depende de quantos pedidos cada servidor atendeu e pode ser qualquer valor entre 1 e 3 s. É preciso juntar os dados brutos ou os histogramas e calcular de novo.
- *Erro típico:* aceitar a média porque "os dois servidores são iguais". Mesmo com volumes iguais, a média dos p99 não é o p99 do conjunto.

**P7 · O7 · calcular · → §6, A4**
A meta é "95% das respostas em menos de 500 ms". Servidor A: 19.000 bons de 20.000. Servidor B: 2.700 bons de 3.000. A meta foi cumprida no conjunto? Quanto dá a média das porcentagens, e por que ela está errada?
- *Gabarito:* conjunto = (19.000 + 2.700) ÷ (20.000 + 3.000) = 21.700 ÷ 23.000 ≈ **94,3%**: meta **não** cumprida. Média das porcentagens: (95% + 90%) ÷ 2 = 92,5%, que ignora que A atendeu quase sete vezes mais pedidos. Contagens se somam; porcentagens não.
- *Erro típico:* "A está em 95%, então está ok" ou tirar a média das porcentagens.

**P8 · O6 · decidir · → §4, A2** *(teste da aula, pergunta 2)*
Seu teste de carga usa 50 usuários virtuais, e cada um só manda o próximo pedido quando o anterior volta. Durante o teste, o servidor trava por 3 segundos, e o p99 do relatório continua ótimo. Por que esse número não é confiável, e o que você muda no teste?
- *Gabarito:* durante a trava, o gerador também parou de mandar: registrou 50 pedidos lentos em vez das centenas que usuários reais teriam mandado nesses 3 s (omissão coordenada). Para medir latência, use ritmo fixo (modelo aberto), que manda pedidos no relógio, responda o servidor ou não.
- *Erro típico:* "aumento o número de usuários virtuais". Mais usuários no modelo fechado continuam esperando a resposta; o erro de medida continua.

**P9 · O6 · achar · → A2**
Você quer rodar o teste do exercício a 200 pedidos por segundo fixos. No k6, que executor você usa, e que aviso indica que o teste não conseguiu manter a taxa?
- *Gabarito:* o executor `constant-arrival-rate` (com a taxa, a unidade de tempo e um estoque de usuários virtuais). Se o resumo mostrar `dropped_iterations` (pedidos que não saíram por falta de usuário virtual livre), o servidor já estava saturado ou o estoque era pequeno; o resultado não é de 200/s.
- *Erro típico:* pôr "200 usuários virtuais" achando que isso dá 200 pedidos por segundo. Usuário virtual no modelo fechado não é taxa: a taxa depende da latência.

**P10 · O3 · calcular · → A3**
Uma tela chama 20 serviços em paralelo e só fica pronta quando o último responde. Cada serviço é lento em 1% das vezes. Qual a chance de a tela ser lenta? E se cada um for lento em 0,1%?
- *Gabarito:* 1 − 0,99²⁰ ≈ **18%**. Com 0,1%: 1 − 0,999²⁰ ≈ **2%**. Baixar o p99 de cada serviço é o que derruba a lentidão da tela. A conta supõe lentidões independentes.
- *Erro típico:* responder 1% ("cada um é lento 1%, a tela também") ou 20% (somar), que só por acaso fica perto com números pequenos e erra feio com n grande (100 serviços daria 100%).

**P11 · O3 · explicar · → §4**
Explique com suas palavras por que a cauda de cada serviço vira o caso comum de uma tela que depende de muitos serviços.
- *Gabarito:* a tela espera todos. Basta um ser lento para a tela inteira ser lenta. Com muitos serviços, a chance de pelo menos um cair na própria cauda fica alta, mesmo que cada um seja lento raramente.
- *Erro típico:* "a tela demora a média dos serviços". Ela demora o mais lento.

**P12 · O4 · diferenciar · → §4**
Qual a diferença entre o tempo que o servidor registra e o tempo que o cliente sente? Dê um caso em que os dois divergem muito.
- *Gabarito:* o servidor só conta a partir de quando o pedido chega até ele; a espera na fila de entrada e o caminho pela rede ficam de fora. Caso: o servidor está saturado e os pedidos esperam na fila de entrada; o servidor registra 50 ms de trabalho, o cliente espera 2 s. Ou: celular em rede ruim, com a ida e volta somando segundos.
- *Erro típico:* "são iguais, só muda quem mede". O cronômetro do servidor não cobre a parte do caminho que costuma doer mais.

**P13 · O1 · decidir · → §1, §4, §6**
O painel diz "tempo médio do checkout: 350 ms" e o suporte recebe reclamações de lentidão. O que você pede antes de responder "está tudo bem"?
- *Gabarito:* o histograma e os percentis altos (p95, p99) do checkout, medidos do lado do cliente (no app), numa janela definida. A média pode estar boa com uma cauda longa; e o servidor não vê a fila de entrada nem a rede.
- *Erro típico:* "a média está abaixo da meta, então o problema é do usuário".

**P14 · O7 · refutar · → §6, A4**
Um colega propõe a meta "tempo médio do checkout abaixo de 500 ms, medido no servidor". Critique e reescreva.
- *Gabarito:* três problemas: média (esconde a cauda), medido no servidor (deixa de fora rede e fila), sem janela. Reescrita: "95% dos checkouts em menos de 500 ms, medido no app, nos últimos 28 dias", e como contagem: checkouts válidos em menos de 500 ms ÷ checkouts válidos ≥ 95%, somando numeradores e denominadores entre servidores e dias.
- *Erro típico:* trocar só a média por p95 e esquecer o lugar de medida e a janela.

**P15 · O5 · interpretar · → §4, §8**
A IA montou o painel de latência com esta conta: "para cada servidor, calcular o p99 dos últimos 5 minutos; mostrar a média desses p99". Os servidores atendem volumes muito diferentes. O que o número do painel diz, e como você o corrige?
- *Gabarito:* ele não é o p99 de nada: é a média de percentis, a terceira regra quebrada, e o servidor com pouco volume pesa tanto quanto o com muito. Correção: somar os histogramas (as contagens por faixa) de todos os servidores e calcular o p99 uma vez.
- *Erro típico:* "a média ponderada pelo volume resolve". Ponderar ainda é média de percentis; o certo é juntar os histogramas.

**P16 · O5 · interpretar · → §8, §4**
A IA escreveu, para o painel de quatro servidores, a consulta `avg(histogram_quantile(0.95, rate(http_duracao_segundos_bucket[5m])))` e respondeu "o p95 geral da rota é 600 ms". O que há de errado no número, e como deveria ser a consulta?
- *Gabarito:* a consulta calcula o p95 de cada servidor e tira a média deles, a terceira regra quebrada (nunca média de percentis): o resultado pode ser qualquer valor entre o menor e o maior p95, conforme quantos pedidos cada servidor atendeu. O certo é somar os histogramas de todos, faixa por faixa, e calcular uma vez: `histogram_quantile(0.95, sum by (le) (rate(http_duracao_segundos_bucket[5m])))`.
- *Erro típico:* aceitar porque "a média dos quatro é razoável". Percentis não se somam nem se fazem média.

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1, P2, P13 · O2: P3, P4, P5 · O3: P10, P11 · O4: P12 (e P13) · O5: P6, P15, P16 · O6: P8, P9 · O7: P7, P14
- Tipo → perguntas: explicar P1, P11 · calcular P2, P3, P5, P7, P10 · achar P9 · diferenciar P12 · decidir P8, P13 · refutar P6, P14 · interpretar P4, P15, P16 · **Total: 16**
- Ponteiros externos: nenhum (as ligações com 6.1 e 5.4 estão no mapa, sem cobrança).
- Teste da aula = P1, P8, P6.
- Releitura como aluno: P3 e P4 exigem A1; P9 exige A2; P10 exige A3; P7 e P14 exigem A4 (e §6).

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): "Para aprofundar" com A1 (percentil com a mão, lista e histograma), A2 (ritmo fixo no k6 e no wrk2), A3 (a conta 1 − (1 − p)ⁿ e a suposição de independência), A4 (meta como contagem, passo a passo); glossário +1 (modelo fechado); exercício aponta para A1 e A2; teste com ponteiros. Precisão: TELA do §4 dizia "três cartões" para quatro (corrigido). Narração sem mudança (883 palavras). Lacuna que fica: caso real datado com número público de cauda (a aula usa cena ilustrativa); aceita, a aula não cobra número de caso real.
- 2026-12-15 ("Aprofundando"): "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (sem teto de tempo, decisão do dono); os itens A1… viraram partes `#### An` com TELA e NARRAÇÃO, sem perder conteúdo; os ponteiros `→ An` continuam valendo. Narração da aula: 1.609 palavras (Aprofundando: 726).
- 2026-12-15 — checagem de fatos: 1 confirmado (opções do `constant-arrival-rate`), 1 corrigido ("o k6 avisa" → a métrica documentada `dropped_iterations`; o aviso em texto não aparece na documentação lida), 0 sem fonte
- 2026-12-15 (Com a IA como demonstração): a seção §8 (Com a IA) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos antigos mantidos; os ponteiros para §8 continuam valendo; +1 pergunta de interpretar a saída da IA (P16, → §8).
