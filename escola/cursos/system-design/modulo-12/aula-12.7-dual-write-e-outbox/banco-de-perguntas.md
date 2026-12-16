# Banco de perguntas — Aula 12.7 — Escrever em dois lugares: dual write e outbox

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha da GRADE ("gravar no banco e avisar outro sistema sem perder nem inventar mensagens: por que o dual write falha e como a outbox resolve, com consumidor idempotente") e com a ficha do módulo (a 12.7 é dona da mecânica da outbox; 12.8 e 13.5 só a usam).

**1. Conceitos**
- escrita dupla (*dual write*): dois lugares sem transação comum → §2
- as duas ordens falham; a fila fora da moldura da transação → §2 · aula 12.6 (moldura)
- outbox: a mensagem na mesma transação do dado; relay → §3
- pelo menos uma vez × exatamente uma vez → §4 · aula 7.5 §4
- consumidor idempotente com restrição de unicidade na transação do efeito → §4, §8, A2
- ordem por id ≠ ordem do commit; ordem por entidade → §4, A1
- `SKIP LOCKED` (vários relays) → §4, A1
- captura de mudanças (CDC) → §6, A5
- enfileirar na mesma transação; tabela como fila → §6
- 2PC, a alternativa rejeitada → §2, glossário

**2. Números e contas**
- id dado no INSERT, não no COMMIT (41 confirma depois de 42) → §4
- atraso do relay ≈ T ÷ 2 em média, T no pior caso → A3
- tamanho da outbox = eventos/dia × tamanho × dias guardados → A3
- saúde: contagem e idade da mais antiga pendente → A3

**3. Como fazer**
- tabela outbox genérica, gravação na mesma transação/conexão, relay com `FOR UPDATE SKIP LOCKED` → A1
- consumidor com `INSERT … ON CONFLICT DO NOTHING` e confirmação depois do COMMIT → A2
- consulta de saúde e limpeza em lotes → A3
- lista de revisão "o segundo lugar" no código → §6
- cache: apagar depois do commit, prazo de validade como rede → §6, A4

**4. Julgamento**
- custo da outbox: atraso, tabela, relay, duplicatas → §5
- cache: apagar, não outbox; demais destinos: outbox → §6, A4
- CDC só em volume alto; tabela como fila quando consumidor está no mesmo sistema (nota nossa) → §6
- efeito fora do banco: chave de idempotência ou duplicata aceita por escrito → A2
- 2PC rejeitado por acoplar e travar → §2

**5. Crenças erradas (e o que as refuta)**
- "pôr gravar e publicar na mesma transação resolve" → a fila não participa da transação → §2
- "inverter a ordem resolve" → troca um erro pelo outro → §2
- "a outbox entrega exatamente uma vez" → o relay pode publicar e cair antes de marcar → §4
- "o relay pode buscar id maior que o último publicado" → perde a linha que confirmou atrasada → §4
- "ordenar por id dá a ordem real" → id é dado no INSERT → §4
- "vários relays com `SKIP LOCKED` mantêm a ordem" → sem divisão por entidade, embaralham → §4
- "deduplicar = conferir se o id existe e depois gravar" → corrida da 12.1 → §8, A2
- "é só fila; cache e e-mail são outra coisa" → mesmo problema em todo segundo lugar → §2, §6
- "atualizar o cache depois do commit é o mesmo que apagar" → atualizações fora de ordem → A4

**6. Casos reais**
- cadastro com e-mail de boas-vindas (genérico, comum em entrevista) → §1, §2
- IA que escreve o fluxo ingênuo e o teste passa → §8
- Debezium como exemplo de ferramenta de CDC → A5

**7. Ligações**
- vem de: 3.3 e 12.6 (transação e a moldura), 12.3 (processo que morre entre dois efeitos), 7.5 (idempotência; chave), 6.8 (filas; quem consome é idempotente), 12.1 (ler-checar-escrever) → §2, §4, §8
- vai para: 12.8 (saga usa a outbox entre passos), 13.5 (eventos) → §9
- confunde-se com: 2PC; "exatamente uma vez" do intermediário; CDC × outbox (a CDC pode ler a própria outbox) → §2, §4, A5

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que a escrita dupla falha nas duas ordens e também dentro da transação do banco;
- **O2** encontrar as escritas duplas num código ("o segundo lugar") e escolher a saída de cada uma;
- **O3** desenhar a outbox (tabela, gravação na mesma transação, relay por situação) a partir do SQL;
- **O4** diferenciar "pelo menos uma vez" de "exatamente uma vez" e desenhar o consumidor idempotente com unicidade;
- **O5** criticar promessas de ordem (por id, vários relays) e dizer qual ordem dá para garantir;
- **O6** calcular atraso e tamanho da outbox e interpretar a saúde dela;
- **O7** decidir entre outbox, enfileirar na mesma transação, apagar o cache, CDC e 2PC.

