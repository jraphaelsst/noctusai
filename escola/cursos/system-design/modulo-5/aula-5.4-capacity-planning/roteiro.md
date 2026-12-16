# Aula 5.4 — Capacity planning: quantas máquinas o pico pede

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~10,1 min de narração (≈ 1761 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação |
| Objetivo | Ao final, o aluno calcula requisições por segundo, concorrência, utilização, saturação e quantas instâncias o pico pede, contando a amplificação das chamadas internas. |
| Pré-requisito | Aulas 5.1 a 5.3 |
| Fontes (internas, não narradas) | S3 L05, trilha B §3 #1 (capacity planning primeiro; utilização 1 GB de 2 GB = 50%; 6.000 por minuto = 100 por segundo; cenário Black Friday de 100 mil requisições simultâneas; insights I2-41 a I2-44: taxa de erro, utilização e saturação) · lei de Little (L = λ·W), conhecimento de livro-texto · modelo de fila M/M/1 (tempo de resposta ≈ tempo de serviço ÷ (1 − utilização)), usado só como intuição · E1, vídeo `E1:V21` [11:31–12:30] (um pedido vira cinco chamadas: 100 mil viram meio milhão) · E1, vídeo `E1:V17` [47:00–47:31] (sala de espera que admite em lotes; a taxa de admissão é conta nossa) · caixa de ferramentas do estudo do especialista, item 15 (amplificação por fan-out síncrono) · *Release It!* (Nygard, 2.ª ed., 2018: retentativas que multiplicam carga) · **Checagem de fatos 2026-12-15:** documentação do k6: opção `--summary-trend-stats`, padrão `avg,min,med,max,p(90),p(95)`, e `stages`: https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/ (lido 2026-12-15); métricas `http_reqs`, `http_req_duration`, `http_req_failed`: https://grafana.com/docs/k6/latest/using-k6/metrics/reference/ (lido 2026-12-15); resumo de fim de teste (modos compact/full; `legacy` removido na v2.0.0): https://grafana.com/docs/k6/latest/results-output/end-of-test/ (lido 2026-12-15) |
| Aplicação de referência | checkout de e-commerce na Black Friday (real, como Mercado Livre e Amazon; números da aula são valores de exemplo) · sala de espera de venda de ingressos no "Da prática" — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 17 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): o teste de carga mede no teto e com o p99 dentro da meta; retentativas como amplificação (3 camadas × 3 tentativas = 27); bloco novo "Com a IA"; teste reescrito com cenários · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 16 perguntas; "Para aprofundar" A1 (teste de carga na prática: script k6 com carga em degraus, o que ler na saída, onde olhar o processador, como achar a vazão no teto), A2 (a lei de Little em três lugares: serviço, pool do banco da aula 1.2, sala de espera), A3 (a conta por serviço, com vazão útil, amplificação e retentativas, dizendo o que é camada e tentativa × nova tentativa); §6 e sua TELA deixam explícito que as 27 são chamadas ao serviço do fundo, com três camadas acima dele fazendo até 3 tentativas cada (a primeira e mais duas), alinhado à 6.9; exercício aponta para A1; ponteiros no teste; narração 805 → 811 palavras · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** uma reunião de planejamento da Black Friday. Num quadro: "pico do ano passado: 100.000 requisições ao mesmo tempo". Um balão responde: "sobe 10 instâncias e um balanceador". Um ponto de interrogação aparece sobre o "10" (valores de exemplo).

**NARRAÇÃO:**
Planejamento da Black Friday. Alguém lembra que, no ano passado, o pico chegou a cem mil requisições ao mesmo tempo. E outra pessoa responde: sobe dez instâncias e um balanceador.
De onde saiu o dez? Se ninguém sabe dizer, não é um plano. É um chute. Esta aula transforma o chute em conta.

### 2. O conceito: cinco números (≈ 1 min 30 s)

**TELA:** um copo de água sob uma torneira; cada número entra como um rótulo no copo:
- "vazão: requisições por segundo" (a água que entra; "6.000 por minuto = 100 por segundo");
- "concorrência = requisições por segundo × tempo de resposta" (a água dentro do copo);
- "utilização" (quanto do copo está ocupado; "1 GB de 2 GB = 50%");
- "saturação" (a água que espera para entrar, acumulando em cima);
- "taxa de erro" (a água que derrama; "1.000/s com metade falhando ≠ 1.000/s de capacidade").

