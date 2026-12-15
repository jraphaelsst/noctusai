# Aula 5.4 — Capacity planning: quantas máquinas o pico pede

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~4,6 min de narração (≈ 811 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno calcula requisições por segundo, concorrência, utilização, saturação e quantas instâncias o pico pede, contando a amplificação das chamadas internas. |
| Pré-requisito | Aulas 5.1 a 5.3 |
| Fontes (internas, não narradas) | S3 L05, trilha B §3 #1 (capacity planning primeiro; utilização 1 GB de 2 GB = 50%; 6.000 por minuto = 100 por segundo; cenário Black Friday de 100 mil requisições simultâneas; insights I2-41 a I2-44: taxa de erro, utilização e saturação) · lei de Little (L = λ·W), conhecimento de livro-texto · modelo de fila M/M/1 (tempo de resposta ≈ tempo de serviço ÷ (1 − utilização)), usado só como intuição · E1, vídeo `E1:V21` [11:31–12:30] (um pedido vira cinco chamadas: 100 mil viram meio milhão) · E1, vídeo `E1:V17` [47:00–47:31] (sala de espera que admite em lotes; a taxa de admissão é conta nossa) · caixa de ferramentas do estudo do especialista, item 15 (amplificação por fan-out síncrono) · *Release It!* (Nygard, 2.ª ed., 2018: retentativas que multiplicam carga) |
| Aplicação de referência | checkout de e-commerce na Black Friday (real, como Mercado Livre e Amazon; números da aula são valores de exemplo) · sala de espera de venda de ingressos no "Da prática" — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 16 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): o teste de carga mede no teto e com o p99 dentro da meta; retentativas como amplificação (3 camadas × 3 tentativas = 27); bloco novo "Com a IA"; teste reescrito com cenários · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 16 perguntas; "Para aprofundar" A1 (teste de carga na prática: script k6 com carga em degraus, o que ler na saída, onde olhar o processador, como achar a vazão no teto), A2 (a lei de Little em três lugares: serviço, pool do banco da aula 1.2, sala de espera), A3 (a conta por serviço, com vazão útil, amplificação e retentativas, dizendo o que é camada e tentativa × nova tentativa); §6 e sua TELA deixam explícito que as 27 são chamadas ao serviço do fundo, com três camadas acima dele fazendo até 3 tentativas cada (a primeira e mais duas), alinhado à 6.9; exercício aponta para A1; ponteiros no teste; narração 805 → 811 palavras |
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

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "monte a tabela de capacidade: vazão no pico, concorrência pela lei de Little, instâncias com teto e folga, e a conta de cada serviço de trás". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "dividiu pela capacidade máxima, sem teto e sem a instância de folga? ✗" e "parou na porta de entrada, sem amplificação nem retentativas no banco? ✗".

**NARRAÇÃO:**
Com a IA, peça a tabela de capacidade completa, linha por linha, e refaça a concorrência pela lei de Little para conferir.
Os dois erros mais comuns: dividir a vazão pelo máximo que uma instância aguenta, sem teto de utilização e sem a instância de folga; e parar a conta na porta de entrada, esquecendo a amplificação e as retentativas que chegam ao banco.

### 8. Fechamento (≈ 20 s)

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

## Para aprofundar (leitura, fora do vídeo)

### A1 — Teste de carga na prática: rodar, ler e achar a vazão no teto

O exercício pede um teste de carga. Aqui está o caminho completo com o **k6**, uma ferramenta de teste de carga de código aberto (outras servem igual; a ideia é a mesma).

**1. O script.** Um arquivo `teste.js`:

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

Um **usuário virtual (VU)** é um "cliente de mentira" que repete o pedido sem parar: manda, espera a resposta, manda de novo. Vários VUs ao mesmo tempo são a **concorrência** do §2.

**2. Rodar.** `k6 run --summary-trend-stats="avg,med,p(95),p(99)" teste.js`. A opção pede que o resumo mostre p95 e p99 (por padrão ele não mostra o p99).

**3. Olhar o processador enquanto roda.** Noutra janela do terminal: `top` (Linux ou Mac) ou, se o servidor roda num container, `docker stats`. Anote o uso de processador em cada degrau.

**4. Ler o resumo.** As linhas que importam (formato simplificado, valores de exemplo):

