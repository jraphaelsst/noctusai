# Banco de perguntas — Aula 7.5 — Idempotência

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- Depois de um timeout, o cliente não sabe se o pedido foi feito; repetir pode duplicar → §1
- Idempotente: repetir dá o mesmo efeito que fazer uma vez; efeito igual ≠ resposta igual → §2
- Métodos HTTP idempotentes (GET, HEAD, OPTIONS, TRACE, PUT, DELETE) e o POST, que não é → §2; aula 2.2 §3
- Chave de idempotência: identifica a intenção, não a tentativa → §3, A1
- Restrição de unicidade como a guarda real (o `if` não basta) → §3, A2
- Sequência com chamada externa: "em andamento" numa transação própria → gateway com a mesma chave → resposta guardada → §3
- Impressão do pedido (mesma chave, outro conteúdo) → §3
- Chave presa "em andamento" e o prazo → §3, A5
- Entrega pelo menos uma vez; "exatamente uma vez" = pelo menos uma vez + consumidor idempotente → §4; aula 6.8 §4
- Consumidor idempotente (tabela de processados na mesma transação) e escrita condicional → §4, A2, A3
- Livro de lançamentos: a soma vira fato único → A3

### Números e contas
- Disco das chaves = pedidos por dia × dias guardados × tamanho da linha → A1
- Stripe guarda chaves por pelo menos 24 h → §3
- Prazo da chave presa > timeout da chamada ao gateway → A5; aula 7.4 §2
- Prazo de guarda > janela em que o app pode repetir → A5

### Como fazer
- Gerar a chave (UUID v4) no app, no primeiro toque, e guardá-la antes de enviar → A1
- `UNIQUE (loja_id, chave)` + `INSERT … ON CONFLICT DO NOTHING RETURNING` e a decisão a partir da linha existente (409 · 422 · resposta salva) → A2
- Escrita condicional e a leitura de `UPDATE 1` / `UPDATE 0` (linhas afetadas) → §4, A2
- Teste que dispara dois pedidos iguais em paralelo, com gateway falso que conta, repetido várias vezes → §6, A4

### Julgamento
- Quando usar tabela de processados × escrita condicional × livro de lançamentos → §4, A3
- O que acontece com a chave reusada com outro conteúdo (recusar, não devolver a resposta guardada) → §3
- O custo (tabela, escrita a mais, limpeza, app guardando a chave) vale perto de uma cobrança dupla → §5
- Desabilitar o botão ajuda o usuário, não protege → §6

### Crenças erradas (com o caso que a refuta)
- "Um `if já vi a chave` resolve" → dois pedidos no mesmo milissegundo passam juntos (§3, §6)
- "Mensagem duplicada é defeito do provedor" → pelo menos uma vez é o contrato da fila e do webhook (§4)
- "Desabilitar o botão protege" → o app pode repetir sozinho depois do timeout; a proteção mora no servidor (§1, §6)
- "Se a operação deu o mesmo efeito, a resposta tem de ser a mesma" → DELETE repetido responde 404 (§2)
- "Chamar o gateway dentro da transação deixa tudo atômico" → a transação só cobre o banco (§3; aula 3.3 §6)
- "Passou no teste sequencial, está protegido" → sequencial nunca acha a corrida (§6, A4)
- "A chave pode ser a hora ou o id do usuário" → colisão no mesmo milissegundo; todo pagamento do usuário com a mesma chave (A1)

### Casos reais
- API de pagamentos do Stripe: cabeçalho `Idempotency-Key`, chave guardada por ≥ 24 h, resposta repetida → §3
- Rascunho IETF do cabeçalho `Idempotency-Key` (409 em processamento; 422 reuso com outro conteúdo) → §3, A2
- Webhook do Pix com identificador único de cada transação (`endToEndId`) → §4

