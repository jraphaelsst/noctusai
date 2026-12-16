# Aula 12.6 — ACID vs BASE

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~10,2 min de narração (≈ 1782 palavras a ~175 palavras/min; sem teto, decisão do dono 2026-12-15), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o que cada modelo promete (ACID: tudo ou nada, regras, isolamento e durabilidade dentro de um banco; BASE: disponível, estado que muda sozinho, consistência eventual) e escolhe por operação, não por empresa. |
| Pré-requisito | Aula 3.3 (transações e ACID) · Aulas 12.2 e 12.4 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V01` [01:30–03:30] (o checkout do monólito numa transação só; a atomicidade) e [05:01–06:31] (o checkout dividido entre serviços perde o tudo-ou-nada) · S3 insights I1-23, I2-60 · DDIA cap. 7 (o significado de cada letra; o C é da aplicação; "ACID" varia entre bancos) · Pritchett, *BASE: An Acid Alternative*, ACM Queue, 2008 · Shapiro et al., *Conflict-free Replicated Data Types*, 2011 (contadores convergem com operações comutativas; G-Counter, A3) · Fox, Gribble, Chawathe, Brewer e Gauthier, *Cluster-Based Scalable Network Services*, SOSP 1997 (origem do nome BASE, A5) · docs do Postgres, *Asynchronous Commit* (janela de até 3 × `wal_writer_delay`, A2) · docs do Postgres, `synchronous_commit` · **Checagem de fatos 2026-12-15:** BASE em Fox, Gribble, Chawathe, Brewer e Gauthier, SOSP-16, Saint-Malo, outubro de 1997 ("BASE — Basically Available, Soft State, Eventual Consistency"): https://people.csail.mit.edu/ledlie/resources/papers/1997/fox97.pdf (lido 2026-12-15) · MongoDB 4.0 com transações ACID de vários documentos: anúncio de 15/02/2018 com entrega prevista para o meio de 2018, https://www.mongodb.com/press/mongodb-announces-multi-document-acid-transactions-in-release-40 (lido 2026-12-15), e lançamento noticiado em julho de 2018, https://www.infoq.com/news/2018/07/MongoDB-4.0-Released (lido 2026-12-15) · transações no DynamoDB, 27/11/2018: https://aws.amazon.com/about-aws/whats-new/2018/11/announcing-amazon-dynamodb-support-for-transactions/ (lido 2026-12-15) · janela de até 3 × `wal_writer_delay`: https://www.postgresql.org/docs/current/wal-async-commit.html; padrão 200 ms: https://www.postgresql.org/docs/current/runtime-config-wal.html (lido 2026-12-15) |
| Precisão ensinada (⚠) | o "C" do ACID é uma propriedade da aplicação (o banco só garante as regras que estiverem escritas como restrição); o "I" do ACID quase nunca é serializável por padrão (aula 12.2); BASE não é um padrão nem uma garantia técnica, é uma postura de projeto; a escolha é por operação, e um mesmo sistema usa os dois |
| Aplicação de referência | contador de curtidas (BASE serve) × transferência entre contas (ACID) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): o D depende da configuração; BASE só converge com operações comutativas (o contador que lê e grava o total perde curtidas); bloco novo "Com a IA"; testes 1 e 2 viram cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: ⚠ precisão na narração do §4 (o "mais um" só converge se for contado uma vez só, mesmo com mensagem repetida; 828 → 844 palavras); "Para aprofundar" com A1 (isolamento, durabilidade e restrições: onde ver no Postgres), A2 (`synchronous_commit = off`: janela de ~600 ms, conta, `SET LOCAL` por operação), A3 (contador que converge com mensagens repetidas), A4 (chamada externa e rollback), A5 (ACID/BASE ≠ relacional/NoSQL; origem do nome); glossário + 2 termos; ponteiros no teste · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: dois nomes que parecem rivais (≈ 25 s)

**TELA:** duas palavras grandes, "ACID" e "BASE", uma de cada lado, como se fossem times. A linha do meio se apaga e as duas palavras passam a ficar na mesma página, cada uma ao lado de uma operação.

**NARRAÇÃO:**
ACID e BASE costumam aparecer como rivais: bancos relacionais de um lado, bancos distribuídos do outro. Como se você escolhesse um time.
Não é assim. Cada sigla é **uma lista de promessas**. E a pergunta útil não é "qual time?". É: **esta operação precisa de quais promessas?**

### 2. O que o ACID promete (≈ 1 min 35 s)

**TELA:** a peça **Banco de dados** com uma moldura de transação tracejada em volta de três linhas (padrão P20): "criar pedido", "baixar estoque", "registrar pagamento". As quatro letras entram uma por vez, cada uma com uma frase:
- A: "falhou no meio? nada fica"
- C: "as regras da aplicação continuam valendo (com restrições escritas)"
- I: "o que se vê das outras transações (o nível importa: aula 12.2)"
- D: "confirmou? sobrevive a uma queda" (com uma nota pequena: "depende da configuração: gravação no disco antes de confirmar · réplica assíncrona na troca")

**NARRAÇÃO:**
**A, atomicidade.** Um grupo de escritas acontece inteiro ou não acontece. Se algo falhar no meio, o banco descarta tudo. Não sobra pedido criado sem estoque baixado.
**C, consistência.** As regras do seu negócio continuam valendo depois da transação, como "estoque nunca negativo". Um detalhe importante: essas regras são **suas**. O banco só garante as que você escreveu como restrição. O resto depende do seu código.
**I, isolamento.** O quanto uma transação enxerga das outras ao mesmo tempo. Você viu na aula dois que o padrão quase nunca é o nível mais forte. "Tem ACID" não quer dizer "não tem anomalia".
**D, durabilidade.** Depois que o banco disse "confirmado", o dado sobrevive a uma queda da máquina.
E até o D depende da configuração. Existem ajustes que confirmam antes de o dado chegar ao disco, para ganhar velocidade. E, como na aula anterior, uma troca para uma réplica assíncrona pode perder os últimos segundos confirmados.
Uma condição atravessa as quatro letras: elas valem **dentro de um banco**. Quando a operação atravessa dois bancos, nenhuma delas vem de graça.

### 3. O que o BASE promete (≈ 1 min)

**TELA:** três cartões com as letras do BASE: "Basicamente disponível: responde, mesmo que com dado velho" · "eStado flexível: as cópias mudam sozinhas enquanto se acertam" · "Eventualmente consistente: ficam iguais, sem prazo". Ao lado, um contador de curtidas em três réplicas tracejadas, mostrando 1.203, 1.205 e 1.204 (valores de exemplo), que convergem para 1.205.

**NARRAÇÃO:**
O **BASE** é outra lista, bem mais curta. O nome é um trocadilho com o ACID: em inglês, as duas palavras são ácido e base, os opostos da química.
**Basicamente disponível**: o sistema responde, mesmo que com um dado um pouco velho.
**Estado flexível**: o valor de uma cópia pode mudar sozinho, sem ninguém escrever, enquanto as cópias se acertam.
**Eventualmente consistente**: se as escritas pararem, as cópias ficam iguais, sem prazo definido.
Repare no tom: quase não há garantia. E é de propósito. O BASE não é um padrão técnico. É uma **postura de projeto**: aceitar promessas fracas para ganhar disponibilidade e escala. O preço vai para o seu código, que precisa lidar com estado intermediário, conflito e nova tentativa.

### 4. Escolher por operação (≈ 1 min 25 s)

**TELA:** um único sistema de rede social com dois caminhos. "Curtir" vai para três réplicas tracejadas com a etiqueta "BASE serve". "Transferir saldo da carteira" vai para uma peça **Banco de dados** com a moldura de transação e a etiqueta "ACID". Um zoom no contador: à esquerda, cada réplica recebe "+1" e todas chegam a 1.205 ✓; à direita, cada réplica lê "1.203", soma um e grava "1.204" por cima, e uma curtida some em alerta (valores de exemplo). Depois, a moldura do checkout se quebra em três peças Banco de dados de três serviços, cada um com a sua moldura, e entre elas uma interrogação: "e o tudo ou nada?".

**NARRAÇÃO:**
Um contador de curtidas pode ser BASE. Se a contagem ficar dois segundos atrás, ninguém perde nada, e o sistema aguenta picos enormes.
Mas um detalhe faz o BASE funcionar: as escritas precisam **convergir sozinhas**. Um contador em que cada cópia recebe "mais um" converge, porque a ordem das somas não muda o total, desde que cada "mais um" seja contado uma vez só, mesmo se a mensagem chegar repetida. Um contador que lê o total, soma um e grava o total de volta perde curtidas: é a atualização perdida da aula um, agora entre cópias. No BASE, prefira operações que dão o mesmo resultado em qualquer ordem.
Uma transferência entre contas precisa de ACID. Ou o dinheiro sai de uma conta e entra na outra, ou nada acontece.
E as duas coisas convivem **no mesmo sistema**. A escolha é por operação, não por empresa nem por produto.
Agora a parte que leva às próximas aulas. Num sistema único, o checkout inteiro cabe numa transação. Quando ele é dividido em serviços, cada um com o próprio banco, a moldura se quebra em três. O tudo ou nada **acabou**, a não ser que um protocolo coordene os três, como você vai ver. Como gravar e avisar outro sistema sem perder nada, e como desfazer um checkout pela metade, são as duas próximas aulas.

### 5. O que você abre mão (≈ 20 s)

**TELA:** a balança. Prato "ACID": "garantias fortes, mas presas a um banco e com custo de coordenação". Prato "BASE": "escala e disponibilidade, mas a complexidade vai para o código". Depois, uma etiqueta "tem ACID" ganha duas perguntas penduradas: "qual isolamento padrão?" e "confirmou e caiu: sobrevive?".

**NARRAÇÃO:**
A troca: o ACID dá garantias fortes, mas presas a um banco e com custo de coordenação. O BASE dá escala e disponibilidade, e manda a complexidade para o seu código.
E um aviso: "este banco tem ACID" diz pouco sozinho. Pergunte qual nível de isolamento é o padrão e o que acontece com uma escrita confirmada se a máquina cair um segundo depois.

### 6. Da prática (≈ 40 s)

**TELA:** à esquerda, um servidor único com três gavetas (pedidos, estoque, pagamento) e uma moldura de transação em volta. À direita, a mesma loja em três caixas separadas, sem moldura comum (padrão P4). Um rótulo sobre a seta entre as duas: "o que você perde ao dividir".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: num sistema único, o checkout inteiro é uma transação só. Criar o pedido, baixar o estoque e registrar o pagamento acontecem juntos, ou nada acontece. É simples e é muito valioso.
Quando a empresa divide isso em serviços, perde essa garantia de graça e passa a precisar de padrões inteiros para compensar.
Na nossa opinião, isso é um bom motivo para manter juntos, no mesmo banco, os dados que **precisam mudar juntos**, enquanto der.

### 7. Aprofundando (≈ 4 min 10 s)

**TELA:** o título "Aprofundando" e os cinco rótulos que vêm a seguir: A1 perguntas ao seu banco · A2 quanto o D pode perder · A3 o contador que converge com repetição · A4 a chamada externa e o rollback · A5 não é "relacional × NoSQL".

**NARRAÇÃO:**
Até aqui, o básico. Agora, como conferir as promessas no seu banco, quanto um ajuste pode custar em transações perdidas, o contador que converge mesmo com mensagens repetidas, por que a chamada externa não volta atrás, e de onde vêm esses dois nomes.

#### A1 — As perguntas que você faz ao seu banco, e onde ver a resposta (Postgres)

**TELA:** três perguntas, cada uma com o comando e a resposta:
1. "Qual o isolamento padrão?" `SHOW default_transaction_isolation;` → `read committed` ("o degrau mais baixo da escada da aula 12.2").
2. "Confirmou e caiu: sobrevive?" `SHOW synchronous_commit;` → `on` ("só diz 'confirmado' depois de gravar no disco") · `off` → "veja o A2".
3. "Quais regras estão escritas como restrição?" `\d produtos` no `psql`, com três seções destacadas: `Indexes` (os `UNIQUE`) · `Check constraints` (os `CHECK`) · `Foreign-key constraints` (as chaves estrangeiras). Etiqueta: "regra que não aparece aqui = o 'C' que é seu".

**NARRAÇÃO:**
"Este banco tem ACID" diz pouco sozinho. Faça três perguntas a ele.
Primeira: qual o isolamento padrão? No Postgres, a resposta de fábrica é *read committed*, o degrau mais baixo da escada da aula doze ponto dois.
Segunda: se confirmou e a máquina caiu, a transação sobrevive? Um ajuste responde. No padrão, o banco só diz "confirmado" depois de gravar o registro no disco. Se esse ajuste estiver desligado, a conta muda, e é o próximo assunto.
Terceira: quais regras estão escritas como restrição? No terminal do Postgres, o comando de descrever a tabela mostra, embaixo dela, os índices, onde aparecem as regras de unicidade, as checagens e as chaves estrangeiras. Regra que não aparece ali depende só do seu código. É o "C" que é seu.

#### A2 — Quanto o D pode perder com `synchronous_commit = off`

**TELA:** uma linha do tempo: "confirmado" sai para o usuário **antes** de o registro chegar ao disco; uma faixa de risco acende: "até 3 × `wal_writer_delay` (padrão 200 ms) ≈ 600 ms". Raio na máquina: o finalzinho some; o resto do banco intacto ("não corrompe, só perde o fim").
A conta: "1.500 confirmações/s × 0,6 s = até **900 transações** vistas como 'pronto' e perdidas".
Depois, dois cartões: "curtida: `SET LOCAL synchronous_commit = off;` (só nesta transação)" · "transferência: `on`". Por último, um aviso vermelho: "`fsync = off` ≠ isto: pode **corromper** o banco numa queda; não se usa em produção".

**NARRAÇÃO:**
Com esse ajuste, o `synchronous_commit`, desligado, o banco responde "confirmado" antes de o registro chegar ao disco, e grava logo depois. Pela documentação do Postgres, a janela de risco é de até três vezes outro ajuste, cujo padrão é duzentos milissegundos. Ou seja, até uns seiscentos milissegundos de transações confirmadas podem sumir se a máquina cair. O banco não fica corrompido. Só perde o finalzinho.
A conta é: confirmações por segundo vezes a janela. Com mil e quinhentas confirmações por segundo e seis décimos de segundo de janela, uma queda pode apagar até novecentas transações que o usuário viu como "pronto".
E a escolha pode ser **por operação**. Dentro de uma transação, um comando desliga o ajuste só para ela. As curtidas podem ganhar velocidade assim, e a transferência continua com o padrão.
Só não confunda com desligar o `fsync`. Esse sim pode **corromper** o banco numa queda, e não se usa em produção.

#### A3 — O contador que converge mesmo com mensagens repetidas

**TELA:** três cópias, A, B e C. Primeiro, o problema: a mensagem "mais um" chega duas vezes na mesma cópia, e o total passa do certo, em alerta ("entrega pelo menos uma vez", aula 7.5 §4).
Depois, a estrutura com uma parcela por cópia (Shapiro et al., 2011): a cópia A guarda `{A: 5, B: 3, C: 0}`; a cópia B guarda `{A: 4, B: 6, C: 0}`. Junção: "cada parcela fica com o **maior**" → `{A: 5, B: 6, C: 0}` → "total 11". A mesma junção repetida: nada muda. Duas etiquetas: "comutativo: qualquer ordem" · "idempotente: repetir não muda".

**NARRAÇÃO:**
"Cada cópia recebe mais um" converge porque a soma não depende da ordem. Mas, se a mensagem "mais um" chegar duas vezes, e na rede ela chega, porque a entrega é pelo menos uma vez, a cópia soma duas vezes e passa do total certo.
A estrutura que resolve foi descrita por Shapiro e colegas em dois mil e onze. Ela guarda uma **parcela por cópia**. Cada cópia só soma na própria parcela. Quando duas cópias trocam o estado, cada parcela fica com o **maior** valor visto, e o total é a soma das parcelas.
Um exemplo com três cópias. A cópia A tem cinco na parcela dela, três na de B e zero na de C. A cópia B tem quatro na de A, seis na dela e zero na de C. Na junção, fica cinco, seis e zero: total onze.
Se a mesma mensagem chegar de novo, o "maior valor" não muda nada. Repetir a junção não soma de novo. Ela é comutativa, funciona em qualquer ordem, **e** idempotente, repetir não muda o resultado. São as duas coisas que o BASE precisa para convergir sozinho.

#### A4 — Por que a chamada externa não volta atrás com o rollback

**TELA:** a moldura de uma transação. Dentro: "abrir" → "gravar pedido" → "chamar gateway" → "mandar e-mail" → "confirmar ✗" (uma restrição recusou). O "gravar pedido" é apagado pelo rollback; o cartão cobrado e o e-mail enviado ficam fora da moldura, acesos em alerta. Etiqueta: "a transação cobre só o que está dentro do banco". Embaixo, duas consequências: "chamada externa fora da transação (senão segura travas esperando a rede)" · "gravar e avisar outro sistema → próxima aula".

**NARRAÇÃO:**
Agora uma sequência que a IA costuma escrever: abrir a transação, gravar o pedido, chamar o gateway de pagamento, mandar o e-mail e confirmar.
Se a confirmação falhar, porque uma restrição recusou ou a conexão caiu, o banco desfaz o pedido. Mas o cartão já foi cobrado, e o e-mail já saiu. A transação cobre **só o que está dentro do banco**.
Duas consequências práticas. Chamada externa não fica dentro da transação, segurando travas enquanto espera a rede. E "gravar no banco e avisar outro sistema" é um problema próprio, com solução própria. É o assunto da próxima aula.

#### A5 — ACID e BASE não são "relacional × NoSQL"

**TELA:** uma linha do tempo: "1997 — o nome BASE (Fox, Brewer et al., serviços de rede em cluster)" · "2008 — Pritchett: 'uma alternativa ao ACID'" · "2018 — MongoDB 4.0: transações ACID em vários documentos" · "2018 — DynamoDB: transações". Ao lado, um Postgres com réplicas assíncronas: "principal: ACID" · "réplicas: leitura eventual". No fim, a pergunta da aula: "de que promessas esta **operação** precisa, e qual configuração as entrega?".

**NARRAÇÃO:**
Por último, de onde vêm esses nomes. O nome BASE aparece em mil novecentos e noventa e sete, num artigo de Fox, Brewer e colegas sobre serviços de rede rodando em várias máquinas. Ele foi popularizado em dois mil e oito por Pritchett, como "uma alternativa ao ACID".
Desde então, a fronteira ficou menos nítida. Vários bancos não relacionais passaram a oferecer transações ACID: o MongoDB, para vários documentos, desde a versão quatro, de dois mil e dezoito, e o DynamoDB também desde dois mil e dezoito. E um Postgres com réplicas assíncronas entrega leituras eventuais nas réplicas.
Por isso a pergunta da aula é por **operação**: de que promessas esta operação precisa, e qual configuração as entrega?

### 8. Com a IA (≈ 1 min 45 s)

**TELA:** o título "Com a IA" e os dois rótulos que vêm a seguir: IA1 o básico com a IA · IA2 aprofundando com a IA. Num canto, a etiqueta "a IA executa, você julga". O assistente aparece como um terminal genérico do Claude Code (exemplo; vale qualquer assistente).

**NARRAÇÃO:**
Agora a aula de novo, com um assistente de IA. O exemplo aqui é o Claude Code, mas vale para qualquer assistente. A IA executa; quem julga é você, com o que acabou de aprender. E ela nem sempre acerta.

#### IA1 — o básico com a IA

**TELA:** o pedido, em texto: "Marque cada operação como ACID ou BASE, com o motivo: curtir, contador de visualizações, transferir saldo, criar pedido + baixar estoque + registrar pagamento." Embaixo, uma resposta plausível: "curtir → BASE (atraso não prejudica ninguém)" · "visualizações → BASE, somando '+1'" · "transferência → ACID (tudo ou nada)" · "checkout num banco só → ACID, numa transação". Ao lado, o cartão "confira": "escolha por operação? ✓" · "'tem ACID, então não tem anomalia'? (se aparecer, ✗: isolamento padrão)" · "contador que lê o total, soma e grava? (se aparecer, ✗: não converge)".

**NARRAÇÃO:**
Primeiro o básico. Peça à IA para marcar cada operação do seu sistema como ACID ou BASE, com o motivo.
Uma resposta boa escolhe por operação: curtidas e visualizações em BASE, somando "mais um"; a transferência de saldo e o checkout num sistema único, em ACID.
Confira com a aula. O motivo é da operação, ou da empresa e do produto? Ela tratou "tem ACID" como "não tem anomalia"? O isolamento padrão quase nunca é o mais forte. E o contador em BASE soma "mais um", ou lê o total, soma e grava de volta? Só o primeiro converge.

#### IA2 — aprofundando com a IA

**TELA:** novo pedido: "Escreva o checkout com Postgres: gravar o pedido, cobrar no gateway e mandar o e-mail. E acelere as curtidas." O código devolvido, com trechos em alerta: `BEGIN` → `INSERT pedido` → `gateway.cobrar()` → `email.enviar()` → `COMMIT` · `ALTER SYSTEM SET synchronous_commit = off;` · a frase "se precisar escalar, migre para NoSQL, que é BASE". A moldura de transação aparece com o envelope do e-mail e o cartão cobrado do lado de fora. Quatro cartões "pegue na revisão": "chamada externa dentro da transação? ✗ (A4)" · "`synchronous_commit = off` no servidor inteiro? ✗ `SET LOCAL` só nas curtidas (A2)" · "`fsync = off`? ✗ pode corromper" · "trocar de banco para escalar dinheiro? ✗ meça antes · NoSQL ≠ BASE (A5)".

**NARRAÇÃO:**
Agora o aprofundando. Peça o checkout escrito em código, com o banco, o gateway e o e-mail, e peça para acelerar as curtidas.
Erros típicos nesse nível.
O primeiro é a chamada externa dentro da transação. A IA abre a transação, grava, chama o pagamento, manda o e-mail e confirma, como se a chamada fosse desfeita junto se algo falhar. Não é: a moldura só cobre o banco, como na parte A4.
O segundo é desligar a confirmação no disco para o servidor inteiro, para acelerar as curtidas. A parte A2 mostrou a escolha por operação: desligue só na transação das curtidas, sabendo quanto pode perder. E, se ela sugerir desligar o `fsync`, recuse: isso pode corromper o banco.
O terceiro é sugerir trocar de banco "para escalar" uma operação de dinheiro, às vezes com "NoSQL é BASE" como motivo. A parte A5 mostrou que a fronteira não é essa. Antes de abrir mão do ACID, meça se o banco atual realmente não aguenta.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: ACID promete tudo ou nada dentro de um banco; BASE promete pouco, de propósito, em troca de escala. Escolha por operação.
Na próxima aula: o que acontece quando você precisa gravar no banco **e** avisar outro sistema.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A regra "estoque nunca negativo" está só num `if` do código. O banco tem ACID. Essa regra está garantida? O que muda se ela virar restrição? *(→ §2, A1)*
2. Um contador de visualizações roda em três réplicas, e cada réplica lê o total, soma um e grava o total de volta. Por que os números nunca batem, e como escrever esse contador no espírito do BASE? *(→ §4, A3)*
3. Por que dividir um checkout em três serviços com três bancos faz perder a atomicidade? *(→ §2, §4)*

<details><summary>Respostas</summary>

1. Não está garantida. O "C" é da aplicação: o banco só garante as regras escritas como restrição. Com o `if` sozinho, dois pedidos concorrentes podem passar (aula 12.1). Com `CHECK (estoque >= 0)`, o banco recusa o valor inválido, venha de onde vier (§2; para ver quais regras já são restrição, `\d` no A1).
2. Porque "ler, somar e gravar o total" perde incrementos: duas réplicas leem o mesmo total e uma grava por cima da outra (atualização perdida). No BASE, cada cópia recebe "mais um", uma operação que dá o mesmo total em qualquer ordem, e as cópias convergem. O "E" só promete que ficam iguais se as escritas pararem, sem prazo. E cada "mais um" precisa ser contado uma vez só: com mensagens repetidas, use a parcela por cópia do A3 (§4, A3).
3. Porque a transação vale dentro de um banco. Com três bancos, cada um confirma a sua parte sozinho; se o terceiro falhar, os dois primeiros já confirmaram (§2: as letras valem dentro de um banco; §4).
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

1. Liste cinco operações do projeto-espinha (ou da loja do aluno). Para cada uma, escreva **ACID** ou **BASE serve**, e uma linha com o motivo.
2. Para uma operação marcada como ACID, escreva quais regras do negócio ela protege e **quais estão escritas como restrição no banco**. As que não estão dependem só do seu código.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para propor restrições (`CHECK`, `UNIQUE`, chave estrangeira) que transformem regras do seu código em regras do banco. Antes de aceitar, explique cada uma com as suas palavras.

## Frase-resumo

> **ACID promete tudo ou nada dentro de um banco; BASE promete pouco, de propósito, em troca de escala. Escolha por operação, não por empresa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Atomicidade | um grupo de escritas acontece inteiro ou é descartado inteiro |
| Consistência (no ACID) | as regras do negócio continuam valendo; o banco só garante as escritas como restrição |
| Isolamento | o quanto uma transação enxerga das outras ao mesmo tempo (aula 12.2) |
| Durabilidade | o que foi confirmado sobrevive a uma queda |
| BASE | postura de projeto: basicamente disponível, estado flexível, eventualmente consistente |
| Estado flexível (*soft state*) | o valor de uma cópia pode mudar sem nova escrita, enquanto as cópias se acertam |
| Moldura de transação | o conjunto de escritas que entra na mesma transação; o que fica fora dela não tem tudo ou nada |
| Operação comutativa | operação que dá o mesmo resultado em qualquer ordem, como "mais um"; é o que deixa as cópias convergirem no BASE |
| `synchronous_commit` | ajuste do Postgres que diz quanto a confirmação espera; `off` confirma antes de o dado chegar ao disco |
| Contador que converge (*G-Counter*) | contador em que cada cópia soma só na própria parcela e a junção fica com o maior valor de cada parcela; converge mesmo com mensagens repetidas |
