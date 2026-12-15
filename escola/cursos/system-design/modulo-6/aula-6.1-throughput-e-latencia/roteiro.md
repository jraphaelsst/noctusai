# Aula 6.1 — Throughput e latência

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~5,2 min de narração (≈ 912 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno diferencia quanto o sistema aguenta (throughput, ou vazão) de quanto cada operação demora (latência), sabe que um não garante o outro e lê os dois sempre junto com a taxa de erro; usa a Lei de Little nos dois sentidos (pedidos em andamento e teto de vazão de um pool) e conta como erro a resposta que chegou depois de o cliente desistir. |
| Pré-requisito | Módulo 5 (perfil de carga, requisições por segundo) · Aula 1.7 (latência e física) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V21` [31:00–31:31] (cada consumidor da fila no próprio ritmo) · DDIA cap. 1 (throughput; tempo de resposta × latência) · S2 K5 · S3 insight I2-43 (vazão sem taxa de erro não é capacidade) · Lei de Little (J. D. C. Little, 1961) · uso inverso da Lei de Little (limite de concorrência ÷ latência = teto de vazão; dimensionamento de pool, HikariCP "About Pool Sizing") |
| Aplicação de referência | Pix (quantas transferências por segundo × quanto demora cada uma), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; correspondem a P2, P5 e P10 do banco `banco-de-perguntas.md` (16 perguntas com gabarito e ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 16 perguntas; "Para aprofundar" A1 (ler a saída de um teste de carga), A2 (unidades e quando Little não vale), A3 (custo do lote em latência); glossário +3; exercício aponta para A1; narração sem mudança (912 palavras) |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a peça **Cliente** (um celular genérico) mostra "Transferência enviada". Acima dela, dois mostradores entram lado a lado: "Quantas por segundo?" e "Quanto demora cada uma?". Nenhuma marca de banco é desenhada.

**NARRAÇÃO:**
Quando alguém diz que um sistema é rápido, pode estar falando de duas coisas diferentes.
Uma é quantas operações ele aguenta por segundo. A outra é quanto tempo cada operação demora.
Pense no Pix numa sexta-feira à noite. Quem opera o sistema quer saber quantas transferências passam por segundo. Você, com o celular na mão, quer saber quanto tempo a sua leva para chegar do outro lado.
São duas perguntas. E um sistema pode ir bem numa e mal na outra.

### 2. Os dois números (≈ 1 min 10 s)

**TELA:** uma estrada vista de cima, com uma faixa. Pontos de dado (os "caminhões") andam da esquerda para a direita. Rótulos: "quantos passam por minuto = **throughput (vazão)**" e "quanto cada um leva de ponta a ponta = **latência**". Depois, a estrada ganha mais duas faixas: passam três vezes mais pontos por minuto, e cada ponto continua com a mesma velocidade. O mostrador de vazão sobe; o de latência fica parado.

**NARRAÇÃO:**
O primeiro número é o **throughput**, que em português se chama **vazão**: quantas operações o sistema completa por unidade de tempo. Pedidos por segundo, mensagens por segundo, transferências por segundo.
O segundo é a **latência**: quanto tempo uma operação leva, do pedido até a resposta. Costuma ser medida em milissegundos.
Imagine uma estrada. A vazão é quantos caminhões passam por minuto. A latência é quanto tempo cada caminhão leva de uma ponta à outra.
Agora abra mais duas faixas. Passam três vezes mais caminhões por minuto: a vazão subiu. Mas cada caminhão continua na mesma velocidade: a latência não mudou.
**Mais capacidade não deixa uma operação mais rápida.** Para isso, é preciso encurtar o caminho de cada uma.
Um detalhe de vocabulário. No dia a dia, quase todo mundo chama de latência o tempo total que o usuário espera. Em rigor, esse tempo total é o **tempo de resposta**: ele soma a ida e volta pela rede, a espera numa fila e o trabalho de verdade. Neste módulo, quando o assunto for o usuário, o número que conta é esse tempo total.

### 3. Onde os dois se encontram (≈ 1 min 35 s)

**TELA:** um gráfico simples. Eixo horizontal: "carga (pedidos por segundo)". Eixo vertical: "latência". A linha é plana por um bom trecho e, perto de uma marca vertical "limite da máquina", sobe quase na vertical. Em paralelo, na frente da peça **Servidor (API)**, uma fila de pontos começa a se formar quando a linha começa a subir. Depois, a conta aparece escrita: "em andamento = vazão × latência" e "1.000/s × 0,2 s = 200" (valores de exemplo). Por fim, a conta ao contrário: a peça **Servidor (API)** com um grupo de 20 fios até o **Banco de dados** e o cartão "20 conexões ÷ 0,05 s = 400 consultas/s no máximo"; o 0,05 vira 0,5 e o resultado cai para "40/s" na cor de alerta (valores de exemplo).

**NARRAÇÃO:**
Vazão e latência são números diferentes, mas conversam.
Enquanto o sistema tem folga, mandar mais pedidos quase não muda a latência. Cada pedido chega, é atendido e sai.
Perto do limite, aparece uma fila. O pedido não fica mais lento para ser processado. Ele demora mais **esperando a vez**. A curva da latência, que era plana, dispara.
Existe uma conta simples que liga as duas coisas, chamada **Lei de Little**: o número de pedidos em andamento ao mesmo tempo é igual à vazão vezes a latência.
Com valores de exemplo: mil pedidos por segundo, cada um levando duzentos milissegundos. Dá duzentos pedidos em andamento ao mesmo tempo. Se a latência dobra, você precisa do dobro de conexões, de memória e de processos para manter a mesma vazão.
É por isso que lentidão vira queda: a demora enche a máquina de pedidos pendurados.
A conta também funciona ao contrário, e é aí que ela mais ajuda. Imagine que o app fala com o banco por um **grupo de conexões**, o *pool*, com vinte conexões, e que cada consulta leva cinquenta milissegundos. Esse grupo passa, no máximo, quatrocentas consultas por segundo, por mais processador que sobre. Se as consultas passam a levar meio segundo, o mesmo grupo passa só quarenta.
O limite de pedidos simultâneos dividido pela latência é o teto da vazão.
Um cuidado: a Lei de Little fala de médias, com o sistema estável, entrando tanto quanto sai. Ela não diz nada sobre os pedidos mais lentos. Disso cuida a próxima aula.

### 4. O terceiro número: a taxa de erro (≈ 45 s)

**TELA:** um cartão de painel: "1.000 pedidos/s" com um ✓. Embaixo entra uma segunda linha, "50% com erro" (valores de exemplo), e o ✓ vira um ✗ na cor de alerta. O cartão se corrige sozinho para "500 pedidos/s úteis".

**NARRAÇÃO:**
Falta um número, e é o que mais engana.
Um sistema que responde mil pedidos por segundo parece ótimo. Mas se metade dessas respostas é erro, ele entrega quinhentos.
E erro costuma ser **rápido**. Um servidor que recusa tudo na hora tem uma latência linda.
Por isso, vazão e latência sempre se leem ao lado da **taxa de erro**. Só contam as respostas certas.
E conte como erro também a resposta que chegou tarde demais. Se o celular desistiu depois de dez segundos, aquele pedido falhou para quem usa, mesmo que o servidor tenha respondido com sucesso logo depois.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma balança. Num prato: "juntar em lotes → mais vazão". No outro: "cada item espera o lote → mais latência". Embaixo, dois rótulos: "relatório: aceita" e "tela de pagamento: não aceita".

**NARRAÇÃO:**
Muitas vezes, um número se compra com o outro. Juntar operações em lotes aumenta a vazão: gravar cem linhas de uma vez custa menos que gravar uma linha cem vezes. Mas cada item espera o lote encher, e a latência dele sobe.
Um relatório aceita essa troca. A tela de pagamento, não. A pergunta é: qual dos dois números o seu usuário sente?

### 6. Da prática (≈ 40 s)

**TELA:** a peça **Servidor (API)** coloca mensagens numa peça **Fila**. Da fila saem três workers (a variante do Servidor com engrenagem), com os rótulos "estoque: 3/s", "notificação: 1/s" e "nota fiscal: 2/s" (valores de exemplo). Na frente do worker de 1/s, as mensagens se acumulam e ganham o halo de alerta.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: **uma cadeia aguenta o que aguenta o seu elo mais lento.**
Imagine um pedido que dispara três tarefas: baixar o estoque, avisar o cliente e emitir a nota fiscal. Se o aviso dá conta de uma tarefa por segundo, não adianta o resto dar conta de dez.
Quando essas tarefas passam por uma fila, cada uma trabalha no próprio ritmo, e as mensagens se acumulam exatamente na frente da mais lenta. É ali que se melhora, e não no sistema inteiro.
Esse acúmulo volta nas aulas de gargalo e de trabalho assíncrono.

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA" com dois pedidos: "faça a conta de Little com estes números: vazão de pico, latência, tamanho do pool, número de processos" e "escreva um teste de carga que suba aos poucos". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "o script conta erro como sucesso? ✗" e "começa direto na carga máxima? ✗".

**NARRAÇÃO:**
Com a IA, peça a conta de Little com os números do seu sistema: vazão de pico, latência, tamanho do grupo de conexões e número de processos. E pergunte qual desses limites estoura primeiro.
Peça também o script do teste de carga, e confira duas coisas antes de rodar.
Primeiro, se ele confere o código de cada resposta. É comum o script contar toda resposta como sucesso, e aí os erros rápidos inflam a vazão.
Segundo, se a carga sobe aos poucos. Um teste que começa no máximo não mostra onde a curva dobra.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: vazão é quanto o sistema aguenta, latência é quanto cada operação demora, e os dois só valem com a taxa de erro do lado.
Na próxima aula: por que a latência média mente, e como ler a latência do jeito certo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Você dobrou o número de servidores do app. A vazão máxima subiu. Por que a latência de cada pedido, com o sistema folgado, provavelmente não mudou? (→ §2)
2. O app tem um grupo de 20 conexões com o banco, e cada consulta leva 50 ms. Qual é a vazão máxima de consultas? Uma consulta nova, mal escrita, sobe a média para 100 ms. O que acontece com esse teto, mesmo com o processador sobrando? (→ §3, A2)
3. Por que um painel que mostra só a vazão e a latência pode esconder um sistema quebrado? (→ §4)

<details><summary>Respostas</summary>

1. Porque mais servidores aumentam quantos pedidos cabem ao mesmo tempo (as faixas da estrada), mas não encurtam o caminho de cada pedido. Com o sistema folgado, não havia fila para encurtar. (ver §2)
2. 400 consultas por segundo (20 ÷ 0,05 s), pela Lei de Little usada ao contrário. Com 100 ms, o teto cai pela metade, para 200 por segundo: o limite é o número de conexões dividido pela latência, e processador sobrando não muda isso. (ver §3 e A2)
3. Porque erro costuma ser rápido e conta como resposta: sem a taxa de erro, um sistema que recusa tudo parece veloz e com muita vazão. (ver §4)
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha uma ação do clone (ou de um app seu), por exemplo "abrir a lista de pedidos". Escreva os três números que você gostaria de ver para ela: vazão no pico, latência aceitável e taxa de erro aceitável. Use os números do Módulo 5 como base.
2. Com a sua IA: peça ao Claude Code, ou à IA que você usa, um teste de carga simples para essa rota, com uma ferramenta de teste de carga de código aberto à sua escolha, que suba a carga aos poucos. Antes de rodar, explique você mesmo o que o script faz. Rode contra o clone na sua máquina, nunca contra um sistema que não é seu.
3. Anote, degrau por degrau, a vazão, a latência (`med` e `max`) e a taxa de erro (como ler a saída: A1). Marque em que carga a latência começa a subir e se a taxa de erro sobe junto. Use a Lei de Little para estimar quantos pedidos estavam em andamento nesse ponto e compare com o tamanho do grupo de conexões do clone: foi ele o teto?

## Frase-resumo

> **Vazão é quanto o sistema aguenta; latência é quanto cada operação demora. Um não garante o outro, e os dois só valem com a taxa de erro do lado.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Throughput (vazão) | quantas operações o sistema completa por unidade de tempo |
| Latência | quanto tempo uma operação leva; no dia a dia, o tempo que o usuário espera |
| Tempo de resposta | o tempo total visto por quem pediu: rede, espera em fila e trabalho somados |
| Lei de Little | pedidos em andamento ao mesmo tempo = vazão × latência (médias, sistema estável); ao contrário, o limite de simultâneos ÷ latência dá o teto da vazão |
| Grupo de conexões (*pool*) | conexões com o banco abertas uma vez e reaproveitadas; o tamanho dele limita quantas consultas andam ao mesmo tempo |
| Taxa de erro | a fração das respostas que falharam (incluindo as que chegaram depois de o cliente desistir); sem ela, vazão e latência enganam |
| Processamento em lote (aqui) | juntar várias operações numa só para ganhar vazão, pagando com latência |
| Teste de carga | mandar carga de propósito, subindo aos poucos, e medir vazão, latência e erro em cada degrau (aula 5.4) |
| Usuário virtual (VU) | no gerador de carga, um "cliente de mentira" que repete pedidos em laço; mais usuários virtuais, mais carga |
| Sistema estável (aqui) | entra, em média, tanto quanto sai; a fila não cresce sem parar. É a condição para a Lei de Little valer |

## Para aprofundar (leitura, fora do vídeo)

**A1 · Como ler a saída de um teste de carga**

O exercício pede que você rode um teste de carga. A ferramenta (k6, Locust, JMeter, Gatling, todas de código aberto) imprime, no fim, um resumo. Os nomes mudam de uma para outra, mas os números que importam são sempre os mesmos quatro. No k6, por exemplo, o resumo traz linhas parecidas com estas (valores de exemplo; o formato exato muda de versão para versão):

```
http_reqs .........: 12000   199.8/s
http_req_duration .: avg=48ms  min=9ms  med=41ms  max=1.9s  p(90)=80ms  p(95)=112ms
http_req_failed ...: 2.10%
vus ...............: 50
```

- **Vazão** é a linha que conta os pedidos: `http_reqs` diz que foram 12 mil pedidos, a quase 200 por segundo.
- **Latência** é a linha de duração: `med` é o valor do meio, `max` o pior. As colunas `p(90)` e `p(95)` são percentis, o assunto da próxima aula; por enquanto, olhe `med` e `max`.
- **Taxa de erro** é a linha de falhas: `http_req_failed` diz que 2,1% dos pedidos falharam. No k6, por padrão, conta como falha a resposta com código de status 400 ou maior. Uma resposta `200` com a mensagem "erro" no corpo **não** conta: para pegá-la, o script precisa conferir o conteúdo da resposta (no k6, com `check`).
- **Carga** é o número de usuários virtuais (`vus`): quantos "clientes de mentira" estão pedindo ao mesmo tempo.

Para achar o ponto em que a curva dobra, rode a carga em **degraus** (por exemplo, 10, 20, 40, 80 usuários virtuais, alguns minutos cada) e anote os quatro números em cada degrau numa tabela. O ponto em que a vazão para de subir enquanto a latência sobe é o limite. E confira a taxa de erro no mesmo degrau: se ela sobe junto, a vazão "a mais" é de erros.

**A2 · A Lei de Little sem tropeço: unidades e quando ela não vale**

A conta é: **em andamento = vazão × latência**. Dois cuidados.

1. **Unidades iguais.** Se a vazão está por segundo, a latência tem de estar em segundos. Duzentos milissegundos são 0,2 segundo. O erro mais comum é multiplicar 1.000 por 200 e achar 200 mil pedidos em andamento, mil vezes mais do que o certo.
2. **Só vale com o sistema estável**, entrando em média tanto quanto sai. Se chegam 500 pedidos por segundo e o sistema só completa 400, a fila cresce 100 por segundo, sem parar: não existe um "número em andamento" fixo para calcular, e a latência sobe minuto a minuto. Nesse caso a conta não descreve o sistema; o que ela diz é que ele **não vai se estabilizar** até a carga cair ou a capacidade subir.

Ao contrário, a conta dá o teto: **vazão máxima = limite de simultâneos ÷ latência**. O "limite de simultâneos" pode ser o grupo de conexões com o banco, o número de processos do servidor ou o número de usuários virtuais do gerador de carga. Quem tiver o menor teto manda.

**Onde achar o tamanho do grupo de conexões.** Ele fica na configuração da biblioteca que fala com o banco, não no banco. Procure, no código ou nas variáveis de ambiente do app, por nomes como `pool_size`, `max_connections`, `maximumPoolSize` ou `pool`. Se ninguém configurou, vale o padrão da biblioteca: no SQLAlchemy (Python), 5 conexões fixas mais até 10 extras; no HikariCP (Java), 10. Peça à IA para apontar a linha exata no código do clone e confira você mesmo.

**A3 · Quanto custa um lote em latência**

Juntar em lotes troca vazão por latência, e a troca tem conta. Um lote fecha quando enche **ou** quando passa um tempo máximo, o que vier primeiro. Se o lote espera no máximo 50 ms, cada item espera **no máximo** 50 ms a mais, e em média menos que isso. Se o lote só fecha quando chegam 100 itens e chegam 20 itens por segundo, o primeiro item espera uns 5 segundos: aceitável para um relatório, inaceitável para a tela de pagamento. Por isso todo lote sério tem as duas condições, tamanho **e** tempo máximo.
