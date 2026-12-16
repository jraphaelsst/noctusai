# Aula 6.1 — Throughput e latência

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~10,5 min de narração (≈ 1.832 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação; por bloco: básico, Da prática e fechamento 818 · Aprofundando 682 · Com a IA 332 |
| Objetivo | Ao final, o aluno diferencia quanto o sistema aguenta (throughput, ou vazão) de quanto cada operação demora (latência), sabe que um não garante o outro e lê os dois sempre junto com a taxa de erro; usa a Lei de Little nos dois sentidos (pedidos em andamento e teto de vazão de um pool) e conta como erro a resposta que chegou depois de o cliente desistir. |
| Pré-requisito | Módulo 5 (perfil de carga, requisições por segundo) · Aula 1.7 (latência e física) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V21` [31:00–31:31] (cada consumidor da fila no próprio ritmo) · DDIA cap. 1 (throughput; tempo de resposta × latência) · S2 K5 · S3 insight I2-43 (vazão sem taxa de erro não é capacidade) · Lei de Little (J. D. C. Little, 1961) · uso inverso da Lei de Little (limite de concorrência ÷ latência = teto de vazão; dimensionamento de pool, HikariCP "About Pool Sizing") · **Checagem de fatos 2026-12-15:** k6: por padrão, resposta "esperada" = código 200 a 399; fora disso conta em `http_req_failed`: https://grafana.com/docs/k6/latest/javascript-api/k6-http/set-response-callback/ (lido 2026-12-15) |
| Aplicação de referência | Pix (quantas transferências por segundo × quanto demora cada uma), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; correspondem a P2, P5 e P10 do banco `banco-de-perguntas.md` (16 perguntas com gabarito e ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 16 perguntas; "Para aprofundar" A1 (ler a saída de um teste de carga), A2 (unidades e quando Little não vale), A3 (custo do lote em latência); glossário +3; exercício aponta para A1; narração sem mudança (912 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 7. Aprofundando (≈ 3 min 55 s)

**TELA:** o título "Aprofundando" entra, com três cartões numerados: "A1 · ler a saída de um teste de carga", "A2 · a Lei de Little sem tropeço", "A3 · quanto custa um lote".

**NARRAÇÃO:**
Até aqui, o básico. Agora, três coisas que você vai precisar quando for medir de verdade.
Como ler a saída de um teste de carga. Como usar a Lei de Little sem tropeçar. E quanto um lote custa em latência.

#### A1 — Como ler a saída de um teste de carga

**TELA:** um terminal com o resumo de um teste de carga no k6 (valores de exemplo; o formato exato muda de versão para versão):

```
http_reqs .........: 12000   199.8/s
http_req_duration .: avg=48ms  min=9ms  med=41ms  max=1.9s  p(90)=80ms  p(95)=112ms
http_req_failed ...: 2.10%
vus ...............: 50
```

Abaixo, os nomes de outras ferramentas de código aberto: "k6 · Locust · JMeter · Gatling". Cada linha do resumo se acende quando a narração fala dela, e ganha um rótulo ao lado: "vazão", "latência", "taxa de erro", "carga".

**NARRAÇÃO:**
O exercício desta aula pede um teste de carga. A ferramenta, seja k6, Locust, JMeter ou Gatling, todas de código aberto, imprime um resumo no fim. Os nomes mudam de uma para outra. Os números que importam são sempre os mesmos quatro.
Na tela, o resumo do k6.
A primeira linha conta os pedidos. Doze mil pedidos, a quase duzentos por segundo. Essa é a **vazão**.
A segunda é a duração. `med` é o valor do meio; `max` é o pior. Essa é a **latência**. As colunas com `p` são percentis, o assunto da próxima aula. Por enquanto, olhe o valor do meio e o pior.
A terceira é a **taxa de erro**: dois vírgula um por cento dos pedidos falharam. No k6, por padrão, conta como falha a resposta com código de status quatrocentos ou maior. Uma resposta duzentos, de sucesso, com a palavra "erro" escrita no corpo, **não** conta. Para pegar essa, o script precisa conferir o conteúdo da resposta. No k6, isso se faz com um `check`.
A última é a **carga**: o número de **usuários virtuais**, os "clientes de mentira" pedindo ao mesmo tempo.

**TELA:** uma tabela se preenche linha a linha. Colunas: "usuários virtuais", "vazão", "latência (med / max)", "taxa de erro". Linhas: 10, 20, 40, 80 (valores de exemplo). Nas três primeiras, a vazão dobra a cada degrau e a latência fica parecida. Na linha de 80, a vazão quase não sobe, a latência salta e a taxa de erro sobe junto; a linha ganha a marca "limite" na cor de alerta.

**NARRAÇÃO:**
Para achar o ponto em que a curva dobra, rode a carga em **degraus**. Por exemplo: dez, vinte, quarenta e oitenta usuários virtuais, alguns minutos cada. Anote os quatro números de cada degrau numa tabela.
O ponto em que a vazão para de subir enquanto a latência sobe é o limite.
E olhe a taxa de erro no mesmo degrau. Se ela sobe junto, a vazão "a mais" é de erros.

#### A2 — A Lei de Little sem tropeço

**TELA:** a conta "em andamento = vazão × latência". Embaixo, dois cálculos lado a lado. À esquerda, riscado na cor de alerta: "1.000 × 200 = 200.000". À direita, com ✓: "1.000/s × 0,2 s = 200". Entre os dois, o rótulo "200 ms = 0,2 s".

**NARRAÇÃO:**
A conta é: pedidos em andamento igual a vazão vezes latência. Dois cuidados.
O primeiro é a **unidade**. Se a vazão está por segundo, a latência tem de estar em segundos. Duzentos milissegundos são zero vírgula dois segundo.
O erro mais comum é multiplicar mil por duzentos e achar duzentos mil pedidos em andamento. Mil vezes mais do que o certo.

**TELA:** uma peça **Fila** na frente do **Servidor (API)**. Entram "500/s"; saem "400/s" (valores de exemplo). A fila cresce sem parar, e um contador ao lado sobe "+100 por segundo". O cartão "em andamento = ?" fica com um ponto de interrogação.

**NARRAÇÃO:**
O segundo cuidado: a conta só vale com o **sistema estável**, entrando em média tanto quanto sai.
Se chegam quinhentos pedidos por segundo e o sistema só completa quatrocentos, a fila cresce cem por segundo, sem parar. Não existe um número fixo de pedidos em andamento para calcular, e a latência sobe minuto a minuto.
Nesse caso, a conta não descreve o sistema. O que ela diz é que ele **não vai se estabilizar** até a carga cair ou a capacidade subir.

**TELA:** a conta ao contrário: "vazão máxima = limite de simultâneos ÷ latência". Três cartões com tetos (valores de exemplo): "grupo de conexões: 20 ÷ 0,05 s = 400/s", "processos do servidor: 8 ÷ 0,05 s = 160/s", "usuários virtuais do teste: 50 ÷ 0,05 s = 1.000/s". O cartão de 160/s se acende: "o menor teto manda".

**NARRAÇÃO:**
Ao contrário, a conta dá o teto: a vazão máxima é o limite de pedidos simultâneos dividido pela latência.
Esse limite pode ser o grupo de conexões com o banco, o número de processos do servidor, ou até o número de usuários virtuais do gerador de carga.
Faça a conta para cada um. **Quem tiver o menor teto manda.**

**TELA:** um trecho de configuração com nomes destacados: `pool_size`, `max_connections`, `maximumPoolSize`, `pool`. Ao lado, um cartão "se ninguém configurou, vale o padrão": "SQLAlchemy (Python): 5 fixas + até 10 extras" e "HikariCP (Java): 10".

**NARRAÇÃO:**
E onde se acha o tamanho do grupo de conexões? Na configuração da biblioteca que fala com o banco, e não no banco.
Procure, no código ou nas variáveis de ambiente do app, nomes como os da tela: `pool_size`, `max_connections`, `maximumPoolSize`, ou simplesmente `pool`.
Se ninguém configurou, vale o padrão da biblioteca. No SQLAlchemy, do Python, são cinco conexões fixas mais até dez extras. No HikariCP, do Java, dez.
Peça à IA para apontar a linha exata no código do clone, e confira você mesmo.

#### A3 — Quanto custa um lote em latência

**TELA:** uma caixa "lote" que vai enchendo de pontos. Dois gatilhos acima dela: "fecha com 100 itens" e "fecha com 50 ms", com "o que vier primeiro" entre os dois. Depois, só o gatilho de tamanho, com "20 itens/s" chegando (valores de exemplo): um relógio sobre o primeiro item marca "≈ 5 s". Ao lado, os rótulos "relatório: aceita" e "tela de pagamento: não aceita".

**NARRAÇÃO:**
Juntar em lotes troca vazão por latência. E essa troca tem conta.
Um lote fecha quando enche **ou** quando passa um tempo máximo, o que vier primeiro.
Se o lote espera no máximo cinquenta milissegundos, cada item espera, no máximo, cinquenta milissegundos a mais. Em média, menos que isso.
Agora imagine um lote que só fecha quando chegam cem itens, e chegam vinte itens por segundo. O primeiro item espera uns cinco segundos. Aceitável para um relatório. Inaceitável para a tela de pagamento.
Por isso, todo lote sério tem as duas condições: tamanho **e** tempo máximo.

### 8. Com a IA (≈ 1 min 55 s)

**TELA:** o título "Com a IA" entra com dois cartões: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". No canto, um lembrete fixo: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula de novo, desta vez feita com um assistente de IA. Aqui, o Claude Code; serve o que você usa.
A IA executa. Quem julga o que ela devolve é você, com o que acabou de aprender.

#### IA1 — o básico com a IA

**TELA:** o terminal do Claude Code. O pedido aparece digitado:

```
> Explique a diferença entre vazão e latência num app de transferências.
> O que acontece com cada uma se eu dobrar o número de servidores?
```

A resposta entra (exemplo plausível, resumido):

```
Vazão: quantas transferências o sistema completa por segundo.
Latência: quanto tempo cada transferência leva, do pedido à resposta.
Dobrando os servidores, a vazão máxima dobra e a latência cai pela metade.
```

Ao lado, o cartão "confira" marca linha a linha: as duas definições com ✓; na terceira, "a vazão máxima dobra" com ✓ ("aproximado") e "a latência cai pela metade" com ✗ na cor de alerta e o rótulo "§2: mais faixas, mesma velocidade". Por fim, um item que falta acende: "e a taxa de erro? (§4)".

**NARRAÇÃO:**
Comece pelo básico. Peça a diferença entre vazão e latência, e o que muda em cada uma se você dobrar os servidores.
As duas definições batem com a aula: quantas por segundo, e quanto demora cada uma.
A última frase é onde se pega o erro. Mais servidores sobem o teto da vazão, como abrir faixas na estrada. Mas, com o sistema folgado, cada pedido faz o mesmo caminho, e a latência não cai pela metade. Ela só melhora se havia fila, e o que some, aí, é a espera.
E falta um número. A resposta não fala da taxa de erro. Pergunte de volta: e se metade dessas respostas for erro?

#### IA2 — aprofundando com a IA

**TELA:** um segundo pedido no terminal:

```
> Vazão de pico: 120 pedidos/s. Latência média: 50 ms.
> Pool de 20 conexões com o banco. 8 processos no servidor.
> Faça a conta de Little e diga qual limite estoura primeiro.
```

A resposta entra (exemplo plausível):

```
Em andamento: 120 × 50 = 6.000 pedidos simultâneos.
Teto do pool: 20 ÷ 0,05 s = 400 consultas/s.
Teto dos processos: 8 ÷ 0,05 s = 160 pedidos/s.
O pool de conexões é o gargalo.
```

O cartão "confira" marca: primeira linha ✗ na cor de alerta, "50 ms = 0,05 s → 120 × 0,05 = 6 (A2)"; segunda e terceira ✓; última ✗, "o menor teto manda: processos, 160/s (A2)". Embaixo, a conta do aluno: "120 de 160 = 75% do teto".

**NARRAÇÃO:**
Agora, o Aprofundando. Dê à IA os números do sistema e peça a conta de Little, com o limite que estoura primeiro.
A primeira linha tropeça na unidade. Ela multiplicou por cinquenta milissegundos como se fossem cinquenta. Em segundos, dá seis pedidos em andamento, não seis mil.
Os dois tetos estão certos. Mas a conclusão não segue deles: quem tem o menor teto manda, e o menor é o dos processos, cento e sessenta por segundo. O pico de cento e vinte já usa três quartos dele.

**TELA:** um terceiro pedido: "> Escreva um teste de carga no k6 para GET /pedidos do clone." A resposta (trecho):

```
export const options = { vus: 200, duration: '5m' };
export default function () {
  http.get('http://localhost:8000/pedidos');
}
```

O cartão "confira" acende dois itens, um de cada vez: "começa direto na carga máxima? ✗ → degraus (A1)" e "confere o conteúdo da resposta? ✗ → `check` (A1)".

**NARRAÇÃO:**
Por fim, peça o script do teste de carga, e leia antes de rodar.
Ele começa com duzentos usuários virtuais de uma vez. Um teste que começa no máximo não mostra onde a curva dobra. Peça a carga em degraus.
E ele não confere nada na resposta. É comum o script da IA contar toda resposta como sucesso; no k6, a resposta duzentos com erro no corpo passa. Os erros rápidos inflam a vazão. Peça um `check` no conteúdo.
A IA fez em segundos o que levaria minutos. Os erros, quem pegou foi você.

### 9. Fechamento (≈ 15 s)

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
