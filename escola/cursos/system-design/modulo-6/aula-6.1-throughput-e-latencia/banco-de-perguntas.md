# Banco de perguntas — Aula 6.1 — Throughput e latência

> Documentação interna (não exibida ao aluno). Feito com a skill `escola-conteudo-e-perguntas` (revisão 2, 2026-12-15). Ponteiros: `→ §n` = seção "### n." do roteiro; `→ An` = parte "#### An" da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula ANTERIOR (nunca posterior). Números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- throughput (vazão): operações completadas por unidade de tempo → §2
- latência; tempo de resposta (rede + fila + trabalho) e qual o usuário sente → §2
- um não garante o outro (mais faixas, mesma velocidade) → §2
- fila perto do limite: o pedido demora esperando a vez → §3
- Lei de Little (em andamento = vazão × latência) e o uso inverso (teto de vazão) → §3, A2
- grupo de conexões (*pool*) como limite de simultâneos → §3, A2
- taxa de erro; vazão útil; resposta tarde demais conta como erro → §4
- processamento em lote: vazão comprada com latência → §5, A3
- elo mais lento de uma cadeia (fila na frente do mais lento) → §6
- teste de carga, usuário virtual → A1 (teste de carga visto na aula 5.4 §4)

**2. Números e contas**
- em andamento = vazão × latência, com unidades iguais (ms → s) → §3, A2
- teto de vazão = limite de simultâneos ÷ latência; o menor teto manda → §3, A2
- vazão útil = vazão × (1 − taxa de erro) → §4
- espera máxima de um lote = tempo máximo do lote, ou tamanho ÷ taxa de chegada → A3

**3. Como fazer**
- ler a saída de um teste de carga (pedidos/s, duração, falhas, usuários virtuais) → A1
- rodar em degraus e montar a tabela por degrau para achar o ponto em que a curva dobra → A1
- achar o tamanho do grupo de conexões na configuração do app → A2
- conferir se o script de carga confere o código da resposta e sobe aos poucos → §8, A1

**4. Julgamento**
- qual número o usuário sente decide se o lote vale (relatório × pagamento) → §5, A3
- melhorar no elo mais lento, não no sistema inteiro → §6
- Little só para médias e sistema estável; não fala da cauda → §3, A2

**5. Crenças erradas**
- "mais servidores deixam cada pedido mais rápido" — a estrada com mais faixas: vazão sobe, latência igual → §2
- "latência baixa = sistema saudável" — o servidor que recusa tudo na hora tem latência linda → §4
- "processador sobrando = cabe mais vazão" — o pool de 20 conexões com consultas de 0,5 s passa só 40/s → §3
- "o servidor respondeu 200, então deu certo" — o celular que desistiu aos 10 s → §4
- "o teste deu 5.000/s, então aguentamos 5.000" — script que conta erro como sucesso e começa no máximo → §8, A1
- "a latência cresce aos poucos com a carga" — a curva plana que dispara perto do limite → §3

**6. Casos reais**
- Pix: "quantas por segundo" (quem opera) × "quanto demora a minha" (quem usa), sem número oficial → §1
- padrões de biblioteca para o pool (SQLAlchemy 5 + 10 extras; HikariCP 10), da documentação de cada uma → A2

**7. Ligações**
- vem de: aula 5.4 §2 (os cinco números, Lei de Little), aula 5.4 §3 (por que não planejar para 100%), aula 1.7 (latência e física)
- vai para: 6.2 (percentis, a cauda que Little não vê), 6.3 (gargalo e saturação), 6.8 (fila e worker)
- confunde-se com: latência × tempo de resposta; vazão medida × capacidade (vazão sem erro); Little (médias) × percentis

**Lacunas encontradas e o que foi feito:** o exercício pedia rodar e ler um teste de carga, mas nenhuma aula ensinava a ler a saída da ferramenta → A1; unidades e a condição de estabilidade da Lei de Little só apareciam numa frase → A2; onde achar o tamanho do pool não era ensinado e o exercício pede → A2; a conta do lote não existia → A3. Fica sem caso real datado com número público (Pix sem número oficial): lacuna aceita, sem destino necessário, porque a aula não cobra número de caso real.

## Objetivos

