# Aula 3.3 — Transações e ACID na vida real

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Dados: o básico que ninguém pode pular |
| Duração-alvo | ~5,8 min de narração (≈ 1007 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica o problema que cada letra de ACID resolve (falha no meio, dado inválido, acesso simultâneo, perda do que foi confirmado) o que commit e rollback fazem, e onde a transação acaba: o que fica fora do banco (uma fila, um gateway) fica fora dela. Fecha a corrida do saldo e recusa transições de estado inválidas com uma atualização condicional (`UPDATE … WHERE`). |
| Pré-requisito | Aulas 3.1 e 3.2 |
| Fontes (internas, não narradas) | S3 L03 (ACID, commit/rollback; insights I1-23, I1-48) · DDIA cap. 7 (significado preciso de cada letra; o C depende da aplicação; isolamento serializável vs níveis fracos; durabilidade não é absoluta) · S3 part 2 §8 (o C de ACID ≠ o C de CAP) · conhecimento de livro-texto: atualização perdida com leitura-e-escrita sob *read committed*, `SELECT … FOR UPDATE`, transações curtas sem chamada externa · E1, vídeo `E1:V01` [01:30–03:30] (checkout de um monólito numa transação só: atomicidade dando tudo ou nada) · E1, vídeo `E1:V07` [11:01–13:01] (publicar na fila antes do commit; o commit falha e a mensagem já saiu: a fila fica fora da transação) · documentação do PostgreSQL (`UPDATE` em read committed reavalia o `WHERE` na versão nova da linha; contagem de linhas alteradas) · E1, caixa de ferramentas (privada): transição recusada também no banco (máquina de estados, STATE [09:31–21:01]) |
| Aplicação de referência | transferência via Pix, real (ver `../../APLICACOES-DE-REFERENCIA.md`). Simplificação declarada na aula: as duas contas no mesmo banco. Pix entre instituições atravessa sistemas e fica para as aulas 12.7 (escrita dupla e caixa de saída) e 12.8 (saga). Da prática: checkout de loja num banco só (pedido, estoque, pagamento) e cadastro com e-mail de boas-vindas, simulados. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "Da prática" trocado pelo checkout numa transação só e por onde a transação acaba (fila e gateway fora da moldura); objetivo novo da GRADE; teste e exercício ajustados. · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): atualização condicional (`UPDATE … WHERE saldo >= 80`, 1 linha × 0 linhas) como forma concreta de fechar o isolamento; seção nova "a mesma ideia nas mudanças de estado" (pedido cancelado não vira pago; aponta para o módulo 13); bloco novo "Com a IA" (ler-conferir-gravar; chamada externa com a transação aberta; teste com dois pedidos simultâneos); teste e exercício ajustados |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** uma transferência Pix de "R$ 100,00" (valores de exemplo) da conta A para a conta B, as duas na peça Banco de dados. Duas operações aparecem em sequência: "tirar 100 de A" e "pôr 100 em B". A primeira acontece; o saldo de A cai. Entre as duas, a peça Servidor (API) fica cinza, com o rótulo de alerta "servidor caiu". O dinheiro fica parado no meio, sem dono.

**NARRAÇÃO:**
Você faz um Pix de cem reais. Para o sistema, isso são pelo menos duas operações: tirar cem reais da sua conta e colocar cem reais na conta de quem recebe.
Agora imagine que o servidor cai bem no meio, entre a primeira e a segunda.
O dinheiro saiu da sua conta e não chegou a lugar nenhum. É para impedir isso que existe a **transação**.

### 2. O conceito: transação, commit e rollback (≈ 35 s)

**TELA:** as duas operações entram numa caixa com o rótulo "transação". Dois finais possíveis saem dela: "COMMIT", com as duas operações valendo; e "ROLLBACK", com as duas desfeitas e os saldos voltando ao valor de antes. No canto, uma nota pequena: "aqui: as duas contas no mesmo banco".

**NARRAÇÃO:**
Uma **transação** é um grupo de operações que o banco trata como uma unidade.
Você abre a transação, faz as operações e, no final, pede o **commit**: "confirme tudo". Se algo dá errado no meio, acontece o **rollback**: tudo o que foi feito naquela transação é desfeito, como se nunca tivesse começado.
Para simplificar, pense nas duas contas no mesmo banco. Entre bancos diferentes, o Pix atravessa vários sistemas, e esse é assunto do módulo doze.
As garantias que um banco de dados dá às transações têm uma sigla famosa: **ACID**. São quatro letras, e cada uma resolve um problema diferente.

