# Aula 12.1 — Concorrência e race conditions

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~11,3 min de narração (≈ 1983 palavras a ~175 palavras/min; sem teto, decisão do dono 2026-12-15), mais as pausas de interação |
| Objetivo | Ao final, o aluno reconhece uma condição de corrida num fluxo real (do Therac-25 a dois compradores e um ingresso) e a impede com isolamento mais uma restrição ou uma escrita atômica. |
| Pré-requisito | Aula 3.3 (transações e ACID) · Aula 1.3 (processos e concorrência) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V22` [20:01–23:01] (Therac-25: a janela de edição rápida) · E1, vídeo `E1:V17` [11:01], [33:31–42:00] (reserva de assento em duas camadas) · Leveson e Turner, *An Investigation of the Therac-25 Accidents*, IEEE Computer, 1993 (6 acidentes conhecidos, 3 mortes; mecanismo da edição dentro da janela) · DDIA cap. 7 (atualização perdida, escrita atômica, trava explícita) · docs do Postgres (Transaction Isolation; `SELECT … FOR UPDATE`; `UPDATE … RETURNING`) · **Checagem de fatos 2026-12-15:** Therac-25: seis acidentes conhecidos entre junho de 1985 e janeiro de 1987 (Leveson e Turner, reimpressão em https://web.mit.edu/6.033/2004/wwwdocs/papers/Therac_1.html, lido 2026-12-15); "Setting the bending magnets takes about 8 seconds" e as edições nesse intervalo não eram percebidas (https://web.mit.edu/6.033/2004/wwwdocs/papers/Therac_2.html, lido 2026-12-15); três pacientes morreram em decorrência da dose (https://en.wikipedia.org/wiki/Therac-25, lido 2026-12-15; o artigo descreve as mortes caso a caso) |
| Precisão ensinada (⚠) | quem impede a venda dupla não é o "C" do ACID, e sim o isolamento junto com uma restrição ou uma escrita atômica; no READ COMMITTED, ler, checar no código e depois atualizar ainda é corrida. Therac-25: 6 acidentes conhecidos e 3 mortes (não "a primeira paciente morreu"); a edição rápida mudava a tela, não o estado da máquina |
| Aplicação de referência | Therac-25 (caso histórico, real) · Sympla, o último ingresso de um show (real; desenho genérico) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (15 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): escrita atômica sem condição e o `CHECK` como segunda barreira; regra de bolso para escolher a ferramenta; bloco novo "Com a IA" (a trava em memória que falha com duas máquinas); teste reescrito com cenários · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" com A1 (conta λ × w da janela), A2 (as três ferramentas em SQL, linhas afetadas, SQLSTATE 23505/23514, resposta 409), A3 (atualização perdida no contador), A4 (teste com barreira); glossário + 2 termos; ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: a máquina que ficou perigosa quando o operador ficou rápido (≈ 1 min)

**TELA:** um console genérico de máquina hospitalar, desenhado em linha (sem marca). Uma linha do tempo horizontal embaixo, com etiquetas de horário (padrão P9). A operadora digita "X", percebe o erro e troca para "E". Acima da linha, uma janela de "≈ 8 s" acende na cor de alerta. Dois painéis lado a lado: "na tela: modo E" e "na máquina: preparada para X". No fim, o rótulo "6 acidentes conhecidos · 3 mortes (1985–1987)".

**NARRAÇÃO:**
Na aula sete ponto um, o Therac-vinte-e-cinco apareceu como exemplo de defeito. Agora vamos abrir a condição de corrida que estava dentro dele.
Entre mil novecentos e oitenta e cinco e mil novecentos e oitenta e sete, essa máquina de radioterapia causou seis acidentes conhecidos com doses muito acima do previsto. Três pessoas morreram.
A causa estava no software. A operadora digitava o tratamento. Se ela escolhesse o modo errado e corrigisse em menos de uns oito segundos, a tela mostrava o valor corrigido. Só que a rotina que preparava a máquina já tinha lido o valor antigo e não voltava a olhar durante esse intervalo. **A tela dizia uma coisa, e a máquina estava em outra.**
O detalhe mais cruel: no começo, quase ninguém digitava tão rápido. O defeito só apareceu quando as operadoras ganharam prática.

### 2. O conceito: condição de corrida (≈ 1 min)

**TELA:** duas faixas horizontais, "rotina A" e "rotina B", com a mesma variável no meio. As setas de leitura e escrita se intercalam em duas ordens diferentes; numa ordem o resultado fica verde, na outra fica na cor de alerta. Rótulo: "o resultado depende da ordem".

**NARRAÇÃO:**
Isso tem nome: **condição de corrida**, ou *race condition*. É quando o resultado depende da ordem em que duas atividades se intercalam no tempo.
Na maior parte das vezes, a ordem é a boa e tudo funciona. Por isso o teste passa e o defeito chega à produção. Ele espera uma janela de tempo e duas coisas acontecendo dentro dela.
No seu sistema, as duas coisas quase nunca são rotinas de uma máquina. São **dois pedidos** que chegam ao mesmo tempo e mexem no mesmo dado.

### 3. Exemplo real: o último ingresso (≈ 1 min 15 s)

**TELA:** um mapa de assentos genérico, com um único assento livre. Duas peças **Cliente** ("Ana" e "Bruno") mandam "comprar A12" para a peça **Servidor (API)**, que conversa com a peça **Banco de dados**. Linha do tempo com etiquetas: "10:00:00,010 Ana lê: disponível" · "10:00:00,012 Bruno lê: disponível" · "Ana grava: vendido" · "Bruno grava: vendido". Os dois recebem "compra confirmada". O assento ganha dois donos, em alerta.

**NARRAÇÃO:**
Agora o caso que você vai encontrar: o último ingresso de um show, num site como a Sympla ou o Ticketmaster.
A Ana e o Bruno clicam em "comprar" com dois milésimos de segundo de diferença. O código faz o óbvio: lê o assento, vê "disponível", grava "vendido".
Só que os dois leram **antes** de qualquer um gravar. Os dois viram "disponível". Os dois gravaram "vendido". Duas pessoas pagaram pelo mesmo lugar.
Esse padrão se chama **ler, checar e depois escrever**. Entre a leitura e a escrita existe uma janela. E, com milhares de pessoas disputando o mesmo show, alguém sempre cai dentro dela.

### 4. Como impedir: o banco como barreira (≈ 1 min 30 s)

**TELA:** três cartões entram um por vez embaixo do mesmo desenho.
1. "Escrita atômica": `UPDATE ingressos SET status = 'vendido' … WHERE id = 'A12' AND status = 'disponivel'`, e a resposta "1 linha → você ganhou" / "0 linhas → alguém foi antes".
2. "Restrição": uma tabela "vendas" com a regra "um assento, uma venda", e o segundo INSERT recusado com um ✗.
3. "Trava": `SELECT … FOR UPDATE`, com o Bruno numa fila esperando a Ana terminar.
Por cima, uma etiqueta corrigida: "não é o C do ACID" riscado; "é isolamento + restrição ou escrita atômica".
No fim, um quarto cartão menor: `UPDATE … SET estoque = estoque - 1` sem condição, com o estoque indo a "-1" em alerta; embaixo, `CHECK (estoque >= 0)` com o rótulo "segunda barreira".

**NARRAÇÃO:**
Como fechar a janela? Três ferramentas, todas dentro do banco.
**Um, a escrita atômica.** Em vez de ler e depois gravar, você manda um comando só: "mude para vendido, **se ainda estiver disponível**". O banco checa e muda de uma vez e responde quantas linhas mudou. Uma linha, você ganhou. Zero, alguém chegou antes.
**Dois, a restrição.** Uma regra no próprio banco, como "um assento tem no máximo uma venda". A segunda tentativa é recusada, não importa a ordem.
**Três, a trava.** Você lê a linha já travando, e quem chega depois espera.
Uma correção importante: muita gente diz que é o "C" do ACID que impede a venda dupla. Não é. Quem impede é o **isolamento**, junto com uma **restrição** ou uma **escrita atômica**. E no nível de isolamento padrão de bancos como o Postgres, ler, checar no código e só depois atualizar ainda deixa a corrida passar.
Um cuidado com a escrita atômica: a condição precisa estar **dentro do comando**. "Diminua o estoque em um", sem o "se ainda houver", é atômico e mesmo assim deixa o estoque ficar negativo. Por isso vale uma segunda barreira: uma restrição "estoque nunca menor que zero" recusa o erro mesmo no dia em que algum código esquecer a condição.

### 5. O que você abre mão (≈ 40 s)

**TELA:** uma balança. Prato esquerdo: "trava: fila no assento disputado". Prato direito: "escrita atômica ou restrição: quem perde recebe um erro e o app precisa tratar". Embaixo, um cartão menor: "trava otimista: confere a versão ao gravar; barata com pouca disputa". Por último, uma regra de bolso em três linhas: "uma linha disputada → escrita atômica" · "um de cada → restrição" · "decisão que lê várias linhas → trava ou isolamento maior (aula 12.2)".

**NARRAÇÃO:**
A troca: a trava enfileira todo mundo que disputa o mesmo assento, e isso pesa quando a disputa é grande. A escrita atômica e a restrição não enfileiram, mas quem perde recebe um erro. E o app precisa transformar esse erro numa mensagem honesta: "alguém foi mais rápido".
E um alívio: a trava otimista, que só confere na hora de gravar se a linha mudou, quase não custa nada quando a disputa é pequena.
Uma regra de bolso para escolher: se a disputa é por uma linha, como o estoque, use a escrita atômica. Se a regra é "um de cada", como um assento por venda, use a restrição. A trava fica para quando a decisão precisa ler várias linhas antes de escrever, que é o assunto da próxima aula.

### 6. Da prática (≈ 40 s)

**TELA:** duas camadas empilhadas. Em cima, a peça **Cache** com um anel de contagem regressiva de "7 min" (valor de exemplo, padrão P21) e o rótulo "reserva: experiência". Embaixo, a peça **Banco de dados** com uma parede grossa e o rótulo "restrição: barreira final". O Cache apaga; o Banco continua de pé.

**NARRAÇÃO:**
Na prática, as plataformas de ingresso usam **duas camadas**. Quando você clica num assento, ele fica reservado por alguns minutos numa memória rápida, com prazo para expirar, e some do mapa dos outros. Isso é a experiência.
A correção mora embaixo, no banco. Se a camada rápida cair, o pior que acontece é alguém clicar num assento que parecia livre e receber "indisponível". Venda dupla não acontece, porque a barreira final é a restrição do banco.
A camada de cache por cima volta no projeto de ingressos, mais adiante.

### 7. Aprofundando (≈ 4 min 50 s)

**TELA:** o título "Aprofundando" e, embaixo, os quatro rótulos que vêm a seguir: A1 a conta da janela · A2 as ferramentas em SQL · A3 a atualização perdida · A4 o teste que prova a corrida.

**NARRAÇÃO:**
Até aqui, o básico. Agora, quatro coisas para usar no trabalho: a conta de quantas vezes alguém cai na janela, as ferramentas escritas em SQL, o contador que perde cliques e o teste que prova a corrida.

#### A1 — De quanto em quanto tempo alguém cai na janela

**TELA:** uma linha do tempo com a janela **w** destacada entre "lê" e "grava" (rótulo "w = 0,03 s", valor de exemplo). Pedidos do mesmo item chegam como pontinhos ao longo da linha; a fórmula "outros pedidos na janela ≈ λ × w" aparece embaixo. Dois cartões lado a lado: "loja pequena: λ = 0,1/s · w = 0,03 s → λ × w = 0,003 (≈ 3 em mil)" e "abertura de vendas: λ = 2.000/s · w = 0,03 s → λ × w = 60" (o segundo cheio de pontinhos, na cor de alerta). Por último, duas etiquetas: "encurtar a janela → corrida mais rara" e "tirar a janela (§4) → corrida fechada".

**NARRAÇÃO:**
A janela é o tempo entre a leitura e a escrita. Se o seu código lê o estoque, chama outro serviço e só depois grava, ela pode durar uns trinta milissegundos.
Chame essa janela de **w**, em segundos. E chame de **lambda** o número de pedidos por segundo sobre o **mesmo** item. Quantos outros pedidos caem, em média, dentro da sua janela? Mais ou menos lambda vezes w.
Numa loja pequena, chega uma compra do mesmo produto a cada dez segundos: lambda é zero vírgula um. Com a janela de trinta milissegundos, a conta dá zero vírgula zero zero três. Umas três compras em cada mil cruzam com outra. É raro, e por isso a equipe diz "nunca deu problema".
Agora a abertura de vendas de um show: dois mil pedidos por segundo disputando os mesmos lugares, com a mesma janela. A conta dá sessenta. Cabem dezenas de outros pedidos dentro de cada janela. A corrida é certa.
É uma estimativa de ordem de grandeza: vale bem enquanto o resultado é pequeno, e quando passa de um, conte com a corrida em quase toda compra.
Duas lições. O mesmo código que passou meses sem defeito quebra no dia do pico. E **encurtar a janela não fecha a corrida**, só a deixa mais rara. Fechar é tirar a janela, com uma das três ferramentas que você acabou de ver.

#### A2 — As ferramentas em SQL, e o que o banco responde

**TELA:** quatro cartões de código, um por vez, cada um com a resposta do banco embaixo.
1. "Escrita atômica": `UPDATE ingressos SET status = 'vendido', comprador = 'ana' WHERE id = 'A12' AND status = 'disponivel';` → `UPDATE 1` (verde, "você ganhou") ou `UPDATE 0` ("alguém foi antes"). Ao lado: "no código: linhas afetadas (psycopg: `cursor.rowcount`)" · "com `RETURNING id`: lista vazia = 0".
2. "Restrição": `ALTER TABLE vendas ADD CONSTRAINT um_por_assento UNIQUE (evento_id, assento);` → `duplicate key value violates unique constraint "um_por_assento"` · `SQLSTATE 23505`. Embaixo: `CHECK (estoque >= 0)` violado → `SQLSTATE 23514`.
3. "Trava pessimista": `BEGIN; SELECT status FROM ingressos WHERE id = 'A12' FOR UPDATE;` → checa no código → `UPDATE …` → `COMMIT;`. O Bruno parado no `SELECT`; quando passa, lê "vendido".
4. "Trava otimista": lê `status = 'disponivel', versao = 7` → `UPDATE … SET status = 'vendido', versao = versao + 1 WHERE id = 'A12' AND versao = 7` → `UPDATE 0` → "leia de novo e decida de novo".
No fim, uma tabela de duas colunas: "`UPDATE 0` · `23505` · `23514` → 'alguém foi antes' → HTTP `409 Conflict`" e "qualquer outro erro → erro de verdade, vai para o log".

**NARRAÇÃO:**
Agora as ferramentas escritas como o banco as recebe.
A escrita atômica é um `UPDATE` com a condição no `WHERE`: mude para vendido onde o assento é o A doze **e** o status ainda é disponível. No terminal do Postgres, a resposta é "UPDATE um", você ganhou, ou "UPDATE zero", a condição já não valia. No seu código, a biblioteca do banco devolve esse número com o nome de **linhas afetadas**. E se você puser `RETURNING` no fim do comando, recebe a lista das linhas que mudaram: lista vazia quer dizer zero.
A restrição de unicidade se cria uma vez, na tabela de vendas: evento e assento não se repetem. A segunda venda do mesmo assento recebe um erro de chave duplicada, com o código padrão **vinte e três quinhentos e cinco**. Esse código padrão de erro se chama **SQLSTATE**. Um `CHECK` violado, como o estoque negativo, devolve o **vinte e três quinhentos e catorze**.
A trava pessimista abre uma transação e lê o assento com `FOR UPDATE`. Quem chega depois fica parado nessa leitura até o primeiro confirmar e, quando passa, já lê "vendido".
A trava otimista usa uma coluna de versão. Você leu "disponível, versão sete" e grava só se a versão ainda for sete, aumentando para oito. Se vier zero linhas, alguém mudou a linha no meio: leia de novo e decida de novo.
E o que fazer com a resposta? "UPDATE zero", vinte e três quinhentos e cinco e vinte e três quinhentos e catorze **não** são falhas do sistema. São o banco dizendo "alguém foi antes". A API responde "esgotado" ou "alguém foi mais rápido", em HTTP normalmente com o código quatrocentos e nove, *Conflict*. Qualquer **outro** erro continua sendo erro, e vai para o log como erro.

#### A3 — Atualização perdida: o contador que esquece cliques

**TELA:** um post com "10 curtidas". Duas faixas, "pedido 1" e "pedido 2": as duas leem 10, somam 1 no código e gravam 11. O contador mostra 11; um rótulo "esperado: 12" na cor de alerta e "uma curtida sumiu, sem erro". Depois, o comando `UPDATE posts SET curtidas = curtidas + 1 WHERE id = 42`, com o pedido 2 esperando e somando em cima do 11 → 12, em verde. Por fim, dois cartões: "curtida: sem regra → atômica sem condição basta" e "estoque: regra 'não passar de zero' → `AND estoque >= 1` dentro do comando".

**NARRAÇÃO:**
Existe uma corrida sem venda dupla, sem erro e sem ninguém reclamar. Um post tem dez curtidas. Dois pedidos chegam juntos. Cada um lê dez, soma um no código e grava onze. O resultado é onze, não doze. Uma curtida sumiu.
Isso é a **atualização perdida**: duas escritas feitas sobre a mesma leitura, e a segunda apaga o efeito da primeira.
A correção é a escrita atômica: "curtidas igual a curtidas mais um", num comando só. O banco lê e soma dentro do mesmo comando, e o segundo pedido espera o primeiro terminar e soma em cima do onze.
Compare com o estoque. Na curtida não existe regra a conferir, toda curtida vale, então a escrita atômica **sem condição** basta. No estoque existe a regra "não passar de zero", então a condição precisa estar **dentro** do comando.

#### A4 — Como provar a corrida com um teste

**TELA:** um teste em quatro passos, que acendem um de cada vez: "1. banco de teste com **1** item em estoque" · "2. N tarefas (ex.: 20) chamando o endpoint, presas numa **barreira** até a última ficar pronta" · "3. solte todas juntas" · "4. confira no banco: exatamente 1 venda, estoque 0 · confira nas respostas: 1 sucesso, N − 1 'esgotado', nenhum 500". Ao lado, a barreira desenhada como uma linha de largada; sem ela, as tarefas saem em fila e não se cruzam. Embaixo: "antes da correção: ✗ falha · depois: ✓ passa" e "passou antes e depois? não está testando a corrida".

**NARRAÇÃO:**
Por último, como provar a corrida. A aula sete ponto um deu a regra: teste de concorrência dispara as operações **ao mesmo tempo**. Na prática, são quatro passos.
Prepare o banco de teste com **um** item em estoque. Crie, por exemplo, vinte tarefas que chamam o endpoint de compra, e segure todas num ponto de largada até a última estar pronta. Esse ponto se chama **barreira**. Sem ela, as tarefas saem uma depois da outra e nunca se cruzam.
Solte todas juntas. E confira em dois lugares. No banco: existe exatamente uma venda, e o estoque é zero. Nas respostas: um sucesso, dezenove "esgotado" e nenhum erro quinhentos.
Rode o teste algumas vezes, porque uma corrida pode não aparecer numa rodada só. O teste precisa **falhar** no código que lê, checa e escreve, e passar depois da correção. Um teste que passa antes e depois não está testando a corrida.

### 8. Com a IA (≈ 2 min)

**TELA:** o título "Com a IA" e os dois rótulos que vêm a seguir: IA1 o básico com a IA · IA2 aprofundando com a IA. Num canto, a etiqueta "a IA executa, você julga". O assistente aparece como um terminal genérico do Claude Code (exemplo; vale qualquer assistente).

**NARRAÇÃO:**
Agora a aula de novo, com um assistente de IA. O exemplo aqui é o Claude Code, mas vale para qualquer assistente. A IA executa; quem julga é você, com o que acabou de aprender. E ela nem sempre acerta.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto: "Tenho a tabela `ingressos (id, status)`. Escreva a compra do assento A12 sem deixar duas pessoas comprarem o mesmo lugar." Embaixo, uma resposta plausível: `UPDATE ingressos SET status = 'vendido' WHERE id = 'A12' AND status = 'disponivel';` e a linha "0 linhas → responder 'já vendido'". Ao lado, o cartão "confira", com três itens que acendem um de cada vez: "condição dentro do comando? ✓" · "confere as linhas afetadas? ✓" · "lê num comando e grava em outro? (aqui não; se aparecer, ✗)".

**NARRAÇÃO:**
Primeiro o básico. Você descreve a tabela de ingressos e pede a compra do assento A doze, sem deixar duas pessoas comprarem o mesmo lugar.
Uma resposta boa se parece com esta: um comando só, "mude para vendido onde o assento é o A doze e o status ainda é disponível", e, se o banco responder zero linhas, "já vendido".
Agora confira com a aula. A condição está dentro do comando? Está. O código olha quantas linhas mudaram? Está. Se a resposta tivesse lido o assento num comando e gravado em outro, seria a corrida da aula, com outra roupa. Nem toda resposta vem assim; por isso você confere.

#### IA2 — aprofundando com a IA

**TELA:** novo pedido: "Agora o teste: 1 item em estoque, 50 pedidos ao mesmo tempo, exatamente 1 venda. E trate o erro de assento duplicado." A resposta plausível tem quatro trechos marcados em alerta: um laço `for i in range(50): comprar('A12')` · `except Exception: return 500` · `BEGIN; SELECT status …; UPDATE …; COMMIT;` "a transação resolve" · uma trava `threading.Lock()` no processo. Quatro cartões "pegue na revisão" acendem: "chamadas em fila, sem barreira? ✗ (A4)" · "`23505` virando 500? ✗ é 409 (A2)" · "ler e gravar dentro da transação, no nível padrão? ✗" · "trava na memória do processo? ✗". No último quadro, duas peças **Servidor (API)**, cada uma com o seu cadeado próprio, as duas gravando no mesmo assento, em alerta.

**NARRAÇÃO:**
Agora o aprofundando. Peça o teste da parte A4: um item em estoque, cinquenta pedidos ao mesmo tempo, exatamente uma venda. E peça para tratar o erro de assento duplicado, da parte A2.
É aqui que a IA mais erra, e quem pega é você. Quatro erros típicos.
Um: o teste chama o endpoint cinquenta vezes num laço, uma depois da outra. Sem barreira, os pedidos nunca se cruzam, e o teste passa antes e depois da correção.
Dois: o vinte e três quinhentos e cinco cai no mesmo tratamento de qualquer erro e vira erro quinhentos. É o banco dizendo "alguém foi antes"; a resposta é o quatrocentos e nove.
Três: ler, checar e gravar em dois comandos dentro de uma transação, como se a transação sozinha resolvesse. No nível padrão, não resolve.
Quatro: uma trava na memória do próprio processo. Funciona no seu computador e falha no dia em que a API roda em duas máquinas, porque cada uma tem a sua trava. A barreira precisa ficar no banco, que todas as máquinas compartilham.
Peça a correção, rode o teste e confira que ele falha no código antigo e passa no novo.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: corrida é ler, decidir e escrever com uma janela no meio. Feche a janela dentro do banco, com uma escrita atômica, uma restrição ou uma trava.
Na próxima aula: os níveis de isolamento, e o que cada um deixa passar.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O endpoint de compra passou em todos os testes e, na primeira venda grande, vendeu o mesmo assento duas vezes. Por que os testes não pegaram, e que teste pegaria? *(→ §2, A1, A4; aula 7.1 §5)*
2. A API roda em três máquinas. Um colega propõe proteger a compra com uma trava em memória dentro do código. Isso fecha a corrida? O que você propõe no lugar? *(→ §8, §4)*
3. O código usa `UPDATE estoque SET qtd = qtd - 1 WHERE produto = 7` para vender o último item. Está seguro? O que falta? *(→ §4, A2)*

<details><summary>Respostas</summary>

1. Porque a corrida depende de uma janela de tempo e de dois pedidos dentro dela; um teste com um pedido por vez nunca cai na janela (como o Therac-25, que só falhou quando as operadoras ficaram rápidas). Pega o teste que dispara muitos pedidos ao mesmo tempo para o último item e exige exatamente uma venda (§2; no pico a janela é atingida quase sempre, A1; o teste com barreira, A4).
2. Não. Cada máquina tem a sua própria trava em memória, então dois pedidos em máquinas diferentes passam juntos. A barreira precisa estar no lugar que todas compartilham, o banco: escrita atômica (`… WHERE status = 'disponivel'`), restrição ("um assento, uma venda") ou `SELECT … FOR UPDATE` (§8, §4).
3. Não. O comando é atômico, mas não tem condição: o segundo comprador leva o estoque a -1. Falta `AND qtd >= 1` no `WHERE`, conferir quantas linhas mudaram (0 = esgotado) e, como segunda barreira, `CHECK (qtd >= 0)`. E lembre: não é o "C" do ACID que impede a venda dupla; é o isolamento junto com a restrição ou a escrita atômica (§4; o código em A2).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. No projeto-espinha (ou na loja do aluno), ache um fluxo de **ler, checar e escrever**: estoque do último item, cupom de uso único, vaga de agenda.
2. Com a sua IA: peça ao Claude Code, ou à IA que você usa, o endpoint "comprar o último item" na sua linguagem. Antes de aceitar, responda:
   - o código lê e depois grava em dois passos?
   - existe uma escrita atômica (`UPDATE … WHERE estoque > 0`) ou uma restrição no banco?
   - o código confere quantas linhas mudaram?
   - a proteção continua valendo com **duas cópias** da API rodando (nada de trava em memória do processo)?
3. Peça à IA um teste que dispare **dois pedidos ao mesmo tempo** contra esse endpoint. Rode antes e depois da correção. Explique para você mesmo por que o primeiro falha.

## Frase-resumo

> **Corrida é ler, decidir e escrever com uma janela no meio. Feche a janela dentro do banco: escrita atômica, restrição ou trava.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Concorrência | duas ou mais atividades acontecendo ao mesmo tempo sobre o mesmo dado |
| Condição de corrida (*race condition*) | quando o resultado depende da ordem em que as atividades se intercalam |
| Ler, checar e escrever (*check-then-act*) | padrão em que a decisão é tomada sobre uma leitura que pode ficar velha antes da escrita |
| Atualização perdida (*lost update*) | duas escritas baseadas na mesma leitura; uma apaga o efeito da outra |
| Escrita atômica | um comando só, que checa e muda junto (`UPDATE … WHERE status = 'disponivel'`) |
| Restrição (*constraint*) | regra guardada no banco que recusa o dado inválido, como "um assento, uma venda" |
| Trava (*lock*) | marca que faz quem chega depois esperar quem chegou antes |
| Trava otimista | não trava nada na leitura; ao gravar, confere se a linha mudou (por um número de versão) e, se mudou, recusa |
| Trava em memória do processo (*mutex*) | trava que só existe dentro de um processo; não protege nada quando a API roda em mais de uma máquina |
| `CHECK` | restrição que recusa um valor fora da regra, como `CHECK (estoque >= 0)` |
| Linhas afetadas | o número que o banco devolve depois de um `UPDATE`: 1 = a mudança aconteceu; 0 = a condição não valia mais (alguém foi antes) |
| SQLSTATE | código de erro padrão do banco; `23505` = violou unicidade, `23514` = violou um `CHECK` |