**NARRAÇÃO:**
**Capacity planning**, ou planejamento de capacidade, começa com cinco números.
O primeiro é a **vazão**: quantas requisições chegam por segundo. Seis mil por minuto são cem por segundo.
O segundo é a **concorrência**: quantas estão em andamento ao mesmo tempo. Existe uma conta simples para ela, a **lei de Little**: concorrência é vazão vezes tempo de resposta. Cem por segundo, cada uma levando meio segundo, dão cinquenta em andamento.
O terceiro é a **utilização**: quanto de um recurso está ocupado. Um giga usado de dois é cinquenta por cento de memória.
O quarto é a **saturação**: trabalho esperando na fila porque o recurso já está cheio.
E o quinto é a **taxa de erro**. Mil requisições por segundo com metade falhando não são capacidade de mil. São quinhentas, e um problema.

### 3. Por que não planejar para cem por cento (≈ 40 s)

**TELA:** um gráfico simples: eixo horizontal "utilização", eixo vertical "tempo de resposta". A curva é quase plana até a metade e sobe muito perto do fim. Duas marcas: "50% → 2× o tempo de serviço" e "90% → 10×" (modelo simples de fila). Uma faixa verde entre 60% e 70% com o rótulo "teto planejado".

**NARRAÇÃO:**
Uma armadilha: planejar cada máquina para trabalhar a cem por cento.
Quando a utilização chega perto do máximo, a fila cresce e o tempo de resposta dispara. Num modelo simples de fila, com metade de uso cada requisição leva o dobro do tempo de serviço; com noventa por cento, leva dez vezes.
Por isso se planeja com um **teto**, muitas vezes entre sessenta e setenta por cento, deixando folga para o pico dentro do pico.

### 4. Exemplo real: o checkout na Black Friday (≈ 1 min 50 s)

**TELA:** a conta montada passo a passo, no estilo de um quadro que cresce (valores de exemplo):
1. "pico no checkout: 3.000 req/s";
2. "tempo de resposta: 0,2 s → 600 em andamento";
3. "teste de carga: 1 instância aguenta 400 req/s com processador a 70%, p99 dentro da meta e erro < 0,1%";
4. "3.000 ÷ 400 = 7,5 → 8";
5. "+1 para quando uma cair → 9".
Na tela, um **Balanceador** com nove peças **Servidor (API)**. Depois, de cada instância saem cinco linhas para cinco serviços (estoque, pagamento, nota fiscal, expedição, notificação); os contadores nas linhas somam "15.000 chamadas internas/s".

**NARRAÇÃO:**
Vamos fazer a conta do checkout, com valores de exemplo.
No pico, o checkout recebe três mil requisições por segundo. Cada uma leva dois décimos de segundo. Pela lei de Little, são seiscentas em andamento ao mesmo tempo.
Quanto aguenta uma instância? Isso não se adivinha: se mede com um **teste de carga**. Digamos que uma instância aguenta quatrocentas por segundo, com o processador em setenta por cento, quase nenhum erro e o **p99** dentro da meta: noventa e nove de cada cem respostas no tempo combinado, o mesmo tipo de percentil da aula cinco ponto dois. Repare: a medida já é feita no teto, não no máximo que a máquina aguenta antes de travar.
Três mil divididas por quatrocentas dão sete e meia. Arredonda para cima: oito. E soma uma, para o sistema continuar de pé quando uma instância cair: nove.
Mas a conta não termina no checkout. Cada compra chama outros serviços: estoque, pagamento, nota fiscal, expedição e notificação. Três mil compras por segundo viram **quinze mil chamadas internas por segundo**. Isso se chama **amplificação**. Cada serviço de trás precisa da sua própria conta, e o banco também.

### 5. O que você abre mão (≈ 30 s)

**TELA:** das nove instâncias, cinco ficam cinza claro, com o rótulo "ociosas fora do pico". Ao lado, um calendário com o teste de carga marcado.

**NARRAÇÃO:**
A folga custa dinheiro: fora do pico, boa parte dessas máquinas fica parada. A aula cinco ponto sete trata disso.
E a conta só vale para a versão do código que foi testada. Mudou muito o código, refaça o teste de carga.

### 6. Da prática (≈ 1 min 25 s)