## Banco de perguntas

Tipos cobertos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**P1 · O1 · explicar · → §2**
Um sistema de matrícula grava o aluno no banco e depois chama a API da plataforma de aulas para liberar o acesso. Explique o que acontece se o processo morrer entre as duas coisas, e o que acontece se a ordem for invertida e o banco falhar depois da chamada.
- *Gabarito:* ordem 1: o aluno existe no banco, mas o acesso nunca é liberado (nada aconteceu no segundo lugar). Ordem 2: o acesso é liberado para alguém cuja matrícula foi desfeita. As duas ordens deixam os dois lugares discordando, porque não existe transação comum entre eles.
- *Erro típico:* "basta tentar a chamada de novo se falhar". Se o processo morreu, não existe ninguém para tentar de novo: a intenção de chamar não ficou gravada em lugar nenhum.

**P2 · O1 · refutar · → §2**
Um colega diz: "é só abrir a transação, gravar no banco, publicar na fila e dar commit. Se algo falhar, o rollback desfaz tudo." Responda.
- *Gabarito:* a fila não faz parte da transação do banco. A publicação acontece na hora: se o commit falhar depois, o rollback desfaz só o banco, e a mensagem já saiu (aviso sobre algo que não existe). O rollback não alcança o que está fora da moldura.
- *Erro típico:* achar que "dentro do bloco da transação no código" é "dentro da transação". O que conta é o que o banco controla.

**P3 · O2 · achar · → §6**
Leia o fluxo de um endpoint de troca de endereço: (1) `UPDATE clientes SET endereco = …`; (2) apaga a chave `cliente:77` do cache; (3) atualiza o documento do cliente no índice de busca; (4) manda um WhatsApp "endereço alterado"; (5) responde 200. Quantas escritas duplas existem e qual a saída para cada uma?
- *Gabarito:* três "segundos lugares": cache (2), busca (3) e WhatsApp (4). Cache: apagar depois do commit, com prazo de validade como rede. Busca e WhatsApp: outbox (o evento "endereço alterado" gravado na mesma transação do `UPDATE`; o relay publica e consumidores atualizam a busca e mandam a mensagem, idempotentes).
- *Erro típico:* contar só o WhatsApp "porque é o único externo". O índice de busca e o cache também são lugares que não compartilham a transação.

**P4 · O3 · explicar · → §3**
Explique, em três frases, por que a outbox não perde e não inventa mensagens.
- *Gabarito:* a mensagem é gravada na mesma transação do dado: ou os dois existem, ou nenhum. Não perde porque está gravada e o relay tenta até publicar. Não inventa porque, se a transação for desfeita, a mensagem é desfeita junto.
- *Erro típico:* "porque o relay é confiável". O relay pode cair; o que garante é a mensagem estar gravada junto com o dado.

**P5 · O3 · interpretar · → A1**
Na revisão, você encontra este relay:
```sql
SELECT * FROM outbox WHERE id > :ultimo_publicado ORDER BY id LIMIT 50;
-- publica e guarda ultimo_publicado = maior id do lote
```
Aponte os dois problemas e reescreva a consulta.
- *Gabarito:* (1) busca por "id maior que o último": perde a linha que pegou um id menor e confirmou depois (fica pendente para sempre); (2) não trava as linhas, então dois relays publicam as mesmas linhas. Reescrita: `SELECT … FROM outbox WHERE situacao = 'pendente' ORDER BY id LIMIT 50 FOR UPDATE SKIP LOCKED;` e, depois de publicar, `UPDATE outbox SET situacao = 'enviada' …` na mesma transação.
- *Erro típico:* trocar só para `FOR UPDATE SKIP LOCKED` e manter o `id >`. A perda silenciosa continua.

**P6 · O4 · diferenciar · → §4 · aula 7.5 §4**
Qual a diferença entre "pelo menos uma vez" e "exatamente uma vez"? Qual a outbox entrega, e como se chega ao efeito "uma vez só"?
- *Gabarito:* pelo menos uma vez: a mensagem nunca se perde, mas pode chegar repetida. Exatamente uma vez: chega uma única vez. A outbox entrega pelo menos uma vez (o relay pode publicar e cair antes de marcar). O efeito "uma vez só" vem do consumidor idempotente: guarda o id do evento com restrição de unicidade e ignora o repetido.
- *Erro típico:* "o intermediário de mensagens garante exatamente uma vez, então não preciso deduplicar". A duplicata nasce antes, no relay.

