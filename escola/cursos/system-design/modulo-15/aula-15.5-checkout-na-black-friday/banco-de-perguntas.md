# Banco de perguntas — Aula 15.5 — Projeto: checkout de e-commerce na Black Friday

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte An da seção "Aprofundando" do roteiro (narrada na aula); `→ aula X.Y §n` = aula anterior. Números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**Conceitos**
- "dez instâncias e um balanceador" sem conta é chute → §1, §2
- amplificação: um pedido vira várias chamadas internas → §2; aula 5.4 §4
- atraso do auto-scaling; pré-escalar o pico com hora marcada; recusar cedo o excedente → §2; aula 14.2 §3
- aceitar agora, processar depois; a fila como caixa d'água → §3; aula 6.8 §2–§3
- reserva do estoque **na requisição**, com escrita condicional; "a correção mora no banco, a fila só alivia" → §3, A1; aula 12.1 §4
- linha quente do produto da vitrine e estoque dividido → §3, A4; aula 11.6 §3
- chave de idempotência por compra; consumidor idempotente; a chave segue até o provedor → §4; aula 7.5 §3–§4
- saga com pivô: compensável, pivô (pagamento aprovado), reexecutável, fila manual → §5; aula 12.8 §3
- consistência eventual na tela ("recebemos, estamos confirmando"); reserva com prazo → §6

**Números e contas**
- 2.000 pedidos/s × 4 chamadas = ~8 mil chamadas internas/s → §2
- instâncias = pico ÷ capacidade medida no teto (60–70%), + folga → §2, A2; aula 5.4 §3–§4
- acúmulo da fila = (entrada − saída) × duração; esvaziar = acúmulo ÷ (saída − entrada depois) → A3
- teto de uma linha ≈ 1 ÷ tempo que a transação segura a trava → §3, A4
- prazo da reserva (15 min no exemplo) contra o tempo de espera na fila → §6, A3, A5

**Como fazer**
- escrever o `UPDATE … WHERE quantidade >= 1` e ler as linhas alteradas (`UPDATE 1`/`UPDATE 0` no `psql`; linhas afetadas no driver) → A1
- responder 0 linhas com "esgotou" (ex.: `409`) e somar `CHECK (quantidade >= 0)` → A1
- montar a tabela de instâncias com teto, +1 e amplificação → A2
- escalar workers pelo tamanho/idade da fila, com teto no que o provedor aceita → A3; aula 6.8 §3
- devolver a reserva vencida com escrita condicional → A5
- dinheiro em `numeric` ou centavos inteiros → A5, §9

**Julgamento**
- auto-scaling para rampa e imprevisto; pré-escala para degrau com hora marcada → §2; aula 14.2 §3
- o que fica dentro da requisição (reserva + pedido pendente) × o que vai para a fila (pagamento, nota, aviso) → §3
- quando dividir o estoque (só o item quente; custo no fim do estoque) → A4
- depois do pivô não se desfaz: reexecuta, e por fim fila manual → §5
- prazo da reserva tem de cobrir a espera na fila → A3, A5

**Crenças erradas (e o caso que refuta)**
- "auto-scaling resolve a Black Friday" → minutos de atraso no degrau da meia-noite → §2, Teste 1
- "a fila garante que não vende a mais" → com o estoque no worker, mil pedidos aceitos para cem unidades → §3, Teste 2
- "ler o estoque e depois diminuir, dentro de uma transação, é seguro" → no isolamento padrão a corrida passa → A1, §9; aula 12.1 §4
- "uma chave nova a cada tentativa é mais seguro" → anula a deduplicação → §4, §9
- "desabilitar o botão resolve o clique duplo" → a proteção mora no servidor → §4; aula 7.5 §6
- "nota fiscal falhou, cancela a venda" → depois do pivô, reexecuta → §5, Teste 3
- "float de 64 bits basta para preço" → `0.1 + 0.2 = 0.30000000000000004` → A5
- "escalar na horizontal só adia o problema" → o problema é o atraso e a amplificação; pré-escala e fila resolvem → §7

**Casos reais**
- grandes marketplaces (Mercado Livre, Amazon) aceitam o pedido e confirmam o pagamento depois: comportamento observável pelo cliente → §7
- APIs de pagamento (Stripe) deduplicam pela chave de idempotência → §4; aula 7.5 §3
- Postgres trava a linha num `UPDATE` concorrente (documentação) → §3, A4