**TELA:** um pedido entra no serviço de pedidos e se divide em cinco setas; o contador passa de "100.000" para "500.000". Depois, uma cadeia: app → serviço A → serviço B → serviço C. As três camadas que chamam e tentam (app, A e B) fazem "até 3 tentativas" cada (a primeira e mais duas); os contadores sobem "A: 3 → B: 9 → C: 27 chamadas por pedido" e C, o serviço do fundo, ganha o halo de alerta (P2). Em seguida, uma sala de espera: pessoas em fila, e uma porta que deixa entrar um lote de cada vez. Conta ao lado: "checkout aguenta 2.000 compras em andamento; cada compra leva 4 min → admitir 500 por minuto" (valores de exemplo).

**NARRAÇÃO:**
Dois conselhos de quem já viu sistema cair em pico.
O primeiro: desconfie de requisição que vira várias. Numa Black Friday, cem mil pedidos chegam ao serviço de pedidos; cada um chama outros quatro ou cinco serviços, e de repente são meio milhão de requisições na arquitetura. Aumentar só a porta de entrada empurra a pressão para quem está atrás.
E a amplificação piora justamente na hora ruim: as **retentativas**. Se três camadas, uma chamando a outra, fazem até três tentativas cada, contando a primeira, o serviço lá no fundo recebe até vinte e sete chamadas para um único pedido. O serviço que já estava sofrendo recebe ainda mais carga. Por isso a conta de capacidade conta as retentativas, e o desenho limita quem tenta de novo: em geral, uma camada só. A aula seis ponto nove volta a esse problema.
O segundo: quando o pico é maior do que qualquer conta razoável, controle a entrada. Venda de ingressos usa uma **sala de espera**, que deixa entrar lotes de pessoas. A taxa sai da mesma lei de Little: se o checkout aguenta duas mil compras em andamento e cada compra leva quatro minutos, dá para admitir quinhentas pessoas por minuto.

### 7. Aprofundando (≈ 4 min 30 s)

**TELA:** os cinco números do §2 encolhem para o canto. Entra o título "Aprofundando" e três rótulos: A1, A2, A3.

**NARRAÇÃO:**
Até aqui, o básico: os cinco números do planejamento de capacidade, e a conta do checkout. Agora, três coisas: como rodar um teste de carga de verdade e ler o resultado, a lei de Little em três lugares diferentes, e a conta por serviço, com erro, amplificação e retentativas.

#### A1 — Teste de carga na prática: rodar, ler e achar a vazão no teto

**TELA:** um editor com o arquivo `teste.js`, do **k6** (ferramenta de teste de carga de código aberto; outras servem igual):

```js
import http from 'k6/http';

export const options = {
  stages: [                              // carga em degraus
    { duration: '1m', target: 20 },      // sobe até 20 usuários virtuais
    { duration: '1m', target: 50 },
    { duration: '1m', target: 100 },
  ],
};

export default function () {
  http.get('http://localhost:8000/produtos');   // o pedido que cada usuário repete
}
```

Os blocos `stages` e a linha `http.get` acendem quando a narração fala deles.

**NARRAÇÃO:**
O exercício desta aula pede um teste de carga. Aqui está o caminho completo com o k6, uma ferramenta de código aberto. Outras servem igual; a ideia é a mesma.
Primeiro, o script. Olhe o bloco de degraus: a carga sobe para vinte usuários virtuais por um minuto, depois cinquenta, depois cem. E olhe a última linha: é o pedido que cada usuário repete.
Um **usuário virtual** é um cliente de mentira que repete o pedido sem parar: manda, espera a resposta, manda de novo. Vários usuários virtuais ao mesmo tempo são a concorrência que você viu no conceito.

**TELA:** um terminal com o comando `k6 run --summary-trend-stats="avg,med,p(95),p(99)" teste.js`. Ao lado, outra janela com `top` (ou `docker stats`, se o servidor roda num container), o uso de processador subindo a cada degrau.

**NARRAÇÃO:**
Para rodar, use o comando na tela. A opção do meio pede que o resumo mostre o p95 e o p99; por padrão, o k6 não mostra o p99.
Enquanto roda, abra outra janela do terminal e acompanhe o processador, com `top` ou, se o servidor roda num container, com `docker stats`. Anote o uso de processador em cada degrau.

**TELA:** o resumo do k6, simplificado (valores de exemplo), com três linhas acesas e a explicação ao lado:

