# Aula 15.6 — Projeto: venda de ingressos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~4,9 min de narração (≈ 849 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno lida com concorrência extrema: admite a multidão em lotes numa sala de espera, segura o assento fora do banco com uma trava atômica que expira (TTL) e só é liberada por quem a criou, calcula o custo da própria sala de espera e o ritmo do portão (controle de admissão), e deixa o banco como a barreira final, com escrita condicional e estorno para a corrida entre o fim da trava e o pagamento. |
| Pré-requisito | Aula 15.5 · 6.6 (cache e TTL) · 7.2 (redundância e failover) · 7.5 (idempotência) · 12.1 (corrida e a camada do banco) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V17` (inteiro; em especial [33:31–39:00] reserva com TTL de 7 min no cache, [39:00–42:30] e se o cache cair, [42:31–43:00] confirmação por webhook, [43:31–47:31] sala de espera, lotes e sorteio) · `E1:V31` [07:31–08:31] (o pico da abertura de vendas: de milhares de visitas por hora a um milhão de pessoas ao mesmo tempo) · docs do Redis: `SET` com `NX` e `PX`, liberação condicional ao dono com script atômico, Sentinel (failover) × Cluster (sharding) · docs do Postgres (`UPDATE … WHERE … RETURNING`) · mapa v2, decisão #13 e flags da 15.6 · revisão 2026-12-05: caixa de ferramentas #46 (sirva o recurso escasso, não a multidão; limite de entrada por usuário) e #19 (holds com TTL + escrita condicional + estorno); conta da sala de espera nossa |
| Aplicação de referência | Sympla (o app) e a abertura de vendas de grandes shows (a estrutura do caso); na tela, mapa de assentos genérico (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: valor da trava na tela passa de `usuario-7` para um valor único por reserva (`reserva-7f3a`), como pede a documentação do Redis; "Para aprofundar" A1–A5 (lei de Little no portão e o custo do prazo; a ficha assinada e a página da fila na CDN; a trava comando por comando, com o script de liberação e a leitura do `redis-cli`; a venda no banco com restrição e estorno idempotente; Sentinel × Cluster e a trava perdida no failover); glossário +2; teste com ponteiros; narração sem mudança |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 20 s)

**TELA:** um contador "50.000 ingressos" de um lado e uma nuvem de pontinhos "10 milhões de pessoas" do outro. Relógio: "10:00, abertura das vendas". Todos os pontinhos avançam ao mesmo tempo para o mesmo mapa de assentos.

**NARRAÇÃO:**
Dez horas, abrem as vendas do show do ano. Cinquenta mil ingressos. Dez milhões de pessoas tentando ao mesmo tempo.
Este caso testa **concorrência extrema**: muita gente disputando a mesma coisa, no mesmo segundo.

### 2. Sirva o recurso escasso, não a multidão (≈ 1 min 45 s)

**TELA:** a multidão chega a um portão: a peça **Fila** rotulada "sala de espera". Cada pessoa recebe uma ficha com uma posição sorteada. O portão deixa passar lotes pequenos (etiqueta "100 por vez, no ritmo da venda"), e só esses lotes chegam ao **Servidor (API)** e ao **Banco de dados**. Um robô genérico tenta furar a fila e volta para uma posição sorteada. Depois, um guardanapo (valores de exemplo): "10 milhões perguntando 'é a minha vez?' a cada 20 s = 500 mil req/s → página estática na **CDN** + ficha assinada" · "2.000 compras ao mesmo tempo ÷ 3 min cada ≈ 670 admitidos/min → 50 mil ingressos em ~75 min". Por fim, dois medidores no portão: "ingressos por conta: até 4" · "requisições por usuário (15.8)".

**NARRAÇÃO:**
Primeira ideia: o sistema **não precisa atender dez milhões de pessoas**. Ele precisa vender cinquenta mil ingressos. Nove milhões e novecentas e cinquenta mil pessoas vão sair sem ingresso de qualquer jeito.
Então, a multidão fica numa **sala de espera** virtual, fora do seu sistema. O portão admite lotes pequenos, num ritmo que você calcula pela capacidade de venda lá dentro. Quem entra compra com o sistema tranquilo.
E na abertura, a posição na fila é sorteada. Quem chegou um segundo antes por morar perto do servidor, ou quem usa robô para clicar mais rápido, não ganha vantagem. Ninguém gosta dessa fila, mas ela é justa e protege a venda.
E a própria sala de espera precisa ser barata. Dez milhões de pessoas perguntando "é a minha vez?" a cada vinte segundos são **quinhentas mil requisições por segundo**. Isso não pode chegar ao seu servidor: a página da fila é estática, sai da CDN, e a vez de cada um vem numa ficha assinada, que o portão confere sem consultar o banco.
Esse **controle de admissão** também sai de uma conta. Se lá dentro cabem duas mil compras ao mesmo tempo e cada uma leva uns três minutos, o portão admite perto de seiscentas e setenta pessoas por minuto. Contando um ingresso por pessoa, os cinquenta mil esgotam em pouco mais de uma hora.
E lá dentro valem dois limites por pessoa: quantos ingressos cada conta compra, e quantas requisições cada usuário faz por segundo, como na aula 15.8.

### 3. Segurar o assento fora do banco, com prazo (≈ 1 min 15 s)

**TELA:** o mapa de assentos. Uma pessoa toca no assento A12. Primeiro, o jeito ingênuo: o **Banco de dados** marca "indisponível"; a pessoa fecha o app; o assento fica cinza para sempre (✗ "abandonado"). Depois, o jeito certo: a peça **Cache** recebe `SET assento:A12 reserva-7f3a NX PX 420000`; um anel de contagem regressiva (P21) de 7 min aparece em volta do assento. Uma segunda pessoa toca no A12 no mesmo instante: o `NX` recusa. Quando o anel zera, o assento volta a ficar livre sozinho. Por fim, o mapa que os outros veem: "livres no banco − seguros no cache".

**NARRAÇÃO:**
Agora, o assento. Você toca no A doze, e ele precisa sumir para os outros enquanto você paga.
O jeito ingênuo marca o assento como indisponível no banco. E se você fechar o app? O assento fica preso para sempre, ou até um processo varrer o banco, que já está sob pressão.
O jeito melhor é **segurar o assento fora do banco, com prazo**. No cache, você grava uma trava com tempo de vida de sete minutos. Passou o prazo, a trava some sozinha e o assento volta.
Dois detalhes fazem isso funcionar. Primeiro: a trava se grava **só se ninguém tiver o assento**, numa operação atômica. Sem isso, duas pessoas tocam no mesmo instante e as duas "seguram".
Segundo: só **o dono** solta a trava. Para liberar ou confirmar, o sistema confere se a trava ainda é sua, na mesma operação. Senão, você poderia apagar a trava de outra pessoa que pegou o assento depois que a sua expirou.

### 4. O banco é a barreira final (≈ 1 min 10 s)

**TELA:** linha do tempo com etiquetas de horário (P9). "10:01 Ana segura o A12 (7 min)" · "10:02 Ana começa a pagar" · "10:08 a trava da Ana expira" · "10:08 Bruno segura o A12 e paga" · "10:09 o banco grava: A12 vendido para Bruno" · "10:10 chega a confirmação do pagamento da Ana". Na última etiqueta, a escrita `UPDATE assentos SET status='vendido' … WHERE id='A12' AND status='disponivel'` volta "0 linhas", e uma caixa "estorno automático para Ana" acende. Depois, a peça **Cache** perde o primário; a réplica (tracejada) assume sem a trava mais recente (✗ "trava perdida no failover"), e a mesma escrita condicional no banco segura a venda.

**NARRAÇÃO:**
A trava no cache é **experiência**, não garantia. A garantia mora no banco.
E aqui volta a corrida da aula doze ponto oito, a do Pix que chega depois do prazo. A trava da Ana expira enquanto o pagamento demora, o Bruno compra o mesmo assento, e só depois chega a confirmação da Ana.
A saída é a mesma da doze ponto oito: a venda é uma **escrita condicional**, vendido **só se** ainda estiver disponível. A escrita da Ana não altera nenhuma linha, e o sistema estorna o pagamento dela automaticamente.
A mesma barreira cobre o cache caindo. Um failover com réplica assíncrona pode perder uma trava recém-criada. No pior caso, duas pessoas veem o assento livre. O banco continua vendendo uma vez só.
E um cuidado de nome: o Sentinel cuida de failover de um primário; o modo Cluster divide os dados entre máquinas e também faz o próprio failover. São coisas diferentes.

### 5. O que você abre mão (≈ 25 s)

**TELA:** três cartões: "sala de espera: espera chata, mas justa" · "trava de 7 min: assento parado sem venda" · "corrida rara: estorno, com aviso claro".

**NARRAÇÃO:**
A sala de espera cobra paciência de todo mundo. A trava deixa assentos parados por até sete minutos sem venda. E a corrida, mesmo rara, termina em estorno, que precisa de uma mensagem clara para quem perdeu o assento.

### 6. Da prática (≈ 40 s)

**TELA:** duas abas do mesmo mapa de assentos. Na primeira, o A12 fica cinza. Na segunda, ele continua verde. A pessoa da segunda aba toca no A12 e recebe "este assento acabou de ser reservado".

**NARRAÇÃO:**
Quem analisou os grandes sites de ingresso aponta um detalhe revelador: o mapa de assentos **não** se atualiza em tempo real. Você vê o assento livre, toca, e só então descobre que alguém pegou.
Não é descuido. Empurrar cada mudança para milhões de telas custaria caro, e o banco já garante que ninguém compra o mesmo assento. A tela pode estar um pouco velha. A venda, não.
A regra que fica: **decisão lê a fonte da verdade; tela lê cópia**.

### 7. Com a IA (≈ 35 s)

**TELA:** uma janela de chat genérica, sem marca, devolve o código da trava e da venda. Três pontos ganham marca de falha (P14), um por vez: "GET para ver se está livre, depois SET" · "liberar com DEL, sem conferir o dono" · "UPDATE … SET vendido sem `AND status='disponivel'`". Ao lado, as correções: "`SET … NX PX`" · "script que só apaga se o valor for o seu" · "condição no WHERE + conferir as linhas alteradas".

**NARRAÇÃO:**
Peça à IA que você usa o código da trava e da venda, e revise três pontos, um por camada.
Na trava, ela costuma consultar se o assento está livre e só depois gravar: duas pessoas passam pela consulta juntas. A gravação condicional faz as duas coisas numa só.
Na liberação, ela costuma apagar a chave sem conferir o dono.
E na venda, ela costuma marcar "vendido" sem a condição "só se ainda disponível", ou sem olhar quantas linhas mudaram. É ali que o estorno da Ana deveria começar.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: sala de espera para a multidão, trava atômica com prazo para o assento e escrita condicional no banco para a venda, com estorno para a corrida.
Na próxima aula: uma plataforma de vídeo, com arquivos de duzentos e cinquenta e seis gigabytes.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um colega grava a trava com dois comandos: primeiro um `GET` para ver se o assento está livre, depois um `SET` com prazo. O que dá errado às 10:00 do dia da abertura? (→ §3, A3)
2. Por que liberar a trava exige conferir o dono? (→ §3, A3)
3. A trava da Ana expirou, o Bruno comprou, e o pagamento da Ana chegou depois. O que impede a venda dupla, e o que acontece com a Ana? (→ §4, A4)

<details><summary>Respostas</summary>

1. (§3, A3) Duas pessoas fazem o `GET` no mesmo instante, as duas veem o assento livre e as duas gravam: as duas acham que seguram o assento. A trava precisa ser uma operação só, que grava só se ninguém tiver o assento (`SET … NX PX`).
2. (§3, A3) Porque a sua trava pode ter expirado e outra pessoa ter pego o assento; sem conferir o dono, você apagaria a trava dela.
3. (§4, A4) A escrita condicional no banco ("vendido, só se ainda disponível") não altera nenhuma linha para a Ana; o sistema estorna o pagamento dela.
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Calcule o ritmo da sala de espera: se o checkout aguenta 500 vendas por minuto e cada pessoa leva 3 minutos para comprar, quantas pessoas podem estar lá dentro ao mesmo tempo? Quantas o portão admite por minuto?
2. Escreva a trava (no Redis: `SET … NX PX …`) e a liberação conferindo o dono (um script atômico que só apaga se o valor for o seu). Peça à IA que você usa para revisar e explique cada linha antes de aceitar.
3. Escreva a escrita condicional da venda e o que o sistema faz quando ela altera 0 linhas.
4. Desenhe a linha do tempo da corrida Ana × Bruno com os seus próprios horários.

## Frase-resumo

> **Sala de espera para a multidão, trava com prazo para a experiência, escrita condicional no banco para a verdade.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Concorrência extrema | muitas pessoas disputando o mesmo recurso no mesmo instante |
| Sala de espera virtual | fila fora do sistema que admite pessoas em lotes, no ritmo da venda |
| Trava (*lock*) com TTL | marca que segura um recurso e expira sozinha depois de um prazo |
| `NX` | "grave só se a chave não existir"; impede duas travas no mesmo assento |
| Liberar conferindo o dono | apagar a trava só se ela ainda for sua, numa operação atômica |
| Barreira final | a regra no banco que impede o erro mesmo quando as camadas de cima falham |
| Estorno | devolver o pagamento de quem perdeu a corrida |
| Sentinel × Cluster | failover entre primário e réplica × dados divididos entre máquinas, com failover próprio |
| Ficha assinada | prova de que a vez da pessoa chegou, assinada pelo servidor e conferida sem consultar o banco |
| Controle de admissão | deixar entrar só o que a capacidade de dentro aguenta; o resto espera fora |
| Lei de Little | pessoas lá dentro = ritmo de entrada × tempo que cada uma fica; vira o ritmo do portão (aula 5.4) |
| Valor da trava | o identificador único da reserva gravado na chave; é ele que prova quem é o dono |

## Para aprofundar (leitura, fora do vídeo)

**A1. O ritmo do portão é a lei de Little (e o prazo da trava também).** A lei de Little (aula 5.4 §2) diz: **quantos estão lá dentro = ritmo de entrada × tempo que cada um fica**. Na sala de espera, você conhece os outros dois números e calcula o ritmo:
- **ritmo do portão** = compras simultâneas que o sistema aguenta ÷ tempo de uma compra. Na narração: 2.000 ÷ 3 min ≈ 670 pessoas/min.
- **tempo para esgotar** = pessoas que precisam comprar ÷ ritmo. Com 50.000 ingressos e 1 por pessoa: 50.000 ÷ 670 ≈ 75 min. Se cada pessoa compra em média 2, bastam 25.000 compradores: ≈ 37 min.
- **carga da sala de espera** = pessoas esperando ÷ intervalo entre perguntas. 10 milhões ÷ 20 s = 500 mil req/s.
A mesma lei mede o **custo do prazo da trava**: assentos parados por travas abandonadas ≈ travas abandonadas por minuto × prazo. Exemplo (valores de exemplo): 500 travas/min, 20% abandonadas, prazo de 7 min → 500 × 0,2 × 7 = **700 assentos** presos, em média, sem ninguém pagar. Prazo menor libera assento mais cedo, mas corta quem paga devagar (Pix, 3-D Secure). É um trade-off com número.

**A2. A sala de espera barata: página estática, um número público e a ficha assinada.** Como dez milhões de telas perguntam "é a minha vez?" sem chegar ao seu servidor:
1. A página da fila é **estática** e sai da CDN (aula 6.7).
2. Cada pessoa recebe, ao entrar, uma **ficha assinada** com a posição sorteada, o identificador da conta e um prazo de validade. "Assinada" quer dizer: o servidor calcula um código a partir do conteúdo e de um segredo que só ele tem (por exemplo, um HMAC). Quem alterar a posição na ficha não consegue refazer o código sem o segredo.
3. O portão publica **um único número**: "admitindo até a posição N". Esse número é o mesmo para todos, então a CDN o guarda por alguns segundos, e a página compara com a posição da própria ficha. Dez milhões de perguntas viram leituras de um arquivo em cache. *(Desenho nosso, para ensinar a ideia; cada fornecedor de sala de espera implementa à sua maneira.)*
4. Na vez da pessoa, o portão confere a assinatura e o prazo da ficha **sem consultar o banco** e deixa entrar. A ficha presa à conta e com prazo curto não serve para revender a vez nem para ser usada duas vezes.

**A3. A trava no Redis, comando por comando.** Para segurar:
```
SET assento:A12 reserva-7f3a NX PX 420000
```
`NX` = só grava se a chave não existir; `PX 420000` = expira em 420.000 ms (7 min). No `redis-cli`, a resposta é `OK` (você segurou) ou `(nil)` (alguém já tem o assento). O valor é um **identificador único da reserva**, não só o da pessoa: a mesma pessoa pode ter duas abas ou uma tentativa velha ainda em voo, e é o valor que prova qual reserva é a dona. `PTTL assento:A12` mostra quantos milissegundos faltam (`-2` se a chave não existe mais).
Para soltar, o script que a documentação do Redis recomenda, rodado de forma atômica pelo próprio Redis:
```
EVAL "if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('del', KEYS[1]) else return 0 end" 1 assento:A12 reserva-7f3a
```
Devolve `1` se apagou (a trava era sua) e `0` se não (expirou, ou já é de outra reserva). Um `GET` seguido de `DEL` no seu código **não** serve: entre os dois, a trava pode expirar e outra pessoa pegar o assento, e o `DEL` apagaria a trava dela.

**A4. A venda no banco: condição, restrição e estorno idempotente.**
```sql
UPDATE assentos
   SET status = 'vendido', pedido_id = 123
 WHERE evento_id = 9 AND assento = 'A12' AND status = 'disponivel';