**Ligações**
- vem de: 5.4 (capacidade, Little, amplificação), 6.8 (fila), 7.4/7.5 (retry, idempotência), 11.6 (chave quente), 12.1 (barreira no banco), 12.8 (saga e corrida prazo × Pix), 14.2 (auto-scaling), 15.1 (roteiro)
- vai para: 15.6 (a mesma barreira, com sala de espera e trava com TTL); recusar o excedente com `429`/`503` + `Retry-After` é aprofundado na 15.8
- confunde-se com: reserva (estado intermediário, tem prazo) × venda (definitiva); fila para aliviar × fila para garantir

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar a amplificação e por que tirar o trabalho lento da requisição corta o pico de dentro, e o que a tela mostra em troca.
- **O2** calcular as instâncias do pico (teto, folga, amplificação) e decidir quando pré-escalar.
- **O3** calcular o acúmulo e o tempo de esvaziamento da fila e confrontá-los com o prazo da reserva.
- **O4** calcular o teto de uma linha quente e dimensionar o estoque dividido.
- **O5** escrever a escrita condicional da reserva, achar as linhas alteradas e decidir o que a API responde com 0.
- **O6** aplicar idempotência do botão ao provedor (chave por compra, consumidor idempotente).
- **O7** diferenciar passos compensáveis, pivô e reexecutáveis e decidir o que fazer em cada falha.
- **O8** criticar um desenho ou código de checkout (de colega ou de IA) que lê antes de escrever, gera chave nova, usa float ou confia só no auto-scaling.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · explicar · → §2, §3, §7; aula 5.4 §4**
Explique por que, num checkout todo síncrono, um pico no serviço de pedidos obriga a escalar também estoque, pagamento e nota fiscal, e o que a fila muda nisso.
- *Gabarito:* cada pedido chama os outros serviços na hora (amplificação): o pico de fora vira pico em todos eles ao mesmo tempo. Com a fila, a requisição só reserva e grava o pendente; pagamento, nota e aviso andam no ritmo dos workers, e os serviços de trás deixam de receber o pico.
- *Erro típico:* "porque o balanceador distribui para todos". O balanceador distribui entre cópias do mesmo serviço; quem espalha o pico é a cadeia síncrona.

**B2 · O2 · calcular · → A2; aula 5.4 §3–§4**
Pico de 3.600 pedidos/s. O teste de carga mostra 300 pedidos/s por instância a 65% de CPU. Cada pedido faz 5 chamadas internas. Quantas instâncias, com uma de folga? Quantas chamadas internas por segundo no pico?
- *Gabarito:* 3.600 ÷ 300 = **12**; + 1 = **13** instâncias. Internas: 3.600 × 5 = **18.000/s**, que cada serviço de trás e o banco precisam aguentar (ou que a fila precisa tirar da requisição).
- *Erro típico:* usar a capacidade a 100% (por exemplo, "uma instância faz 460/s no máximo") e chegar a 8; ou parar na porta de entrada sem a amplificação.

**B3 · O3 · calcular · → A3, A5**
Na meia-noite, entram 900 pagamentos/s por 20 minutos, e o provedor aceita 400/s. Depois do pico, entram 150/s. Quanto a fila acumula, quanto tempo leva para esvaziar, e o que isso diz sobre um prazo de reserva de 15 minutos?
- *Gabarito:* acúmulo = (900 − 400) × 1.200 s = **600.000** mensagens. Esvazia a 400 − 150 = 250/s → 600.000 ÷ 250 = **2.400 s = 40 min**. Um pedido do fim do pico espera ~40 min na fila, mais que os 15 min da reserva: o estoque voltaria à prateleira antes de o pagamento ser processado. Ou o prazo cresce para cobrir a espera, ou a reserva conta o tempo de fila (e a tela avisa a demora).
- *Erro típico:* dividir o acúmulo pela vazão do provedor (600.000 ÷ 400 = 25 min), esquecendo que continuam entrando 150/s enquanto a fila esvazia.