| Linha | Exemplo | O que significa |
|---|---|---|
| `http_reqs` | `…  410/s` | vazão: pedidos atendidos por segundo |
| `http_req_duration` | `med=45ms p(95)=120ms p(99)=310ms` | tempo de resposta: mediana, p95 e p99 (aula 5.2) |
| `http_req_failed` | `0.05%` | taxa de erro |

Depois, a tabela por degrau (valores de exemplo; meta: p99 até 400 ms, erro abaixo de 0,1%):

| VUs | vazão | p99 | erro | processador |
|---|---|---|---|---|
| 20 | 180/s | 240 ms | 0% | 35% |
| 50 | 390/s | 300 ms | 0% | 68% |
| 100 | 450/s | 1.900 ms | 2% | 97% |

A linha de 50 VUs ganha o selo "capacidade: ~390/s"; na linha de 100, o p99 e o erro ficam vermelhos. A curva do §3 aparece ao lado. No rodapé: "máquina parecida com a de produção · nunca em produção sem combinar · a versão que vai para o ar".

**NARRAÇÃO:**
No resumo, três linhas importam. `http_reqs` é a vazão, os pedidos atendidos por segundo. `http_req_duration` é o tempo de resposta: mediana, p95 e p99. E `http_req_failed` é a taxa de erro.
Agora, ache a vazão no teto. Leia degrau a degrau e monte uma tabela: usuários, vazão, p99, erro e processador.
A capacidade que entra na conta é a do **último degrau em que tudo estava dentro**: processador no teto combinado, de sessenta a setenta por cento; p99 dentro da meta; erro abaixo do combinado. Neste exemplo, umas trezentas e noventa por segundo.
Repare no degrau de cem usuários. A vazão quase não subiu, mas o p99 disparou e começaram os erros. É a curva que você viu no começo da aula, aparecendo na prática.
Dois cuidados. Teste numa máquina parecida com a de produção, e nunca no sistema de produção sem combinar. E teste a versão do código que vai para o ar.

#### A2 — A lei de Little em três lugares

**TELA:** no topo, a conta: "em andamento = vazão × tempo". Três cartões entram, um por pergunta:
1. "Quantas requisições ao mesmo tempo no serviço?" → 3.000/s × 0,2 s = 600 → com 9 instâncias, ~67 em cada uma (processos, threads ou conexões, aula 1.2)
2. "Quantas conexões com o banco?" → requisições/s que vão ao banco × tempo segurando a conexão; e some as cópias: 9 instâncias × pool de 20 = 180 conexões > limite padrão do PostgreSQL, 100 (aula 1.2)
3. "Quantas pessoas admitir na sala de espera?" → vazão = em andamento ÷ tempo → 2.000 compras em andamento ÷ 4 min = 500 por minuto (§6)

**NARRAÇÃO:**
A lei de Little diz: o que está em andamento é a vazão vezes o tempo. A mesma conta responde três perguntas diferentes.
Primeira: quantas requisições ao mesmo tempo no serviço? Três mil por segundo, vezes dois décimos de segundo, dá seiscentas. Com nove instâncias, umas sessenta e sete em cada uma. Cada instância precisa aguentar isso, em processos, threads ou conexões abertas.
Segunda: quantas conexões com o banco? É a conta do pool da aula 1.2: requisições por segundo que vão ao banco, vezes o tempo que cada uma segura a conexão. E some as cópias. Nove instâncias com um pool de vinte conexões cada são cento e oitenta conexões. O PostgreSQL vem com limite padrão de cem. Ou seja: mais instâncias na frente podem estourar o banco atrás.
Terceira: quantas pessoas admitir na sala de espera? Vire a conta: vazão é o que está em andamento dividido pelo tempo. Se o checkout aguenta duas mil compras em andamento, e cada uma leva quatro minutos, admitem-se quinhentas pessoas por minuto.

#### A3 — A conta por serviço, com erro, amplificação e retentativas

**TELA:** uma tabela por serviço (valores de exemplo, 3.000 compras/s no pico):

| Serviço | chamadas por compra | vazão no pico | aguenta por instância (no teto) | instâncias (+1 folga) |
|---|---|---|---|---|
| checkout | 1 | 3.000/s | 400/s | 8 + 1 = 9 |
| estoque | 2 | 6.000/s | 1.500/s | 4 + 1 = 5 |
| pagamento | 1 | 3.000/s | 250/s | 12 + 1 = 13 |

