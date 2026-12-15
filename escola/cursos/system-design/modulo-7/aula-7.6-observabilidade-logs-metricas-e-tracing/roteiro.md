# Aula 7.6 — Observabilidade: logs, métricas e tracing

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~4,6 min de narração (≈ 800 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno prova que o sistema está bem e acha onde ele não está: métricas (os quatro sinais de ouro) para saber se está bem, logs estruturados para saber o que aconteceu, e tracing para achar onde um pedido demorou ou falhou, tudo ligado por um identificador que viaja com o pedido. |
| Pré-requisito | Aula 7.3 (SLO) · Aula 6.2 (percentis) · Aula 6.8 (fila e worker) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V21` [32:00–33:00] (a profundidade da fila mostra onde está o gargalo) · exemplo genérico nosso (logs de um servidor só, um relógio só, se alinham pelo horário; entre máquinas, não) · E1, vídeo `E1:V22` [10:24] (a mensagem "Malfunction 54" e o operador apertando P) · E1, vídeo `E1:V07` [14:30–15:30] (a inconsistência invisível: o código parece certo e o dado diverge) · Google, *Site Reliability Engineering* (2016), cap. 6 (os quatro sinais de ouro; alertar por sintoma) · OpenTelemetry (documentação: sinais, contexto propagado) · W3C Trace Context (cabeçalho `traceparent`) · Leveson e Turner (1993) · S3 insight I2-68 · lacuna G19 · Google SRE cap. 6 (latência de sucesso × de erro; alerta acionável) · documentação do Prometheus, "Metric and label naming" e boas práticas de cardinalidade · AWS Builders' Library (idade da mensagem mais velha como sinal de fila) · caixa de ferramentas (privada) item 21 |
| Precisão (⚠) | (1) "Com fila é só olhar o tópico" (EDA [32:30]): a profundidade da fila é ótimo sinal de saturação, mas rastrear um pedido de ponta a ponta fica **mais difícil** numa arquitetura de eventos, não mais fácil: o identificador precisa viajar dentro da mensagem. (2) Correlacionar por horário funciona dentro de um servidor (um relógio só); entre máquinas, os relógios divergem, e quem liga os registros é um identificador propagado, não o horário. |
| Aplicação de referência | logs e métricas do clone (real, clone) · Therac-25 (real) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (15 perguntas, com gabarito) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | exemplo trocado por um genérico (decisão do dono), 2026-12-04: a correlação por horário usa os logs de um servidor só · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 15 perguntas em `banco-de-perguntas.md`; "Para aprofundar" A1–A6 (ler um trace e o caminho crítico, `traceparent` e o id dentro da mensagem, conta de cardinalidade, conta da fila, amostragem, filtrar log estruturado); ponteiros no teste; narração sem mudança |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um balão de mensagem chega: "o checkout está lento". O quadro do clone aparece com todas as peças cinza, sem nenhum número. Cada peça ganha um ponto de interrogação.

**NARRAÇÃO:**
Chega uma mensagem: o checkout está lento. Onde?
No banco, no pagamento, na fila, na rede? Se o sistema não conta o que está fazendo, você está chutando.
**Observabilidade** é a capacidade de responder essa pergunta olhando o que o sistema emite, sem precisar subir código novo para descobrir.

### 2. Métricas: está tudo bem? (≈ 1 min 35 s)

**TELA:** um painel com quatro gráficos de linha, um por vez: "latência (p99)", "tráfego (pedidos/s)", "erros (%)", "saturação (CPU, conexões, profundidade da fila)". No gráfico de saturação, a linha da **Fila** sobe sem parar enquanto as outras estão estáveis; o **worker** ganha um halo de alerta. Por fim, uma linha horizontal tracejada "SLO" no gráfico de erros e um sino que só toca quando a linha a cruza. Depois, dois detalhes: (a) o gráfico de latência se divide em "pedidos bons" e "erros"; a linha dos erros fica rente ao zero, com a etiqueta "erro rápido puxa a média para baixo"; (b) uma métrica com a etiqueta "id do pedido" se multiplica em milhares de linhas finas até encher o gráfico, com o rótulo "uma série por valor", e o "id do pedido" desce para um cartão de log.

**NARRAÇÃO:**
A primeira ferramenta são as **métricas**: números medidos ao longo do tempo. São baratas de guardar e boas para alertas e painéis.
Se você só puder medir quatro coisas, meça estas, que ficaram conhecidas como os **quatro sinais de ouro**.
**Latência**: quanto demora, em percentis, porque a média esconde os lentos.
**Tráfego**: quantos pedidos por segundo.
**Erros**: que fração dá errado.
E **saturação**: quão perto do limite está o recurso mais apertado.
Num sistema com fila, um ótimo sinal de saturação é a **profundidade da fila**. Se ela só cresce, quem consome não está dando conta, e você sabe exatamente onde agir. Melhor ainda é a **idade da mensagem mais velha**: mil mensagens podem ser dez segundos de trabalho, ou uma hora.
E o alerta dispara pelo **sintoma** que o usuário sente, ligado ao seu SLO, não por cada processador que passou de oitenta por cento. Alerta demais é alerta ignorado.
Dois cuidados que enganam muita gente. Meça a latência dos pedidos bons separada da dos erros: um erro que volta em dois milissegundos deixa o gráfico de latência lindo justamente no pior dia. E não use um identificador, como o id do pedido ou do usuário, como etiqueta de métrica. Cada valor diferente vira uma série nova, e cem mil pedidos viram cem mil séries. Identificador mora no log e no trace.

### 3. Logs: o que aconteceu? (≈ 1 min)

**TELA:** à esquerda, uma linha de texto solta: "erro ao processar". À direita, a mesma ocorrência como registro estruturado, com campos: "horário · nível: erro · id do pedido · id do rastreio · etapa: pagamento · causa: cartão recusado · ação: pedir outro cartão". Depois, um painel antigo com "MALFUNCTION 54" e um dedo apertando "P"; ao lado, a versão boa: "dose não entregue: parâmetros inconsistentes. Não prossiga. Chame o físico responsável."

**NARRAÇÃO:**
A métrica diz que algo está errado. O **log** diz o que aconteceu: um registro de cada evento importante.
Prefira **logs estruturados**: em vez de uma frase solta, campos com nome. Horário, nível, identificador do pedido, etapa, causa. Assim dá para filtrar e contar, em vez de ler linha por linha.
E a mensagem precisa ter causa e ação. No Therac vinte e cinco, a máquina mostrava "Malfunction cinquenta e quatro", um código que não estava em nenhum manual. Como os erros eram frequentes e sem explicação, os operadores aprenderam a apertar a tecla de prosseguir. Mensagem que ninguém entende treina as pessoas a ignorar.
Um cuidado: senha, token e dado pessoal não vão para o log.

### 4. Tracing: onde demorou? (≈ 1 min 20 s)

**TELA:** uma linha do tempo horizontal com etiquetas de horário, que é o trace de um pedido. Barras empilhadas: "API 0–900 ms", dentro dela "banco 20–60 ms", "pagamento 70–820 ms" (a mais longa, com halo de alerta), "fila 830–850 ms" (valores de exemplo). Um cartão "id do rastreio: 7f3a…" passa de peça em peça, inclusive dentro da mensagem que entra na **Fila**. Depois, dois relógios de máquinas diferentes, marcando horários ligeiramente diferentes, com o rótulo "relógios não concordam".

**NARRAÇÃO:**
A terceira ferramenta responde onde o tempo foi gasto. É o **tracing**, ou rastreamento.
Quando um pedido entra, ele ganha um **identificador de rastreio**. Cada etapa que ele atravessa, o banco, o pagamento, a fila, registra um trecho com início e fim, carregando esse mesmo identificador. Juntos, os trechos viram uma linha do tempo. Aqui, o pagamento levou setecentos e cinquenta dos novecentos milissegundos. Achou.
Você pode pensar: e se eu só juntar os logs pelo horário? Dentro de um único servidor, isso funciona. Os logs de uma máquina só usam o mesmo relógio, então a ordem pelo horário bate.
Entre máquinas diferentes, não. Os relógios de servidores diferentes não concordam, e a ordem pelo horário engana. Quem liga os registros é o identificador que viaja com o pedido. Existe um padrão aberto para isso, o **OpenTelemetry**.
E numa arquitetura de eventos, rastrear fica mais difícil, não mais fácil: o identificador precisa ir dentro de cada mensagem, ou a linha do tempo se quebra na fila.

### 5. O que você abre mão (≈ 20 s)

**TELA:** uma balança. Num prato, "achar o problema em minutos"; no outro, "armazenamento · amostragem · ruído de alertas · cuidado com dado pessoal".

**NARRAÇÃO:**
O preço: guardar logs e traces custa caro em volume, então muita gente guarda só uma amostra dos traces. E cada alerta mal escolhido é ruído que cansa o time.

### 6. Da prática (≈ 55 s)

**TELA:** dois cilindros, **Banco de dados** e **Busca**, lado a lado, cada um com um contador: "pedidos: 10.482" e "pedidos indexados: 10.479 (valores de exemplo)". A diferença "3" acende na cor de alerta. Embaixo, o rótulo "meça o invariante". Depois, um sino de alerta com um cartão preso: "o que fazer: 1. … 2. … 3. …"; um segundo sino, sem cartão, fica cinza com a etiqueta "apague ou escreva o cartão".

**NARRAÇÃO:**
Quem já investigou produção sabe que os piores problemas são os invisíveis. O código parece certo, os testes passam, e o dado diverge aos poucos: um pedido que existe no banco e não chegou à busca, ou o contrário.
Para esses, nenhum log grita. A saída é medir o próprio invariante: uma métrica que compara as duas contagens e alerta quando elas se afastam.
O sistema precisa conferir as próprias promessas.
E uma regra de plantão que vale adotar: todo alerta que acorda alguém vem com o que fazer, nem que sejam três passos. Se ninguém sabe o que fazer quando ele toca, ou ele está medindo a coisa errada, ou falta escrever o procedimento.

### 7. Com a IA (≈ 30 s)

**TELA:** uma conversa genérica com uma IA. O pedido: "adicione logs e métricas na rota criar pedido". A resposta mostra um log com o pedido inteiro, e três etiquetas acendem na cor de alerta: "CPF e token no log", "id do pedido como etiqueta de métrica", "texto solto, sem campos". Ao lado, um carimbo "você julga".
**NARRAÇÃO:**
A IA instrumenta uma rota inteira em minutos. Peça os quatro sinais, o log estruturado e a propagação do identificador de rastreio. E confira três erros comuns. O log que grava o pedido inteiro, levando junto documento, token ou endereço do cliente. O identificador usado como etiqueta de métrica. E a frase solta no lugar dos campos com nome, que ninguém consegue filtrar depois.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: métricas dizem se está bem, logs dizem o que aconteceu, traces dizem onde. E um identificador que viaja com o pedido liga os três.
Na próxima aula: como entregar versões novas sem parar o sistema.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Depois de um deploy, o p99 de latência do checkout cai de 800 ms para 40 ms, e o painel parece ótimo. Na mesma hora, a taxa de erros sobe de 0,1% para 30%. O que provavelmente aconteceu, e como o painel deveria medir a latência para não enganar? *(→ §2)*
2. Um colega quer achar os pedidos lentos e adiciona o id do pedido como etiqueta da métrica de latência. Em uma semana, o sistema de métricas fica lento e caro. Por quê, e onde esse id deveria estar? *(→ §2, A3)*
3. O checkout publica uma mensagem na fila e um worker cobra o pagamento. O trace do pedido termina na publicação, e você não acha o tempo do worker. O que faltou? Para os pedidos lentos de hoje, você juntaria os logs do servidor e do worker pelo horário? Por quê? *(→ §4, A2)*

<details><summary>Respostas</summary>

1. Os pedidos passaram a falhar rápido, e erros rápidos puxaram a latência para baixo. O painel deve medir a latência dos pedidos bons separada da dos erros, e olhar os quatro sinais juntos (latência e erros na mesma tela), com o alerta ligado ao SLO. (§2)
2. Cada valor diferente de uma etiqueta cria uma série nova: milhares de pedidos viram milhares de séries, e o custo explode (alta cardinalidade). O id do pedido mora no log estruturado e no trace; a métrica fica com etiquetas de poucos valores (rota, status, região). (§2, A3)
3. Faltou levar o identificador de rastreio dentro da mensagem e o worker continuar o trace com ele. Juntar pelo horário não serve: são máquinas diferentes, com relógios que não concordam, e a ordem pode sair trocada; quem liga os registros é o identificador propagado. (§4, A2)
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha uma rota do clone (ou de um app seu), por exemplo "criar pedido". Escreva as quatro métricas de ouro dela: o nome de cada uma e de onde o número viria.
2. Reescreva um log real do seu código como registro estruturado: quais campos? Tem causa e ação? Tem algum dado que não deveria estar ali?
3. Desenhe o trace dessa rota como uma linha do tempo: quais etapas, e qual você acha que é a mais lenta. Depois meça e compare.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para adicionar um identificador de rastreio que nasce na entrada do pedido e aparece em todos os logs da rota (e dentro das mensagens de fila, se houver). Confira você mesmo, com um pedido de teste, se o mesmo identificador aparece do começo ao fim.

## Frase-resumo

> **Métricas dizem se está bem, logs dizem o que aconteceu, traces dizem onde. Um identificador que viaja com o pedido liga os três.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Observabilidade | conseguir entender o que o sistema está fazendo a partir do que ele emite |
| Métrica | número medido ao longo do tempo (latência, erros, pedidos por segundo) |
| Quatro sinais de ouro | latência, tráfego, erros e saturação |
| Saturação | quão perto do limite está o recurso mais apertado |
| Profundidade da fila | quantas mensagens esperam na fila; se só cresce, o consumo não dá conta |
| Log estruturado | registro de um evento com campos nomeados, que dá para filtrar e contar |
| Tracing (rastreamento) | a linha do tempo de um pedido através de todas as etapas que ele atravessa |
| Identificador de rastreio | o número que acompanha um pedido por todas as etapas e liga os registros |
| OpenTelemetry | padrão aberto para emitir métricas, logs e traces |
| Invariante | uma regra que precisa ser sempre verdade (ex.: todo pedido do banco está na busca) |
| Idade da mensagem mais velha | há quanto tempo espera a mensagem mais antiga da fila; mostra o atraso, não só a quantidade |
| Cardinalidade (de uma métrica) | quantos valores diferentes uma etiqueta assume; cada valor vira uma série a guardar |
| Trecho (*span*) | a parte de um trace que mede uma etapa, com início, fim e o trecho "pai" que a chamou |
| Caminho crítico | a sequência de trechos que de fato determina a duração total do pedido |
| `traceparent` | cabeçalho HTTP padrão (W3C Trace Context) que leva o identificador de rastreio de um serviço ao outro |
| Amostragem | guardar só uma parte dos traces, para caber no orçamento |

## Para aprofundar (leitura, fora do vídeo)

**A1 · Como ler um trace.** A tela de um trace (em ferramentas como Jaeger, Grafana Tempo ou a de um fornecedor) é a linha do tempo da §4: uma barra por **trecho** (*span*, em inglês), com início, fim e duração. Os trechos formam uma árvore: o trecho da API é o **pai**; os trechos do banco e do pagamento, chamados por ela, são **filhos** e aparecem recuados embaixo dela. Leia assim: (1) olhe a duração total, no trecho raiz; (2) procure a barra mais longa **entre os filhos**; (3) veja se os filhos estão em sequência ou em paralelo. Em sequência, os tempos se somam. Em paralelo, só o mais longo conta: se a API chama o estoque (200 ms) e o frete (500 ms) ao mesmo tempo, o pedido espera ~500 ms, e acelerar o estoque não muda nada. A sequência de trechos que de fato determina o total é o **caminho crítico**: é nele que vale otimizar. Um espaço vazio entre dois filhos, sem trecho nenhum, é tempo gasto no próprio código da API (ou numa etapa que ninguém instrumentou).

**A2 · Como o identificador viaja.** Entre serviços que conversam por HTTP, o padrão aberto é o cabeçalho **`traceparent`** (W3C Trace Context), que o OpenTelemetry usa por padrão. Ele tem quatro partes separadas por hífen: versão, **id do rastreio** (32 dígitos hexadecimais, o mesmo do começo ao fim), **id do trecho pai** (16 dígitos, muda a cada salto) e opções (por exemplo, se este trace está sendo guardado). Exemplo de forma: `00-<32 dígitos>-<16 dígitos>-01`. Quem recebe o pedido lê o cabeçalho e cria os próprios trechos como filhos daquele pai. Numa fila, não existe cabeçalho HTTP: quem publica põe o mesmo valor nos **atributos** (metadados) da mensagem, e o worker lê de lá ao consumir. Se ninguém faz isso, o trace termina na publicação e o worker começa um trace novo, sem ligação: é o caso da pergunta 3 do teste. E o mesmo id do rastreio vai como campo em todo log estruturado, para que do trace se chegue aos logs, e vice-versa.

**A3 · A conta da cardinalidade.** Uma métrica guarda uma **série** (uma linha no gráfico) para cada combinação diferente de valores das etiquetas. O número de séries é o **produto** dos valores possíveis. Exemplo: latência com as etiquetas rota (20 valores), status (5) e região (3) → 20 × 5 × 3 = 300 séries. Tranquilo. Acrescente "id do usuário" com 200 mil usuários → 300 × 200.000 = 60 milhões de séries, e o sistema de métricas fica lento e caro. Regra prática: etiqueta de métrica tem poucos valores, conhecidos de antemão. Tudo o que é único por pedido ou por pessoa vai para o log e para o trace.

**A4 · A conta da fila.** A profundidade diz quantas mensagens esperam; a idade da mais velha diz há quanto tempo. As duas se ligam pelo ritmo de consumo. Se 3.000 mensagens esperam e os workers consomem 100 por segundo, sem nada novo chegando, a última sai em ~30 s. Se chegam 80 por segundo enquanto saem 100, a fila encolhe só 20 por segundo: 3.000 ÷ 20 = 150 s. Se chegam 120 e saem 100, a fila **nunca** esvazia: cresce 20 por segundo, e a idade da mais velha sobe sem parar. Por isso o alerta bom de fila é pela idade (o atraso que o usuário sente), com a profundidade e as taxas de chegada e saída ao lado para explicar o porquê.

**A5 · Amostragem: qual trace guardar.** Guardar todo trace custa caro, então se guarda uma amostra. Há dois jeitos. **Na entrada** (*head sampling*): decide-se no começo do pedido, por sorteio, por exemplo 1%. É simples e barato, mas o sorteio não sabe se o pedido vai dar erro: um erro raro (1 em 10 mil) quase nunca cai na amostra. **No fim** (*tail sampling*): espera-se o pedido terminar e guarda-se todo trace com erro ou acima de um limite de latência, mais um sorteio pequeno dos normais. Guarda exatamente os traces que você vai querer abrir, ao custo de segurar os trechos na memória até o pedido acabar. O OpenTelemetry oferece os dois.

**A6 · Filtrar um log estruturado.** Um log estruturado costuma ser uma linha JSON por evento: `{"horario": "…", "nivel": "erro", "id_rastreio": "7f3a…", "etapa": "pagamento", "causa": "cartao_recusado"}`. Como os campos têm nome, dá para perguntar em vez de ler. No terminal, com a ferramenta `jq`: `jq 'select(.id_rastreio == "7f3a…")' app.log` mostra só os eventos daquele pedido; `jq -r 'select(.nivel == "erro") | .causa' app.log | sort | uniq -c` conta os erros por causa. Ferramentas de log (Loki, Elasticsearch, CloudWatch e outras) fazem o mesmo filtro por campo. Os **níveis** ajudam a separar: `erro` (algo falhou e alguém pode precisar agir), `aviso` (estranho, mas seguiu), `info` (marcos normais) e `debug` (detalhe, em geral desligado em produção).