**B4 · O4 · calcular · → A4, §3**
Cada transação de reserva segura a linha do estoque por 2,5 ms. O item da vitrine recebe 1.500 reservas/s. Qual o teto de uma linha, e em quantas partes você divide o estoque?
- *Gabarito:* teto ≈ 1 ÷ 0,0025 = **400/s** por linha. 1.500 ÷ 400 = 3,75 → no mínimo **4** partes; com folga para o pico dentro do pico, 6 a 8. Cada pedido sorteia uma parte e, com 0 linhas, tenta outra.
- *Erro típico:* "o banco faz milhares de escritas por segundo, então cabe". Faz, em linhas diferentes; na mesma linha, cada escrita espera a anterior.

**B5 · O5 · achar · → A1**
Você rodou a reserva no `psql` e no código. Onde você vê se ela valeu, e o que cada resultado quer dizer?
- *Gabarito:* no `psql`, a linha de resposta `UPDATE 1` ou `UPDATE 0`; no código, o número de linhas afetadas que o driver devolve. 1 → reservou: grava o pedido pendente na mesma transação. 0 → a condição `quantidade >= 1` não valia: nada mudou, e a API responde "esgotou" (ex.: `409`).
- *Erro típico:* olhar só se o comando "deu erro". Uma escrita condicional que não acha linha **não** dá erro; ela devolve 0, e ignorar isso aceita pedido sem estoque.

**B6 · O2 · diferenciar · → §2; aula 14.2 §3**
Qual a diferença entre auto-scaling e pré-escalar? Dê um exemplo de quando cada um é a ferramenta certa.
- *Gabarito:* auto-scaling reage a uma métrica e leva minutos para aprontar máquinas: bom para rampas e imprevistos (um post que viraliza à tarde). Pré-escalar é subir a capacidade **antes** por agendamento: certo para degrau com hora marcada (meia-noite da Black Friday, abertura de uma promoção anunciada).
- *Erro típico:* "pré-escalar é auto-scaling com limite maior". Subir o máximo não tira o atraso; o que tira é subir o **mínimo** antes do pico.

**B7 · O7 · diferenciar · → §5; aula 12.8 §3**
Classifique cada passo de um checkout como compensável, pivô ou reexecutável: (a) aplicar cupom; (b) reservar estoque; (c) pagamento aprovado; (d) somar pontos de fidelidade; (e) enviar o e-mail de confirmação.
- *Gabarito:* (a) e (b) compensáveis (devolver o cupom, devolver a unidade); (c) **pivô**; (d) e (e) reexecutáveis: depois do pagamento, se falharem, tenta de novo com espera crescente e, se insistir, fila manual.
- *Erro típico:* colocar os pontos de fidelidade como compensáveis "porque dá para tirar". Estão depois do pivô: a falha deles nunca desfaz a venda; e tudo que pode falhar por regra de negócio deveria vir antes do pivô.

**B8 · O6 · interpretar · → §4; aula 7.5 §3**
Log do servidor de um cliente cobrado duas vezes:
```
00:01:12 POST /pagamentos  pedido=81  Idempotency-Key=a1f3  → timeout no app
00:01:20 POST /pagamentos  pedido=81  Idempotency-Key=c9e0  → 201
00:01:21 provedor: cobrança 1 aprovada (chave a1f3)
00:01:22 provedor: cobrança 2 aprovada (chave c9e0)
```
O que deu errado e como corrigir?
- *Gabarito:* o app gerou uma **chave nova** na segunda tentativa (a1f3 → c9e0). Para o servidor e o provedor, são duas compras diferentes, e as duas foram cobradas. A chave nasce uma vez por compra e se repete em todas as tentativas; com a1f3 de novo, o servidor devolveria a mesma resposta e o provedor deduplicaria.
- *Erro típico:* culpar o timeout ou "o provedor que não deduplicou". O provedor deduplicou certo: as chaves eram diferentes.

**B9 · O6 · decidir · → §4; aula 7.5 §4**
O worker chamou o provedor para cobrar o pedido 92, e caiu antes de confirmar a mensagem. A fila entrega a mensagem de novo para outro worker. O que esse worker faz?
- *Gabarito:* confere se o pedido 92 já está pago (ou faz a atualização condicional "pago, só se ainda aguardando"); e, se for chamar o provedor de novo, usa a **mesma chave** (o id do pedido), para o provedor devolver o resultado da primeira cobrança em vez de cobrar outra vez. Entrega pelo menos uma vez + consumidor idempotente.
- *Erro típico:* "a fila não entrega duas vezes". Entrega: o contrato é pelo menos uma vez, e é justamente nessa queda que acontece.

