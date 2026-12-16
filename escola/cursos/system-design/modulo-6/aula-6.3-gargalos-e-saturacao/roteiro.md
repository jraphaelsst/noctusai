# Aula 6.3 — Gargalos e saturação

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · Desempenho |
| Duração-alvo | ~10,0 min de narração (≈ 1.746 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação; por bloco: básico, Da prática e fechamento 763 · Aprofundando 709 · Com a IA 274 |
| Objetivo | Ao final, o aluno acha o recurso que satura primeiro, olhando utilização, saturação e erros de cada recurso (incluindo os esquecidos: conexões com o banco, processos, travas), e sabe que cada correção move o gargalo para a próxima peça; desconfia da média da máquina (núcleo a 100% numa CPU a 25%) e sabe que, quando faltam conexões com o banco, subir o limite quase sempre piora. |
| Pré-requisito | Aulas 6.1 e 6.2 · Aula 3.4 (índices) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V33` [03:30–05:00] (o banco como elo mais fraco: limite de conexões, fila, timeout no front) · `E1:V32` [12:30–13:01] (depois de abrir a camada web, o banco é quem não aguenta) · `E1:V04` [07:31–08:00] (leituras caras competem com as escritas por memória, CPU, conexões e disco) · `E1:V26` [01:00–04:02] (as dores do crescimento descendo de camada) · DDIA cap. 1 · S3 L05; insights I2-44, I2-48 · método USE (Brendan Gregg) · teoria de filas, modelo M/M/1 (espera na fila = ρ/(1−ρ) × tempo de serviço) · documentação do PostgreSQL e wiki "Number Of Database Connections" (mais conexões que núcleos e discos aumentam a disputa) · PgBouncer (intermediário de conexões) |
| Aplicação de referência | o clone sob teste de carga, real (clone); a busca com `LIKE '%…%'` multiplicada pela carga (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; correspondem a P9, P6 e P12 do banco `banco-de-perguntas.md` (15 perguntas com gabarito e ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" A1 (onde olhar cada recurso: comandos e o que ler), A2 (espera na fila × tempo de resposta, reconciliando com a 5.4), A3 (quantas conexões o banco precisa: Little, ponto de partida, intermediário); glossário +2; exercício aponta para A1; narração sem mudança (848 palavras) · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** padrão "um quadro que cresce" (P1): o título "arquitetura atual" em tinta e, embaixo, **Cliente** → **Servidor (API)** → **Banco de dados**. Pontos de dado entram cada vez mais rápido. O mostrador de latência sobe e aparecem os primeiros ✗.

**NARRAÇÃO:**
Você roda um teste de carga no clone. A partir de certo ponto, a latência dispara e os erros começam.
A pergunta não é "o sistema está lento?". A pergunta é: **qual recurso acabou primeiro?**
Esse recurso tem nome. É o **gargalo**. E achar o gargalo antes de mexer em qualquer coisa economiza dinheiro e semanas de trabalho no lugar errado.

### 2. Gargalo, utilização e saturação (≈ 1 min 35 s)

**TELA:** uma ampulheta: a parte de cima cheia de pontos, o gargalo estreito deixando passar um de cada vez. Depois, ao lado da peça **Servidor (API)**, uma lista de recursos com uma barrinha de uso cada: "CPU", "memória", "disco", "rede", "conexões com o banco", "processos", "travas". Por fim, três rótulos por recurso: "utilização", "saturação", "erros". Depois, a barrinha "CPU 25%" se abre em quatro núcleos: um a 100% com o halo de alerta, três quase vazios (valores de exemplo).

**NARRAÇÃO:**
O gargalo é o recurso que limita a vazão do sistema inteiro. Como o gargalo da ampulheta: não importa quanta areia há em cima, passa o que o gargalo deixa.
E recurso não é só processador e memória. É também disco, rede, e os que todo mundo esquece: as conexões com o banco, os processos que atendem pedidos, as travas numa tabela.
Para cada recurso, olhe três coisas.
A **utilização**: quanto do tempo ele está ocupado.
A **saturação**: quanto trabalho está esperando porque ele está ocupado. É a fila na frente dele.
E os **erros**: pedidos recusados, conexões negadas, tempo esgotado.
Esse jeito de olhar tem nome, **método USE**, das iniciais em inglês. O recurso com fila crescendo é o gargalo. A utilização mostra que ele está ocupado; a saturação mostra que ele já não dá conta.
E cuidado com a média, de novo. Um painel diz que o processador está em vinte e cinco por cento. Mas a máquina tem quatro núcleos, e o app roda num processo só, que usa um núcleo. Esse núcleo está em cem por cento, e o app não aguenta mais nada. Uma média de um minuto também esconde picos de poucos segundos. Olhe cada núcleo, e olhe a fila.

### 3. Por que cem por cento é tarde demais (≈ 40 s)

**TELA:** um gráfico: eixo horizontal "utilização", eixo vertical "espera na fila (em tempos de serviço)". Três pontos marcados: "50% → 1×", "80% → 4×", "90% → 9×". A curva sobe quase na vertical perto de 100%. Rótulo pequeno: "modelo simples de fila".

**NARRAÇÃO:**
Um recurso não vai bem até cem por cento e depois quebra. A espera começa a crescer muito antes.
Num modelo simples de fila, a cinquenta por cento de utilização, cada pedido espera, em média, o tempo de um atendimento. A oitenta por cento, espera quatro. A noventa, nove.
Repare: o tempo de cada atendimento quase não mudou. O que cresceu foi a espera.
Por isso se planeja com folga. E por isso a cauda da aula anterior é a primeira a sentir: ela é feita das esperas.

### 4. O halo que desce (≈ 1 min 40 s)

**TELA:** de volta à "arquitetura atual" (P1 + P2). O **Servidor (API)** ganha o halo de alerta, rótulo "CPU 100%". Duas cópias do Servidor entram ao lado dele. O halo pula para o **Banco de dados**, rótulo "conexões: 100/100" (valores de exemplo), com uma fila de pontos na frente. Um cartão faz a conta: "3 servidores × 50 conexões cada = 150 conexões pedidas · limite do banco = 100" (valores de exemplo); ao lado, a tentação "subir o limite para 300" ganha um ✗ (P14) com o nome "mais disputa pelos mesmos núcleos". Uma seta de volta ao Cliente ganha um ✗ com a palavra "timeout". Depois, dentro do banco, aparece a consulta "WHERE nome LIKE '%pizza%'" com o rótulo "varre a tabela inteira" e um contador "× 1.000 por segundo" (valores de exemplo).

**NARRAÇÃO:**
Agora siga a carga pelo desenho. Primeiro, o processador do servidor do app chega a cem por cento. Você coloca mais servidores. Resolvido?
O gargalo não sumiu. Ele **desceu**. Agora são três servidores mandando consultas para o mesmo banco. O banco tem um limite de conexões simultâneas. Quando ele enche, os pedidos fazem fila, o app fica esperando, e o cliente recebe tempo esgotado.
Faça a conta. Cada servidor do app abriu um grupo de cinquenta conexões. Três servidores pedem cento e cinquenta, e o banco aceita cem.
A tentação é subir o limite do banco. Quase sempre piora: mais conexões disputando os mesmos núcleos e o mesmo disco deixam cada consulta mais lenta. O caminho é o contrário: grupos menores, um intermediário que compartilha poucas conexões entre todos os servidores, e consultas mais curtas, que devolvem a conexão mais cedo.
Uma consulta que era inofensiva vira o problema. Uma busca com "LIKE" e porcentagem no começo varre a tabela inteira. Com dez usuários, ninguém percebe. Com mil buscas por segundo, ela come o processador do banco.
Ela tem conserto, com um índice feito para texto, que o curso mostra no módulo de modelos de dados. Mas antes alguém precisa medir e descobrir que o problema é ela.
É a regra desta aula: **cada correção move o gargalo para a próxima peça**. Escalar é seguir o halo.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato: "folga: paga por máquina parada". No outro: "sem folga: a cauda explode no pico".

**NARRAÇÃO:**
Folga custa dinheiro: trabalhar a cinquenta por cento é pagar por metade da máquina parada na maior parte do tempo.
Trabalhar perto do limite é barato até o primeiro pico, quando a fila cresce e a cauda explode. Quanto de folga manter é uma decisão de negócio, feita com os números do módulo cinco.

### 6. Da prática (≈ 45 s)

**TELA:** a peça **Banco de dados** no centro. Em volta dela, quatro etiquetas acendem: "atomicidade", "isolamento", "índices", "travas". Duas setas chegam ao mesmo tempo, "leitura cara" e "escrita", e disputam os mesmos recursos: "memória", "CPU", "conexões", "disco".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: quando o sistema cresce, **olhe para o banco primeiro**. Ele é o elo mais caro da cadeia. Cada operação paga atomicidade, isolamento, índices e travas, e o número de conexões é limitado.
E uma leitura cara não atrapalha só a si mesma. Ela disputa memória, processador, conexões e disco com as escritas, e o carrinho de compras fica lento por causa de uma tela de vitrine.
Mas olhar primeiro não é concluir antes. Às vezes o gargalo está no app. Meça cada recurso e só então mexa.

### 7. Aprofundando (≈ 4 min 5 s)

**TELA:** o título "Aprofundando" entra, com três cartões numerados: "A1 · onde olhar cada recurso", "A2 · espera × tempo de resposta", "A3 · quantas conexões o banco precisa".

**NARRAÇÃO:**
Até aqui, o básico. Agora, o como fazer.
Onde olhar cada recurso, e o que ler em cada saída. Por que esta aula e a aula cinco ponto quatro mostram números diferentes para a mesma fila. E quantas conexões o banco precisa de verdade.

#### A1 — Onde olhar cada recurso, e o que ler na saída

**TELA:** um terminal com o rótulo "Linux (onde o clone roda: contêiner ou servidor)". Uma tabela se monta linha a linha; cada linha se acende quando a narração chega nela:

| Recurso | Comando | Utilização | Saturação (a fila) | Erros |
|---|---|---|---|---|
| Processador, por núcleo | `top` e aperte `1` (ou `htop`, ou `mpstat -P ALL 1`) | o uso de **cada** núcleo, não só o total | `vmstat 1`, coluna `r`: processos esperando núcleo; se fica acima do número de núcleos, há fila | — |
| Memória | `free -m` | memória usada | `vmstat 1`, colunas `si` e `so`: troca com o disco acontecendo agora; deveria ser zero | processo morto por falta de memória (no registro do sistema, *out of memory*) |
| Disco | `iostat -x 1` | `%util` | `aqu-sz` (em versões antigas, `avgqu-sz`): pedidos na fila do disco; `r_await` e `w_await`: espera em milissegundos | erros de leitura e escrita no registro do sistema |
| Contêiner | `docker stats` | CPU % (100% = **um** núcleo; num contêiner com 4 núcleos, o máximo é 400%) e memória usada ÷ limite | — | contêiner reiniciado |
| Conexões com o banco (PostgreSQL) | `SHOW max_connections;` (o padrão é 100) e `SELECT state, count(*) FROM pg_stat_activity GROUP BY state;` | conexões abertas ÷ limite | pedidos do app esperando uma conexão livre do grupo (aparece no registro ou nas métricas da biblioteca do grupo) | a mensagem `sorry, too many clients already` e tempo esgotado ao pedir conexão |
| Travas (PostgreSQL) | `SELECT wait_event_type, count(*) FROM pg_stat_activity WHERE state = 'active' GROUP BY 1;` | — | consultas com `wait_event_type = Lock`: esperando uma trava | `deadlock detected` no registro |

**NARRAÇÃO:**
Os comandos da tela são do Linux, que é onde o clone roda, num contêiner ou num servidor. Para cada recurso, você procura as três coisas do método USE: utilização, saturação e erros.
Processador: rode `top` e aperte a tecla um. Ele mostra o uso de **cada** núcleo, e não só o total. A fila aparece no `vmstat`, na coluna `r`: são processos esperando um núcleo livre. Se esse número fica acima do número de núcleos, há fila.
Memória: `free` mostra quanto está em uso. A saturação aparece de novo no `vmstat`, nas colunas `si` e `so`. Elas mostram a máquina trocando memória com o disco agora mesmo. O normal é zero. E o erro é o sistema matar um processo por falta de memória. Isso fica no registro do sistema, com as palavras *out of memory*.
Disco: `iostat` com a opção `-x`. A utilização é a coluna `%util`. A fila é a coluna `aqu-sz`, os pedidos esperando o disco, e as colunas `await` dizem quantos milissegundos cada um esperou.
Num contêiner, `docker stats`. Atenção à conta: cem por cento é **um** núcleo. Num contêiner com quatro núcleos, o máximo é quatrocentos.
Conexões com o PostgreSQL: `SHOW max_connections` diz o limite. O padrão é cem. E a consulta em `pg_stat_activity` conta as conexões abertas, por estado. O erro clássico é a mensagem "*too many clients already*", ou o tempo esgotado ao pedir uma conexão.
Travas: a mesma tabela, filtrando as consultas ativas. As que aparecem com o tipo de espera `Lock` estão esperando uma trava. E o erro é a palavra *deadlock* no registro: duas transações esperando uma pela outra.

**TELA:** dois cartões. O primeiro: "CPU 25%" numa máquina de 4 núcleos se abre em "núcleo 1: 100% · núcleos 2, 3, 4: 0%". O segundo: uma lista de `pg_stat_activity` com várias linhas `idle in transaction` acesas na cor de alerta, ocupando vagas no limite sem trabalhar.

**NARRAÇÃO:**
Dois cuidados de leitura.
Primeiro: os vinte e cinco por cento de processador de uma máquina com quatro núcleos podem ser um núcleo a cem por cento. É por isso que se olha por núcleo.
Segundo: no `pg_stat_activity`, muitas conexões no estado *idle in transaction*, "parada dentro de uma transação", são conexões presas por uma transação que o app abriu e não fechou. Elas ocupam o limite sem trabalhar.

#### A2 — Espera na fila × tempo de resposta: as duas contas do mesmo modelo

**TELA:** as duas fórmulas do modelo simples de fila (chegadas ao acaso, um atendente; *u* = utilização):
- "espera na fila = u ÷ (1 − u) × tempo de atendimento"
- "tempo de resposta = espera + atendimento = 1 ÷ (1 − u) × tempo de atendimento"

Uma tabela com duas colunas se preenche: "50%: espera 1× · resposta 2×", "80%: 4× · 5×", "90%: 9× · 10×". A coluna "espera" ganha o rótulo "esta aula"; a coluna "resposta", o rótulo "aula 5.4". Uma seta entre as duas: "+ 1× de atendimento".

**NARRAÇÃO:**
Talvez você tenha notado. Esta aula disse que, a cinquenta por cento de utilização, a espera é de um atendimento. A aula cinco ponto quatro disse que, a cinquenta por cento, o tempo dobra.
As duas estão certas. É o mesmo modelo, olhando para duas coisas diferentes.
A **espera na fila** é a utilização dividida por um menos a utilização, vezes o tempo de atendimento. A cinquenta por cento, dá uma vez.
O **tempo de resposta** é a espera mais o próprio atendimento. A cinquenta por cento, dá duas vezes. A noventa, a espera é nove vezes, e o tempo de resposta, dez.
As duas colunas diferem só por aquele atendimento.
Um cuidado: esse modelo é intuição, não previsão exata. Sistemas reais têm vários atendentes e chegadas em rajadas, e a curva muda de lugar. Mas o formato se mantém: plana, e depois quase vertical.

#### A3 — Quantas conexões o banco precisa de verdade

**TELA:** a conta da aula 6.1 reaparece: "conexões em uso = consultas/s × duração". Com valores de exemplo: "1.200/s × 0,008 s ≈ 10 conexões". Um grupo de 12 conexões fica com ✓, "folga para picos". Embaixo, um cartão: "conta ≫ núcleos do banco → suspeite de consulta lenta, não de grupo pequeno".

**NARRAÇÃO:**
A Lei de Little, da aula seis ponto um, responde. Conexões em uso, em média, é igual a consultas por segundo vezes a duração de cada consulta.
Com mil e duzentas consultas por segundo, de oito milissegundos cada, dá cerca de dez conexões ocupadas. Um grupo um pouco maior que isso, para os picos, basta.
Se a conta der muito mais conexões do que o banco tem de núcleos, o problema costuma ser consulta lenta, e não grupo pequeno.

**TELA:** um cartão "ponto de partida (wiki do PostgreSQL, página *Number Of Database Connections*)": "conexões ≈ núcleos do banco × 2 + número de discos", com o rótulo "para medir, não lei". Depois, quatro peças **Servidor (API)**, cada uma com "25", somam "100 = limite padrão". Por fim, uma peça "intermediário de conexões (ex.: PgBouncer)" entra entre os servidores e o **Banco de dados**: muitos fios de um lado, poucos do outro.

**NARRAÇÃO:**
Para o tamanho total, existe um ponto de partida, sugerido no wiki do PostgreSQL: o número de núcleos do banco vezes dois, mais o número de discos. É um ponto de partida para medir, não uma lei.
Com vários servidores do app, some os grupos. Quatro servidores com vinte e cinco conexões cada dão cem. Esse já é o limite padrão do PostgreSQL.
Quando os servidores são muitos, entra um **intermediário de conexões**, como o PgBouncer. Ele fica entre os servidores e o banco. Cada servidor fala com o intermediário, e ele empresta uma das poucas conexões reais só durante cada transação.

### 8. Com a IA (≈ 1 min 35 s)

**TELA:** o título "Com a IA" entra com dois cartões: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". No canto, um lembrete fixo: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula de novo, desta vez feita com um assistente de IA. Aqui, o Claude Code; serve o que você usa.
A IA executa. Quem julga o que ela devolve é você.

#### IA1 — o básico com a IA

**TELA:** o terminal do Claude Code. O pedido aparece digitado:

```
> Explique gargalo, utilização e saturação. O servidor do meu app tem 4 núcleos
> e o painel mostra CPU a 25%. Ele aguenta o dobro da carga?
```

A resposta entra (exemplo plausível, resumido):

```
Gargalo: o recurso que limita a vazão do sistema inteiro.
Utilização: quanto do tempo o recurso está ocupado.
Saturação: trabalho esperando na fila porque o recurso está ocupado.
Com CPU a 25%, há folga para até quatro vezes a carga.
A fila só começa a crescer quando a utilização chega a 100%.
```

O cartão "confira" marca linha a linha: as três definições com ✓; a quarta com ✗ na cor de alerta, "25% pode ser um núcleo a 100% (§2)"; a quinta com ✗, "a espera cresce muito antes: 80% → 4× (§3)".

**NARRAÇÃO:**
Comece pelo básico. Peça as três palavras da aula e faça a pergunta que todo mundo faz: com vinte e cinco por cento de processador, aguenta o dobro?
As três definições batem com a aula.
A quarta linha é a média enganando. Numa máquina de quatro núcleos, vinte e cinco por cento pode ser um núcleo a cem, com o app num processo só. Antes de responder, peça os números por núcleo e a fila.
E a última contraria a curva. A espera começa a crescer muito antes de cem por cento. A oitenta, cada pedido já espera quatro atendimentos.

#### IA2 — aprofundando com a IA

**TELA:** um segundo pedido, com saídas coladas de um teste de carga (valores de exemplo): `vmstat 1` com a coluna `r` em "3"; a contagem do `pg_stat_activity` com "active 12 · idle in transaction 85 · idle 3"; uma linha do registro do app: `sorry, too many clients already`. "> Monte a tabela utilização, saturação e erros e diga qual é o gargalo e o que fazer." A resposta (trecho):

```
Recurso            Utilização   Saturação       Erros
Processador        ...          r = 3 (< 4)     —
Conexões (banco)   100 / 100    pedidos à espera  too many clients
Gargalo: conexões com o banco.
Correção: aumente max_connections para 300 e o grupo de cada servidor para 100.
```

O cartão "confira" marca: a tabela e o gargalo com ✓; a correção com ✗ na cor de alerta, "receita pronta: subir o limite piora (§4)". Embaixo, a pergunta do aluno: "qual medida mostra a causa?", e a linha `idle in transaction 85` se acende: "conexões presas por transação que não fechou (A1)". Ao lado, a conta: "1.200/s × 0,008 s ≈ 10 conexões em uso (A3)".

**NARRAÇÃO:**
Agora, o Aprofundando. Cole as saídas dos comandos e peça a tabela do método USE, com o gargalo.
A tabela sai certa, e rápido. O processador tem fila abaixo do número de núcleos. As conexões estão no limite, com o erro de clientes demais. O gargalo são as conexões.
A correção é o erro mais comum dela: a receita pronta. Aumente o limite, aumente o grupo. Você já sabe que subir o limite costuma piorar: mais conexões disputando os mesmos núcleos.
Pergunte qual medida mostra a causa. Está na saída: oitenta e cinco conexões paradas dentro de uma transação. O app abre a transação e não fecha. E a Lei de Little diz que, com mil e duzentas consultas de oito milissegundos por segundo, umas dez conexões dariam conta.
A IA leu os números depressa. Quem achou a causa foi você.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o gargalo é o recurso com fila. Ache-o olhando utilização, saturação e erros, e lembre que cada correção o empurra para a próxima peça.
Na próxima aula: máquina maior ou mais máquinas.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. No teste de carga, a CPU do banco está em 95%, sem nenhum pedido esperando por ela. Já as conexões com o banco estão em 60%, na média do minuto, mas há pedidos esperando por uma conexão livre. Qual dos dois é o gargalo agora, e por que os 60% não tranquilizam? (→ §2)
2. Você colocou mais três servidores de app e o sistema continua caindo no pico. Qual é o próximo lugar para olhar, e por quê? (→ §4)
3. Três servidores do app, cada um com um grupo de 50 conexões; o banco aceita 100. No pico, chegam erros de conexão recusada. Por que subir o limite do banco para 300 quase sempre não é a correção, e o que fazer? (→ §4, A3)

<details><summary>Respostas</summary>

1. As conexões. Utilização é quanto do tempo o recurso está ocupado; saturação é a fila na frente dele, e é a fila que marca o gargalo. Uma CPU a 95% sem fila ainda está dando conta. E a média de 60% num minuto pode esconder segundos inteiros a 100%, que é exatamente quando a fila se forma. (ver §2)
2. O banco de dados (ou outro recurso compartilhado por todos os servidores, como as conexões com ele): mais servidores de app mandam mais consultas para o mesmo banco, e o gargalo desce para ele. (ver §4)
3. Porque o banco não ganhou núcleos nem disco: 300 conexões disputando os mesmos recursos deixam cada consulta mais lenta, e cada conexão fica presa por mais tempo. O caminho é diminuir os grupos, colocar um intermediário que compartilha poucas conexões entre os servidores e encurtar as consultas, para cada conexão voltar mais cedo. (ver §4 e A3)
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Rode o teste de carga do clone até a latência disparar. Enquanto ele roda, olhe pelo menos quatro recursos: CPU do app (por núcleo, não só a média) e memória do app, CPU do banco e conexões abertas no banco, comparadas com o tamanho do grupo de conexões do clone. Os comandos e o que ler em cada saída estão em A1.
2. Monte uma tabela com uma linha por recurso e três colunas: utilização, saturação (tem fila?) e erros. Marque o gargalo.
3. Com a sua IA: mostre ao Claude Code, ou à IA que você usa, a rota mais lenta e o plano de execução da consulta dela (o `EXPLAIN` da aula 3.4). Peça uma hipótese de por que ela é o gargalo e, antes de aceitar, explique você mesmo a hipótese.
4. Escreva uma linha: se você corrigir esse gargalo, qual peça você espera que vire o próximo?

## Frase-resumo

> **O gargalo é o recurso com fila. Ache-o pela utilização, pela saturação e pelos erros; cada correção o empurra para a próxima peça.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Gargalo | o recurso que limita a vazão do sistema inteiro |
| Utilização | quanto do tempo um recurso está ocupado |
| Saturação | quanto trabalho espera por um recurso ocupado; a fila na frente dele |
| Método USE | olhar, para cada recurso, utilização, saturação e erros (*Utilization, Saturation, Errors*) |
| Limite de conexões | quantas conexões simultâneas o banco aceita; acabar com elas é um gargalo comum, e subir o limite quase nunca é a cura |
| Intermediário de conexões (*connection pooler*) | processo entre os servidores do app e o banco que compartilha poucas conexões reais entre muitos clientes |
| Teste de carga | mandar carga crescente e controlada a um sistema para achar onde ele satura |
| Fila de execução (*run queue*) | processos prontos para rodar esperando um núcleo livre; é a saturação do processador |
| Troca com o disco (*swap*) | quando a memória acaba e o sistema passa páginas para o disco; é a saturação da memória, e deixa tudo muito lento |