| Linha | Exemplo | O que significa |
|---|---|---|
| `http_reqs` | `…  410/s` | vazão: pedidos atendidos por segundo |
| `http_req_duration` | `med=45ms p(95)=120ms p(99)=310ms` | tempo de resposta: mediana, p95 e p99 (aula 5.2) |
| `http_req_failed` | `0.05%` | taxa de erro |

**5. Achar a vazão no teto.** Rode um degrau por vez (ou leia degrau a degrau) e monte uma tabela:

| VUs | vazão | p99 | erro | processador |
|---|---|---|---|---|
| 20 | 180/s | 240 ms | 0% | 35% |
| 50 | 390/s | 300 ms | 0% | 68% |
| 100 | 450/s | 1.900 ms | 2% | 97% |

*(valores de exemplo; meta: p99 até 400 ms, erro abaixo de 0,1%)*

A capacidade que entra na conta é a do **último degrau em que tudo estava dentro**: processador no teto (60–70%), p99 dentro da meta e erro abaixo do combinado. Aqui, **~390/s**. Repare no degrau de 100 VUs: a vazão quase não subiu (450), mas o p99 disparou e começaram os erros. É a curva do §3 aparecendo na prática.

**Cuidados.** Teste numa máquina parecida com a de produção, nunca no sistema de produção sem combinar. E teste a versão do código que vai para o ar (§5).

### A2 — A lei de Little em três lugares

A mesma conta, **em andamento = vazão × tempo**, responde três perguntas diferentes:

1. **Quantas requisições ao mesmo tempo no serviço?** 3.000/s × 0,2 s = 600 (§4). Com 9 instâncias, ~67 em andamento em cada uma: cada instância precisa aguentar isso (processos, threads ou conexões abertas, aula 1.2).
2. **Quantas conexões com o banco?** É a conta do pool da aula 1.2 §5: requisições por segundo que vão ao banco × tempo que cada uma segura a conexão. E some as cópias: 9 instâncias com pool de 20 cada são 180 conexões, e o PostgreSQL vem com limite padrão de 100 (aula 1.2). Mais instâncias na frente podem estourar o banco atrás.
3. **Quantas pessoas admitir na sala de espera?** Vire a conta: vazão = em andamento ÷ tempo. Se o checkout aguenta 2.000 compras em andamento e cada uma leva 4 min, admitem-se 2.000 ÷ 4 = 500 por minuto (§6).

### A3 — A conta por serviço, com erro, amplificação e retentativas

A conta do §4 vale para **cada** serviço, numa tabela (valores de exemplo, 3.000 compras/s no pico):

| Serviço | chamadas por compra | vazão no pico | aguenta por instância (no teto) | instâncias (+1 folga) |
|---|---|---|---|---|
| checkout | 1 | 3.000/s | 400/s | 8 + 1 = 9 |
| estoque | 2 | 6.000/s | 1.500/s | 4 + 1 = 5 |
| pagamento | 1 | 3.000/s | 250/s | 12 + 1 = 13 |

Três ajustes que a conta precisa:

- **Vazão útil.** No teste de carga, conte só o que deu certo: vazão útil = vazão × (1 − taxa de erro). 1.000/s com 50% de erro = 500/s (§2).
- **Amplificação.** Vazão de um serviço de trás = compras por segundo × chamadas por compra. Por isso o estoque, com 2 chamadas por compra, recebe o dobro do checkout.
- **Retentativas.** Aqui, **camada** é cada serviço que chama o de baixo e tenta de novo quando ele não responde; o serviço do fundo, que só recebe, não entra na conta. E **tentativa** conta a primeira chamada: "até 3 tentativas" = a primeira e mais duas **novas tentativas**; "tenta de novo até 3 vezes" = 4 tentativas. Se *c* camadas fazem até *t* tentativas cada, o serviço do fundo pode receber *t* elevado a *c* chamadas por pedido: app → A → B → C, com app, A e B fazendo até 3 tentativas, dá 3 × 3 × 3 = **27** em C (§6); com "tenta de novo até 3 vezes" seriam 4 × 4 × 4 = **64**. Com novas tentativas numa camada só, o pior caso cai para 3. Na conta de capacidade, reserve folga para as retentativas do serviço que tenta de novo.