**B10 · O8 · refutar · → §3, A1**
Um colega diz: "a fila processa um pedido por vez, então ela garante que não vendemos a mais; não precisa de condição no banco". Responda.
- *Gabarito:* a fila alivia a carga, não garante correção. Ela tem vários workers em paralelo, entrega repetido, e o pedido já foi **aceito** antes de entrar nela: com o estoque conferido só no worker, a loja aceita mil pedidos de um produto com cem e depois precisa cancelar novecentos. A correção mora no banco: escrita condicional dentro da requisição.
- *Erro típico:* responder "basta usar um worker só". Mata a vazão e continua aceitando pedidos sem estoque, porque a aceitação aconteceu antes.

**B11 · O8 · refutar · → §4; aula 7.5 §6**
"Desabilitamos o botão 'Pagar' depois do primeiro toque, então cobrança dupla não acontece mais." O que você responde?
- *Gabarito:* ajuda o usuário, mas não protege: o app pode reenviar sozinho depois de um timeout, a rede pode repetir, a pessoa pode recarregar a página ou usar duas abas. A proteção mora no servidor (chave de idempotência única no banco) e no worker (consumidor idempotente), com a chave seguindo até o provedor.
- *Erro típico:* aceitar porque "no teste manual funcionou". O teste que acha a corrida dispara dois pedidos ao mesmo tempo.

**B12 · O1 · explicar · → §6**
Por que a tela diz "recebemos seu pedido, estamos confirmando o pagamento" em vez de "compra aprovada", e o que essa tela precisa ter?
- *Gabarito:* o pagamento é processado depois, pela fila: no momento da resposta, o pedido está pendente (consistência eventual). A tela precisa dizer isso com clareza, mostrar o estado e avisar quando confirmar ou falhar; e a reserva tem prazo, devolvida se o pagamento não confirmar.
- *Erro típico:* mostrar "aprovado" para parecer rápido. Se o pagamento for recusado, o cliente recebe uma contradição.

**B13 · O2 · interpretar · → §2; aula 14.2 §3**
Painel da última Black Friday:

| Hora | Pedidos/s | Instâncias prontas | Erros |
|---|---|---|---|
| 23:55 | 300 | 4 | 0% |
| 00:00 | 2.400 | 4 | 55% |
| 00:03 | 2.500 | 7 | 22% |
| 00:06 | 2.400 | 11 | 0,5% |

Cada instância atende ~250/s. O que esses números dizem e o que você muda neste ano?
- *Gabarito:* o tráfego subiu num degrau à meia-noite; o auto-scaling só aprontou capacidade suficiente (~10 instâncias para 2.400/s) uns 6 minutos depois, e os erros dos primeiros minutos são esse atraso. Neste ano: pré-escalar às 23:30 para ~11 instâncias (2.400 ÷ 250 = 9,6 → 10, + 1), manter o auto-scaling para o imprevisto e recusar cedo o excedente.
- *Erro típico:* "o auto-scaling funcionou, porque em 00:06 o erro zerou". Funcionou tarde: os minutos perdidos eram os mais valiosos do ano.

**B14 · O7 · decidir · → A5; aula 12.8 §3**
A reserva do pedido 55 venceu às 00:20, o job devolveu a unidade, e ela foi vendida para outra pessoa às 00:21. Às 00:23 chega a confirmação do pagamento do pedido 55. O que o sistema faz?
- *Gabarito:* tenta confirmar com escrita condicional ("vendido, se a reserva ainda for do pedido 55"): 0 linhas. Segue o caminho escrito de antemão: tenta reservar outra unidade; se não houver, estorna automaticamente e avisa o cliente. O pagamento aconteceu, mas o passo anterior foi desfeito pelo relógio.
- *Erro típico:* "confirma mesmo assim, o pagamento é o pivô". Confirmar sem a condição vende a mesma unidade duas vezes.

**B15 · O8 · refutar · → A5, §9**
"Float de 64 bits tem precisão de sobra para preço; centavos inteiros é exagero." Responda com um exemplo.
- *Gabarito:* 0,1 não tem representação exata em binário: `0.1 + 0.2` dá `0.30000000000000004`. Somando itens, descontos e parcelas, a diferença aparece em comparações ("total == pago?") e arredondamentos. Dinheiro vai em decimal (`numeric`) ou inteiro em centavos.
- *Erro típico:* "é só arredondar na hora de mostrar". O erro está na conta e na comparação, não só na tela.

