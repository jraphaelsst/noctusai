# Aula 13.6 — CQRS: a escada

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Dados derivados: lote, fluxo e eventos |
| Duração-alvo | ~10,7 min de narração (≈ 1.871 palavras a ~175 palavras/min, das quais 756 na seção "Aprofundando" e 251 na seção "Com a IA"), sem teto de tempo, mais as pausas de interação |
| Objetivo | Ao final, o aluno separa o modelo de escrita do de leitura no degrau certo: modelos separados no código → tabelas ou visões de leitura no mesmo banco → loja de leitura alimentada por CDC; sabe que réplica de leitura não é CQRS (ela resolve falta de capacidade, não a forma da consulta), que CQRS exige só modelos separados e que decisões leem o modelo de escrita; sobe cada degrau pelo seu gatilho, um número; e alimenta a leitura por um feed de mudanças quando não há CDC (cursor no banco, transações abertas, marca de exclusão). |
| Pré-requisito | Aulas 3.4 (índices), 6.4 (escalar vertical e horizontal), 11.2 (réplicas de leitura), 13.1 (fonte × derivado, CDC) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V04` [03:00–07:31] (assimetria: muito mais leitura que escrita, e leitura muito mais cara, com a página de produto juntando dezenas de tabelas), [07:31–09:30] (crescer a máquina ajuda, mas consulta lenta continua lenta: a estrada com mais faixas), [10:01–11:30] (índice alivia a leitura e pesa na escrita), [13:30–14:30] (**réplica de leitura não é CQRS**, é a porta de entrada: separa só o acesso a dados), [19:31–24:30] (dois serviços, gateway roteando por verbo HTTP, banco de escrita como fonte da verdade, banco de leitura desnormalizado e descartável, CDC lendo o log do banco, fila e worker gravando no formato da leitura) · S3-P2 §2 #5, §8; insights I2-21, I2-58 (nota I2-54 atualizada: o especialista distingue réplica de CQRS no YouTube) · DDIA cap. 11–12 (visões materializadas, dados derivados, CDC) · Greg Young, *CQRS Documents* (2010) e Martin Fowler, "CQRS" (bliki), para a definição mínima · documentação do PostgreSQL (`CREATE MATERIALIZED VIEW`, `REFRESH MATERIALIZED VIEW CONCURRENTLY`; sequências atribuídas na inserção, fora da ordem de commit; `pg_snapshot_xmin`) · padrão de arquitetura orientada a eventos da casa (feed global paginado sem pular transação que termina tarde) · E1, `E1:V07` [20:31–22:00] (outbox lida por `ORDER BY id`; a precisão sobre a ordem de commit é nossa) |
| Flags de precisão ensinadas | CQRS exige **só modelos separados**; banco separado é um degrau, não a definição · o desenho dele (dois serviços, dois bancos, gateway por verbo, CDC) é o **último degrau**, adotado por padrão só com carga medida que o pede · lojas de leitura defensáveis: motor de busca para busca, chave-valor para consulta por chave, documento ou tabela desnormalizada para telas · CQRS e event sourcing são independentes · a visão materializada do Postgres não se atualiza sozinha: precisa de `REFRESH MATERIALIZED VIEW` explícito ou agendado |
| Aplicação de referência | página de produto de um marketplace (Mercado Livre), real (ver `../../APLICACOES-DE-REFERENCIA.md`; o mapa v2 usa a página de produto nesta aula e deixa o extrato bancário para a 13.7) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O6 e banco de 15 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A5 (achar a tela pelos números, degrau dois em SQL com visão materializada e `REFRESH CONCURRENTLY`, uma escrita que vira muitas, cursor que não pula transações com `pg_snapshot_xmin`, ler as próprias escritas na loja de leitura); ponteiros no teste; narração inalterada · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** a página de um produto num marketplace, desenhada como blocos genéricos: título, preço, frete, vendedor, fotos, perguntas, avaliações, produtos parecidos. De cada bloco sai uma linha até uma tabela diferente na peça Banco de dados; são mais de dez linhas. Um contador: "1 clique → 1 consulta com mais de 10 junções". Ao lado, um cartão pequeno: "escritas: uma compra, uma pergunta, uma avaliação".

**NARRAÇÃO:**
Abra a página de um produto num grande marketplace. Título, preço, frete, vendedor, fotos, perguntas, avaliações, produtos parecidos. Cada bloco desses vem de uma tabela diferente.
Para montar a página, o banco junta mais de dez tabelas, a cada clique, de milhões de pessoas. Já as escritas são raras: uma compra, uma pergunta, uma avaliação.

### 2. O sintoma e as primeiras saídas (≈ 1 min 10 s)

**TELA:** o Banco de dados ganha o halo de alerta. Dois cartões lado a lado, a altura mostrando o custo: "escrita", baixo; "leitura", alto. Primeira tentativa: o tile do banco cresce ("mais CPU e memória"); o halo diminui, mas não some, e aparece a etiqueta "a consulta lenta continua lenta". Segunda: "índices"; o cartão de leitura encolhe, o de escrita cresce e ganha o halo. Terceira: aparece a variante réplica (Banco de dados tracejado) recebendo as leituras; o halo pula para ela, com a etiqueta "o mesmo modelo, copiado".

**NARRAÇÃO:**
O problema tem dois lados: **muito mais leitura que escrita**, e cada leitura **muito mais cara** que uma escrita. As leituras pesadas disputam memória, processador e conexões com as escritas, e o checkout fica lento junto.
A primeira saída é crescer a máquina. Ajuda, mas uma consulta que junta dez tabelas continua lenta numa máquina maior. Abrir mais faixas numa estrada não faz o caminhão andar mais rápido.
A segunda é criar índices. A leitura melhora, mas agora toda escrita também atualiza os índices.
A terceira é uma réplica de leitura. Ela tira carga do banco principal, mas repare: é **o mesmo modelo**, copiado. A consulta de dez junções continua lá, só que em outra máquina.

### 3. O conceito: CQRS (≈ 50 s)

**TELA:** duas raias horizontais, "comandos (escrita)" em cima e "consultas (leitura)" embaixo. Na raia de cima, o comando "fazer pergunta" passa por um portão "valida as regras" e grava em tabelas normalizadas, em tinta. Na raia de baixo, a consulta "página do produto" lê um único documento já montado, tracejado, com dados repetidos destacados.

**NARRAÇÃO:**
CQRS é a sigla, em inglês, de separar a responsabilidade de comando da de consulta. Um **comando** muda o estado e protege as regras: "comprar", "fazer pergunta". Uma **consulta** só lê, no formato da tela.
A ideia central: **o modelo de escrita e o modelo de leitura não precisam ser o mesmo**. A escrita fica normalizada, para garantir as regras. A leitura pode ser desnormalizada, com dado repetido, já montada para a tela. Repetir dado, aqui, é o preço aceito.
E o que CQRS exige é só isso: modelos separados. Banco separado é um degrau possível, não a definição.

### 4. A escada (≈ 1 min 20 s)

**TELA:** a escada de três degraus sobre a cena, cada um com uma etiqueta de custo à direita. Degrau 1, "modelos separados no código": um só Banco de dados e duas caixas de código, "comandos" e "consultas"; etiqueta "nenhum atraso". Degrau 2, "tabelas ou visões de leitura no mesmo banco": uma tabela tracejada "pagina_produto" ao lado das tabelas normalizadas, dentro da mesma moldura de transação; uma variante "visão materializada" com o relógio "recalcula a cada 5 min" (valor de exemplo); etiqueta "atraso zero ou controlado". Degrau 3, "loja de leitura separada": Banco de dados (escrita) → log do banco → CDC → variante log da Fila → worker → Busca, Cache e um banco de documentos, todos tracejados; etiqueta "consistência eventual + mais peças para operar".

**NARRAÇÃO:**
Então CQRS é uma escada, e cada degrau custa mais.
**Degrau um: modelos separados no código.** Os comandos passam por uma camada que valida e grava. As consultas passam por outra, que devolve só o que a tela usa. Mesmo banco, nenhum atraso. Já organiza muito.
**Degrau dois: tabelas de leitura no mesmo banco.** Você cria uma tabela no formato da página do produto e a atualiza na mesma transação da escrita. Ou usa uma visão materializada, que o banco recalcula quando você manda, na hora ou num agendamento. A leitura vira uma consulta simples, e o atraso é zero ou é você quem controla. A tabela de resumo da aula oito ponto quatro é este degrau.
**Degrau três: uma loja de leitura separada.** O banco de escrita continua a fonte da verdade. O CDC lê o log dele, e um worker grava cada mudança no formato que a leitura quer: um motor de busca para buscar, um cache chave-valor para consultas por chave, um banco de documentos para montar telas. Aqui entra a **consistência eventual**: a leitura atrasa um pouco, e você opera mais peças.

### 5. Quando subir, e como alimentar a leitura (≈ 1 min 15 s)

**TELA:** a escada da seção anterior, menor, à esquerda; ao lado de cada degrau, um cartão de gatilho (valores de exemplo): degrau 1, "um comando com regras"; degrau 2, "p95 da tela acima de 300 ms por causa de junções · 100 leituras por escrita"; degrau 3, "precisa de outro motor (texto, chave a 50 mil/s) · ou outro time é dono da leitura". Fora da escada, a variante réplica com a etiqueta "mesma consulta, só mais capacidade". Depois, à direita, a tabela de eventos como fileira de slots: o worker carrega um marcador "cursor: 100", guardado dentro do Banco de dados. Os slots 101 e 102 aparecem; o 101 fica cinza, "transação ainda aberta", e o 102 acende primeiro. O cursor salta para 102 e o 101, ao acender, fica para trás com ✗ "nunca lido". A cena volta e o cursor para no 100 até o 101 fechar. Por fim, passa um slot "excluído: produto 55", e o item some da página.

**NARRAÇÃO:**
Cada degrau tem um gatilho, e ele é um número. O primeiro vale quase sempre que um comando tem regras. O segundo, quando uma tela passa do seu orçamento de tempo por causa das junções, e a leitura é muito mais frequente que a escrita. O terceiro, quando a leitura precisa de outro motor, como busca por texto, ou quando outro time passa a ser dono dela.
E a réplica? Ela é a resposta certa quando a mesma consulta só precisa de mais capacidade. Mas não é um degrau do CQRS.
Para alimentar a loja de leitura sem CDC, o worker pode ler a tabela de eventos como um feed, guardando um **cursor** no banco, na mesma transação em que atualiza a leitura. Dois cuidados. O número do evento é dado quando a linha é inserida, não quando a transação termina; quem avança o cursor sem esperar as transações abertas pula eventos para sempre. E apagar também é um evento: sem a **marca de exclusão**, o produto removido continua na página.
Suba só com o número medido na mão.

### 6. O que você abre mão (≈ 35 s)

**TELA:** na raia de leitura, a página mostra "estoque: 1"; na raia de escrita, o estoque já é "0". O botão "comprar" tenta ler da raia de leitura; um ✗ na cor de alerta aparece sobre a seta, e ela é refeita indo ao modelo de escrita, que responde "esgotado".

**NARRAÇÃO:**
Do degrau dois em diante, você mantém dois modelos do mesmo dado. Do degrau três em diante, eles discordam por um tempo.
Por isso vale a regra da primeira aula do módulo: **decisões leem o modelo de escrita.** A página pode mostrar "resta uma unidade" atrasada. O botão de comprar confere o estoque na fonte, dentro da transação.

### 7. Da prática (≈ 50 s)

**TELA:** o desenho do último degrau, completo: uma peça **Servidor (API)** na frente, com o rótulo "roteador", mandando "GET" para um "serviço de leitura" e "POST · PATCH · DELETE" para um "serviço de escrita"; cada um com o seu banco; o CDC no meio. O banco de leitura é apagado e trocado por outro, sem que a raia de escrita se mexa; etiqueta "aqui está o valor" no banco de escrita. Depois, a escada inteira aparece com esse desenho no topo, aceso, e os degraus 1 e 2 com a etiqueta "onde a maioria dos sistemas resolve".

**NARRAÇÃO:**
Quem ensina CQRS para entrevistas de empresas grandes faz questão de avisar: réplica de leitura não é CQRS. É a porta de entrada, porque separa só o acesso aos dados, não o modelo.
O desenho que costuma aparecer nessas aulas tem dois serviços, um portão que manda leituras para um e escritas para o outro, dois bancos e o CDC no meio. O banco de leitura pode ser apagado e trocado; o valor está no de escrita.
Esse desenho é bom. Ele é o último degrau. Para a maioria dos sistemas, o primeiro ou o segundo resolvem, sem consistência eventual e sem peça nova para operar.
E um aviso para a próxima aula: CQRS costuma aparecer junto com event sourcing, mas um não exige o outro.

### 8. Aprofundando (≈ 4 min 20 s)

**TELA:** a escada da seção 3 volta, com os três degraus: "modelos separados no código" → "tabelas ou visões de leitura" → "loja de leitura por CDC". Cinco etiquetas se acendem ao lado: "A1 os números", "A2 o degrau dois em SQL", "A3 uma escrita vira muitas", "A4 o cursor", "A5 quem acabou de escrever".

**NARRAÇÃO:**
Até aqui, o básico: réplica não é CQRS, a escada e o gatilho de cada degrau. Agora, como achar a tela que pede o degrau, como ele fica escrito, e as armadilhas de cada um.

#### A1 — Achar a tela que pede o degrau dois, com números

**TELA:** três mostradores, um para cada número do gatilho da seção 5. "Tempo da tela": o p95 da rota da página, "820 ms", contra o orçamento "300 ms" (valores de exemplo). "Culpa das junções": um plano `EXPLAIN ANALYZE` com três junções destacadas e, ao lado, uma linha de `pg_stat_statements` com as colunas `calls` e `mean_exec_time` circuladas. "Leituras por escrita": `2.000.000 visualizações ÷ 20.000 mudanças por dia = 100`.

**NARRAÇÃO:**
O gatilho da seção cinco tem três números. E cada um tem onde olhar.
O tempo da tela: o p noventa e cinco da rota da página, da aula seis ponto dois, comparado com o orçamento dela. Por exemplo, trezentos milissegundos.
A culpa das junções: a consulta da página no "explain analyze", da aula três ponto quatro. E, no Postgres, a lista das consultas que mais somam tempo, da aula seis ponto nove. Olhe duas colunas: quantas vezes a consulta rodou, e o tempo médio dela.
E as leituras por escrita: quantas vezes a página é lida para cada vez que um dado dela muda. Dois milhões de visualizações por dia, contra vinte mil mudanças de preço, estoque e perguntas, dão cem leituras por escrita. Quanto maior essa razão, mais compensa pagar o trabalho na escrita para economizar na leitura.

**TELA:** dois diagnósticos lado a lado. "Consulta lenta, banco folgado" → "forma" → "degrau dois". "Consulta rápida, banco saturado de leituras iguais" → "capacidade" → "réplica ou cache", com o rótulo "fora da escada".

**NARRAÇÃO:**
Agora, leia os números juntos.
Se a consulta é lenta, mas o banco está folgado, o problema é **forma**, não capacidade. É o degrau dois.
Se a consulta é rápida, mas o banco está saturado de leituras iguais, o problema é capacidade. Aí a resposta é réplica ou cache, fora da escada.

#### A2 — O degrau dois em SQL: tabela de leitura ou visão materializada

**TELA:** o primeiro jeito, a tabela de leitura atualizada na mesma transação:
```sql
BEGIN;
UPDATE produtos SET preco = 189.90 WHERE id = 55;
UPDATE pagina_produto SET preco = 189.90, atualizado_em = now() WHERE produto_id = 55;
COMMIT;
```
Um selo: "atraso zero: as duas mudam juntas ou nenhuma muda".

**NARRAÇÃO:**
O degrau dois tem dois jeitos, em SQL.
O primeiro: uma tabela de leitura atualizada na mesma transação. O comando que muda o preço do produto também atualiza a linha da página. Atraso zero: as duas mudam juntas, ou nenhuma muda.

**TELA:** o segundo jeito, a visão materializada:
```sql
CREATE MATERIALIZED VIEW pagina_produto_mv AS
  SELECT p.id, p.titulo, p.preco, v.nome AS vendedor, count(a.id) AS avaliacoes
  FROM produtos p JOIN vendedores v ON v.id = p.vendedor_id
  LEFT JOIN avaliacoes a ON a.produto_id = p.id
  GROUP BY p.id, v.nome;