Três cartões de ajuste entram:
- "vazão útil = vazão × (1 − taxa de erro) → 1.000/s com 50% de erro = 500/s"
- "amplificação: vazão de trás = compras/s × chamadas por compra"
- "retentativas: até *t* tentativas em *c* camadas → até *t* elevado a *c* chamadas no fundo". Um desenho: app → A → B → C; app, A e B fazem até 3 tentativas: 3 × 3 × 3 = **27** em C. Embaixo: "'tenta de novo até 3 vezes' = 4 tentativas → 4 × 4 × 4 = **64**" e "novas tentativas numa camada só → pior caso 3".

**NARRAÇÃO:**
A conta da aula vale para **cada** serviço, numa tabela. O checkout recebe uma chamada por compra; o estoque, duas; o pagamento, uma. Divida a vazão de cada um pelo que cada instância aguenta no teto, e some uma de folga.
E a conta precisa de três ajustes.
Primeiro, a **vazão útil**. No teste de carga, conte só o que deu certo. Mil por segundo com metade de erro são quinhentas por segundo úteis.
Segundo, a **amplificação**. A vazão de um serviço de trás é o número de compras por segundo vezes as chamadas por compra. Por isso o estoque, com duas chamadas por compra, recebe o dobro do checkout.
Terceiro, as **retentativas**. Aqui, camada é cada serviço que chama o de baixo e tenta de novo quando ele não responde. O serviço do fundo, que só recebe, não entra na conta.
E atenção à palavra "tentativa": ela conta a primeira chamada. "Até três tentativas" é a primeira e mais duas novas. Já "tenta de novo até três vezes" são quatro tentativas.
Se várias camadas tentam de novo, as tentativas se multiplicam. O app chama A, que chama B, que chama C. Se o app, A e B fazem até três tentativas cada, C pode receber três vezes três vezes três: vinte e sete chamadas por pedido. Com "tenta de novo até três vezes", seriam sessenta e quatro. Se só uma camada tenta de novo, o pior caso cai para três.
Na conta de capacidade, reserve folga para as retentativas do serviço que tenta de novo.

### 8. Com a IA (≈ 1 min 15 s)

#### IA1 — o básico com a IA

**TELA:** um terminal com o Claude Code aberto (exemplo; qualquer assistente de IA serve). O pedido aparece em texto: "No pico, meu checkout recebe 3.000 requisições por segundo e cada uma leva 0,2 s. No teste de carga, uma instância aguentou 400 por segundo no teto. Quantas estão em andamento, e quantas instâncias eu preciso? Mostre a conta." A resposta entra, curta (exemplo plausível):
- "Em andamento: 3.000 × 0,2 = 600 (lei de Little)."
- "Instâncias: 3.000 ÷ 400 = 7,5 → 8, mais 1 de folga = 9."
Ao lado, um cartão "confira" com três itens que ganham ✓ um a um: "usou a lei de Little", "arredondou para cima", "somou a instância de folga".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. No curso, o exemplo é o Claude Code; qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Dê os números do checkout e peça a conta: quantas em andamento e quantas instâncias.
Confira com a aula. A concorrência saiu da lei de Little: três mil vezes dois décimos, seiscentas. A divisão usou o que a instância aguenta no teto, não no máximo. Arredondou para cima. E somou uma instância de folga. Refaça a conta de cabeça: é curta.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Leia este resumo do k6 por degrau e me diga a capacidade de uma instância. Depois, monte a tabela por serviço (checkout, estoque, pagamento), com amplificação, vazão útil e retentativas, e a conta de conexões com o banco." A resposta (exemplo) entra; três trechos ganham ✗, com a correção ao lado:
- "Capacidade: 450/s (degrau de 100 VUs)" ✗ "nesse degrau o p99 e o erro estouraram; vale o último degrau dentro (A1)"
- "Estoque: 3.000/s ÷ 1.500 = 2 instâncias" ✗ "sem amplificação nem folga: são 2 chamadas por compra (A3)"
- "Banco: 9 instâncias, sem conta de conexões" ✗ "9 × pool de 20 = 180 > limite padrão de 100 (A2)"