### Ligações
- Vem de: aula 7.4 §3 (retry e a "quinta regra"), aula 6.8 §4 (consumidor idempotente, apresentado), aula 3.3 §6 (a transação acaba no banco), aula 2.2 §3–§4 (métodos e status 409/422) → §1, §2, §3
- Vai para: outbox e saga (módulo 12), log de eventos (módulo 13), checkout (15.5) — só citados, não cobrados
- Confunde-se com: "seguro" (GET) × "idempotente" (PUT, DELETE); deduplicar no cliente × no servidor

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que o retry depois de um timeout exige idempotência, diferenciando efeito de resposta.
- **O2** diferenciar a verificação no código da restrição de unicidade no banco, e justificar qual protege.
- **O3** decidir a sequência certa da chave de idempotência com chamada externa e tratar as bordas (outro conteúdo, chave presa).
- **O4** tornar idempotente um consumidor de fila ou webhook (tabela de processados, escrita condicional ou livro de lançamentos).
- **O5** calcular o disco das chaves e escolher prazos (chave presa e guarda).
- **O6** encontrar e interpretar a prova: a resposta do banco (`UPDATE 0/1`, `RETURNING` vazio) e o teste em paralelo.
- **O7** criticar uma implementação (de colega ou de IA) pelos erros típicos.

## Banco de perguntas

**P1 · O1 · explicar · → §1, §2**
O app manda "criar pedido" e recebe tempo esgotado. Explique por que o app não tem como saber se o pedido foi criado, e por que isso torna perigoso tentar de novo um POST.
- *Gabarito:* o timeout só diz que a resposta não chegou. O pedido pode não ter chegado, ou ter chegado, sido feito e só a resposta ter sumido. O POST não é idempotente: se foi feito, repetir cria um segundo pedido.
- *Erro típico:* "se deu timeout, o servidor não fez nada". Confunde "não recebi resposta" com "não foi feito".

**P2 · O1 · diferenciar · → §2**
"Definir o estoque do produto 9 como 7" e "baixar 1 do estoque do produto 9": qual é idempotente? E por que um DELETE repetido que responde 404 continua idempotente?
- *Gabarito:* definir como 7 é idempotente (o estado final é 7 em qualquer repetição); baixar 1 não é (cada repetição baixa de novo). O DELETE é idempotente porque o efeito (o item não existe) é o mesmo; a resposta pode mudar.
- *Erro típico:* "o DELETE deu 404 na segunda vez, então não é idempotente". Idempotência é sobre o efeito, não sobre a resposta.

**P3 · O2 · diferenciar · → §3, A2**
Qual a diferença entre "consultar se a chave existe e, se não existir, gravar" no código e uma restrição `UNIQUE (loja_id, chave)` no banco? Dê o cenário em que só a segunda protege.
- *Gabarito:* a consulta e a gravação são dois passos: dois pedidos simultâneos consultam, os dois veem "não existe" e os dois gravam e cobram. A restrição de unicidade é conferida pelo próprio banco na gravação: só um consegue gravar; o outro recebe conflito (ou `RETURNING` vazio, com `ON CONFLICT DO NOTHING`).
- *Erro típico:* "o código é rápido, a chance de dois chegarem juntos é desprezível". Retry com timeout e duplo toque produzem exatamente pedidos simultâneos.

**P4 · O3 · decidir · → §3; aula 3.3 §6**
Um colega escreve: abre a transação, grava a chave, chama o gateway, grava a resposta, faz o commit. Que problemas isso tem, e qual é a ordem certa?
- *Gabarito:* o gateway fica fora da moldura da transação: se o commit falhar depois da cobrança, o banco desfaz a chave e a cobrança fica sem registro; e a transação fica aberta (e a linha travada) enquanto espera o gateway. Ordem certa: (1) grava "em andamento" numa transação própria e confirma; (2) chama o gateway com a mesma chave; (3) guarda a resposta na linha.
- *Erro típico:* "está tudo dentro da transação, então é atômico". A transação só cobre o banco.