**P7 · O4 · refutar · → §8, A2 · aula 12.1 §3**
A IA entregou o consumidor assim: "se `SELECT 1 FROM eventos_processados WHERE evento_id = X` não retornar nada, aplica o efeito e grava o id". Um colega diz que está idempotente. Responda.
- *Gabarito:* é ler, checar e escrever: duas cópias do consumidor recebendo a mesma mensagem ao mesmo tempo passam juntas pelo `SELECT` e aplicam o efeito duas vezes. A deduplicação precisa de restrição de unicidade no `evento_id`, gravado na **mesma transação** do efeito (`INSERT … ON CONFLICT DO NOTHING`; 0 linhas = já processado).
- *Erro típico:* "na prática só existe um consumidor". Basta um segundo processo no deploy, ou a mesma mensagem reentregue durante um processamento lento.

**P8 · O4 · decidir · → A2 · aula 7.5 §3**
O consumidor do evento "pedido pago" manda um e-mail de recibo pelo provedor de e-mail. Ele grava o `evento_id` com unicidade e depois chama o provedor. Onde está o buraco, e o que você faz?
- *Gabarito:* o envio do e-mail está fora do banco, então não cabe na mesma transação: se o processo gravar o id e cair antes de enviar, o recibo nunca sai; se enviar e cair antes do commit, sai repetido. Saída: passar o `evento_id` como chave de idempotência ao provedor, se ele aceitar uma; se não aceitar, decidir por escrito qual erro é aceitável (um recibo repetido raro é melhor que um recibo perdido, então enviar e só depois gravar).
- *Erro típico:* achar que a tabela de processados resolve qualquer efeito. Ela só protege o que mora na mesma transação.

**P9 · O5 · refutar · → §4**
"Nossa outbox ordena por id e temos 3 relays com `SKIP LOCKED`, então os eventos de cada pedido chegam na ordem." Responda.
- *Gabarito:* duas falhas. O id é dado no INSERT, não no COMMIT, então a ordem por id não é a ordem real entre transações. E com vários relays pegando lotes diferentes, o evento 2 de um pedido pode ser publicado por um relay antes de o evento 1 sair por outro. Ordem por entidade exige um único relay e uma única partição por entidade (escolhidos pelo id dela) ou a regra "só o pendente mais antigo de cada entidade".
- *Erro típico:* aceitar porque "cada relay publica o seu lote em ordem". A ordem dentro de cada lote não diz nada sobre a ordem entre lotes.

**P10 · O5 · diferenciar · → §4, A1**
Diferencie ordem global e ordem por entidade. Dê um exemplo em que só a segunda importa.
- *Gabarito:* ordem global: todos os eventos de todas as entidades na ordem exata em que aconteceram; a outbox não promete. Ordem por entidade: os eventos de **um** pedido (criado → pago → enviado) na ordem desse pedido; dá para prometer com relay e partição por entidade ou com a regra do mais antigo pendente. Exemplo: o rastreamento de entregas precisa que "pago" chegue antes de "enviado" para o mesmo pedido, mas não liga se o pedido 10 aparece antes do 11.
- *Erro típico:* exigir ordem global "por segurança". Ela custa um único relay e uma única partição para tudo, e quase nunca é necessária.

**P11 · O6 · calcular · → A3**
O relay consulta a outbox a cada 2 segundos. A loja gera 30.000 eventos por dia, cada linha com cerca de 2 KB, e guarda as enviadas por 10 dias. Qual o atraso médio e máximo que o relay acrescenta, e quanto espaço a outbox ocupa no regime?
- *Gabarito:* atraso médio ≈ 1 s (T ÷ 2), máximo ≈ 2 s, mais o tempo de publicar. Espaço: 30.000 × 2 KB = 60 MB por dia × 10 dias ≈ **600 MB** (mais os índices).
- *Erro típico:* esquecer a limpeza e calcular "60 MB por dia para sempre", ou concluir que a outbox "não cresce porque as linhas são marcadas como enviadas". Marcar não apaga.

**P12 · O6 · interpretar · → A3**
Você roda a consulta de saúde da outbox três vezes:
```
10:00  count = 1.240   idade da mais antiga = 00:00:03
10:05  count =    18   idade da mais antiga = 00:00:01
10:30  count =   950   idade da mais antiga = 00:21:40
```
O que cada linha diz, e qual delas pede ação?
- *Gabarito:* 10:00: muitos pendentes, mas a mais antiga tem 3 s: um pico de eventos sendo escoado, normal. 10:05: escoou. 10:30: a mais antiga espera há mais de 21 minutos: nada está saindo (relay parado ou intermediário fora). Esta pede ação; o alarme deve olhar a idade.
- *Erro típico:* alarmar às 10:00 por causa da contagem e achar 10:30 "melhor, porque são menos linhas".

