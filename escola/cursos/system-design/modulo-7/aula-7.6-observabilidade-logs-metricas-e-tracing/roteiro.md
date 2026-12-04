# Aula 7.6 — Observabilidade: logs, métricas e tracing

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~3,4 min de narração (≈ 600 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno prova que o sistema está bem e acha onde ele não está: métricas (os quatro sinais de ouro) para saber se está bem, logs estruturados para saber o que aconteceu, e tracing para achar onde um pedido demorou ou falhou, tudo ligado por um identificador que viaja com o pedido. |
| Pré-requisito | Aula 7.3 (SLO) · Aula 6.2 (percentis) · Aula 6.8 (fila e worker) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `8xFBQc1A4B8` [32:00–33:00] (a profundidade da fila mostra onde está o gargalo) · exemplo genérico nosso (logs de um servidor só, um relógio só, se alinham pelo horário; entre máquinas, não) · Renato Augusto, YouTube `4WCYIdJxTQw` [10:24] (a mensagem "Malfunction 54" e o operador apertando P) · Renato Augusto, YouTube `voeWcHeYzLI` [14:30–15:30] (a inconsistência invisível: o código parece certo e o dado diverge) · Google, *Site Reliability Engineering* (2016), cap. 6 (os quatro sinais de ouro; alertar por sintoma) · OpenTelemetry (documentação: sinais, contexto propagado) · W3C Trace Context (cabeçalho `traceparent`) · Leveson e Turner (1993) · S3 insight I2-68 · lacuna G19 |
| Precisão (⚠) | (1) "Com fila é só olhar o tópico" (EDA [32:30]): a profundidade da fila é ótimo sinal de saturação, mas rastrear um pedido de ponta a ponta fica **mais difícil** numa arquitetura de eventos, não mais fácil: o identificador precisa viajar dentro da mensagem. (2) Correlacionar por horário funciona dentro de um servidor (um relógio só); entre máquinas, os relógios divergem, e quem liga os registros é um identificador propagado, não o horário. |
| Aplicação de referência | logs e métricas do clone (real, clone) · Therac-25 (real) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | exemplo trocado por um genérico (decisão do dono), 2026-12-04: a correlação por horário usa os logs de um servidor só |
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

### 2. Métricas: está tudo bem? (≈ 1 min 10 s)

**TELA:** um painel com quatro gráficos de linha, um por vez: "latência (p99)", "tráfego (pedidos/s)", "erros (%)", "saturação (CPU, conexões, profundidade da fila)". No gráfico de saturação, a linha da **Fila** sobe sem parar enquanto as outras estão estáveis; o **worker** ganha um halo de alerta. Por fim, uma linha horizontal tracejada "SLO" no gráfico de erros e um sino que só toca quando a linha a cruza.

**NARRAÇÃO:**
A primeira ferramenta são as **métricas**: números medidos ao longo do tempo. São baratas de guardar e boas para alertas e painéis.
Se você só puder medir quatro coisas, meça estas, que ficaram conhecidas como os **quatro sinais de ouro**.
**Latência**: quanto demora, em percentis, porque a média esconde os lentos.
**Tráfego**: quantos pedidos por segundo.
**Erros**: que fração dá errado.
E **saturação**: quão perto do limite está o recurso mais apertado.
Num sistema com fila, um ótimo sinal de saturação é a **profundidade da fila**. Se ela só cresce, quem consome não está dando conta, e você sabe exatamente onde agir.
E o alerta dispara pelo **sintoma** que o usuário sente, ligado ao seu SLO, não por cada processador que passou de oitenta por cento. Alerta demais é alerta ignorado.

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

### 6. Da prática (≈ 40 s)

**TELA:** dois cilindros, **Banco de dados** e **Busca**, lado a lado, cada um com um contador: "pedidos: 10.482" e "pedidos indexados: 10.479 (valores de exemplo)". A diferença "3" acende na cor de alerta. Embaixo, o rótulo "meça o invariante".

**NARRAÇÃO:**
Quem já investigou produção sabe que os piores problemas são os invisíveis. O código parece certo, os testes passam, e o dado diverge aos poucos: um pedido que existe no banco e não chegou à busca, ou o contrário.
Para esses, nenhum log grita. A saída é medir o próprio invariante: uma métrica que compara as duas contagens e alerta quando elas se afastam.
O sistema precisa conferir as próprias promessas.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: métricas dizem se está bem, logs dizem o que aconteceu, traces dizem onde. E um identificador que viaja com o pedido liga os três.
Na próxima aula: como entregar versões novas sem parar o sistema.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Quais são os quatro sinais de ouro, e qual deles a profundidade de uma fila representa?
2. Por que juntar logs de servidores diferentes só pelo horário pode enganar?
3. Numa arquitetura com fila, o que precisa acontecer para o trace de um pedido não "quebrar" na fila?

<details><summary>Respostas</summary>

1. Latência, tráfego, erros e saturação. A profundidade da fila é um sinal de saturação: se ela só cresce, quem consome não está dando conta.
2. Porque os relógios de máquinas diferentes não concordam exatamente; a ordem pelo horário pode sair trocada. Quem liga os registros é um identificador propagado com o pedido.
3. O identificador de rastreio precisa ir dentro da mensagem, e o consumidor precisa continuar o trace com ele.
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