**P5 · O3 · decidir · → §3** *(teste da aula, 1)*
O app manda "pagar R$ 100" com a chave a1b2, recebe tempo esgotado e, por um defeito, repete com a mesma chave e "R$ 120". O que o servidor faz, e por que devolver a resposta guardada seria errado?
- *Gabarito:* recusa (por exemplo, 422 "chave reusada com outro pedido"), porque a impressão guardada (valor e destino) não bate. Devolver a resposta guardada diria "pago" para uma compra de R$ 120 nunca cobrada.
- *Erro típico:* "a chave é a mesma, então devolve a resposta salva". Mesma chave tem de significar mesma intenção.

**P6 · O3 · decidir · → §3, A5** *(teste da aula, 2)*
O servidor gravou "em andamento", chamou o gateway (que cobrou) e caiu antes de guardar a resposta. Dez minutos depois o app repete com a mesma chave. O que acontece e por que não há cobrança dupla?
- *Gabarito:* o prazo venceu; a nova tentativa chama o gateway de novo com a mesma chave; o gateway, idempotente, devolve a cobrança original; o servidor guarda a resposta na mesma linha e a marca como concluída.
- *Erro típico:* "o servidor apaga a linha presa e cobra de novo do zero". Sem a mesma chave no gateway, isso cobra duas vezes.

**P7 · O4 · decidir · → §4, A3** *(teste da aula, 3)*
O webhook do Pix chegou duas vezes e o consumidor faz "somar R$ 50 ao saldo da loja". Dê duas formas de torná-lo idempotente.
- *Gabarito:* (a) gravar o id da transação Pix numa tabela de processados com unicidade, na mesma transação da soma; (b) trocar a soma por uma linha única num livro de lançamentos (unicidade no id da transação) e calcular o saldo a partir delas.
- *Erro típico:* gravar o id de processado numa transação e somar em outra. Se cair entre as duas, ou o id fica sem a soma, ou a soma fica sem o id.

**P8 · O4 · refutar · → §4**
Um colega diz: "o provedor mandou o mesmo webhook duas vezes; vou abrir um chamado, isso é bug deles". O que você responde?
- *Gabarito:* webhooks e filas entregam pelo menos uma vez; a repetição é o contrato, não defeito. Se o consumidor processou e caiu antes de confirmar, ou a confirmação se perdeu, o provedor reenvia. A defesa é o consumidor idempotente.
- *Erro típico:* "dá para pedir ao provedor entrega exatamente uma vez". Exatamente uma vez no efeito se obtém do lado de quem consome.

**P9 · O7 · refutar · → §1, §6**
"Já desabilitei o botão depois do primeiro toque; não preciso de chave de idempotência." Refute com um caso.
- *Gabarito:* o próprio app repete o pedido depois de um timeout (retry da aula 7.4), sem toque nenhum; e um cliente pode reabrir a tela ou chamar a API direto. A proteção mora no servidor e no banco; o botão só melhora a experiência.
- *Erro típico:* "sem dois toques, não há duplicata". A duplicata vem do retry, não só do dedo.

**P10 · O5 · calcular · → A1**
Uma loja processa 120 mil pagamentos por dia e guarda as chaves por 7 dias; cada linha (chave, impressão, situação, resposta) ocupa ~800 bytes. Quanto disco a tabela ocupa, aproximadamente? E se a limpeza parasse por um ano?
- *Gabarito:* 120.000 × 7 × 800 B ≈ 672 MB. Sem limpeza, 120.000 × 365 × 800 B ≈ 35 GB por ano, crescendo sem parar (e o índice único junto).
- *Erro típico:* esquecer os dias guardados (120.000 × 800 B ≈ 96 MB) ou concluir que "é pouco, não precisa limpar".

