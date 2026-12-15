# Banco de perguntas — Aula 3.3 — Transações e ACID na vida real

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- transação, commit, rollback → §2
- atomicidade (indivisível, não rápido) → §3
- consistência em ACID (regras da aplicação; o banco ajuda com restrições) → §3
- isolamento; o nível padrão não fecha o ler-conferir-gravar → §3
- durabilidade (não é imortalidade; réplicas e backups) → §3
- atualização condicional; 1 linha × 0 linhas → §3, §4
- transição de estado recusada pelo banco → §4
- trava; espera; transação curta → §3, §5, A2, A3
- a transação só cobre o banco; fila e gateway ficam fora → §6
- escrita dupla (nome; aula própria no módulo 12) → §6, glossário
- rollback automático (queda) × pedido pelo programa (comando com erro) → A1
- `SELECT … FOR UPDATE`; linha quente → A2, A3
- C de ACID × C de CAP → A4

**2. Números e contas**
- R$ 100 e dois Pix de R$ 80 → −R$ 60 → §3
- teto de vazão numa linha travada = 1 ÷ tempo da trava → A3

**3. Como fazer**
- `BEGIN`, `COMMIT`, `ROLLBACK` no SQLite → §2, exercício, A1
- escrever a atualização condicional e ler 1 × 0 → §3, §4; aula 1.3 A3
- ver quantas linhas mudaram no SQLite (`.changes on`, `changes()`) e no PostgreSQL (`UPDATE n`) → A2; aula 1.3 A3
- travar a linha com `FOR UPDATE` e ver a espera em dois terminais → A2
- tratar erro dentro da transação com `ROLLBACK` (`with conexao:`) → A1
- pedir à IA um teste com dois pedidos simultâneos → §8

**4. Julgamento**
- atualização condicional × trava × isolamento mais forte → §3, A2
- transação curta, sem chamada externa → §5, §6, A3
- o que vai na mesma transação (checkout num banco só) e o que fica fora (fila, gateway) → §6

**5. Crenças erradas (e o caso que refuta)**
- "atômico é rápido" → atômico é indivisível (§3)
- "estar dentro de uma transação basta contra a corrida" → os dois Pix de R$ 80 (§3, teste 2)
- "durável é imortal" → disco destruído sem cópia (§3)
- "o banco garante a consistência sozinho" → a regra que ninguém escreveu (§3)
- "o que publiquei dentro da transação volta no rollback" → as boas-vindas para quem não existe (§6, teste 3)
- "se um comando falha, o banco desfaz a transação" → crédito gravado sem débito no SQLite (A1)
- "ler, conferir no código e gravar é seguro" → Flexcoin, 2014 (A4)

**6. Casos reais**
- Pix simplificado para duas contas no mesmo banco (dito em voz alta) → §2
- checkout de um monólito numa transação só (exemplo de quem trabalha com isso) → §6
- Flexcoin, março de 2014 → A4

**7. Ligações**
- vem de: aula 1.3 (condição de corrida; gravação condicional, A3), aula 3.1 §4 (saldo e linha na mesma transação), aula 3.2 §3 (restrições)
- vai para: 3.4 (índices), 12.1 e 12.2 (corrida e níveis de isolamento), 12.5 (CAP), 12.7 (escrita dupla e caixa de saída), 12.8 (saga), 13.7 (máquina de estados)
- confunde-se com: C de ACID × C de CAP (A4); consistência × isolamento; atomicidade × velocidade

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar transação, commit e rollback num caso novo (§2)
- **O2** dizer o problema que cada letra de ACID resolve (§3)
- **O3** criticar as versões erradas de cada letra (atômico ≠ rápido, durável ≠ imortal, C é regra da aplicação) (§3, A4)
- **O4** fechar uma corrida com atualização condicional ou trava, e ler a resposta 1 × 0 (§3, A2; aula 1.3 A3)
- **O5** recusar uma transição de estado inválida no banco (§4)
- **O6** decidir o que fica dentro e o que fica fora da transação (§6)
- **O7** calcular o custo de segurar uma trava (§5, A3)
- **O8** rodar e conferir uma transação no SQLite, inclusive o rollback depois de um erro (A1, A2)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Um hotel registra uma reserva em duas operações: marcar o quarto 204 como ocupado de 10 a 12 de março e gravar o sinal pago. Explique o que o commit e o rollback garantem aqui, e o que pode dar errado se as duas operações forem feitas sem transação.
- *Gabarito:* com transação, ou as duas valem (commit) ou nenhuma vale (rollback). Sem transação, uma falha entre as duas deixa o quarto ocupado sem sinal registrado, ou o sinal registrado sem quarto.
- *Erro típico:* "o rollback desfaz só a operação que falhou". Ele desfaz tudo o que a transação fez.

