# Aula 15.6 — Projeto: venda de ingressos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~11,7 min de narração (≈ 2.042 palavras a ~175 palavras/min; sem teto de tempo, decisão do dono 2026-12-15), mais as pausas de interação; inclui a seção "Aprofundando" (≈ 1.012 palavras) e a seção "Com a IA" (≈ 270 palavras) |
| Objetivo | Ao final, o aluno lida com concorrência extrema: admite a multidão em lotes numa sala de espera, segura o assento fora do banco com uma trava atômica que expira (TTL) e só é liberada por quem a criou, calcula o custo da própria sala de espera e o ritmo do portão (controle de admissão), e deixa o banco como a barreira final, com escrita condicional e estorno para a corrida entre o fim da trava e o pagamento. |
| Pré-requisito | Aula 15.5 · 6.6 (cache e TTL) · 7.2 (redundância e failover) · 7.5 (idempotência) · 12.1 (corrida e a camada do banco) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V17` (inteiro; em especial [33:31–39:00] reserva com TTL de 7 min no cache, [39:00–42:30] e se o cache cair, [42:31–43:00] confirmação por webhook, [43:31–47:31] sala de espera, lotes e sorteio) · `E1:V31` [07:31–08:31] (o pico da abertura de vendas: de milhares de visitas por hora a um milhão de pessoas ao mesmo tempo) · docs do Redis: `SET` com `NX` e `PX`, liberação condicional ao dono com script atômico, Sentinel (failover) × Cluster (sharding) · docs do Postgres (`UPDATE … WHERE … RETURNING`) · mapa v2, decisão #13 e flags da 15.6 · revisão 2026-12-05: caixa de ferramentas #46 (sirva o recurso escasso, não a multidão; limite de entrada por usuário) e #19 (holds com TTL + escrita condicional + estorno); conta da sala de espera nossa |
| Aplicação de referência | Sympla (o app) e a abertura de vendas de grandes shows (a estrutura do caso); na tela, mapa de assentos genérico (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: valor da trava na tela passa de `usuario-7` para um valor único por reserva (`reserva-7f3a`), como pede a documentação do Redis; partes A1–A5 (lei de Little no portão e o custo do prazo; a ficha assinada e a página da fila na CDN; a trava comando por comando, com o script de liberação e a leitura do `redis-cli`; a venda no banco com restrição e estorno idempotente; Sentinel × Cluster e a trava perdida no failover); glossário +2; teste com ponteiros; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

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

### 7. Aprofundando (≈ 5 min 45 s)

**TELA:** o desenho da venda de ingressos, menor, com cinco lupas: sobre o portão (A1), sobre a página da fila na **CDN** (A2), sobre a trava no **Cache** (A3), sobre a escrita no **Banco de dados** (A4) e sobre o primário e a réplica do cache (A5).

**NARRAÇÃO:**
Até aqui, o básico: a sala de espera, a trava com prazo e o banco como barreira final. Agora, vamos fazer as contas do portão e da trava, e ver cada peça comando por comando.

#### A1 — O ritmo do portão é a lei de Little (e o prazo da trava também)

**TELA:** a fórmula da lei de Little (aula 5.4 §2): "**lá dentro = ritmo de entrada × tempo que cada um fica**". Três contas, uma por vez: "**ritmo do portão** = compras simultâneas ÷ tempo de uma compra = 2.000 ÷ 3 min ≈ **670/min**" · "**tempo para esgotar** = compradores ÷ ritmo = 50.000 ÷ 670 ≈ **75 min** · 2 ingressos por pessoa → 25.000 compradores → ≈ **37 min**" · "**carga da sala** = pessoas esperando ÷ intervalo = 10 milhões ÷ 20 s = **500 mil req/s**". Depois, o mapa de assentos com alguns presos por travas abandonadas, e a quarta conta (valores de exemplo): "assentos parados ≈ travas abandonadas/min × prazo · 500 travas/min × 20% × 7 min = **700 assentos**". Uma balança: "prazo menor → libera mais cedo" × "corta quem paga devagar (Pix, 3-D Secure)".

**NARRAÇÃO:**
Na aula, o ritmo do portão saiu de uma conta. Essa conta tem nome: **lei de Little**. Ela diz: quantos estão lá dentro é igual ao ritmo de entrada vezes o tempo que cada um fica.
Na sala de espera, você conhece dois desses números e calcula o terceiro, o ritmo.
O ritmo do portão é o número de compras simultâneas que o sistema aguenta, dividido pelo tempo de uma compra. Duas mil divididas por três minutos: umas seiscentas e setenta pessoas por minuto.
O tempo para esgotar é o número de compradores dividido por esse ritmo. Com cinquenta mil ingressos e um por pessoa, uns setenta e cinco minutos. Se cada pessoa compra dois em média, bastam vinte e cinco mil compradores: uns trinta e sete minutos.
A carga da própria sala de espera é o número de pessoas esperando dividido pelo intervalo entre perguntas. Dez milhões divididos por vinte segundos: quinhentas mil requisições por segundo.
E a mesma lei mede o **custo do prazo da trava**. Assentos parados por travas abandonadas são, em média, travas abandonadas por minuto vezes o prazo.
Um exemplo, com valores inventados: quinhentas travas por minuto, vinte por cento abandonadas, prazo de sete minutos. Quinhentas vezes zero vírgula dois vezes sete: **setecentos assentos** presos, em média, sem ninguém pagar.
Prazo menor libera o assento mais cedo, mas corta quem paga devagar, com Pix ou com a verificação extra do cartão. É um trade-off com número.

#### A2 — A sala de espera barata: página estática, um número público e a ficha assinada

**TELA:** quatro passos, um por vez. "1. página da fila **estática**, na CDN (aula 6.7)". "2. ficha assinada": um cartão com "posição sorteada · id da conta · validade" e, embaixo, um código "HMAC(conteúdo, segredo)"; alguém troca a posição na ficha, e o código não bate (✗, P14). "3. um único número público": "admitindo até a posição N", guardado por alguns segundos na CDN; dez milhões de telas leem o mesmo arquivo e comparam com a própria ficha. Nota em letra menor: "desenho nosso, para ensinar a ideia; cada fornecedor implementa à sua maneira". "4. na vez": o portão confere assinatura e prazo **sem consultar o banco** e deixa entrar; uma ficha repassada para outra conta e uma ficha usada pela segunda vez são recusadas.

**NARRAÇÃO:**
Como dez milhões de telas perguntam "é a minha vez?" sem chegar ao seu servidor? Em quatro passos.
Um: a página da fila é **estática**, e sai da CDN.
Dois: cada pessoa recebe, ao entrar, uma **ficha assinada**, com a posição sorteada, o identificador da conta e um prazo de validade. Assinada quer dizer o seguinte: o servidor calcula um código a partir do conteúdo da ficha e de um segredo que só ele tem. Um jeito comum de fazer isso se chama HMAC. Quem alterar a posição na ficha não consegue refazer o código sem o segredo.
Três: o portão publica **um único número**: "admitindo até a posição N". Esse número é o mesmo para todos, então a CDN o guarda por alguns segundos. A página só compara esse número com a posição da própria ficha. Dez milhões de perguntas viram leituras de um arquivo em cache.
Esse é um desenho nosso, para ensinar a ideia. Cada fornecedor de sala de espera implementa à sua maneira.
Quatro: na vez da pessoa, o portão confere a assinatura e o prazo da ficha **sem consultar o banco**, e deixa entrar. Como a ficha é presa à conta e tem prazo curto, ela não serve para revender a vez, nem para ser usada duas vezes.

#### A3 — A trava no Redis, comando por comando

**TELA:** um terminal do `redis-cli`:

```
> SET assento:A12 reserva-7f3a NX PX 420000
OK
> SET assento:A12 reserva-91bc NX PX 420000
(nil)
> PTTL assento:A12
(integer) 401233
```

Etiquetas: "`NX` = só grava se não existir" · "`PX 420000` = expira em 420.000 ms = 7 min" · "`OK` = você segurou · `(nil)` = alguém já tem" · "`PTTL` = ms que faltam · `-2` = a chave não existe mais". O valor `reserva-7f3a` ganha um balão: "id único da **reserva**, não da pessoa → duas abas, tentativa velha em voo". Depois, a liberação:

```
EVAL "if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('del', KEYS[1]) else return 0 end" 1 assento:A12 reserva-7f3a
```

com "`1` = apagou, era sua · `0` = expirou ou é de outra reserva" e a etiqueta "script recomendado pela documentação do Redis, rodado de forma atômica". Por fim, linhas de vida (P13) do jeito errado: `GET` no código → a trava expira → outra pessoa pega o A12 → `DEL` apaga a trava dela (✗, P14).

**NARRAÇÃO:**
Agora, a trava no Redis, comando por comando.
Para segurar o assento, o comando é SET, com a chave do assento, o valor da reserva e duas opções. **NX** quer dizer: só grave se a chave não existir. **PX** com quatrocentos e vinte mil quer dizer: expire em quatrocentos e vinte mil milissegundos, sete minutos.
No terminal do Redis, a resposta é OK, você segurou, ou nil, alguém já tem o assento.
Repare no valor gravado: é um **identificador único da reserva**, não só o da pessoa. A mesma pessoa pode ter duas abas abertas, ou uma tentativa velha ainda em andamento. É o valor que prova qual reserva é a dona.
O comando PTTL mostra quantos milissegundos faltam. Se a chave não existe mais, ele devolve menos dois.
Para soltar a trava, a documentação do Redis recomenda um pequeno script, que o próprio Redis roda de forma atômica: se o valor da chave for o meu, apague; senão, não faça nada. Ele devolve um, se apagou, porque a trava era sua. E zero, se não, porque expirou ou já é de outra reserva.
E por que não ler no seu código e depois apagar? Porque, entre as duas operações, a trava pode expirar, outra pessoa pega o assento, e o seu apagar levaria a trava dela.

#### A4 — A venda no banco: condição, restrição e estorno idempotente

**TELA:** o comando:

```sql
UPDATE assentos
   SET status = 'vendido', pedido_id = 123
 WHERE evento_id = 9 AND assento = 'A12' AND status = 'disponivel';