**P11 · O5 · decidir · → A5; aula 7.4 §2**
O timeout da chamada ao gateway é 30 s. Um colega propõe liberar chaves presas "em andamento" depois de 10 s, "para o cliente não esperar". O que dá errado, e que prazo faz sentido?
- *Gabarito:* com 10 s, a nova tentativa pode chamar o gateway enquanto a primeira chamada ainda está viva, e as duas tentativas pisam na mesma linha. O prazo precisa ser maior que o timeout do gateway, com folga (acima de 30 s). E a guarda das chaves precisa cobrir toda a janela em que o app pode repetir.
- *Erro típico:* escolher o prazo pela paciência do usuário, e não pelo tempo máximo da chamada.

**P12 · O6 · interpretar · → §4, A2**
Um consumidor roda `UPDATE pedidos SET situacao = 'pago' WHERE id = 77 AND situacao = 'aguardando'`. Na primeira entrega o banco responde `UPDATE 1`; na segunda, `UPDATE 0`. O que cada resposta diz, e o que o consumidor faz na segunda?
- *Gabarito:* `UPDATE 1`: a linha estava aguardando e virou paga (primeira aplicação). `UPDATE 0`: nenhuma linha atendeu à condição; a mensagem já tinha sido aplicada (ou o pedido está noutra situação). O consumidor confirma a mensagem e não faz mais nada.
- *Erro típico:* tratar `UPDATE 0` como erro e devolver a mensagem para a fila, que a reentrega para sempre.

**P13 · O6 · interpretar · → A4, §6**
O time tem dois testes. "Pedido, espera a resposta, pedido igual": passa sempre. "Dois pedidos iguais disparados juntos, 50 vezes": em 3 das 50 o gateway falso registra duas cobranças. O que esses resultados dizem sobre o código?
- *Gabarito:* a nova tentativa sequencial está protegida, mas há uma corrida: em pedidos simultâneos, os dois passam pela guarda. Provavelmente a guarda é uma consulta no código (ou num cache), sem unicidade no banco. As 3 falhas em 50 mostram por que o teste de corrida precisa repetir.
- *Erro típico:* "47 de 50 passaram, é instabilidade do teste". Qualquer cobrança dupla é defeito.

**P14 · O6 · achar · → A4**
Você precisa provar que o endpoint de pagamento é idempotente sob corrida. Como dispara os pedidos, e quais três coisas confere no fim?
- *Gabarito:* dispara os dois ao mesmo tempo (por exemplo, `asyncio.gather` com cliente HTTP assíncrono, ou `curl … & curl … & wait`), com um gateway falso que conta, repetindo dezenas de vezes. Confere: o gateway foi chamado uma vez; há uma linha na tabela de chaves; uma resposta é sucesso e a outra é 409 (ou o mesmo sucesso).
- *Erro típico:* conferir só o status 200 das respostas, sem contar as cobranças no gateway falso.

**P15 · O3 · achar · → §3, A1**
Onde nasce a chave de idempotência, em que momento, onde ela viaja no pedido, e por que nem a hora do pedido nem o id do usuário servem de chave?
- *Gabarito:* nasce no app, no primeiro toque em "pagar", é guardada antes do envio e viaja num cabeçalho do pedido (`Idempotency-Key`), igual em todas as tentativas. A hora colide entre pedidos no mesmo milissegundo; o id do usuário daria a mesma chave a todos os pagamentos dele.
- *Erro típico:* gerar uma chave nova a cada tentativa, o que anula a proteção.

**P16 · O7 · refutar · → §8, §3**
A IA entregou: "se a chave está no cache, devolve a resposta; senão, cobra e grava a chave no cache". Diz que "está idempotente". Aponte três problemas.
- *Gabarito:* (1) a verificação no cache não tem unicidade: dois pedidos simultâneos passam; (2) a chave não inclui a loja: duas lojas podem gerar a mesma chave; a unicidade é (loja, chave); (3) não há "em andamento" antes da cobrança nem impressão do pedido: se cair entre cobrar e gravar, ou se a chave voltar com outro valor, o desenho falha. (Se a cobrança estiver dentro de uma transação aberta, é um quarto problema.)
- *Erro típico:* aceitar porque "funciona no teste manual", que nunca dispara pedidos em paralelo.

