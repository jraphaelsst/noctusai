# Aula 11.5 — Particionamento (sharding)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Dados distribuídos I: replicação e particionamento |
| Duração-alvo | ~5,9 min de narração (≈ 1.039 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno divide dados entre máquinas e escolhe a chave de partição: sabe o que faz uma boa chave (cardinalidade alta, distribuição uniforme, manter junto o que se consulta junto), compara partição por faixa e por hash (`hash(chave) % N`) e conhece o custo das consultas que atravessam partições; escolhe como gerar identificadores sem o contador do banco (UUID v7, ou 64 bits com o pedaço dentro) e exige um hash estável no roteador. |
| Pré-requisito | Aulas 3.2 (chaves), 3.4 (índices) e 11.1 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V26` [07:01–09:30] (o banco fatiado como uma pizza; cada pedaço é um banco de verdade) e [10:31–29:31] (chave de partição; afinidade, cardinalidade e distribuição; faixa × hash; módulo; partições numeradas a partir de zero; gerador de ID; o problema de mudar o número de partições) e [32:31–34:30] (consulta entre partições, resolvida com cache) · `E1:V12` [29:01–34:30] (o log de eventos usa a mesma conta: hash da chave da partida, resto pelo número de partições, todos os eventos de uma partida na mesma partição e em ordem) · `E1:V27` [15:30] (chave de partição num banco wide-column) · DDIA cap. 6 (partição por faixa e por hash; consultas por chave secundária; *scatter/gather*) · blog público de engenharia do Discord (2017) sobre como guardam mensagens: chave de partição = canal + janela de tempo · documentação do Citus/PostgreSQL (distribuir por `tenant_id`) · blog público de engenharia do Instagram, "Sharding & IDs at Instagram" (2012: id com tempo + número do pedaço + sequência por pedaço) · S3 insight I2-51 · RFC 9562 (2024: UUID versões 4 e 7) · documentação do Python (`hash()` de texto é aleatorizado por processo; `PYTHONHASHSEED`) e do Kafka (partição padrão por murmur2 da chave) |
| Aplicação de referência | mensagens do Discord particionadas por canal (real) · SaaS multi-tenant com a empresa cliente como chave (sim), ver `../../APLICACOES-DE-REFERENCIA.md`. Só o que o blog público conta. |
| Precisão (METODOLOGIA §4) | (1) partição por faixa é comum, não rara (partição por tempo, bancos SQL distribuídos que dividem por faixa); a aula fica neutra entre faixa e hash e ensina a troca (decisão 21 do mapa); (2) módulo é o resto da divisão, explicado como tal; (3) o hash não precisa ser reversível, só determinístico e bem espalhado; (4) aumentar o número de partições muda o destino das chaves e, num log de eventos, quebra a ordem por chave; (5) particionar não exige microsserviços antes: num monólito modular ou num SaaS multi-tenant a chave natural já existe. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): seção "quem dá o número do pedido?" (contador por pedaço colide; UUID v4 × UUID v7 × 64 bits com o pedaço dentro; identificador gerado na aplicação); bloco "Com a IA" (hash embutido não é estável entre processos); pergunta 3 virou cenário de identificador; o caso multi-tenant foi para o exercício |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: a tabela que se parte (≈ 35 s)

**TELA:** padrão P5. Uma tabela "mensagens" com linhas visíveis (canal, autor, texto, data; dados inventados) dentro de um único Banco de dados. A tabela se parte em três fatias, e cada fatia desliza para dentro de um cilindro com o rótulo P0, P1 e P2 (a variante partição). Cada cilindro ganha um pequeno chip de processador e um disco próprios. Rótulo: "nenhum guarda tudo".

**NARRAÇÃO:**
Na aula onze ponto um, o último degrau da escada era a partição entre máquinas. Agora vamos subir nele.
Particionar, ou fazer **sharding**, é cortar os dados em pedaços e colocar cada pedaço num banco diferente, com processador, memória e disco próprios. Pense numa pizza grande cortada em fatias, cada fatia num prato.
**Nenhum banco guarda tudo.** E isso traz a primeira pergunta: se eu quero a mensagem tal, em qual pedaço ela está?

### 2. A chave de partição (≈ 1 min 10 s)

**TELA:** um roteador (um Servidor (API) com o rótulo "roteador") recebe um pedido "mensagens do canal 42". Uma coluna da tabela, "canal", fica acesa: a chave. Três cartões aparecem: "muitos valores diferentes" · "espalha por igual" · "o que se lê junto fica junto". No terceiro, o canal 42, as mensagens dele e as reações dele deslizam juntas para P1. Uma consulta sem a chave ("todas as mensagens do autor Ana") vai para P0, P1 e P2 ao mesmo tempo, com o rótulo "perguntar a todos".

**NARRAÇÃO:**
A resposta é a **chave de partição**: a coluna que decide em qual pedaço cada linha mora. Ela é usada para gravar e para buscar. É a primeira decisão de qualquer particionamento, e a mais difícil de mudar depois.
Uma boa chave tem três qualidades.
**Muitos valores diferentes.** Particionar por "ano" dá meia dúzia de valores; particionar por "canal" dá milhões.
**Espalha a carga por igual**, sem um pedaço recebendo quase tudo.
E **mantém junto o que se lê junto.** Se o canal mora num pedaço, as mensagens dele e as reações a elas também devem morar nesse pedaço. Assim a tela de um canal fala com um banco só.
Toda consulta que **não** usa a chave precisa perguntar a todos os pedaços e juntar as respostas. Com três pedaços, isso incomoda. Com cem, isso dói.

### 3. Faixa × hash (≈ 1 min 20 s)

**TELA:** dois quadros. À esquerda, "por faixa": P0 = "jan", P1 = "fev", P2 = "mar", com uma consulta "pedidos de 10 a 20 de fev" indo direto a P1. À direita, "por hash" (padrão P8): uma máquina com a etiqueta `hash(chave) % 3` recebe o ponto de dado "canal 42", gira e solta o ponto em P2; o mesmo ponto entra de novo, e de novo cai em P2. Um quadro-negro pequeno mostra "10 % 3 → 10 = 3 × 3 + **1** → P1". Por fim, a consulta "fev" no quadro da direita vai para P0, P1 e P2.

**NARRAÇÃO:**
Existem dois jeitos clássicos de dividir.
**Por faixa.** Cada pedaço guarda um intervalo da chave: janeiro num, fevereiro no outro, março no terceiro. A vantagem é grande: uma busca por intervalo, como "pedidos entre dez e vinte de fevereiro", vai direto a um pedaço só. Partir por tempo é muito comum, em pedidos, em métricas, em registros de acesso.
**Por hash.** Você passa a chave por uma função de hash, que transforma qualquer valor num número grande, e pega o **resto da divisão** desse número pelo número de pedaços. Esse resto é o pedaço. Um exemplo com números pequenos: dez dividido por três dá três e sobra um. A linha vai para a partição um. Como o resto vai de zero a dois, os pedaços se numeram a partir de zero.
O ponto importante: **a mesma chave sempre cai no mesmo pedaço.** O hash não precisa ser reversível, só precisa dar sempre o mesmo número para a mesma entrada e espalhar bem.
A troca entre os dois é clara. Hash espalha a carga por igual e perde a ordem: a busca por intervalo vira pergunta a todos. Faixa mantém a ordem e arrisca concentrar a carga num pedaço só, como você vai ver na próxima aula.

### 4. Exemplo real: as mensagens do Discord (≈ 50 s)

**TELA:** um canal genérico de chat com mensagens rolando. A chave aparece como uma etiqueta com duas partes coloridas: "canal" + "janela de dias". O canal 42 se divide em vários pedaços, um por janela, e cada pedaço cai numa partição por hash. Ao lado, um segundo quadro: uma loja de software para empresas, com a etiqueta "empresa_id" presa em todas as tabelas, e cada empresa caindo inteira numa partição.

**NARRAÇÃO:**
O Discord contou no blog de engenharia como guarda mensagens. A chave de partição junta duas coisas: o **canal** e uma **janela de tempo** de alguns dias.
Repare como isso combina as duas ideias. Por canal, as mensagens de uma conversa ficam juntas e a tela do canal fala com um pedaço. Pela janela de tempo, um canal muito antigo não vira um pedaço gigante: cada período fica no seu.
Outro caso comum é o software vendido para empresas, em que cada empresa cliente tem os seus dados. Aí a chave natural é o identificador da empresa, que já está em quase todas as tabelas. Repare que você não precisou quebrar o sistema em microsserviços para achar uma boa chave.

### 5. O que você abre mão (≈ 40 s)

**TELA:** três cartões com ✗ na cor de alerta: "consulta sem a chave → perguntar a todos" · "transação entre pedaços → módulo 12" · "contador automático de ID não serve mais → gerador de ID". No fim, `% 3` vira `% 5` e o ponto "canal 42" cai num pedaço diferente, com o rótulo "próxima aula".

**NARRAÇÃO:**
O preço de particionar.
Toda consulta que não usa a chave vira uma pergunta a todos os pedaços, como "os dez posts mais curtidos do sistema". A saída costuma ser calcular de vez em quando e guardar o resultado num cache.
Uma transação que mexe em dois pedaços deixa de ser simples, e isso é assunto do módulo doze.
E se o número de pedaços mudar, o resto da divisão muda junto. É a próxima aula.

### 6. Quem dá o número do pedido? (≈ 1 min 15 s)

**TELA:** dois pedaços, P0 e P1, cada um com o seu contador automático; os dois soltam um pedido com o número "1001", e os dois cartões colidem, na cor de alerta. Depois, três formatos de identificador lado a lado: "UUID v4: 128 bits sorteados" com um índice em árvore recebendo inserções espalhadas por todas as folhas · "UUID v7: horário + sorteio" com as inserções chegando sempre na ponta direita da árvore · "64 bits: horário + número do pedaço + sequência" com o número do pedaço destacado. Um cartão final: "gerado na aplicação = conhecido antes de gravar".

**NARRAÇÃO:**
Com um banco só, o contador automático dava o número de cada pedido. Com dois pedaços, cada um conta sozinho, e os dois criam o pedido mil e um. O identificador passa a nascer fora da sequência do banco. Três jeitos comuns.
O **UUID aleatório**, a versão quatro: cento e vinte e oito bits sorteados, sem coordenação nenhuma. O custo aparece no índice: cada inserção cai num lugar sorteado da árvore, e o índice fica maior e mais lento de manter.
O **UUID versão sete**, padronizado em 2024: começa pelo horário, em milissegundos, e termina com bits sorteados. Continua sem coordenação, e as inserções chegam em ordem, no fim do índice. Para um sistema novo, é uma boa escolha padrão.
E o **identificador de sessenta e quatro bits com o pedaço dentro**, como o do Instagram: horário, número do pedaço e uma sequência local. É menor e diz onde a linha mora.
Um bônus de gerar na aplicação: você sabe o identificador antes de gravar, e uma nova tentativa reenvia o mesmo, sem criar um pedido duplicado.

### 7. Da prática (≈ 45 s)

**TELA:** um log de eventos como uma fileira de slots numerados (a variante log/tópico da Fila), dividido em duas partições. Eventos da partida A, com a mesma cor, caem sempre na partição 0, em ordem; os da partida B, na partição 1. Cada partição tem um consumidor (worker). Ao lado, a escada do 11.1 com o degrau "partição" aceso.

**NARRAÇÃO:**
Um conselho de quem já fatiou bancos: a chave vem da entidade mais importante do sistema, e tudo o que se relaciona com ela vai junto.
E repare que a mesma conta aparece fora do banco. Um log de eventos, como o Kafka, faz o hash do identificador da partida e pega o resto pelo número de partições. Assim todos os eventos de uma partida caem na mesma partição, em ordem. Por isso, aumentar o número de partições depois é delicado: uma partida pode mudar de partição no meio do jogo, e a ordem se perde.
Uma divergência honesta: muita gente trata hash como o padrão e faixa como raridade. Faixa é comum, principalmente por tempo. Escolha pela consulta que mais importa.

### 8. Com a IA (≈ 30 s)

**TELA:** uma janela de conversa genérica gera um roteador de uma linha: "partição = hash(chave) % 4". A palavra "hash" acende na cor de alerta: o mesmo "cliente 42" cai em P1, o programa reinicia, e ele cai em P3. A linha é trocada por "hash estável (MD5, MurmurHash)", e o cliente 42 fica em P1 depois de reiniciar.

**NARRAÇÃO:**
A IA escreve o roteador em uma linha: o hash da chave, e o resto pelo número de pedaços. Confira qual hash ela usou.
Em várias linguagens, como o Python, o hash embutido de um texto muda a cada execução, de propósito, por segurança. O mesmo cliente cairia num pedaço diferente depois de reiniciar. O roteador precisa de um hash estável, como o MD5 ou o MurmurHash. E confira se ela não deixou o contador automático do banco gerando os identificadores.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: particionar divide os dados entre máquinas, e a chave decide onde cada linha mora. Faixa mantém a ordem; hash espalha a carga. Toda consulta sem a chave pergunta a todos.
Na próxima aula: quando um pedaço recebe tudo, e como mudar o número de pedaços.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Com quatro partições por hash, a chave cujo hash é 27 vai para qual partição? Mostre a conta.
2. Você precisa buscar "todos os pedidos de uma semana" com frequência. Partição por faixa de data ou por hash do id do pedido? Qual o risco da sua escolha?
3. Depois de particionar a loja em dois pedaços, o suporte recebe dois pedidos diferentes com o mesmo número, 1001. Por que isso aconteceu, e que identificador você usaria? Por que não simplesmente um UUID aleatório?

<details><summary>Respostas</summary>

1. 27 dividido por 4 dá 6 e sobra 3: partição 3 (as partições vão de 0 a 3).
2. Por faixa de data: a busca vai a um pedaço só (ou poucos). O risco é concentrar as escritas no pedaço mais recente (hot spot, próxima aula). Por hash, a carga espalha, mas a busca da semana pergunta a todos os pedaços.
3. Cada pedaço manteve o próprio contador automático, e os dois chegaram a 1001. O identificador precisa nascer fora do contador: UUID versão 7 (sem coordenação e em ordem de tempo) ou um identificador de 64 bits com o número do pedaço dentro. O UUID aleatório (versão 4) também evita a colisão, mas espalha as inserções pelo índice inteiro, que fica maior e mais lento.
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. Para três apps (um de chat, uma loja virtual e um app de agendamento de clínica), escolha a chave de partição. Para o app de agendamento, vendido a várias clínicas, pense primeiro no identificador da clínica, a chave natural de um sistema multi-tenant. Para cada um, diga: quantos valores diferentes ela tem (ordem de grandeza), o que fica junto com ela e **uma** consulta importante que passaria a perguntar a todos os pedaços.
2. Faixa ou hash? Para cada app, escolha e diga o que você ganha e o que paga.
3. Com a IA que você usa (no curso, o Claude Code serve de exemplo): peça um script curto que distribua cem mil chaves inventadas em quatro partições por `hash(chave) % 4`, com um hash estável (não a função de hash embutida da linguagem), e imprima quantas caíram em cada uma. Depois distribua as mesmas chaves por faixa de data, com 80% delas no último mês (valores de exemplo). Compare os dois histogramas. Antes de rodar, escreva o que você espera ver.

## Frase-resumo

> **Particionar divide os dados entre máquinas, e a chave decide onde cada linha mora. Faixa mantém a ordem; hash espalha a carga. Toda consulta sem a chave pergunta a todos.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Partição (*shard*) | um pedaço dos dados, guardado numa máquina (ou grupo de réplicas) própria |
| Chave de partição | a coluna que decide em qual partição cada linha mora |
| Cardinalidade | quantos valores diferentes uma coluna tem |
| Partição por faixa | cada partição guarda um intervalo contínuo da chave (de A a F, janeiro) |
| Partição por hash | a partição é o resto da divisão do hash da chave pelo número de partições |
| Módulo (`%`) | o resto de uma divisão: 10 % 3 = 1 |
| Roteador | a parte do sistema que calcula em qual partição está cada chave |
| Consulta entre partições (*scatter/gather*) | perguntar a todas as partições e juntar as respostas |
| Multi-tenant | um mesmo sistema servindo várias empresas clientes, cada uma com os seus dados |
| UUID v4 | identificador de 128 bits quase todo sorteado; não precisa de coordenação, mas espalha as inserções pelo índice |
| UUID v7 | identificador de 128 bits que começa pelo horário (padrão RFC 9562, de 2024); sem coordenação e em ordem de tempo |
| Hash estável | função de hash que dá o mesmo número para a mesma entrada em qualquer processo e máquina (MD5, MurmurHash) |