Ao final, o aluno consegue…
- **O1** · diferenciar vazão de latência (e de tempo de resposta) e explicar por que um não garante o outro
- **O2** · calcular, com a Lei de Little, pedidos em andamento e o teto de vazão de um limite de simultâneos, com as unidades certas
- **O3** · explicar por que a latência dispara perto do limite e por que lentidão vira queda
- **O4** · diferenciar sucesso no servidor de sucesso para quem usa e calcular a vazão útil
- **O5** · encontrar, na saída de um teste de carga e na configuração do app, os números que importam
- **O6** · decidir quando juntar em lotes, olhando o número que o usuário sente
- **O7** · criticar um teste de carga ou um painel que conta erro como sucesso

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique a diferença entre latência e tempo de resposta. Qual dos dois o usuário sente quando toca num botão do app?
- *Gabarito:* tempo de resposta é o total que quem pediu espera: ida e volta pela rede, espera em fila e o trabalho de verdade. Latência, em rigor, é uma parte disso; no dia a dia, as pessoas usam a palavra para o total. O usuário sente o tempo de resposta inteiro, por isso é o número que conta quando o assunto é ele.
- *Erro típico:* "o usuário sente o tempo que o servidor leva para processar". Esquece a rede e a fila, que podem ser a maior parte da espera.

**P2 · O1 · explicar · → §2** *(teste da aula, pergunta 1)*
Você dobrou o número de servidores do app. A vazão máxima subiu. Por que a latência de cada pedido, com o sistema folgado, provavelmente não mudou?
- *Gabarito:* mais servidores aumentam quantos pedidos cabem ao mesmo tempo (as faixas da estrada), mas não encurtam o caminho de cada pedido. Com o sistema folgado não havia fila; não havia espera para tirar.
- *Erro típico:* "o dobro de servidores deixa cada pedido duas vezes mais rápido". Confunde capacidade com velocidade de uma operação.

**P3 · O1 · diferenciar · → §2, §5**
Dê um exemplo de sistema com vazão alta e latência alta, e outro com latência baixa e vazão baixa.
- *Gabarito:* vazão alta e latência alta: um processamento em lote que fecha milhões de registros por hora, mas cada registro só fica pronto no fim do lote. Latência baixa e vazão baixa: um único servidor pequeno que responde cada pedido em 5 ms, mas só aguenta poucas dezenas por segundo antes de formar fila. Os dois números são independentes.
- *Erro típico:* achar que "rápido" é uma coisa só e que os dois sobem e descem juntos.

**P4 · O2 · calcular · → §3, A2**
Uma API recebe 250 pedidos por segundo e cada um leva 400 ms. Quantos pedidos estão em andamento ao mesmo tempo? Se a latência sobe para 1,2 s com a mesma vazão, quantos passam a ser?
- *Gabarito:* 250 × 0,4 = **100** em andamento. Com 1,2 s: 250 × 1,2 = **300**, o triplo. O app precisa do triplo de conexões, memória e processos para manter a mesma vazão; é assim que lentidão vira queda.
- *Erro típico:* multiplicar 250 × 400 e achar 100 mil. Esqueceu de converter milissegundos em segundos.

**P5 · O2 · calcular · → §3, A2** *(teste da aula, pergunta 2)*
O app tem um grupo de 20 conexões com o banco, e cada consulta leva 50 ms. Qual é a vazão máxima de consultas? Uma consulta nova, mal escrita, sobe a média para 100 ms. O que acontece com esse teto, mesmo com o processador sobrando?
- *Gabarito:* 20 ÷ 0,05 = **400 consultas/s**. Com 100 ms, 20 ÷ 0,1 = **200/s**: o teto cai pela metade. O limite é conexões ÷ latência; processador sobrando não muda isso.
- *Erro típico:* "o processador está folgado, então o teto não muda". O recurso que limita aqui é o pool, não o processador.

**P6 · O2 · calcular · → A2**
Um servidor tem 32 processos (cada um atende um pedido por vez), e cada pedido leva 80 ms no total. Dentro desse tempo, cada pedido faz uma consulta de 20 ms num grupo de 10 conexões. Qual é o teto de pedidos por segundo, e quem o define?
- *Gabarito:* processos: 32 ÷ 0,08 = **400 pedidos/s**. Pool: 10 ÷ 0,02 = **500 consultas/s**, e como há uma consulta por pedido, 500 pedidos/s. O menor teto manda: **400/s, definido pelos processos**. Aumentar o pool não sobe esse teto.
- *Erro típico:* somar os tetos (900/s) ou escolher o maior. Numa cadeia, quem tem o menor teto limita o resto.

**P7 · O3 · explicar · → §3**
Explique por que, perto do limite da máquina, a latência dispara mesmo que cada pedido continue levando o mesmo tempo de processamento.
- *Gabarito:* perto do limite aparece uma fila. O processamento de cada pedido não fica mais lento; o pedido passa mais tempo **esperando a vez**. Como o tempo de resposta soma a espera, a curva que era plana sobe quase na vertical.
- *Erro típico:* "o servidor fica cansado e processa mais devagar". O trabalho é o mesmo; o que cresce é a espera.

**P8 · O3 · interpretar · → §3, A1**
Um teste de carga em degraus deu esta tabela (valores de exemplo):