**P2 · O2 · explicar · → §3**
Diga qual letra de ACID trata de cada problema: (a) a luz acaba 1 segundo depois de a tela mostrar "pedido confirmado"; (b) um bug deixa o estoque em −3; (c) duas pessoas clicam no mesmo assento ao mesmo tempo; (d) o servidor cai entre gravar o pedido e gravar os itens.
- *Gabarito:* (a) D, durabilidade; (b) C, consistência (a regra "estoque ≥ 0", que a aplicação define e o banco ajuda a garantir com `CHECK`); (c) I, isolamento; (d) A, atomicidade.
- *Erro típico:* trocar (c) por A. Atomicidade é sobre falhar no meio; acesso ao mesmo tempo é isolamento.

**P3 · O3 · refutar · → §3**
Um colega diz: "operação atômica é a que roda numa única instrução do processador, por isso é rápida". Responda no sentido de ACID.
- *Gabarito:* em ACID, atômico quer dizer indivisível: a transação acontece inteira ou não acontece. Não tem nada a ver com velocidade; uma transação atômica pode levar segundos.
- *Erro típico:* tentar conciliar ("é atômica porque é rápida e não dá tempo de falhar"). Velocidade não garante tudo ou nada.

**P4 · O3 · refutar · → §3**
"Nosso banco é ACID, então tem durabilidade: não precisamos pagar backup." Responda.
- *Gabarito:* durabilidade garante que o confirmado sobrevive a uma queda do servidor, porque já foi gravado em armazenamento permanente. Não protege contra perder esse armazenamento (disco destruído, apagamento por engano). Para isso existem réplicas e backups.
- *Erro típico:* "durabilidade quer dizer que o dado nunca se perde". Durabilidade não é imortalidade.

**P5 · O4 · calcular · → §3**
Uma conta tem R$ 250. Chegam três Pix de R$ 100 quase no mesmo instante. (a) Com a atualização condicional `UPDATE contas SET saldo = saldo - 100 WHERE id = 'X' AND saldo >= 100`, quantos passam e qual o saldo final? (b) Se o código lê o saldo, confere no programa e depois faz `saldo = saldo - 100`, e os três leem R$ 250 antes de qualquer débito, qual o saldo final?
- *Gabarito:* (a) passam dois (250 → 150 → 50); o terceiro altera 0 linhas e é recusado; saldo final **R$ 50**. (b) os três passam a conferência; saldo final 250 − 300 = **−R$ 50**.
- *Erro típico:* em (a), achar que o terceiro "espera e passa" porque o saldo é positivo. Depois de dois débitos, R$ 50 não cumpre `saldo >= 100`.

**P6 · O4 · interpretar · → §3; aula 1.3 A3**
O log de uma API de pagamentos mostra:
```
10:15:02.101  UPDATE contas SET saldo = saldo - 60 WHERE id = 'C7' AND saldo >= 60  → UPDATE 1
10:15:02.104  UPDATE contas SET saldo = saldo - 60 WHERE id = 'C7' AND saldo >= 60  → UPDATE 0
10:15:02.110  resposta ao cliente: "Pix enviado"   (pedido 1)
10:15:02.112  resposta ao cliente: "Pix enviado"   (pedido 2)
```
O banco errou? Onde está o defeito?
- *Gabarito:* o banco acertou: o segundo débito alterou 0 linhas, ou seja, foi recusado. O defeito está no código, que responde "Pix enviado" sem olhar o número de linhas. Com 0, a resposta deveria ser "saldo insuficiente".
- *Erro típico:* "a atualização condicional falhou, precisa de trava". A proteção funcionou; quem ignorou a resposta foi o programa.

**P7 · O4 · decidir · → A2, §3**
Duas regras para o Pix: (a) não deixar o saldo ficar negativo; (b) não passar de R$ 1.000 em Pix no dia, somando os Pix já feitos hoje. Para cada uma, você usa a atualização condicional ou a trava da linha? Por quê?
- *Gabarito:* (a) atualização condicional: a regra cabe no `WHERE` da própria linha (`saldo >= valor`). (b) a decisão precisa somar outras linhas antes de gravar, então trave a linha da conta no começo com `SELECT … FOR UPDATE` (ou use um nível de isolamento mais forte); assim, dois Pix do mesmo cliente não somam o dia ao mesmo tempo.
- *Erro típico:* usar a trava para tudo "por segurança". Para (a), ela custa uma ida a mais ao banco e segura a linha sem necessidade.