### 3. As quatro letras, no Pix (≈ 1 min 45 s)

**TELA:** quatro cartões em linha: A, C, I, D. Cada um acende com o seu problema escrito embaixo: A, "caiu no meio"; C, "saldo inválido"; I, "dois Pix ao mesmo tempo"; D, "acabou a luz depois do OK". No cartão I, a animação mostra dois Pix de "R$ 80" saindo de uma conta com "R$ 100"; os dois leem "100", os dois passam, e o saldo termina em "−R$ 60", na cor de alerta. Depois a cena se repete com um cadeado na linha do saldo: o segundo Pix espera, lê "20" e é recusado. Por fim, a mesma proteção numa linha só:

```sql
UPDATE contas SET saldo = saldo - 80
WHERE id = 'A' AND saldo >= 80;
```

O primeiro Pix recebe "1 linha alterada" (✓); o segundo, "0 linhas alteradas", com o rótulo "recusado" (valores de exemplo).

**NARRAÇÃO:**
**A, de atomicidade.** O problema: falhar no meio. A garantia: ou tudo acontece, ou nada acontece. O débito e o crédito valem juntos, ou nenhum dos dois vale. Atômico, aqui, quer dizer indivisível. Não tem nada a ver com velocidade.
**C, de consistência.** O problema: o dado ficar inválido. As regras do negócio, como "o saldo não pode ficar negativo" ou "uma transferência não cria nem some com dinheiro", continuam verdadeiras depois da transação. Um detalhe que pouca gente conta: quem define essas regras é a aplicação. O banco ajuda a garantir algumas delas, com restrições no esquema, mas não adivinha a regra que ninguém escreveu.
**I, de isolamento.** O problema: duas transações ao mesmo tempo. Você tem cem reais e dispara dois Pix de oitenta quase no mesmo instante. Se cada um lê o saldo, vê cem e segue em frente, os dois passam, e a conta fica com sessenta reais negativos. Isolamento é a garantia de que transações simultâneas não se atrapalham. Atenção: o nível de isolamento padrão de muitos bancos **não** bloqueia esse caso sozinho. Você precisa pedir, travando a linha do saldo, ou fazendo a checagem e o débito numa operação só. A segunda forma cabe numa linha de SQL: diminua o saldo em oitenta, **onde** o saldo for pelo menos oitenta. O banco responde quantas linhas mudou. Uma: passou. Zero: recusado. Os dois Pix não passam juntos. Os níveis de isolamento têm uma aula inteira no módulo doze.
**D, de durabilidade.** O problema: perder o que já foi confirmado. Depois que o banco respondeu "confirmado", a transferência sobrevive mesmo que o servidor desligue no segundo seguinte, porque já foi gravada em armazenamento permanente. Mas durabilidade não é imortalidade: se o disco for destruído e não houver cópia, nenhum banco salva o dado. Por isso existem réplicas e backups.

### 4. A mesma ideia nas mudanças de estado (≈ 25 s)

**TELA:** um cartão "pedido 1001" com o status "cancelado". Uma seta "confirmação de pagamento" chega atrasada. A consulta aparece:

```sql
UPDATE pedidos SET status = 'pago'
WHERE id = 1001 AND status = 'aguardando_pagamento';
```

O banco responde "0 linhas alteradas" e o cartão continua "cancelado" (✓). Uma etiqueta pequena no canto: "módulo 13".

**NARRAÇÃO:**
A mesma ferramenta protege as mudanças de estado. Um pedido cancelado não pode virar pago. Em vez de ler o status, conferir no código e depois gravar, grave já com a condição: mude para "pago" **só se** ainda estiver aguardando pagamento. Se uma confirmação chegar atrasada, ou duas vezes, o banco altera zero linhas. A regra fica no lugar que todos os caminhos atravessam. Isso vira um padrão completo no módulo treze.

### 5. O que você abre mão (≈ 15 s)