```

Duas saídas: "`UPDATE 1` → vendido para este pedido ✓" · "`UPDATE 0` → alguém comprou antes → caminho escrito de antemão (aula 12.8 §3): estornar + avisar 'o assento foi vendido enquanto seu pagamento era confirmado'". Depois, uma tabela de vendas com o cadeado "`UNIQUE (evento_id, assento)`" e a etiqueta "segunda barreira (aula 12.1 §4)". Por fim, a confirmação do pagamento chega duas vezes; o estorno leva a etiqueta "chave = id do pagamento" e só acontece uma vez (aula 7.5 §3–§4).

**NARRAÇÃO:**
A venda no banco é a escrita condicional da tela: marque o assento como vendido para este pedido, **só se** o status ainda for disponível.
"UPDATE um" quer dizer: vendido para este pedido.
"UPDATE zero" quer dizer: alguém comprou antes. Aí começa o caminho que você escreveu de antemão: estornar o pagamento e avisar "o assento foi vendido enquanto seu pagamento era confirmado".
E vale uma segunda barreira: uma regra de unicidade numa tabela de vendas, para o par evento e assento. Ela recusa a segunda venda mesmo que algum código esqueça a condição.
O estorno também precisa ser idempotente. A confirmação do pagamento pode chegar duas vezes. Então o estorno usa o identificador do pagamento como chave, para nunca devolver o dinheiro duas vezes.

#### A5 — Sentinel × Cluster, e por que a trava pode sumir

**TELA:** lado a lado (P7). À esquerda, "Sentinel": um primário com duas réplicas, cada uma com **todos** os dados, e três vigias em volta; o primário cai e os vigias promovem uma réplica. À direita, "Cluster": três primários, cada um com um **pedaço** das chaves e as suas réplicas; o próprio cluster promove uma réplica quando um primário cai. Embaixo dos dois, linhas de vida (P13): o cliente grava a trava; o primário responde `OK`; a cópia para a réplica ainda está a caminho (etiqueta "assíncrona, aula 11.3") quando o primário cai; a réplica promovida não tem a trava (✗ "trava perdida", P14). Um cartão: "`WAIT` reduz a janela · documentação do Redis: não torna o Redis fortemente consistente". Por fim, a escrita condicional da A4 acende: "a garantia é o banco".

**NARRAÇÃO:**
Por último, por que a trava pode sumir, e a diferença entre Sentinel e Cluster.
Os dois são formas de rodar o Redis com mais de uma máquina, e resolvem problemas diferentes.
No **Sentinel**, há um primário com réplicas, e processos que vigiam o primário. Se ele cai, os vigias promovem uma réplica. Os dados não são divididos: cada réplica tem tudo.
No **Cluster**, os dados são **divididos** entre vários primários. Cada chave cai num pedaço. Cada primário tem as suas réplicas, e o próprio cluster faz o failover.
Nos dois, a réplica recebe as escritas de forma **assíncrona**. O primário responde OK ao cliente antes de a réplica ter a escrita. Se ele cai nesse intervalo, a réplica promovida não tem a trava recém-criada, e outra pessoa consegue o mesmo assento no cache.
Existe um comando, o WAIT, que espera as réplicas confirmarem e reduz essa janela. Mas a própria documentação do Redis diz que ele não torna o Redis fortemente consistente.
Por isso o desenho não tenta deixar o cache perfeito. A garantia é a escrita condicional no banco.

### 8. Com a IA (≈ 1 min 35 s)

#### IA1 — o básico com a IA

**TELA:** um terminal do Claude Code, o exemplo do curso, com a etiqueta "qualquer assistente serve". O pedido, em texto: "Venda de ingressos de um show: 10 milhões de pessoas querem 50 mil ingressos. Qual é o desenho, e onde está a garantia de que ninguém compra o mesmo assento?" A resposta da IA, curta: "sala de espera que admite em lotes · trava do assento com prazo no Redis · venda confirmada no banco, com condição · mapa de assentos atualizado em tempo real, por WebSocket, para todas as telas". Ao lado, o cartão "confira": "serve o recurso escasso, não a multidão? ✓" · "a garantia está no banco, não na trava? ✓" · "mapa em tempo real para milhões de telas? ✗ tela lê cópia; a decisão lê a fonte".

**NARRAÇÃO:**
Agora, a aula inteira feita com uma IA. O exemplo do curso é o Claude Code, mas qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Passe os números do show e peça o desenho, e onde está a garantia de que ninguém compra o mesmo assento.
Ela devolve: sala de espera em lotes, trava com prazo no Redis, venda confirmada no banco com condição. E um extra: o mapa de assentos atualizado em tempo real para todas as telas.
Confira com a aula. As três peças estão certas, e a garantia está no banco. Mas o extra custa caro e não protege nada. Lembre o conselho da prática: **decisão lê a fonte da verdade; tela lê cópia**.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. O pedido: "Agora escreva a trava e a liberação no Redis e a venda no Postgres, e calcule o ritmo do portão com 2.000 compras simultâneas de 3 minutos cada." A resposta da IA aparece, e quatro trechos ganham marca de falha (P14), um por vez, cada um com a correção ao lado: "`GET` para ver se está livre, depois `SET`" → "`SET assento:A12 reserva-7f3a NX PX 420000` (A3)" · "liberar com `DEL`, sem conferir o dono" → "script que só apaga se o valor for o seu (A3)" · "`UPDATE … SET status='vendido'` sem `AND status='disponivel'`" → "condição no `WHERE` + conferir as linhas alteradas (A4)" · "ritmo: 2.000 × 3 = 6.000 por minuto" → "2.000 ÷ 3 ≈ 670 por minuto (lei de Little, A1)".

**NARRAÇÃO:**
Agora, o aprofundado. Peça o código da trava e da venda, e a conta do portão. Revise com as partes do Aprofundando. Quatro erros típicos aparecem nesse nível, um por camada e um na conta.
Na trava, ela costuma consultar se o assento está livre e só depois gravar: duas pessoas passam pela consulta juntas. O SET com NX e prazo, da parte A3, faz as duas coisas numa só.
Na liberação, ela costuma apagar a chave sem conferir o dono. Use o script da parte A3.
Na venda, ela costuma marcar "vendido" sem a condição "só se ainda disponível", ou sem olhar quantas linhas mudaram. É ali que o estorno da Ana deveria começar.
E, na conta, ela multiplica em vez de dividir. Pela lei de Little, o ritmo é duas mil compras divididas por três minutos: umas seiscentas e setenta pessoas por minuto, não seis mil.

### 9. Fechamento (≈ 15 s)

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