**P8 · O5 · decidir · → §4**
Num app de corridas, a corrida 5521 está com status `procurando_motorista`. Dois motoristas tocam em "aceitar" no mesmo segundo. Escreva a gravação que garante um só motorista e diga o que cada um recebe.
- *Gabarito:* `UPDATE corridas SET status = 'aceita', motorista_id = :m WHERE id = 5521 AND status = 'procurando_motorista';`. O primeiro altera 1 linha (fica com a corrida); o segundo altera 0 linhas e recebe "a corrida já foi aceita".
- *Erro típico:* ler o status, conferir no código e depois gravar. Os dois leem `procurando_motorista` e os dois "aceitam".

**P9 · O5 · interpretar · → §4**
O gateway avisa duas vezes que o pagamento do pedido 3307 foi aprovado. No banco, o primeiro aviso deu `UPDATE 1` e o segundo, `UPDATE 0`, para `UPDATE pedidos SET status = 'pago' WHERE id = 3307 AND status = 'aguardando_pagamento'`. O segundo aviso é um erro a investigar? O que o sistema deve fazer com ele?
- *Gabarito:* não é erro: é o aviso repetido, e o banco recusou a segunda mudança porque o pedido já não estava aguardando. O sistema responde "recebido" ao gateway e não faz nada de novo (não separa nem envia o pedido duas vezes).
- *Erro típico:* tratar `UPDATE 0` como falha e devolver erro ao gateway, que então reenvia o aviso de novo e de novo.

**P10 · O6 · decidir · → §6, §4**
O checkout faz, numa transação só: grava o pedido, chama o gateway de pagamento (que leva ~800 ms) e grava o pagamento. O que está errado, e como você reorganiza com o que esta aula ensinou?
- *Gabarito:* o gateway está fora do banco, então não é desfeito por um rollback, e esperar a resposta com a transação aberta segura as travas por ~800 ms. Reorganizado: transação curta que grava o pedido como `aguardando_pagamento`; chamada ao gateway fora da transação; outra transação curta com a atualização condicional para `pago` (só se ainda estiver aguardando). O jeito completo de avisar outro sistema com segurança (escrita dupla, caixa de saída) fica para o módulo 12.
- *Erro típico:* "aumentar o tempo limite da transação". O problema não é o limite; é o gateway dentro da moldura.

**P11 · O6 · refutar · → §6**
"Publiquei a mensagem na fila dentro da transação; se der rollback, a mensagem volta junto." Responda.
- *Gabarito:* a transação só cobre o que está dentro do banco. A fila é outro sistema: a mensagem já saiu e não volta com o rollback. Se o commit falhar, quem recebe a mensagem age sobre um dado que não existe (as boas-vindas para um usuário que não foi criado).
- *Erro típico:* "basta publicar depois do commit, e está resolvido". Melhora, mas aí a aplicação pode morrer entre o commit e a publicação, e a mensagem nunca sai: é a escrita dupla, assunto do módulo 12.

**P12 · O7 · calcular · → A3**
O estoque do produto em promoção é uma linha só. Cada compra segura a trava dessa linha por 40 ms. (a) Qual o máximo de compras por segundo desse produto? (b) Se a transação ficar só com as gravações e segurar a linha por 2 ms, qual o novo teto? (c) A promoção prevê 300 compras por segundo: qual das duas aguenta?
- *Gabarito:* (a) 1 ÷ 0,040 = **25 por segundo**. (b) 1 ÷ 0,002 = **500 por segundo**. (c) só a de 2 ms; com 40 ms, a fila cresce sem parar.
- *Erro típico:* "basta pôr mais servidores". A fila é na linha do banco; mais servidores só mandam mais gente esperar a mesma trava.

**P13 · O8 · interpretar · → A1**
Sessão no terminal do SQLite (a conta 1 tem R$ 100, a conta 2 tem R$ 0, e existe `CHECK (saldo >= 0)`):
```
sqlite> BEGIN;
sqlite> UPDATE contas SET saldo = saldo + 150 WHERE id = 2;
sqlite> UPDATE contas SET saldo = saldo - 150 WHERE id = 1;
Error: CHECK constraint failed: saldo >= 0
sqlite> COMMIT;
sqlite> SELECT id, saldo FROM contas;
1|100
2|150
```
O que aconteceu, e qual comando deveria ter sido usado no lugar do `COMMIT`? (A forma exata da mensagem de erro muda com a versão.)
- *Gabarito:* o banco recusou só o débito; a transação continuou aberta com o crédito, e o `COMMIT` gravou o crédito sem o débito: R$ 150 apareceram do nada. Depois de um erro dentro da transação, o programa manda `ROLLBACK`.
- *Erro típico:* "a atomicidade deveria ter desfeito tudo sozinha". Ela garante que a transação vale inteira ou nada **no commit**; quem decidiu confirmar a transação incompleta foi quem mandou o `COMMIT`.

