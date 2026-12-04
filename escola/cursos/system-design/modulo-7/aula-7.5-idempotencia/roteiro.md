# Aula 7.5 — Idempotência

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~4,0 min de narração (≈ 698 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno faz o botão "pagar" apertado três vezes cobrar uma vez só (chave de idempotência guardada com restrição de unicidade) e faz quem consome uma fila ou um webhook aguentar a mesma mensagem duas vezes (consumidor idempotente). |
| Pré-requisito | Aula 7.4 (retry) · Aula 6.8 (fila e worker) · Aula 3.3 (transações) · Aula 2.2 (métodos HTTP) |
| Fontes (internas, não narradas) | **Lacuna fina do Renato** (mapa v2 §1): ele não ensina idempotência; usamos o gancho dele e as fontes substitutas. Gancho: Renato Augusto, YouTube `jHbI9ej5O1Y` [07:31] (o gateway avisa o sistema quando o Pix por QR code é pago, ou seja, um webhook). Furos que viram exemplo: `voeWcHeYzLI` (outbox), `GwK9hxNS7l4` (consumidores do placar), `wfcEM5GNOaE` (passos da saga). Núcleo: documentação do Stripe, "Idempotent requests" (cabeçalho `Idempotency-Key`, chaves guardadas por pelo menos 24 h, a resposta da primeira chamada é devolvida de novo) · blog público do Stripe, "Designing robust and predictable APIs with idempotency" (Brandur Leach, 2017) · RFC 9110 §9.2.2 (métodos idempotentes: PUT, DELETE e os métodos seguros; POST não) · rascunho IETF "The Idempotency-Key HTTP Header Field" (httpapi; chave em processamento → 409 Conflict) · Brandur Leach (2017) também para a sequência com chamada externa: chave "em andamento" numa transação própria → gateway com a mesma chave → resposta guardada · Banco Central, API Pix: identificador único de cada transação (`endToEndId`) no webhook · S3 insight I2-59 |
| Precisão (⚠) | (1) O teste "já vi esta chave?" num `if` não basta: dois pedidos simultâneos passam juntos. A guarda é a **restrição de unicidade** no banco. Quando o efeito é uma chamada externa (a cobrança no gateway), ele não cabe na transação: (a) grava a chave "em andamento" numa transação própria; (b) chama o gateway com a mesma chave; (c) guarda a resposta na linha da chave; duplicata concorrente recebe 409 / "em andamento", nova tentativa depois de concluída recebe a resposta guardada. Quando o efeito é uma escrita no próprio banco (consumidor idempotente), o id vai na mesma transação do efeito. (1b) Também são idempotentes HEAD, OPTIONS e TRACE; efeito igual não é resposta igual (DELETE repetido pode dar 404, RFC 9110 §9.2.2). (2) Fila e webhook entregam **pelo menos uma vez**; "exatamente uma vez" no efeito = entrega pelo menos uma vez + consumidor idempotente. (3) Grupo de consumidores distribui trabalho, não deduplica (flag de PLACAR [26:01]). (4) O cabeçalho `Idempotency-Key` ainda é um rascunho da IETF; o padrão de fato vem de APIs de pagamento. |
| Fio entre módulos | **Abre o fio "todo padrão assíncrono termina com quem consome é idempotente"** (mapa v2 §6, regra 3), retomado em 12 (outbox, saga), 13 (log, eventos) e 15.5 (checkout). |
| Aplicação de referência | Stripe (chave de idempotência) · webhook do Pix, reais (mapa v2; ver `../../APLICACOES-DE-REFERENCIA.md`, linha antiga 12.3) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 |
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

### 3. A chave de idempotência (≈ 1 min 20 s)

**TELA:** o Cliente gera um cartão "chave: a1b2… (valor de exemplo)" no momento do primeiro toque em "pagar" e o prende no pedido. No servidor, uma tabela na peça **Banco de dados** com as colunas "chave (única)", "situação" e "resposta salva". Primeira chegada, em três passos numerados: (1) a linha nasce com "em andamento", numa moldura tracejada própria, "transação 1"; (2) uma seta sai para uma caixa cinza "gateway do cartão", levando a mesma chave, **fora** de qualquer moldura; (3) a resposta volta e é gravada na linha, que passa a "concluída". Dois pedidos com a mesma chave chegam no mesmo instante: um cria a linha, o outro esbarra na coluna única e volta com "409 · em andamento". Depois, uma nova tentativa com a mesma chave chega quando a linha já está "concluída" e volta com a resposta guardada, sem passar pela cobrança.

**NARRAÇÃO:**
A técnica mais usada para isso é a **chave de idempotência**.
O app gera um identificador único para a **intenção** de pagar, não para cada tentativa. Toda tentativa daquele mesmo pagamento leva a mesma chave, num cabeçalho do pedido.
No servidor, a chave vai para uma tabela em que ela é **única**. A cobrança no cartão é uma chamada externa, então ela não cabe dentro da transação do banco. A ordem é esta. Primeiro, o servidor grava a chave como "em andamento" e confirma. Depois, chama o gateway passando a mesma chave. Por fim, guarda a resposta na linha da chave. Se a mesma chave chegar enquanto a primeira está em andamento, recebe "ainda processando". Se chegar depois, o servidor não cobra: devolve a resposta que guardou.
Um detalhe que pega muita gente: não basta um "se eu já vi essa chave" no código. Dois pedidos iguais podem chegar no mesmo milissegundo e passar os dois pelo teste. Quem garante é a **restrição de unicidade no banco**: só um consegue gravar.
É assim que APIs de pagamento como a do Stripe funcionam. Elas guardam cada chave por pelo menos um dia, e a IETF está padronizando um cabeçalho para isso.

### 4. O consumidor idempotente (≈ 1 min 10 s)

**TELA:** uma peça **Fila** entregando uma mensagem "Pix recebido · id E2E-123 (valor de exemplo)" a um **worker**. O worker processa, mas cai antes de confirmar a entrega (✗ "caiu antes do ok"). A fila entrega a mesma mensagem de novo. O worker consulta uma tabela "eventos processados (id único)" no **Banco de dados**: o id já está lá, então ele confirma e ignora. Embaixo, uma faixa: "entrega: pelo menos uma vez + consumidor idempotente = efeito uma vez".

**NARRAÇÃO:**
O mesmo problema aparece do outro lado, sem botão nenhum.
Quando o Pix cai, o provedor de pagamento avisa o seu sistema por um **webhook**. Filas funcionam do mesmo jeito. Os dois entregam **pelo menos uma vez**: se o seu consumidor processa a mensagem e cai antes de confirmar, ela chega de novo. Uma entrega duplicada não é defeito do provedor; é o contrato.
A defesa é o **consumidor idempotente**. Cada mensagem tem um identificador único. No Pix, cada transação tem o dela. O consumidor grava esse identificador numa tabela de únicos, na mesma transação do efeito. Se ele chegar de novo, o consumidor reconhece, confirma e não faz nada.
"Exatamente uma vez", na prática, é isto: entrega pelo menos uma vez, e quem consome é idempotente.
Guarde essa frase, porque ela vai voltar em todo o curso: **todo padrão assíncrono termina com "e quem consome é idempotente"**.

### 5. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato, "cobra uma vez só"; no outro, "uma tabela a mais · uma escrita a mais por pedido · limpeza das chaves antigas · o app precisa guardar a chave".

**NARRAÇÃO:**
O preço: uma tabela a mais, uma escrita a mais por pedido, uma rotina para apagar chaves velhas, e um app que precisa guardar a chave entre as tentativas. É pouco perto de explicar uma cobrança dupla a um cliente.

### 6. Da prática (≈ 40 s)

**TELA:** três desenhos pequenos lado a lado: "publica o evento", "consumidores do placar", "passos da saga". Em cada um, a seta final termina num ponto de interrogação na cor de alerta: "e se chegar duas vezes?". Depois, um botão "pagar" desabilitado, com a etiqueta "ajuda, mas não protege".

**NARRAÇÃO:**
Quando você estudar padrões assíncronos por aí, em vídeos e até em livros, repare numa coisa. Muitas explicações param em "publica o evento" e não dizem o que acontece quando ele chega duas vezes. Faça essa pergunta sempre. É nela que mora o bug de produção.
E um conselho prático nosso: desabilitar o botão depois do primeiro toque ajuda o usuário, mas não protege nada. A proteção mora no servidor e no banco.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: só repita o que é idempotente. No pedido, use uma chave de idempotência guardada como única. Na fila e no webhook, um consumidor que reconhece o que já fez.
Na próxima aula: como saber o que o sistema está fazendo agora.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. "Somar R$ 50 ao saldo" é idempotente? E "definir o saldo como R$ 150"? Por quê?
2. Por que checar "já vi esta chave?" com um `if` no código não basta?
3. O webhook do Pix chegou duas vezes. É um defeito do provedor? Como o seu sistema deve reagir?

<details><summary>Respostas</summary>

1. Somar não é: cada repetição soma de novo. Definir o saldo é: repetir deixa o mesmo valor. (Definir tem outro risco, sobrescrever uma mudança de outra pessoa, que é assunto do Módulo 12.)
2. Porque dois pedidos com a mesma chave podem chegar ao mesmo tempo e passar os dois pelo `if` antes de qualquer um gravar. Quem garante é a restrição de unicidade no banco: a chave é gravada como "em andamento" antes da cobrança, só um dos dois consegue gravar, e o outro recebe "ainda processando".
3. Não: webhooks e filas entregam pelo menos uma vez, e duplicata faz parte do contrato. O consumidor procura o identificador único da transação na tabela de processados; se já estiver lá, confirma o recebimento e não faz nada.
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
