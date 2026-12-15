# Aula 12.7 — Escrever em dois lugares: dual write e outbox

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~5,1 min de narração (≈ 897 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno grava no banco e avisa outro sistema sem perder nem inventar mensagens: explica por que o dual write falha nas duas ordens e como a outbox resolve, com consumidor idempotente. |
| Pré-requisito | Aula 12.6 (a moldura da transação) · Aula 12.3 (o processo que morre entre dois efeitos) · Aula 7.5 (idempotência) · Aula 6.8 (filas) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V07` [00:01–01:30] (o cadastro com e-mail de boas-vindas), [07:00–13:01] (as duas ordens falham), [13:30–15:00] (os outros destinos: cache, busca, serviço de terceiros), [15:31–22:00] (a outbox e o relay), [22:30–23:30] (CDC) · E1, vídeo `E1:V05` [07:01–08:00] (a IA escreve o fluxo ingênuo e o teste passa) · DDIA cap. 11 (dual write, CDC) · docs do Postgres (`SELECT … FOR UPDATE SKIP LOCKED`; sequências não seguem a ordem do commit) · microservices.io (Transactional outbox; Polling publisher) · docs do Kafka (ordem garantida só dentro de uma partição) · caixa de ferramentas do estudo privado, item "checklist de dual write + enfileirar na mesma transação" (síntese nossa) · DDIA cap. 11 (deduplicação por id do evento) |
| Precisão ensinada (⚠) | a outbox entrega **pelo menos uma vez**, nunca "exatamente uma vez": o consumidor é idempotente e deduplica pelo id do evento; o id sequencial é dado no INSERT, não no COMMIT, então "ordenar por id" não é a ordem real entre transações; a ordem por entidade exige um relay por partição de entidade (hash do id) e o intermediário particionado pela mesma chave, ou a regra "só o evento pendente mais antigo de cada entidade"; vários relays com `FOR UPDATE SKIP LOCKED` sem essa regra não prometem ordem nenhuma; uma outbox genérica (tipo e id da entidade, tipo do evento, conteúdo), sem chave estrangeira para cada tabela; 2PC existe e é a alternativa rejeitada |
| Aplicação de referência | cadastro com e-mail de boas-vindas (real, genérico) · avisos do checkout da loja do aluno — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (14 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): a armadilha do relay que busca "id maior que o último" (perde a linha que confirmou atrasada); lista de revisão do dual write (fila, cache, busca, e-mail/pagamento/WhatsApp) e enfileirar na mesma transação pela mesma conexão; deduplicação com restrição de unicidade na transação do efeito; bloco novo "Com a IA" (o fluxo ingênuo da IA saiu do "Da prática" para ele); teste 2 vira cenário · coerência entre aulas, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: "Para aprofundar" com A1 (outbox em SQL: tabela genérica, gravação, relay com `SKIP LOCKED`, regra do mais antigo por entidade), A2 (consumidor com `ON CONFLICT DO NOTHING`; efeito fora do banco), A3 (atraso, tamanho e saúde: idade da mais antiga pendente), A4 (apagar × atualizar o cache), A5 (o que a CDC lê); glossário + 2 termos; ponteiros no teste; narração sem mudança |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o cadastro mais simples do mundo (≈ 30 s)

**TELA:** uma peça **Cliente** manda "cadastrar Ana" para a peça **Servidor (API)**. O servidor faz duas coisas em sequência: grava na peça **Banco de dados** e publica "usuário cadastrado" na peça **Fila**. Da Fila sai um envelope "boas-vindas".

**NARRAÇÃO:**
Um cadastro: a pessoa preenche os dados, o sistema grava no banco e envia um e-mail de boas-vindas. Para não travar a resposta, o envio vai por uma fila.
O código parece óbvio: grava no banco, publica na fila, responde "criado". O teste passa. E esse fluxo tem um defeito que reprova muita gente em entrevista e aparece toda semana em produção.

### 2. Por que falha, nas duas ordens (≈ 1 min 15 s)

**TELA:** linha do tempo com etiquetas (padrão P9). Quadro 1: "grava no banco ✓" → um ✗ grande sobre o processo (padrão P14, rótulo "processo morreu") → "publica" nunca acontece. Resultado: "Ana existe, ninguém foi avisado". Quadro 2: uma moldura de transação tracejada (padrão P20) em volta do banco; a peça Fila fica **do lado de fora** da moldura. "Publica ✓" → "commit ✗". Resultado: "e-mail para alguém que não existe". Quadro 3 (padrão P3, mesmo molde): a Fila é trocada por **Cache**, por **Busca** e por uma caixa cinza "serviço de terceiros"; o mesmo ✗ aparece nos quatro.

**NARRAÇÃO:**
Primeira ordem: grava no banco e, antes de publicar, o processo morre. A Ana existe, mas ninguém foi avisado. O e-mail nunca sai.
A reação comum é: coloca tudo numa transação. Abre a transação, grava, publica, confirma. Só que a fila **não faz parte da transação do banco**. A mensagem já saiu. Se a confirmação falhar depois disso, o banco desfaz o cadastro, e a Ana recebe boas-vindas de um sistema onde ela não existe.
Inverter a ordem só troca um erro pelo outro. Existe um protocolo que coordena os dois lados, a confirmação em duas fases, mas ele prende banco e fila um ao outro e trava os dois enquanto espera. Por isso quase ninguém o usa aqui.
Isso se chama **escrita dupla**, ou *dual write*: gravar em dois lugares que não compartilham a mesma transação. E não é só fila. Gravar no banco e atualizar o cache, o índice de busca ou chamar a API de um parceiro: é o mesmo problema.

### 3. A outbox: uma caixa de saída dentro do banco (≈ 1 min)

**TELA:** a moldura de transação agora envolve duas linhas no mesmo Banco de dados: "usuários: Ana" e "outbox: usuário cadastrado · pendente". Depois do commit, uma peça **Servidor** com engrenagem (variante worker), rotulada "relay", lê a linha pendente, publica na Fila e marca "enviada". Se a publicação falha, a linha continua "pendente" e o relay tenta de novo.

**NARRAÇÃO:**
A solução se chama **outbox**, caixa de saída.
Na **mesma transação** em que grava a Ana, o sistema grava também uma linha numa tabela de saída: "usuário cadastrado, pendente". Agora as duas escritas estão dentro da moldura. Ou as duas acontecem, ou nenhuma.
Depois, um processo separado, o **relay**, lê as linhas pendentes, publica cada uma e marca como enviada. Se a fila estiver fora do ar, a linha continua pendente, e ele tenta de novo mais tarde.
A mensagem não se perde, porque está gravada. E não existe mensagem sobre um cadastro desfeito, porque as duas nasceram juntas.

### 4. Os detalhes que fazem funcionar (≈ 1 min 20 s)

**TELA:** três cartões.
1. O relay publica e cai antes de marcar "enviada"; a mesma mensagem sai duas vezes. O consumidor confere "id do evento 8812 já processado" e ignora a segunda (selo "aula 7.5").
2. Duas transações: a que pegou o id 41 confirma **depois** da que pegou o id 42; o rótulo "ordem por id ≠ ordem real" e, embaixo, "ordem por entidade = um relay e uma partição por entidade (pelo id dela)". Um quadro extra: um relay com a nota "já publiquei até 42" pede "ids > 42"; a linha 41, que confirmou depois, fica para sempre "pendente", em alerta. Correção ao lado: "buscar por situação = pendente" ✓.
3. Dois relays lado a lado, cada um pegando linhas diferentes, com o rótulo "pular linhas já travadas"; um aviso pequeno: "sem divisão por entidade, sem ordem".

**NARRAÇÃO:**
Três detalhes separam a outbox que funciona da que só parece funcionar.
**Um.** O relay pode publicar e cair antes de marcar como enviada. Quando volta, publica de novo. A outbox entrega **pelo menos uma vez**, nunca exatamente uma. Por isso, quem consome precisa ser **idempotente**: guarda o id de cada evento e ignora o repetido. É a regra que vale para todo padrão assíncrono.
**Dois.** O número sequencial da linha é dado quando ela é inserida, não quando a transação confirma. Uma transação pode pegar o número quarenta e um e confirmar depois da que pegou o quarenta e dois. Então não prometa ordem global. Dá para prometer ordem **por entidade**, os eventos da Ana na ordem da Ana, mas só se cada entidade tiver um único relay responsável e uma única partição na fila, escolhidos pelo id dela.
E esse detalhe esconde uma armadilha. O relay que anota "já publiquei até o quarenta e dois" e, na volta seguinte, pede "os maiores que quarenta e dois" **nunca** publica o quarenta e um, que confirmou atrasado. A mensagem se perde em silêncio. O relay busca pela situação, "pendente", e não pelo maior número que já viu.
**Três.** Com vários relays, cada um trava as linhas que pegou e **pula as já travadas**. Assim dois relays não publicam a mesma linha. Sem a divisão por entidade, porém, eles embaralham a ordem.

### 5. O que você abre mão (≈ 20 s)

**TELA:** a balança. Prato "outbox": "nada perdido, nada inventado". Prato oposto: "a mensagem sai um pouco depois · uma tabela para limpar · um relay para operar · duplicatas que o consumidor absorve".

**NARRAÇÃO:**
A troca: a mensagem sai alguns instantes depois, aparece uma tabela para limpar, um processo para operar e duplicatas que o consumidor precisa absorver. Em troca, nada se perde e nada é inventado.

### 6. Da prática (≈ 1 min)

**TELA:** uma lista de revisão com o título "o segundo lugar": "banco + fila" · "banco + cache" · "banco + índice de busca" · "banco + e-mail, pagamento ou mensagem de WhatsApp". Ao lado de cada item, a saída: "outbox" ou, para o cache, "apagar depois do commit, com prazo de validade como rede". Um quadro menor: a **Fila** de tarefas desenhada dentro da peça Banco de dados, com a moldura de transação em volta do dado e da tarefa, e o aviso "a função de enfileirar usa a mesma conexão?". Depois, um degrau extra (padrão P19): "relay lendo a tabela" → "captura de mudanças lendo o log do banco".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: transforme a aula numa lista de revisão. Em todo código que grava no banco, procure **o segundo lugar**: fila, cache, índice de busca, e-mail, pagamento, mensagem de WhatsApp. Cada um é uma escrita dupla. Para o cache, apague a entrada depois do commit, com um prazo de validade como rede de segurança. Para os outros, outbox.
E um atalho: se a sua fila de tarefas mora no mesmo banco, enfileire **na mesma transação** do dado. Só confira que a função de enfileirar usa a mesma conexão. Se ela abrir outra, são duas transações de novo.
Outro conselho: em volume alto, em vez de o relay consultar a tabela, uma ferramenta de **captura de mudanças** lê o log do próprio banco e publica.
E uma nota nossa: se quem consome está no mesmo sistema, a própria tabela de saída pode **ser** a fila. Um intermediário de mensagens só se paga quando o aviso atravessa processos ou times.

### 7. Com a IA (≈ 40 s)

**TELA:** uma tela de editor genérica onde uma IA gera o fluxo "grava e publica"; um teste fica verde. Um balão por cima: "e se o processo morrer aqui?". Depois, um cartão "confira", com dois itens: "relay que busca 'ids maiores que o último'? ✗" e "consumidor que confere se o id existe e só depois grava, sem restrição de unicidade? ✗".

**NARRAÇÃO:**
Com a IA, peça esse cadastro e ela vai escrever o fluxo ingênuo. Roda, o teste passa, a resposta volta como criado. **O teste não mata o processo no meio.** Quem faz essa pergunta é você.
Depois, peça a outbox completa e confira dois detalhes que costumam sair errados. O relay que busca "maiores que o último id", e perde o que confirmou atrasado. E o consumidor que deduplica conferindo primeiro se o id já existe e só depois gravando: dois consumidores ao mesmo tempo passam juntos, a corrida da aula um. O id do evento precisa de uma restrição de unicidade, gravada na mesma transação do efeito.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: gravar em dois lugares sem transação comum perde ou inventa mensagens. Grave a mensagem na mesma transação, publique depois, e faça quem consome ser idempotente.
Na próxima aula: quando a operação atravessa vários serviços. A saga.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que colocar "gravar no banco" e "publicar na fila" dentro da mesma transação do banco não resolve o dual write? *(→ §2)*
2. O relay guarda "último id publicado = 42" e, na volta seguinte, busca as linhas com id maior que 42. A linha 41 confirmou depois da 42. O que acontece com ela, e como corrigir? E, mesmo corrigido, a outbox entrega cada mensagem exatamente uma vez? *(→ §4, A1, A2)*
3. Por que "ordenar a outbox pelo id" não garante a ordem real em que as transações confirmaram? *(→ §4)*

<details><summary>Respostas</summary>

1. Porque a fila não participa da transação do banco. A mensagem sai na hora da publicação; se o commit falhar depois, o banco desfaz o dado, mas a mensagem já foi (§2).
2. A linha 41 nunca é publicada: a mensagem se perde em silêncio. O relay deve buscar pela situação ("pendente"), não pelo maior id já visto. E não: a entrega é pelo menos uma vez, porque o relay pode publicar e cair antes de marcar como enviada. Quem consome precisa ser idempotente: grava o id de cada evento com restrição de unicidade, na mesma transação do efeito, e ignora repetidos (§4; o SQL em A1 e A2).
3. Porque o id sequencial é dado no INSERT, não no COMMIT. Uma transação que pegou um id menor pode confirmar depois de outra com id maior. A ordem que dá para garantir é por entidade, e só quando cada entidade tem um único relay e uma única partição na fila, escolhidos pelo id dela (§4).
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

1. No projeto-espinha (ou na loja do aluno), ache todo lugar em que o código **grava no banco e depois faz outra coisa**: publica, atualiza cache, chama API, manda e-mail. Liste.
2. Escolha um e desenhe a versão com outbox: a tabela de saída (tipo e id da entidade, tipo do evento, conteúdo, situação), o relay e o consumidor idempotente.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para implementar essa outbox. Antes de aceitar, confira:
   - a linha da outbox é gravada na **mesma transação** do dado?
   - o relay pula linhas já travadas por outro relay?
   - o relay busca por situação ("pendente"), e não por "id maior que o último publicado"?
   - o consumidor guarda o id do evento com restrição de unicidade, na mesma transação do efeito, e ignora repetidos?
   - nada promete ordem global? E, se promete ordem por entidade, cada entidade cai num único relay e numa única partição?

## Frase-resumo

> **Gravar em dois lugares sem transação comum perde ou inventa mensagens. Grave a mensagem na mesma transação, publique depois e faça quem consome ser idempotente.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Escrita dupla (*dual write*) | gravar em dois sistemas que não compartilham uma transação; uma das duas pode falhar sozinha |
| Outbox (caixa de saída) | tabela no mesmo banco onde a mensagem é gravada na mesma transação do dado |
| Relay | processo que lê a outbox, publica as mensagens pendentes e as marca como enviadas |
| Pelo menos uma vez | garantia de entrega em que a mesma mensagem pode chegar mais de uma vez |
| Consumidor idempotente | quem recebe guarda o id de cada evento e ignora o repetido (aula 7.5) |
| Pular linhas travadas (`SKIP LOCKED`) | cada relay pega só linhas que nenhum outro travou |
| Captura de mudanças (CDC) | ler o log do próprio banco para publicar o que mudou, sem consultar a tabela |
| Enfileirar na mesma transação | quando a fila de tarefas mora no mesmo banco, gravar a tarefa junto com o dado, pela mesma conexão; é a outbox sem relay |
| 2PC (confirmação em duas fases) | protocolo que coordena uma transação entre dois sistemas; existe, mas acopla e trava, por isso costuma ser evitado |
| Idade da mais antiga pendente | há quanto tempo a linha pendente mais velha da outbox espera; o melhor sinal de que o relay ou o intermediário parou |
| `ON CONFLICT DO NOTHING` | forma do Postgres de tentar gravar uma linha e, se a chave única já existe, não fazer nada (0 linhas afetadas) |

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional. Não entra no vídeo, mas é conteúdo da aula: o banco de perguntas pode apontar para estes itens.

**A1 · A outbox em SQL: a tabela, a gravação e o relay.**
Uma outbox genérica serve para qualquer entidade, sem chave estrangeira para cada tabela:

```sql
CREATE TABLE outbox (
  id            bigserial PRIMARY KEY,            -- só para buscar as mais antigas primeiro
  evento_id     uuid NOT NULL UNIQUE,             -- o id que o consumidor usa para deduplicar
  entidade_tipo text NOT NULL,                    -- 'usuario', 'pedido'…
  entidade_id   text NOT NULL,
  evento_tipo   text NOT NULL,                    -- 'usuario_cadastrado'
  conteudo      jsonb NOT NULL,
  situacao      text NOT NULL DEFAULT 'pendente', -- 'pendente' ou 'enviada'
  criado_em     timestamptz NOT NULL DEFAULT now(),
  enviado_em    timestamptz
);
```

**Gravar** o dado e a mensagem na mesma transação, pela mesma conexão:

```sql
BEGIN;
INSERT INTO usuarios (id, nome, email) VALUES (…);
INSERT INTO outbox (evento_id, entidade_tipo, entidade_id, evento_tipo, conteudo)
  VALUES (gen_random_uuid(), 'usuario', '…', 'usuario_cadastrado', '{…}');
COMMIT;
```

**O relay**, a cada volta:

```sql
BEGIN;
SELECT id, evento_id, evento_tipo, conteudo FROM outbox
 WHERE situacao = 'pendente'
 ORDER BY id LIMIT 100
 FOR UPDATE SKIP LOCKED;   -- pula as linhas que outro relay já pegou
-- publica cada linha no intermediário de mensagens
UPDATE outbox SET situacao = 'enviada', enviado_em = now() WHERE id = ANY(…);
COMMIT;
```

Três observações. O `ORDER BY id` aqui só pega as mais antigas primeiro; ele **não** promete ordem (§4). Se o relay cair entre publicar e o `COMMIT`, as linhas continuam pendentes e saem de novo: é o "pelo menos uma vez". E, quando a ordem por entidade importa e você não pode dar um relay por entidade, existe uma regra alternativa: o relay só publica, de cada entidade, **o evento pendente mais antigo**; o seguinte só sai depois que o anterior foi marcado como enviado.

**A2 · O consumidor idempotente em SQL.**

```sql
BEGIN;
INSERT INTO eventos_processados (evento_id) VALUES ($1)
  ON CONFLICT (evento_id) DO NOTHING;
-- 0 linhas afetadas: já processado. COMMIT e confirma a mensagem.
-- 1 linha afetada: aplica o efeito AQUI, na mesma transação.
COMMIT;
-- só depois do COMMIT, confirma a mensagem para o intermediário
```

Por que não "`SELECT` para ver se já existe e depois `INSERT`"? Porque é o ler, checar e escrever da aula 12.1: dois consumidores recebendo a mesma mensagem passam juntos pelo `SELECT`. Com a restrição de unicidade, o segundo espera o primeiro e recebe 0 linhas.
Um limite honesto: quando o efeito fica **fora do banco** (mandar o e-mail, chamar um parceiro), ele não cabe na mesma transação. Aí use a técnica da aula 7.5: passe o `evento_id` como chave de idempotência, se o serviço de fora aceitar uma; se não aceitar, um efeito repetido raro (um e-mail de boas-vindas em dobro) precisa ser aceitável, e isso é uma decisão escrita, não um acidente.

**A3 · Os números da outbox: atraso, tamanho e saúde.**
- **Atraso.** Se o relay consulta a tabela a cada T segundos, a mensagem espera em média T ÷ 2 e, no pior caso, T, mais o tempo de publicar. Com T = 1 s, cerca de meio segundo a mais em média.
- **Tamanho.** Linhas por dia × tamanho de cada linha × dias guardados. Exemplo: 200.000 eventos por dia × ~1 KB ≈ 200 MB por dia; guardando as enviadas por 7 dias, ≈ 1,4 GB. Por isso a limpeza é parte do desenho: `DELETE FROM outbox WHERE situacao = 'enviada' AND enviado_em < now() - interval '7 days'`, rodado em lotes.
- **Saúde.** Dois números, numa consulta só: `SELECT count(*), now() - min(criado_em) FROM outbox WHERE situacao = 'pendente';`. O primeiro é quantas esperam; o segundo, a **idade da mais antiga**. Um pico de cadastros sobe a contagem por alguns segundos e a idade continua pequena: normal. A idade **crescendo sem parar** quer dizer que nada está saindo: o relay parou ou o intermediário está fora. O alarme vai na idade, não na contagem.

**A4 · Por que o cache se apaga, e não se atualiza, depois do commit.**
Dois pedidos mudam o preço de um produto: A grava 10 e confirma, depois B grava 12 e confirma. O banco termina em 12. Se cada um **atualizar** o cache depois do commit, as atualizações podem chegar fora de ordem (B primeiro, A depois), e o cache fica em 10 para sempre, errado. Se cada um **apagar** a entrada, a próxima leitura busca no banco o valor atual. O apagar também pode falhar (o processo morre logo depois do commit); por isso o prazo de validade da entrada é a rede de segurança: no pior caso, o valor velho dura até o prazo vencer.

**A5 · Captura de mudanças (CDC): o que ela lê.**
Todo banco relacional grava cada mudança num log antes de aplicá-la, para se recuperar de uma queda e alimentar as réplicas (no Postgres, esse log se chama WAL). Uma ferramenta de captura de mudanças (o Debezium é um exemplo conhecido, de código aberto) lê esse log e publica cada mudança, na ordem em que as transações confirmaram, sem o relay precisar consultar a tabela. Ganha-se atraso menor e nenhuma consulta repetida; paga-se com mais uma peça para operar. Uma combinação comum: a captura lê **só a tabela outbox**, e assim publica eventos de negócio escritos por você, e não cada linha mudada em qualquer tabela.