**P17 · O6 · interpretar · → §8, A2**
A IA escreveu o consumidor do webhook de confirmação de pagamento:
`cur.execute("UPDATE pedidos SET situacao='pago' WHERE id=%s AND situacao='aguardando'", [id])` · `if cur.rowcount == 0: raise RuntimeError("pedido não atualizado")`.
No log de produção aparece a mesma mensagem sendo reprocessada dezenas de vezes, sempre com esse erro. O que está acontecendo, e qual é o conserto?
- *Gabarito:* a mensagem foi entregue de novo (ou duas vezes), e a escrita condicional funcionou: a segunda entrega encontrou o pedido já "pago", mudou zero linhas e não repetiu o efeito. O defeito é o código tratar `rowcount == 0` como falha: a exceção impede a confirmação, a fila entrega outra vez, e o ciclo não acaba. O conserto: zero linhas afetadas quer dizer "já aplicada" (ou o pedido está noutra situação, que vale registrar); o consumidor confirma a mensagem e segue.
- *Erro típico:* "tirar a condição `AND situacao='aguardando'` para o UPDATE sempre mudar uma linha". Isso mata a idempotência: a segunda entrega reaplicaria o efeito.

### Conferência nos dois sentidos

- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3 · O3: P4, P5, P6, P15 · O4: P7, P8 · O5: P10, P11 · O6: P12, P13, P14, P17 · O7: P9, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** o `INSERT … ON CONFLICT`, o `UPDATE 0/1` e o mapeamento 409/422 estão em A2; o teste em paralelo, em A4; o prazo da chave presa e a guarda, em A5; o livro de lançamentos, em A3. Ponteiros para aulas anteriores: 2.2 §3–§4, 3.3 §6, 6.8 §4, 7.4 §2–§3.
- **Todo item do mapa tem seção:** sim; módulos 12, 13 e 15 só são citados como "para onde vai", sem pergunta.
- **Contagem por tipo:** explicar 1 (P1) · calcular 1 (P10) · achar 2 (P14, P15) · diferenciar 2 (P2, P3) · decidir 5 (P4, P5, P6, P7, P11) · refutar 3 (P8, P9, P16) · interpretar 3 (P12, P13, P17). **Total: 17.**

## Revisão

- 2026-12-15 (revisão 2): mapa em 7 camadas, objetivos O1–O7 e banco de 16 perguntas. Lacunas viraram leitura: A1 (gerar e guardar a chave; conta de disco), A2 (`UNIQUE (loja_id, chave)`, `ON CONFLICT DO NOTHING RETURNING`, 409/422/resposta salva, leitura de `UPDATE 0/1`), A3 (livro de lançamentos, que a resposta 3(b) do teste já cobrava sem ensinar), A4 (como escrever o teste em paralelo, que o exercício pedia), A5 (prazo da chave presa e limpeza). Narração sem mudança (943 palavras). Ficha corrigida: o fio "quem consome é idempotente" foi aberto na 6.8 §4; esta aula o aprofunda. Lacunas que ficaram: prazo concreto da chave presa (depende do gateway; não demos número), grupo de consumidores não deduplica (está só na ficha, não narrado nem cobrado), comportamento exato do gateway Stripe com chave em processamento (cobrado só como desenho, não como fato do produto).
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§7), com A1–A5 narrados em TELA/NARRAÇÃO (834 palavras, ≈ 4 min 45 s); sem teto de tempo; narração total 1777 palavras (~10,2 min). Ponteiros `→ An` mantidos.
- 2026-12-15 — checagem de fatos: 2 confirmados (`Idempotency-Key`; chave guardada por pelo menos 24 h, na API v1 da Stripe), 0 corrigidos, 0 sem fonte
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P17 (interpretar o consumidor que a IA escreveu: UPDATE 0 tratado como erro, → §8, A2). Total 17.