**NARRAÇÃO:**
Agora, aprofundando. Peça que ela leia o resultado do teste de carga por degrau, monte a tabela por serviço e faça a conta das conexões com o banco. E refaça a concorrência pela lei de Little para conferir.
Na revisão, três erros típicos. Primeiro, tomar como capacidade o degrau em que a vazão foi mais alta, mesmo com o p99 e o erro fora da meta. A capacidade é a do último degrau em que tudo estava dentro. Segundo, dividir pelo máximo de uma instância, sem teto e sem a instância de folga, e parar a conta na porta de entrada, esquecendo a amplificação e as retentativas que chegam aos serviços de trás. Terceiro, esquecer o banco: nove instâncias com pool de vinte são cento e oitenta conexões, acima do limite padrão de cem.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o número de máquinas sai de uma conta: vazão no pico, dividida pelo que uma instância aguenta medida em teste, com teto de utilização, mais uma de folga, e a amplificação contada em cada serviço de trás.
Na próxima aula: como chegar nesses números de pico antes de ter qualquer medição, com contas de guardanapo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um serviço recebe 200 requisições por segundo e cada uma leva 0,5 segundo. Quantas estão em andamento ao mesmo tempo? *(→ §2)*
2. O teste de carga mostra que uma instância chega a 520 requisições por segundo com o processador a 95%, ainda sem erros. Você usa 520 na conta de instâncias? Por quê? *(→ §3, §4)*
3. O checkout precisa de 9 instâncias no pico. Por que isso não diz quantas instâncias o serviço de estoque precisa? *(→ §4, §6)*

<details><summary>Respostas</summary>

1. 100 (lei de Little: 200 × 0,5) (§2).
2. Não. Perto do máximo, qualquer variação faz a fila crescer e o tempo de resposta disparar. Use a vazão medida no teto (por exemplo, com o processador a 60 ou 70% e o p99 dentro da meta), que vai ser bem menor que 520, e deixe a folga para o pico dentro do pico (§3, §4; como achar esse ponto num teste, em A1).
3. Por causa da amplificação: cada compra gera chamadas para outros serviços, com volume e custo próprios. Cada serviço precisa da sua conta (§4, §6; a tabela por serviço está em A3).
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Refaça a conta do checkout com outros números: pico de 5.000 requisições por segundo, tempo de resposta de 0,3 s e uma instância aguentando 350 por segundo a 70% de processador. Quantas em andamento? Quantas instâncias, com uma de folga?
2. Agora conte a amplificação: se cada compra chama 4 serviços, quantas chamadas internas por segundo eles recebem no total?
3. Com a IA que você usa (no curso, o Claude Code serve de exemplo), peça um script de teste de carga simples para uma API de exemplo na sua máquina, numa ferramenta de teste de carga de código aberto. Rode com carga crescente e anote em que vazão o tempo de resposta começa a subir rápido. Antes de rodar, explique para você mesmo o que cada parte do script faz. O passo a passo, com um exemplo de script e o que ler na saída, está em A1.
4. Se não puder rodar nada: desenhe a curva "utilização × tempo de resposta" de memória e marque onde você poria o teto, e por quê.

## Frase-resumo

> **Instâncias = vazão no pico ÷ o que uma aguenta (medido), com teto de utilização e uma de folga. E toda requisição que vira várias precisa da sua própria conta.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Capacity planning (planejamento de capacidade) | calcular quantos recursos o sistema precisa para a carga esperada, com folga |
| Vazão (*throughput*) | quantas requisições o sistema atende por segundo |
| Concorrência | quantas requisições estão em andamento ao mesmo tempo |
| Lei de Little | em andamento = vazão × tempo de resposta |
| Utilização | quanto de um recurso (processador, memória) está ocupado |
| Saturação | trabalho esperando na fila porque o recurso já está cheio |
| Taxa de erro | a fração das requisições que falha |
| Teste de carga | medir quanto uma instância aguenta, aumentando a carga de propósito |
| Amplificação | uma requisição de fora que vira várias chamadas internas |
| Retentativa (*retry*) | repetir uma chamada que falhou; sem limite, multiplica a carga sobre quem já está sofrendo |
| Tentativa × nova tentativa | "até 3 tentativas" = a primeira chamada e mais duas novas tentativas; "tenta de novo até 3 vezes" = 4 tentativas (A3) |
| Sala de espera | fila na entrada que admite pessoas em lotes, numa taxa que o sistema aguenta |
| Usuário virtual (VU) | no teste de carga, um "cliente de mentira" que repete pedidos sem parar; vários VUs ao mesmo tempo simulam concorrência (A1) |
| Vazão útil | vazão sem contar os pedidos que falharam: vazão × (1 − taxa de erro) (A3) |