**P13 · O7 · decidir · → §6, A4**
Três casos: (a) o preço do produto também mora num cache; (b) a tarefa "gerar o PDF da nota" vai para uma fila de tarefas que mora no **mesmo** Postgres; (c) o pedido criado precisa avisar o time de logística, que tem o próprio sistema e lê de um intermediário de mensagens. Qual a saída para cada um?
- *Gabarito:* (a) apagar a entrada do cache depois do commit, com prazo de validade como rede (atualizar pode deixar o valor errado se as atualizações chegarem fora de ordem). (b) enfileirar a tarefa na mesma transação do dado, conferindo que a função de enfileirar usa a mesma conexão. (c) outbox: o evento gravado na transação do pedido, relay publica, consumidor da logística idempotente.
- *Erro típico:* outbox para tudo, inclusive o cache. Funciona, mas é peça a mais onde apagar a entrada resolve; e no caso (b) a fila já está dentro da transação.

**P14 · O7 · decidir · → §2, §5, §6, A5**
O time propõe três caminhos para avisar o sistema de estoque: (1) 2PC entre o Postgres e o intermediário; (2) outbox com relay consultando a tabela; (3) captura de mudanças lendo o log do banco. O volume é de cerca de 50 eventos por minuto, e o time é pequeno. O que você escolhe e por quê?
- *Gabarito:* (2). O 2PC prende banco e intermediário um ao outro e trava os dois enquanto espera, por isso quase ninguém o usa aqui. A captura de mudanças vale em volume alto, mas é mais uma peça para operar; com 50 eventos por minuto, o relay simples dá conta. Em qualquer caminho, o consumidor do estoque é idempotente.
- *Erro típico:* escolher 2PC "porque garante atomicidade". Garante ao custo de prender e travar os dois lados enquanto espera (§2).

**P15 · O5 · interpretar · → §8, §4, A1**
Você pediu à IA o relay da outbox. Ela devolveu:
```
SELECT id, evento_id, conteudo FROM outbox
 WHERE id > :ultimo_publicado
 ORDER BY id LIMIT 100;
-- publica cada linha; depois ultimo_publicado = max(id)
```
O que esse relay perde, em que situação, e como fica o certo?
- *Gabarito:* perde, em silêncio e para sempre, a linha cuja transação pegou um id menor e confirmou **depois** de uma com id maior (ex.: a 41 confirma depois da 42; o relay já anotou "até 42" e nunca pede a 41). O certo busca pela situação: `WHERE situacao = 'pendente' ORDER BY id LIMIT 100 FOR UPDATE SKIP LOCKED`, publica e marca `situacao = 'enviada'` na mesma transação.
- *Erro típico:* "o `ORDER BY id` garante a ordem, então não perde nada". O `ORDER BY` ordena o que já é visível; a linha atrasada ainda não era visível quando o relay passou.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa feito; narração sem mudança (897 palavras). Lacunas fechadas na leitura: A1 (o SQL da outbox, que o exercício pede para desenhar; a regra "pendente mais antigo por entidade", que estava só na ficha), A2 (consumidor com `ON CONFLICT DO NOTHING`; o limite do efeito fora do banco), A3 (números: atraso, tamanho, saúde pela idade da mais antiga), A4 (por que apagar o cache e não atualizar, citado sem explicação no §6), A5 (o que a CDC lê). Glossário + 2 termos. Teste da aula mantido, com ponteiros. Nenhum erro de precisão encontrado no conteúdo existente.
- **Lacunas que ficaram:** se um intermediário específico suporta 2PC não é ensinado nem cobrado. Debezium aparece só como exemplo de ferramenta, não como recomendação.
- **2026-12-15 (Aprofundando narrado):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro (§7, ≈ 5 min 10 s), em partes A1, A2… com os mesmos números; os ponteiros `→ An` continuam valendo. Decisão do dono: tudo narrado na aula, sem teto de tempo.
- **2026-12-15 (Com a IA como demonstração):** a ordem da aula passou a ser Da prática → Aprofundando → Com a IA; o Com a IA (§8) virou demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da seção antiga mantidos em IA2. Os ponteiros `→ §8` continuam valendo. Nova P15 (interpretar a saída da IA, → §8).