| carga pedida | vazão medida | latência (med) | falhas |
|---|---|---|---|
| 100/s | 100/s | 40 ms | 0% |
| 200/s | 200/s | 42 ms | 0% |
| 300/s | 300/s | 46 ms | 0% |
| 350/s | 340/s | 95 ms | 0% |
| 400/s | 345/s | 700 ms | 3% |

O que estes números dizem? Onde está o limite?
- *Gabarito:* até 300/s a latência quase não muda (folga). Entre 300 e 350/s a curva dobra: a vazão para de acompanhar a carga e a latência dobra, sinal de fila. Em 400/s a vazão fica parada perto de 345/s, a latência explode e aparecem erros: o limite é por volta de 340–345/s, e a operação segura fica abaixo do ponto em que a curva dobra (com a folga da aula 5.4 §3).
- *Erro típico:* "aguenta 400/s, porque o teste chegou a 400". A carga pedida não é a vazão entregue, e a vazão do último degrau inclui erros e espera longa.

**P9 · O5 · interpretar · → A1, §4**
O resumo de um teste de carga mostra: `http_reqs: 30000  500/s` · `http_req_duration: med=3ms max=40ms` · `http_req_failed: 40%`. O colega comemora a latência de 3 ms. O que estes números dizem?
- *Gabarito:* 40% dos pedidos falharam: a vazão útil é 500 × 0,6 = **300/s**. A latência mediana de 3 ms é suspeita: erro costuma ser rápido (recusa na hora), então os erros puxam a latência para baixo. Antes de comemorar, separe a latência das respostas certas e descubra por que 40% falham.
- *Erro típico:* ler só a linha de duração e concluir que o sistema está ótimo.

**P10 · O4 · explicar · → §4** *(teste da aula, pergunta 3)*
Por que um painel que mostra só a vazão e a latência pode esconder um sistema quebrado?
- *Gabarito:* porque erro costuma ser rápido e conta como resposta. Sem a taxa de erro, um sistema que recusa tudo parece veloz e com muita vazão.
- *Erro típico:* "se a latência está boa, o sistema está bem". Latência boa de erros é sintoma, não saúde.

**P11 · O4 · decidir · → §4**
O app do celular desiste de um pedido depois de 8 segundos. O registro do servidor mostra 99,5% de respostas `200`, mas uma parte delas sai depois de 10 a 12 segundos. O painel diz "erro: 0,5%". O que você faz com esse número?
- *Gabarito:* conta como erro também toda resposta que saiu depois de 8 s, porque para quem usa aquele pedido falhou. O painel precisa medir o tempo contra o limite do cliente (ou medir do lado do cliente), e a taxa de erro real é 0,5% mais a fração que passou de 8 s.
- *Erro típico:* "o servidor respondeu 200, então é sucesso". Sucesso é o que chega a tempo para quem pediu.

**P12 · O4 · calcular · → §4**
Uma rota responde 2.000 pedidos por segundo. 15% das respostas são erro, e outros 5% chegam depois de o cliente desistir. Qual é a vazão útil?
- *Gabarito:* 2.000 × (1 − 0,15 − 0,05) = **1.600/s**. As respostas tardias contam como erro para quem usa.
- *Erro típico:* 2.000 × 0,85 = 1.700, esquecendo as respostas que chegaram tarde demais.

**P13 · O6 · decidir · → §5, A3**
Você pode juntar o envio de mensagens em lotes de 200, o que corta o custo pela metade. Chegam 40 mensagens por segundo. Você usaria o lote (a) no código de verificação por SMS do login e (b) no resumo semanal por e-mail? Como você configuraria o lote, se usar?
- *Gabarito:* com lote só por tamanho, o primeiro item espera 200 ÷ 40 = 5 s. (a) Código de login: o usuário está parado na tela esperando; 5 s a mais é ruim, então não use lote, ou use um tempo máximo muito curto. (b) Resumo semanal: ninguém sente segundos; use o lote. Em qualquer caso, o lote fecha por tamanho **ou** por tempo máximo, o que vier primeiro.
- *Erro típico:* "lote é sempre melhor porque custa menos". Ignora qual número o usuário sente.

**P14 · O7 · refutar · → §8, A1**
Um colega diz: "o teste de carga que a IA escreveu deu 5.000 pedidos por segundo, então o servidor aguenta 5.000". O script começa direto em 5.000 e não confere o código das respostas. Responda.
- *Gabarito:* dois problemas. Sem conferir o código da resposta, erros rápidos contam como sucesso e inflam a vazão (no k6, uma resposta `200` com erro no corpo só é pega com `check`). Começando no máximo, o teste não mostra onde a curva dobra: precisa subir em degraus e anotar vazão, latência e erro em cada um. "Aguenta" é a vazão sem erro e com a latência dentro da meta.
- *Erro típico:* aceitar o número porque "a ferramenta mediu". A ferramenta mede o que o script manda medir.