```
`UPDATE 1`: vendido para este pedido. `UPDATE 0`: alguém comprou antes, e começa o caminho escrito de antemão (aula 12.8 §3): estornar o pagamento e avisar "o assento foi vendido enquanto seu pagamento era confirmado". Segunda barreira, como na aula 12.1 §4: uma restrição de unicidade numa tabela de vendas, `UNIQUE (evento_id, assento)`, recusa a segunda venda mesmo que algum código esqueça a condição.
O estorno também é idempotente (aula 7.5 §3–§4): a confirmação do pagamento pode chegar duas vezes, e o estorno usa o identificador do pagamento como chave, para nunca devolver o dinheiro duas vezes.

**A5. Sentinel × Cluster, e por que a trava pode sumir.** Os dois são formas de rodar o Redis com mais de uma máquina, e resolvem problemas diferentes:
- **Sentinel**: um primário com réplicas, e processos que vigiam o primário; se ele cai, promovem uma réplica (failover). Os dados não são divididos: cada réplica tem tudo.
- **Cluster**: os dados são **divididos** entre vários primários (cada chave cai num pedaço), cada um com suas réplicas, e o próprio cluster faz o failover.
Nos dois, a réplica recebe as escritas de forma **assíncrona** (aula 11.3): o primário responde `OK` ao cliente antes de a réplica ter a escrita. Se ele cai nesse intervalo, a réplica promovida não tem a trava recém-criada, e outra pessoa consegue o mesmo assento no cache. O comando `WAIT` reduz essa janela, mas a documentação do Redis diz que ele não torna o Redis fortemente consistente. Por isso o desenho não tenta deixar o cache perfeito: a garantia é a escrita condicional no banco (A4).