**TELA:** várias transações numa fila diante de uma linha com cadeado; a primeira segura o cadeado e as outras esperam. Um relógio corre e um medidor "operações por segundo" desce.

**NARRAÇÃO:**
Garantia custa. Para isolar, o banco às vezes faz uma transação **esperar** a outra terminar. Quanto mais longa a transação, mais gente fica na fila, e menos operações por segundo o banco aguenta.

### 6. Da prática: onde a transação acaba (≈ 1 min 40 s)

**TELA:** padrão "antes/depois com posições fixas" (P4) e "moldura de transação" (P20). Antes: uma peça Servidor (API) com o rótulo "checkout" e uma peça Banco de dados com três gavetas: "pedidos", "estoque", "pagamentos". Uma moldura tracejada em tinta envolve as três gavetas, com o rótulo "uma transação". Uma das gavetas falha e as três voltam juntas ao estado de antes. Depois, a cena do cadastro: a moldura envolve só a gaveta "usuários"; do lado de fora da moldura, a peça Fila recebe a mensagem "enviar boas-vindas". A mensagem sai, a gravação ganha um ✗ na cor de alerta com o nome "commit falhou", e um envelope chega a uma pessoa cujo cadastro não existe. Por fim, o "antes/depois": as mesmas três gavetas viram três peças Banco de dados separadas, sem moldura comum, com a etiqueta "módulo 12".

**NARRAÇÃO:**
Agora, como isso aparece no trabalho.
Pense no checkout de uma loja que roda num único sistema, com um banco só. Criar o pedido, baixar o estoque e registrar o pagamento são três gravações em três tabelas, dentro da mesma transação. Se o estoque não tem o produto, o rollback desfaz o pedido também. É a atomicidade fazendo o trabalho pesado, de graça. Por isso, enquanto tudo mora num banco só, o checkout é simples.
O erro mais comum vem quando a operação precisa avisar alguém fora do banco. Um cadastro, por exemplo: gravar o usuário e publicar numa fila a mensagem "mande o e-mail de boas-vindas". O código abre a transação, grava, publica na fila, e só então pede o commit. Parece seguro, porque está tudo "dentro" da transação.
Não está. **A transação só cobre o que está dentro do banco.** A fila é outro sistema. Se o commit falhar depois da publicação, porque a aplicação morreu ou a rede caiu, o banco desfaz o cadastro, mas a mensagem já foi. A pessoa recebe as boas-vindas e não consegue entrar, porque o usuário dela não existe.
O mesmo vale para chamar um gateway de pagamento: ele também fica fora da moldura. E tem um custo extra, que é o da seção anterior: se você espera a resposta dele com a transação aberta, a linha fica travada esse tempo todo. **Mantenha a transação curta, só com gravações no banco.**
Gravar no banco e avisar outro sistema com segurança tem nome, e tem aula própria no módulo doze: a escrita dupla e a caixa de saída. E quando cada parte do checkout ganha o próprio banco, a transação comum some de vez. Aí entra a saga.

### 7. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA" com o pedido "escreva a transferência entre duas contas". Ao lado, um cartão "confira" com dois trechos de código genéricos que ganham ✗ um de cada vez: "SELECT saldo … if saldo >= valor … UPDATE" (com o rótulo "ler, conferir, gravar") e "chamar o gateway com a transação aberta". Embaixo, um teste com o rótulo "dois pedidos ao mesmo tempo" e um sinal verde.

**NARRAÇÃO:**
Peça à IA a transferência entre contas, e confira dois erros que ela comete com frequência.
O primeiro é ler o saldo, conferir no código e só depois gravar. Parece certo, até dentro de uma transação, e deixa passar os dois Pix. Peça a checagem dentro da própria escrita, ou a trava da linha.
O segundo é chamar outro sistema, uma fila ou um gateway, com a transação aberta.
E não aceite "está certo" sem prova: peça um teste que dispara dois pedidos ao mesmo tempo.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha, com os quatro cartões A, C, I, D embaixo.