**P15 · O5 · achar · → A1, A2**
Você vai fazer o exercício da aula. (a) Na saída do teste de carga, em que linha você acha a taxa de erro e o que ela conta como erro por padrão? (b) Onde você procura o tamanho do grupo de conexões do clone, e o que vale se ninguém configurou?
- *Gabarito:* (a) na linha de falhas (no k6, `http_req_failed`); por padrão conta resposta com código 400 ou maior, não uma `200` com erro no corpo. (b) Na configuração da biblioteca que fala com o banco, no código ou nas variáveis de ambiente (nomes como `pool_size`, `max_connections`, `maximumPoolSize`); sem configuração, vale o padrão da biblioteca (SQLAlchemy: 5 + até 10 extras; HikariCP: 10).
- *Erro típico:* procurar o tamanho do pool no banco de dados. O limite do banco (máximo de conexões aceitas) é outro número; o pool fica no app.

**P16 · O2 · refutar · → §3**
Um colega diz: "o processador está a 30%, então cabem pelo menos três vezes mais pedidos". Responda com o exemplo da aula.
- *Gabarito:* o teto pode ser outro recurso. Um grupo de 20 conexões com consultas de 0,5 s passa só 40 consultas por segundo, com o processador sobrando. Antes de prometer o triplo, faça a conta de Little ao contrário para cada limite de simultâneos (pool, processos) e veja quem tem o menor teto.
- *Erro típico:* tratar o processador como o único recurso que limita.

**P17 · O2 · interpretar · → §8, A2**
Você deu à IA: vazão de pico 200 pedidos/s, latência média 40 ms, pool de 10 conexões, 12 processos. Ela devolveu: "Em andamento: 200 × 40 = 8.000. Teto do pool: 10 ÷ 0,04 s = 250/s. Teto dos processos: 12 ÷ 0,04 s = 300/s. Os processos são o gargalo, porque são o maior número." O que está certo e o que você corrige?
- *Gabarito:* os dois tetos estão certos. A primeira linha erra a unidade: 40 ms = 0,04 s, então 200 × 0,04 = 8 pedidos em andamento, não 8.000. A conclusão também está errada: quem tem o **menor** teto manda, e o menor é o do pool (250/s); o pico de 200/s já usa 80% dele.
- *Erro típico:* aceitar a conclusão porque as contas dos tetos estão certas. A IA executa; a leitura do resultado é do aluno.

### Conferência nos dois sentidos
- Objetivo → perguntas: O1: P1, P2, P3 · O2: P4, P5, P6, P16, P17 · O3: P7, P8 · O4: P10, P11, P12 · O5: P9, P15 · O6: P13 · O7: P14
- Tipo → perguntas: explicar P1, P2, P7, P10 · calcular P4, P5, P6, P12 · achar P15 · diferenciar P3 · decidir P11, P13 · refutar P14, P16 · interpretar P8, P9, P17 · **Total: 17**
- Ponteiros externos: só aula 5.4 §3 (P8), anterior; a seção existe e ensina a folga do teto.
- Teste da aula = P2, P5, P10.
- Releitura como aluno: P6 exige o "menor teto manda" (A2, último parágrafo antes de "Onde achar"); P9 exige ler a saída (A1) e a vazão útil (§4); P15 exige A2 "Onde achar o tamanho do grupo de conexões".

## Revisão

- 2026-12-15 (revisão 2, destrinchar antes de perguntar): "Para aprofundar" com A1 (ler a saída de um teste de carga, degraus), A2 (unidades, sistema estável, o menor teto manda, onde achar o tamanho do pool), A3 (custo do lote em latência); glossário +3 (teste de carga, usuário virtual, sistema estável); exercício passo 3 aponta para A1; teste da aula com ponteiros. Narração sem mudança (912 palavras). Nenhum erro de precisão encontrado no conteúdo existente. Lacuna que fica: caso real com número público datado (aceita; a aula não cobra número de caso real).
- 2026-12-15 ("Aprofundando"): "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro (sem teto de tempo, decisão do dono); os itens A1… viraram partes `#### An` com TELA e NARRAÇÃO, sem perder conteúdo; os ponteiros `→ An` continuam valendo. Narração da aula: 1.594 palavras (Aprofundando: 682).
- 2026-12-15 — checagem de fatos: 1 confirmado (k6 conta falha fora de 200–399, ou seja, 400 ou mais na prática), 0 corrigidos, 0 sem fonte
- 2026-12-15 (Com a IA como demonstração): a seção §8 (Com a IA) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos antigos mantidos; os ponteiros para §8 continuam valendo; +1 pergunta de interpretar a saída da IA (P17, → §8).