**P14 · O8 · achar · → A2**
Você está no terminal do SQLite e quer saber se a sua atualização condicional alterou 1 ou 0 linhas. Como você vê isso? E no terminal do PostgreSQL?
- *Gabarito:* no SQLite, `.changes on` (uma vez; cada comando passa a mostrar `changes: n`) ou `SELECT changes();` logo depois do comando. No PostgreSQL, o terminal já responde `UPDATE 1` ou `UPDATE 0`.
- *Erro típico:* rodar um `SELECT` na tabela e comparar a olho. Com outros acessos ao mesmo tempo, o número de linhas alteradas é a única resposta confiável sobre o **seu** comando.

**P15 · O2, O3 · diferenciar · → §3**
Qual a diferença entre consistência (C) e isolamento (I)? Dê um caso em que só o C falha e um em que só o I falha.
- *Gabarito:* C: as regras da aplicação valem depois da transação (ex.: uma transação sozinha grava estoque −1 porque ninguém declarou `CHECK (estoque >= 0)`). I: transações simultâneas não se atrapalham (ex.: duas vendas leem estoque 1 ao mesmo tempo e as duas vendem; cada uma, sozinha, estaria certa).
- *Erro típico:* "consistência é o banco não ter dados corrompidos". Em ACID, é a aplicação que define as regras; o banco ajuda a garantir as que foram declaradas.

**P16 · O4 · interpretar · → §8, A2**
Você pediu à IA o teste "dois pedidos ao mesmo tempo" para a transferência de R$ 80 de uma conta com R$ 100. Ela mostra a saída: "pedido 1: UPDATE 1 · pedido 2: UPDATE 1 · saldo final de A: −60 · teste passou". O que essa saída diz?
- *Gabarito:* os dois débitos passaram (UPDATE 1 nos dois) e o saldo ficou negativo: a corrida aconteceu, a checagem não está dentro da escrita (ou a linha não foi travada). O teste "passou" porque não confere o resultado: devia exigir um UPDATE 1 e um UPDATE 0, e o saldo final 20. Peça a atualização condicional (`... AND saldo >= 80`) ou a trava com `FOR UPDATE`, e o teste com essa afirmação.
- *Erro típico:* confiar no "teste passou". Um teste sem a afirmação certa passa com o erro que ele devia pegar.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P15 · O3: P3, P4, P15 · O4: P5, P6, P7, P16 · O5: P8, P9 · O6: P10, P11 · O7: P12 · O8: P13, P14.
- **Toda pergunta aponta seção que existe e ensina aquilo:** ler `UPDATE 1/0` no PostgreSQL vem da aula 1.3 A3 (anterior) e de A2; `.changes on`, `FOR UPDATE` e a escolha trava × condicional, de A2; o teto 1 ÷ tempo da trava, de A3; o comportamento depois de um erro no SQLite, de A1.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 2 · calcular 2 · achar 1 · diferenciar 1 · decidir 3 · refutar 3 · interpretar 4. **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O8; banco de 15 perguntas. O roteiro ganhou "Para aprofundar" A1 (quem pede o rollback), A2 (contar linhas no SQLite, `FOR UPDATE` em dois terminais, `BEGIN IMMEDIATE`, trava × condicional), A3 (teto de vazão numa linha travada; linha quente) e A4 (caso Flexcoin; C de ACID × C de CAP). Exercício, passo 4: pedia para "ver o banco responder zero linhas", mas o terminal do SQLite não mostra isso sem `.changes on`; agora ensina e aponta para A2, e avisa para terminar com `ROLLBACK` depois do erro. Teste da aula mantido, com ponteiros. Narração sem mudança (1.006 palavras).
- **Erro de precisão corrigido (fora da narração):** "se algo dá errado no meio, acontece o rollback" (§2) só é automático quando o servidor cai. Quando um comando falha e o programa segue, o rollback tem de ser pedido; no SQLite, um `COMMIT` depois do erro grava a parte que deu certo. A1 ensina a versão precisa; a narração ficou, porque fala do caso da abertura (o servidor caiu).
- **Lacunas e pontos não verificados:** o número de bitcoins da Flexcoin (896) vem do comunicado da empresa; conferido em 2026-12-15 na cópia arquivada do comunicado (fonte na ficha), e a narração passou a dizer o número. Níveis de isolamento por nome ficam para a aula 12.2 e não são cobrados aqui.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 1 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). A narração passou de "algumas centenas" para o número do comunicado (896). Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§8) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A1, A2 e A3); os ponteiros §8 continuam valendo; nova P16 (interpretar a saída da IA, → §8, A2).
