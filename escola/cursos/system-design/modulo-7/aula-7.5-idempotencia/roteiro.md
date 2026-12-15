# Aula 7.5 — Idempotência

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~5,4 min de narração (≈ 943 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno faz o botão "pagar" apertado três vezes cobrar uma vez só (chave de idempotência guardada com restrição de unicidade) e faz quem consome uma fila ou um webhook aguentar a mesma mensagem duas vezes (consumidor idempotente ou escrita condicional), cobrindo as bordas (mesma chave com outro conteúdo, chave presa "em andamento") e provando com um teste que dispara os pedidos em paralelo. |
| Pré-requisito | Aula 7.4 (retry) · Aula 6.8 (fila e worker) · Aula 3.3 (transações) · Aula 2.2 (métodos HTTP) |
| Fontes (internas, não narradas) | **Lacuna fina do especialista** (mapa v2 §1): ele não ensina idempotência; usamos o gancho dele e as fontes substitutas. Gancho: E1, vídeo `E1:V53` [07:31] (o gateway avisa o sistema quando o Pix por QR code é pago, ou seja, um webhook). Furos que viram exemplo: `E1:V07` (outbox), `E1:V12` (consumidores do placar), `E1:V01` (passos da saga). Núcleo: documentação do Stripe, "Idempotent requests" (cabeçalho `Idempotency-Key`, chaves guardadas por pelo menos 24 h, a resposta da primeira chamada é devolvida de novo) · blog público do Stripe, "Designing robust and predictable APIs with idempotency" (Brandur Leach, 2017) · RFC 9110 §9.2.2 (métodos idempotentes: PUT, DELETE e os métodos seguros; POST não) · rascunho IETF "The Idempotency-Key HTTP Header Field" (httpapi; chave em processamento → 409 Conflict) · Brandur Leach (2017) também para a sequência com chamada externa: chave "em andamento" numa transação própria → gateway com a mesma chave → resposta guardada · Banco Central, API Pix: identificador único de cada transação (`endToEndId`) no webhook · S3 insight I2-59 · rascunho IETF `Idempotency-Key` (chave reusada com outro conteúdo → 422) · Stripe, "Idempotent requests" (parâmetros diferentes com a mesma chave são recusados) · Brandur Leach (2017), recuperação da chave presa "em andamento" · caixa de ferramentas (privada) itens 17 e 19 (teste em paralelo; escrita condicional) |
| Precisão (⚠) | (1) O teste "já vi esta chave?" num `if` não basta: dois pedidos simultâneos passam juntos. A guarda é a **restrição de unicidade** no banco. Quando o efeito é uma chamada externa (a cobrança no gateway), ele não cabe na transação: (a) grava a chave "em andamento" numa transação própria; (b) chama o gateway com a mesma chave; (c) guarda a resposta na linha da chave; duplicata concorrente recebe 409 / "em andamento", nova tentativa depois de concluída recebe a resposta guardada. Quando o efeito é uma escrita no próprio banco (consumidor idempotente), o id vai na mesma transação do efeito. (1b) Também são idempotentes HEAD, OPTIONS e TRACE; efeito igual não é resposta igual (DELETE repetido pode dar 404, RFC 9110 §9.2.2). (2) Fila e webhook entregam **pelo menos uma vez**; "exatamente uma vez" no efeito = entrega pelo menos uma vez + consumidor idempotente. (3) Grupo de consumidores distribui trabalho, não deduplica (flag de PLACAR [26:01]). (4) O cabeçalho `Idempotency-Key` ainda é um rascunho da IETF; o padrão de fato vem de APIs de pagamento. |
| Fio entre módulos | **Aprofunda o fio "todo padrão assíncrono termina com quem consome é idempotente"**, aberto na aula 6.8 §4 (mapa v2 §6, regra 3), retomado em 12 (outbox, saga), 13 (log, eventos) e 15.5 (checkout). |
| Aplicação de referência | Stripe (chave de idempotência) · webhook do Pix, reais (mapa v2; ver `../../APLICACOES-DE-REFERENCIA.md`, linha antiga 12.3) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (16 perguntas, com gabarito) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos e banco de 16 perguntas em `banco-de-perguntas.md`; "Para aprofundar" A1–A5 (gerar e guardar a chave, a unicidade em SQL e a leitura de `UPDATE 0/1`, soma virando fato único, teste em paralelo, prazo da chave presa e limpeza); ponteiros no teste; ficha corrigida: o fio do consumidor idempotente foi aberto na 6.8, não aqui; narração sem mudança |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** linhas de vida: **Cliente** à esquerda, **Servidor (API)** à direita. Uma seta "pagar R$ 100 (valor de exemplo)" vai até o servidor; o servidor mostra ✓ "cobrado". A seta de volta, com a resposta, ganha um ✗ na cor de alerta: "timeout". O Cliente mostra um ponto de interrogação e repete a seta, com o rótulo "retry".

**NARRAÇÃO:**
Na aula passada, você aprendeu a tentar de novo. Agora veja o problema.
O app manda "pagar cem reais". O servidor cobra o cartão. A resposta se perde no caminho, e o app recebe um tempo esgotado.
Do lado do app, é impossível saber se o pedido não chegou, ou se chegou, foi feito, e só a resposta sumiu. Se ele tentar de novo, cobra duas vezes?

### 2. O que é idempotente (≈ 1 min)

**TELA:** dois cartões lado a lado. Cartão 1: "marcar pedido 42 como pago" repetido três vezes; o estado final é o mesmo, com ✓. Cartão 2: "somar R$ 50 ao saldo" repetido três vezes; o saldo sobe três vezes, com ✗. Embaixo, uma faixa com os métodos HTTP: "GET · HEAD · OPTIONS · TRACE · PUT · DELETE: idempotentes" e "POST: não"; uma nota pequena: "mesmo efeito ≠ mesma resposta (DELETE repetido → 404)".

**NARRAÇÃO:**
Uma operação é **idempotente** quando fazer duas, três, dez vezes dá o mesmo efeito que fazer uma vez.
"Marcar o pedido quarenta e dois como pago" é idempotente: depois da primeira vez, as outras não mudam nada.
"Somar cinquenta reais ao saldo" não é: cada repetição soma de novo.
O HTTP já separa isso. GET, PUT e DELETE são idempotentes por definição, assim como HEAD, OPTIONS e TRACE. POST, que é o que normalmente cria um pagamento ou um pedido, não é. E repare: o que se repete igual é o efeito, não a resposta. Apagar de novo pode responder "não encontrado".
E esta é a regra que fecha a aula anterior: **só é seguro repetir o que é idempotente**. Se a operação não é, você precisa torná-la.

### 3. A chave de idempotência (≈ 1 min 45 s)

**TELA:** o Cliente gera um cartão "chave: a1b2… (valor de exemplo)" no momento do primeiro toque em "pagar" e o prende no pedido. No servidor, uma tabela na peça **Banco de dados** com as colunas "chave (única)", "situação" e "resposta salva". Primeira chegada, em três passos numerados: (1) a linha nasce com "em andamento", numa moldura tracejada própria, "transação 1"; (2) uma seta sai para uma caixa cinza "gateway do cartão", levando a mesma chave, **fora** de qualquer moldura; (3) a resposta volta e é gravada na linha, que passa a "concluída". Dois pedidos com a mesma chave chegam no mesmo instante: um cria a linha, o outro esbarra na coluna única e volta com "409 · em andamento". Depois, uma nova tentativa com a mesma chave chega quando a linha já está "concluída" e volta com a resposta guardada, sem passar pela cobrança. Por fim, dois casos de borda: (a) a mesma chave chega com "R$ 120" no lugar de "R$ 100"; a linha guarda uma "impressão do pedido" que não bate, e a resposta é "422 · chave reusada com outro pedido"; (b) a linha fica parada em "em andamento" porque o servidor caiu no meio; um relógio "prazo vencido" acende, e uma nova tentativa chama o gateway de novo com a mesma chave, que devolve a cobrança original.

**NARRAÇÃO:**
A técnica mais usada para isso é a **chave de idempotência**.
O app gera um identificador único para a **intenção** de pagar, não para cada tentativa. Toda tentativa daquele mesmo pagamento leva a mesma chave, num cabeçalho do pedido.
No servidor, a chave vai para uma tabela em que ela é **única**. A cobrança no cartão é uma chamada externa, então ela não cabe dentro da transação do banco. A ordem é esta. Primeiro, o servidor grava a chave como "em andamento" e confirma. Depois, chama o gateway passando a mesma chave. Por fim, guarda a resposta na linha da chave. Se a mesma chave chegar enquanto a primeira está em andamento, recebe "ainda processando". Se chegar depois, o servidor não cobra: devolve a resposta que guardou.
Um detalhe que pega muita gente: não basta um "se eu já vi essa chave" no código. Dois pedidos iguais podem chegar no mesmo milissegundo e passar os dois pelo teste. Quem garante é a **restrição de unicidade no banco**: só um consegue gravar.
E duas bordas que separam o desenho certo do quase certo. Primeiro: guarde junto da chave uma impressão do pedido, o valor e o destino. Se a mesma chave voltar com outro valor, é um defeito do app, e o servidor recusa, em vez de devolver a resposta de outra compra. Segundo: se o servidor cair entre gravar "em andamento" e guardar a resposta, a linha fica presa. Depois de um prazo, uma nova tentativa pode chamar o gateway de novo, porque ela leva a mesma chave e o gateway também é idempotente.
É assim que APIs de pagamento como a do Stripe funcionam. Elas guardam cada chave por pelo menos um dia, e a IETF está padronizando um cabeçalho para isso.

### 4. O consumidor idempotente (≈ 1 min 25 s)

**TELA:** uma peça **Fila** entregando uma mensagem "Pix recebido · id E2E-123 (valor de exemplo)" a um **worker**. O worker processa, mas cai antes de confirmar a entrega (✗ "caiu antes do ok"). A fila entrega a mesma mensagem de novo. O worker consulta uma tabela "eventos processados (id único)" no **Banco de dados**: o id já está lá, então ele confirma e ignora. Ao lado, um segundo caminho, sem tabela: uma linha de código genérica "atualizar pedido 42 para pago, só se estiver aguardando" e um contador "linhas alteradas: 1" na primeira entrega e "0" na segunda. Embaixo, uma faixa: "entrega: pelo menos uma vez + consumidor idempotente = efeito uma vez".

**NARRAÇÃO:**
O mesmo problema aparece do outro lado, sem botão nenhum.
Quando o Pix cai, o provedor de pagamento avisa o seu sistema por um **webhook**. Filas funcionam do mesmo jeito. Os dois entregam **pelo menos uma vez**: se o seu consumidor processa a mensagem e cai antes de confirmar, ela chega de novo. Uma entrega duplicada não é defeito do provedor; é o contrato.
A defesa é o **consumidor idempotente**. Cada mensagem tem um identificador único. No Pix, cada transação tem o dela. O consumidor grava esse identificador numa tabela de únicos, na mesma transação do efeito. Se ele chegar de novo, o consumidor reconhece, confirma e não faz nada.
Às vezes nem precisa de tabela: dá para tornar o próprio efeito idempotente. "Atualize o pedido para pago, só se ele ainda estiver aguardando" muda uma linha na primeira entrega e zero linhas na segunda. A condição dentro da escrita faz o papel da guarda.
"Exatamente uma vez", na prática, é isto: entrega pelo menos uma vez, e quem consome é idempotente.
Guarde essa frase, porque ela vai voltar em todo o curso: **todo padrão assíncrono termina com "e quem consome é idempotente"**.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato, "cobra uma vez só"; no outro, "uma tabela a mais · uma escrita a mais por pedido · limpeza das chaves antigas · o app precisa guardar a chave".

**NARRAÇÃO:**
O preço: uma tabela a mais, uma escrita a mais por pedido, uma rotina para apagar chaves velhas, e um app que precisa guardar a chave entre as tentativas. É pouco perto de explicar uma cobrança dupla a um cliente.

### 6. Da prática (≈ 50 s)

**TELA:** três desenhos pequenos lado a lado: "publica o evento", "consumidores do placar", "passos da saga". Em cada um, a seta final termina num ponto de interrogação na cor de alerta: "e se chegar duas vezes?". Depois, um botão "pagar" desabilitado, com a etiqueta "ajuda, mas não protege". Por fim, dois testes lado a lado: "pedido, depois pedido igual: passa" e "dois pedidos iguais ao mesmo tempo: uma cobrança só ✓".

**NARRAÇÃO:**
Quando você estudar padrões assíncronos por aí, em vídeos e até em livros, repare numa coisa. Muitas explicações param em "publica o evento" e não dizem o que acontece quando ele chega duas vezes. Faça essa pergunta sempre. É nela que mora o bug de produção.
E um conselho prático nosso: desabilitar o botão depois do primeiro toque ajuda o usuário, mas não protege nada. A proteção mora no servidor e no banco. E o teste que prova isso dispara os dois pedidos ao mesmo tempo. Mandar um, esperar a resposta e mandar o outro nunca acha a corrida.

### 7. Com a IA (≈ 30 s)

**TELA:** uma conversa genérica com uma IA. O pedido: "torne este endpoint de pagamento idempotente". A resposta mostra um trecho "se a chave existe no cache, devolve"; três etiquetas acendem na cor de alerta: "verificação sem unicidade no banco", "chave sem a loja (tenant)", "chamada ao gateway dentro da transação". Embaixo, o pedido de conferência: "agora escreva o teste que dispara dois pedidos iguais em paralelo".

**NARRAÇÃO:**
Peça à IA para tornar o endpoint idempotente, e depois procure três erros que ela costuma cometer. A verificação feita num `if` ou num cache, sem a unicidade no banco. A chave sem o dono: num sistema com várias lojas, duas lojas podem gerar a mesma chave, então a unicidade é da loja mais a chave. E a chamada ao gateway dentro da transação do banco. Por fim, peça o teste que dispara dois pedidos iguais ao mesmo tempo, e rode.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: só repita o que é idempotente. No pedido, use uma chave de idempotência guardada como única. Na fila e no webhook, um consumidor que reconhece o que já fez.
Na próxima aula: como saber o que o sistema está fazendo agora.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. O app manda "pagar R$ 100" com a chave a1b2, recebe tempo esgotado e, por um defeito, repete com a mesma chave e "R$ 120". O que o servidor deve fazer, e por que devolver a resposta guardada seria errado? *(→ §3)*
2. O servidor gravou a chave como "em andamento", chamou o gateway (que cobrou) e caiu antes de guardar a resposta. Dez minutos depois, o app tenta de novo com a mesma chave. O que acontece no desenho da aula, e por que não há cobrança dupla? *(→ §3, A5)*
3. O webhook do Pix chegou duas vezes, e o seu consumidor faz "somar R$ 50 ao saldo da loja". Dê duas formas de torná-lo idempotente. *(→ §4, A3)*

<details><summary>Respostas</summary>

1. Recusar (por exemplo, 422 "chave reusada com outro pedido"). A linha da chave guarda uma impressão do pedido (valor e destino); como ela não bate, devolver a resposta guardada diria "pago" para uma compra de R$ 120 que nunca foi cobrada. Mesma chave tem de significar mesma intenção. (§3)
2. A linha está presa em "em andamento" com o prazo vencido. A nova tentativa chama o gateway de novo **com a mesma chave**; o gateway, que também é idempotente, reconhece a chave e devolve a cobrança original, sem cobrar outra vez. O servidor guarda essa resposta e marca a linha como concluída. (§3, A5)
3. (a) Gravar o identificador único da transação Pix numa tabela de processados com restrição de unicidade, na mesma transação da soma; a segunda entrega esbarra na unicidade e é só confirmada. (b) Trocar a soma por um efeito idempotente: registrar o recebimento como uma linha única por identificador da transação e calcular o saldo a partir delas. Em nenhum caso é defeito do provedor: entrega pelo menos uma vez é o contrato. (§4, A3)
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. No clone (ou num app seu), liste as operações que **criam** ou **cobram** algo (criar pedido, pagar, enviar mensagem). Para cada uma, responda: é idempotente hoje? O que acontece se o app repetir o pedido depois de um tempo esgotado?
2. Escolha uma e desenhe a tabela de chaves: colunas, qual é única, quando a linha nasce, quando morre.
3. Liste os consumidores de fila ou de webhook que você tem (ou terá). Para cada um, escreva qual é o identificador único da mensagem.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para implementar a chave de idempotência no endpoint de pagamento do clone. Revise você mesmo: a chave tem restrição de unicidade no banco? A chave é gravada como "em andamento" **antes** de chamar o gateway, a chamada leva a mesma chave, e a resposta é guardada depois na linha da chave? O que acontece com dois pedidos simultâneos com a mesma chave? Peça um teste que dispare os dois ao mesmo tempo.

## Frase-resumo

> **Só repita o que é idempotente. No pedido, chave de idempotência guardada como única; na fila e no webhook, quem consome reconhece o que já fez.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Idempotente | fazer várias vezes dá o mesmo efeito que fazer uma vez |
| Chave de idempotência | identificador único de uma intenção, que acompanha todas as tentativas dela |
| Restrição de unicidade | regra do banco que impede duas linhas com o mesmo valor numa coluna |
| Webhook | o aviso que um sistema externo manda ao seu quando algo acontece (ex.: Pix recebido) |
| Entrega pelo menos uma vez | garantia de que a mensagem chega, com a possibilidade de chegar repetida |
| Consumidor idempotente | quem processa mensagens e reconhece as que já processou |
| "Exatamente uma vez" | efeito único, obtido com entrega pelo menos uma vez + consumidor idempotente |
| Impressão do pedido (*fingerprint*) | resumo do conteúdo do pedido guardado com a chave, para recusar a mesma chave com outro conteúdo |
| Escrita condicional | escrita que só acontece se o estado atual for o esperado (ex.: "só se ainda estiver aguardando") |
| UUID | identificador de 128 bits gerado ao acaso, praticamente impossível de repetir; o formato mais comum de chave de idempotência |
| `ON CONFLICT DO NOTHING` | cláusula do PostgreSQL que faz um `INSERT` não fazer nada, em vez de dar erro, quando bate numa restrição de unicidade |
| Livro de lançamentos | tabela em que cada movimento de dinheiro é uma linha única que nunca muda; o saldo é a soma delas |

## Para aprofundar (leitura, fora do vídeo)

**A1 · Gerar e guardar a chave.** A chave nasce **no app**, no primeiro toque em "pagar", e é gravada no próprio app (na memória da tela e, no celular, no armazenamento local) **antes** do primeiro envio. Assim, se o app fechar e abrir de novo, a nova tentativa leva a mesma chave. O formato mais comum é um **UUID versão 4**: 128 bits sorteados, escritos como `3f1c9a7e-…`, com chance de repetição desprezível. Não sirva de chave: a hora do pedido (dois pedidos no mesmo milissegundo colidem), o id do usuário (todo pagamento dele teria a mesma chave) ou um número que o servidor gera (o app precisaria de uma ida ao servidor só para pegar a chave, e essa ida também pode se perder). Guardar chaves custa disco, e a conta é simples: **pedidos por dia × dias guardados × tamanho da linha**. Exemplo: 50 mil pagamentos por dia, guardados por 3 dias, com linhas de 1 KB (chave, impressão, situação e resposta salva): 50.000 × 3 × 1 KB = 150 MB. É pouco; o que não pode é guardar para sempre sem limpeza (A5).

**A2 · A unicidade em SQL, e como ler a resposta do banco.** Em PostgreSQL, a tabela de chaves tem uma restrição de unicidade sobre **(loja, chave)**: `UNIQUE (loja_id, chave)`. O primeiro passo da §3 é um `INSERT INTO chaves (loja_id, chave, impressao, situacao) VALUES (…, 'em andamento') ON CONFLICT DO NOTHING RETURNING id`. Se o `INSERT` devolve uma linha, este pedido é o primeiro: siga para o gateway. Se não devolve nada, a chave já existia: leia a linha e decida. Impressão diferente → recuse com **422**. Situação "em andamento" e dentro do prazo → **409**, "ainda processando". Situação "concluída" → devolva a resposta salva, com o mesmo status da primeira vez. (Os códigos 409 e 422 são os da aula 2.2 §4.) A escrita condicional da §4 se lê do mesmo jeito: `UPDATE pedidos SET situacao = 'pago' WHERE id = 42 AND situacao = 'aguardando'`. No `psql`, o banco responde `UPDATE 1` (uma linha mudou: esta foi a primeira entrega) ou `UPDATE 0` (nada mudou: a mensagem já tinha sido aplicada, ou o pedido está noutra situação). Na sua linguagem, o mesmo número vem como "linhas afetadas" (por exemplo, `rowcount`). `UPDATE 0` não é erro: o consumidor confirma a mensagem e segue.

**A3 · Quando o efeito é uma soma: transforme-a num fato único.** "Somar R$ 50 ao saldo" nunca é idempotente sozinho. Há dois jeitos de proteger. (a) Guardar o id da mensagem numa tabela de processados com unicidade, **na mesma transação** da soma: se a soma acontecer, o id fica gravado junto; se a transação falhar, nenhum dos dois fica. (b) Trocar a soma por um fato: em vez de mudar um número, grave uma linha num **livro de lançamentos** ("recebido R$ 50, transação Pix E2E-123"), com unicidade no id da transação. A segunda entrega esbarra na unicidade e não entra. O saldo passa a ser a soma das linhas (ou um total recalculado a partir delas). O jeito (b) tem uma vantagem a mais: dá para conferir, linha a linha, de onde veio cada centavo do saldo.

**A4 · O teste que acha a corrida.** Mandar um pedido, esperar e mandar outro testa só a nova tentativa, nunca a corrida. O teste dispara os dois **ao mesmo tempo**. Em Python, por exemplo, `asyncio.gather(pagar(chave), pagar(chave))`, com um cliente HTTP assíncrono; no terminal, `curl … & curl … & wait`. Use um gateway falso que conta as cobranças. Confira três coisas: o gateway foi chamado **uma** vez; existe **uma** linha na tabela de chaves; uma das respostas é o sucesso e a outra é 409 (ou a mesma resposta de sucesso, se chegou depois). Como a corrida depende de quem chega primeiro, rode o teste várias vezes (por exemplo, 50 repetições num laço): um teste de corrida que passa uma vez não prova nada.

**A5 · A chave presa e a limpeza.** O prazo que libera uma chave presa em "em andamento" precisa ser **maior** que o tempo máximo que a chamada ao gateway pode levar, o timeout da aula 7.4 §2, com folga. Se o prazo for menor, uma nova tentativa pode chamar o gateway enquanto a primeira chamada ainda está viva; o gateway idempotente segura a cobrança, mas a sua tabela fica com duas tentativas pisando na mesma linha. Por isso, a nova tentativa depois do prazo **atualiza a própria linha** (de "em andamento" para "concluída", com a resposta do gateway), nunca cria outra. Já a limpeza é uma rotina periódica que apaga as chaves mais velhas que o prazo de guarda. Esse prazo precisa ser maior que o tempo durante o qual o app pode repetir o pedido: se o app pode tentar de novo amanhã, guardar a chave só por uma hora reabre a cobrança dupla.