**B16 · O5 · interpretar · → A1, §9; aula 12.1 §4**
A IA entregou esta reserva:
```sql
BEGIN;
SELECT quantidade FROM estoque WHERE produto_id = 7;   -- código: se > 0, continua
UPDATE estoque SET quantidade = quantidade - 1 WHERE produto_id = 7;
COMMIT;
```
Com 1 unidade e dois pedidos ao mesmo tempo, o que acontece no isolamento padrão do Postgres? Reescreva.
- *Gabarito:* os dois `SELECT` leem 1, os dois passam no `if`, os dois `UPDATE` rodam (o segundo espera a trava do primeiro e depois diminui de novo): quantidade = −1, venda a mais. A transação não protege porque a condição está no código, não no comando. Correção: `UPDATE estoque SET quantidade = quantidade - 1 WHERE produto_id = 7 AND quantidade >= 1;`, conferir as linhas alteradas, e `CHECK (quantidade >= 0)` como segunda barreira.
- *Erro típico:* "o `BEGIN … COMMIT` torna atômico, então está certo". Atômico não é isolado contra essa corrida; no nível padrão, ler, decidir no código e escrever deixa a janela aberta.

**B17 · O8 · interpretar · → §9 (IA2), A1, A2**
A IA calculou "pico de 3.000 pedidos/s ÷ 300 por instância (já a 70%) = 10 instâncias" e escreveu `cur.execute('SELECT quantidade FROM estoque WHERE item=%s')` seguido de `UPDATE estoque SET quantidade = quantidade - 1` se a quantidade for maior que zero. O que você corrige?
- *Gabarito:* Instâncias: falta a folga, mais uma (ou mais) para continuar de pé quando uma cair: 11. Estoque: ler e depois diminuir deixa outro pedido passar no meio; use `UPDATE … SET quantidade = quantidade - 1 WHERE item = … AND quantidade >= 1` e confira as linhas alteradas (1 = reservou; 0 = esgotou, a API responde 409).
- *Erro típico:* confiar na transação em volta do SELECT + UPDATE; no isolamento padrão do Postgres ela não impede a venda a mais.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar).** Erro de precisão corrigido: a amplificação dizia "dez mil chamadas por segundo" para 2.000 pedidos × 4 chamadas; agora "oito mil chamadas internas por segundo" (narração e tela). Narração 856 → 857 palavras. Criado o "Para aprofundar": A1 (a escrita condicional em SQL, `UPDATE 1/0`, resposta da API e `CHECK`), A2 (conta de instâncias com teto, +1, amplificação e pré-escala), A3 (acúmulo e esvaziamento da fila; o sinal para escalar workers), A4 (teto de uma linha ≈ 1 ÷ t; estoque dividido e o custo no fim), A5 (devolução condicional da reserva, a corrida prazo × pagamento, dinheiro em `numeric`/centavos). Glossário: amplificação, linhas alteradas, estoque dividido. Teste mantido, com ponteiros.
- **Lacunas que ficaram:** o código de status para "esgotou" (`409`) é escolha nossa de desenho, não norma; o "~4 minutos" do auto-scaling é valor de exemplo; recusar o excedente com `Retry-After` só é ensinado na 15.8, então nenhuma pergunta deste banco cobra o detalhe do cabeçalho.
- **2026-12-15 (decisão do dono: tudo dentro da aula).** O "Para aprofundar" (leitura fora do vídeo) virou a seção narrada §8 "Aprofundando", com as mesmas partes A1… (TELA + NARRAÇÃO, nada de conteúdo perdido); os ponteiros `→ An` continuam valendo e agora apontam para partes narradas. Sem teto de tempo: narração total 1.791 palavras (≈ 10,2 min), dos quais 933 na seção "Aprofundando".
- **2026-12-15 (ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração).** A §9 "Com a IA" passou a IA1 (o básico com a IA: o pedido, a resposta e o que conferir) e IA2 (aprofundando com a IA: partes A1, A2 e outras aplicadas com a IA, com os erros típicos de antes mantidos). Ponteiros `→ §9` continuam valendo. Nova pergunta B17 (interpretar a saída da IA, → §9 IA2). Narração total 1791 → 1954 palavras (254 na seção "Com a IA").