**NARRAÇÃO:**
Resumindo: uma transação faz várias operações valerem como uma só. Atomicidade resolve a falha no meio, consistência protege as regras, isolamento resolve o acesso ao mesmo tempo, e durabilidade garante que o confirmado fica. E ela só cobre o que está dentro do banco.
Na próxima aula: como o banco acha uma linha entre bilhões sem olhar todas. Os índices.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O servidor cai entre o débito e o crédito de uma transferência. Qual letra de ACID impede que o dinheiro suma, e como? E se o débito e o crédito fossem duas transações separadas, uma para cada operação?
2. Dois Pix de R$ 80 saem ao mesmo tempo de uma conta com R$ 100. Qual letra trata disso, e por que só "usar uma transação" pode não bastar?
3. Um cadastro grava o usuário e publica "mande as boas-vindas" numa fila, tudo antes do commit. O commit falha. O que acontece, e por quê?

<details><summary>Respostas</summary>

1. A, de atomicidade: a transação não teve commit, então o banco desfaz o débito (rollback) e é como se nada tivesse acontecido. Com duas transações separadas, o débito já teria commit e ficaria valendo sozinho: a atomicidade só vale dentro de uma transação.
2. I, de isolamento. O nível de isolamento padrão de muitos bancos deixa as duas transações lerem o mesmo saldo; é preciso travar a linha ou fazer a checagem e o débito numa operação só, como `UPDATE contas SET saldo = saldo - 80 WHERE id = 'A' AND saldo >= 80` (o segundo altera zero linhas e é recusado), ou usar um nível de isolamento mais forte.
3. O banco desfaz o cadastro, mas a mensagem já saiu: a pessoa recebe as boas-vindas e não existe no sistema. A transação só cobre o que está dentro do banco; a fila é outro sistema (o jeito seguro, a caixa de saída, vem no módulo 12).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Veja uma transação acontecer de verdade, com a ajuda da IA que você usa (no curso, o Claude Code serve de exemplo).

1. Peça à IA os comandos para criar, no **SQLite**, uma tabela de contas com saldo e a regra "saldo não pode ser negativo" (uma restrição `CHECK`). Crie duas contas, com R$ 100 e R$ 0.
2. Abra uma transação (`BEGIN`), faça o débito e o crédito, e termine com `ROLLBACK`. Consulte os saldos: o que mudou?
3. Repita terminando com `COMMIT`. Consulte de novo.
4. Tente transferir R$ 150 da conta que tem R$ 100. Qual letra de ACID apareceu aqui, e quem escreveu a regra: você ou o banco? Depois, faça o débito com a condição na própria escrita (`UPDATE … WHERE id = … AND saldo >= 150`) e veja o banco responder que alterou zero linhas.
5. Peça à IA um trecho de código que grava um usuário e publica uma mensagem numa fila dentro da mesma transação. Marque com um X o ponto exato em que, se o commit falhar, a mensagem já saiu. Explique com as suas palavras antes de pedir à IA para conferir.
6. Pense num app que você usa: escreva uma ação dele que precisa ser **tudo ou nada**, e o que daria errado se ela parasse no meio.

## Frase-resumo

> **Uma transação faz várias operações valerem como uma só. A resolve a falha no meio, C protege as regras, I resolve o acesso ao mesmo tempo, D guarda o confirmado.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Transação | grupo de operações que o banco trata como uma unidade |
| Commit | o pedido de confirmar tudo o que foi feito na transação |
| Rollback | desfazer tudo o que foi feito na transação, como se ela nunca tivesse começado |
| Atomicidade | tudo ou nada: a transação não fica pela metade |
| Consistência (em ACID) | as regras do negócio continuam valendo depois da transação; quem define as regras é a aplicação |
| Isolamento | transações simultâneas não se atrapalham; o quanto, depende do nível escolhido |
| Durabilidade | o que foi confirmado sobrevive a uma queda do servidor |
| Restrição (*constraint*) | regra declarada no esquema que o banco recusa violar (ex.: saldo ≥ 0) |
| Escrita dupla (*dual write*) | gravar em dois sistemas (banco e fila, por exemplo) sem uma transação comum; um pode dar certo e o outro não (módulo 12) |
| Trava (*lock*) | marca que faz outras transações esperarem para mexer na mesma linha |
| Atualização condicional | `UPDATE … WHERE` com a regra na condição (saldo suficiente, status esperado); o número de linhas alteradas diz se passou (1) ou foi recusada (0) |
| Transição de estado | a mudança de um status para outro (aguardando pagamento → pago); as permitidas são regras, e o banco pode recusar as outras |