CREATE UNIQUE INDEX ON pagina_produto_mv (id);
REFRESH MATERIALIZED VIEW CONCURRENTLY pagina_produto_mv;
```
Destaques, um de cada vez: o `REFRESH` com um relógio "a cada 5 min" (valor de exemplo); o `CONCURRENTLY` ligado por uma seta ao `CREATE UNIQUE INDEX`; e, por fim, o rótulo "cada REFRESH refaz a consulta inteira = um job de lote (aula 13.3)".

**NARRAÇÃO:**
O segundo: a visão materializada. O banco guarda o resultado de uma consulta pronta, com as junções já feitas.
Leia com cuidado. Ela **não** se atualiza sozinha. Só muda quando alguém roda o "refresh", à mão ou num agendamento, por exemplo a cada cinco minutos.
O refresh comum bloqueia as leituras da visão enquanto recalcula. A opção "concurrently" deixa ler durante o recálculo. Mas exige um índice único na visão: é a linha do "create unique index".
E o recálculo refaz a consulta inteira. Numa base grande, cada refresh é um job de lote, como na aula treze ponto três.

#### A3 — O preço escondido de desnormalizar: uma escrita vira muitas

**TELA:** o vendedor "Loja Azul" troca de nome. No modelo de escrita, uma linha muda. No modelo de leitura, a mesma troca se espalha por "50.000 linhas de `pagina_produto`" (valor de exemplo), que acendem em cascata. Duas saídas aparecem: "atualizar fora da transação, por um worker, com atraso aceito" e "deixar fora da tabela de leitura e buscar à parte, por chave". No rodapé, a pergunta: "quantas linhas de leitura uma escrita toca?".

**NARRAÇÃO:**
Repetir dado na leitura tem um preço escondido. Quando o dado muda, **todas as cópias** mudam.
Exemplo: o nome do vendedor está repetido em cada linha da página de produto. Um vendedor com cinquenta mil produtos troca de nome. Uma escrita no modelo de escrita vira cinquenta mil atualizações no de leitura.
Na mesma transação, isso trava cinquenta mil linhas, e pode demorar.
Por isso, dados que mudam raramente mas aparecem em muitas linhas costumam ser atualizados **fora** da transação do comando, por um worker, com atraso aceito. Ou ficam fora da tabela de leitura e são buscados à parte, por chave.
A pergunta de projeto é sempre: quantas linhas de leitura uma escrita toca?

#### A4 — O cursor que não pula transações, no PostgreSQL

**TELA:** duas transações em raias paralelas. A transação A pega o número de evento "101" e fica aberta; a transação B pega o "102" e termina primeiro. O worker lê até 102 e move o cursor para 102. Depois, A termina, e o evento 101 aparece atrás do cursor, acinzentado: "pulado".

**NARRAÇÃO:**
O problema da seção cinco: o número do evento é dado na inserção. E uma transação que pegou o cento e um pode terminar depois da que pegou o cento e dois. O worker já passou. O cento e um fica para trás.
Duas saídas, da mais simples para a mais precisa.

**TELA:** saída 1, "janela de segurança": o worker relê sempre os últimos 30 s além do cursor (valor de exemplo); o consumidor tem o selo "idempotente"; condição em letra pequena: "nenhuma transação aberta mais que N segundos". Saída 2, "esperar as transações abertas": cada evento grava `pg_current_xact_id()`; o worker só lê eventos com número de transação menor que `pg_snapshot_xmin(pg_current_snapshot())`, rotulado "a transação mais antiga ainda aberta"; nota "PostgreSQL 13+". Nas duas, o cursor é gravado na mesma transação que atualiza a leitura.

**NARRAÇÃO:**
A primeira: uma **janela de segurança**. O worker relê sempre os eventos dos últimos segundos, trinta por exemplo, além do cursor. E o consumidor é idempotente: aplicar o mesmo evento duas vezes não muda nada. Funciona se nenhuma transação ficar aberta mais tempo que a janela.
A segunda: **esperar as transações abertas**. Cada evento grava também o número da transação que o criou. E o Postgres sabe dizer qual é a transação mais antiga ainda aberta. O worker só lê eventos de transações anteriores a ela. Tudo abaixo dela já terminou. Então nenhum evento com número menor pode aparecer depois.
Nos dois casos, o cursor é gravado na mesma transação em que a leitura é atualizada, como na seção cinco.

#### A5 — A leitura atrasada e quem acabou de escrever

**TELA:** uma pessoa faz uma pergunta na página do produto e recarrega; a pergunta não aparece, e um relógio "loja de leitura: 4 s atrás" (valor de exemplo) aparece entre os dois modelos. Depois, a correção: para essa pessoa, por alguns segundos, a seta de leitura vai ao modelo de escrita; para os outros visitantes, a seta continua indo à loja de leitura. Rodapé: "ler as próprias escritas (aula 11.2) · idade da cópia (aula 13.1, A1)".

**NARRAÇÃO:**
No degrau três, a pessoa que acabou de fazer uma pergunta na página pode recarregar e não ver a própria pergunta. A loja de leitura ainda não recebeu a mudança.
É o mesmo problema da réplica atrasada. E tem a mesma solução: **ler as próprias escritas**, da aula onze ponto dois.
Para quem acabou de escrever, a tela lê do modelo de escrita por alguns segundos, ou espera a leitura alcançar a posição da escrita. Os outros visitantes continuam lendo da loja de leitura.
E para saber quanto ela atrasa, meça a idade da cópia, como na aula treze ponto um.

### 9. Com a IA (≈ 1 min 25 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code (o assistente de exemplo do curso; vale qualquer um), com o selo "a IA executa, você julga". O pedido: "A página de produto junta dez tabelas e está lenta. O que é CQRS e como ele resolve isso? Proponha a solução." A resposta (exemplo plausível): "CQRS separa comandos, que mudam o estado, de consultas, que só leem. Solução: crie uma réplica de leitura e aponte as consultas para ela com uma segunda conexão; isso implementa CQRS." Cartão "confira": "comando × consulta ✓" · "réplica = CQRS ✗ → mesmo modelo, copiado; CQRS são modelos separados (§3, §7)".

**NARRAÇÃO:**
Agora, a aula inteira com um assistente de IA. No curso, o Claude Code serve de exemplo; vale qualquer um. A regra não muda: a IA executa, você julga.
Primeiro, o básico. Descreva a página da abertura e peça a definição de CQRS e uma solução.
A definição costuma vir certa: o comando muda o estado, a consulta só lê.
A proposta é onde você confere. Assistentes costumam chamar de CQRS uma réplica com duas conexões. É o mesmo modelo, copiado: a consulta de dez junções continua lá, só que em outra máquina. CQRS é um modelo de leitura diferente do de escrita. Pergunte de volta: "qual é o modelo de leitura?". Se a resposta for a mesma tabela, não é CQRS.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Proponha a tabela de leitura da página de produto, diga quando ela é atualizada e escreva o worker que a mantém lendo a tabela de eventos. Números: p95 da rota 900 ms, orçamento 300 ms; 2 milhões de visualizações e 20 mil mudanças por dia." A resposta traz "100 leituras por escrita → degrau dois ✓ (A1)". Três marcas se acendem: a tabela `pagina_produto` com `nome_vendedor` em cada linha: "troca de nome de um vendedor com 50 mil produtos? → 50 mil atualizações (A3)"; o worker com `WHERE id > :ultimo` que avança o cursor: "✗ sem esperar as transações abertas, pula eventos (§5, A4)"; nenhum ramo para "produto removido": "✗ o produto continua na página (§5)".

**NARRAÇÃO:**
Agora, aprofundando. Dê os números e peça a tabela de leitura, o momento em que ela é atualizada e o worker que a mantém.
A conta, a IA acerta: cem leituras por escrita, com a tela três vezes acima do orçamento. É o degrau dois.
Agora revise o desenho e o worker.
A tabela repete o nome do vendedor em cada linha. Pergunte quantas linhas uma troca de nome toca. Um vendedor com cinquenta mil produtos vira cinquenta mil atualizações, e isso não vai na transação do comando.
O worker: se ele lê "eventos com número maior que o último" e avança o cursor sem esperar as transações abertas, alguns eventos nunca chegam à leitura.
E as exclusões: sem a marca de exclusão, o produto removido continua na página.

### 10. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha, com as duas raias e a escada ao fundo.

**NARRAÇÃO:**
Resumindo: CQRS é separar o modelo de escrita do de leitura. Comece com modelos separados no mesmo banco e suba a escada só quando a carga medida pedir. Decisões sempre leem a escrita.
Na próxima aula: guardar o histórico como eventos, e quando isso paga.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A página do produto leva novecentos milissegundos, com doze junções, e o banco principal está folgado. Um colega propõe uma réplica de leitura. Você aceita? Que degrau resolve, e com que número você decide? (→ §2, §5, A1)
2. O worker que alimenta a busca lê "eventos com número maior que o último lido". De vez em quando, uma mudança de preço nunca aparece na busca, mesmo dias depois. Qual é a causa provável? (→ §5, A4)
3. A página mostra "resta 1 unidade". De onde o botão "comprar" deve ler o estoque? (→ §6)

<details><summary>Respostas</summary>

1. Não resolve: a réplica copia o mesmo modelo, e a consulta de doze junções continua lenta em outra máquina; ela só ajudaria se faltasse capacidade, e o banco está folgado. O degrau dois resolve: uma tabela (ou visão materializada) no formato da página. O número é o p95 da página contra o orçamento de tempo, mais a proporção de leituras por escrita (§2, §5; onde medir, A1).
2. O número do evento é dado na inserção, não no fim da transação. Uma transação mais lenta grava o evento 101 depois de o 102 já estar visível; o worker leu o 102, avançou o cursor e nunca mais volta ao 101. A correção é avançar o cursor só até onde não há transação aberta (ou reler uma janela de segurança), com o consumidor idempotente (§5; as duas técnicas em A4).
3. Do modelo de escrita (a fonte da verdade), dentro da transação da compra. A página pode ler uma cópia atrasada; a decisão, não (§6).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Escolha uma tela pesada de um app que você usa, ou do seu projeto do curso (por exemplo, a página de um produto ou o painel de pedidos de uma loja).

1. Liste os blocos da tela e de qual tabela cada um vem. Quantas junções a consulta faria?
2. Escreva o **comando** e a **consulta** dessa parte do sistema, separados: o que o comando valida e grava; o que a consulta devolve.
3. Desenhe o degrau dois: a tabela de leitura (colunas) e em que momento ela é atualizada (os dois jeitos, em SQL, estão em A2 da seção "Aprofundando"; o custo de repetir dado, em A3).
4. Escreva o número que te faria subir para o degrau três (leituras por segundo, tempo da consulta).
5. Peça à IA que você usa (no curso, o Claude Code serve de exemplo) para sugerir a tabela de leitura. Antes de aceitar, responda: ela é atualizada na mesma transação? O que acontece se a atualização falhar?

## Frase-resumo

> **CQRS é separar o modelo de escrita do de leitura. Comece no degrau mais baixo que resolve, suba só com a carga medida, e decida sempre lendo a escrita.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| CQRS | separar a responsabilidade de comando (escrita) da de consulta (leitura), com modelos diferentes |
| Comando | operação que muda o estado e protege as regras do negócio |
| Consulta | operação que só lê, no formato que a tela precisa |
| Modelo de leitura | a forma do dado preparada para ler rápido, muitas vezes desnormalizada |
| Desnormalizar | repetir dados de propósito para evitar junções na leitura |
| Visão materializada | consulta cujo resultado o banco guarda pronto e recalcula quando você pede |
| Loja de leitura | banco separado, alimentado a partir do de escrita, só para leituras |
| Consistência eventual | as cópias ficam iguais à fonte depois de um tempo, não na hora |
| Feed de mudanças | ler uma tabela de eventos, só de inserções, em ordem, para alimentar as cópias |
| Cursor (do consumidor) | a posição do último evento aplicado, guardada no banco junto com a atualização da leitura |
| Marca de exclusão (*tombstone*) | evento que avisa que algo foi apagado, para que a leitura também apague (aula 13.1) |
| Leituras por escrita | quantas vezes um dado é lido para cada vez que ele muda; quanto maior, mais compensa preparar a leitura na escrita (A1) |
| `REFRESH MATERIALIZED VIEW CONCURRENTLY` | recalcula a visão materializada sem bloquear quem lê; exige índice único na visão (A2) |
| Janela de segurança | reler sempre os eventos dos últimos segundos além do cursor, com consumidor idempotente, para não pular transação que terminou tarde (A4) |
