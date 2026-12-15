# Aula 12.6 — ACID vs BASE

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Dados distribuídos II: consistência, transações e consenso |
| Duração-alvo | ~4,8 min de narração (≈ 844 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe o que cada modelo promete (ACID: tudo ou nada, regras, isolamento e durabilidade dentro de um banco; BASE: disponível, estado que muda sozinho, consistência eventual) e escolhe por operação, não por empresa. |
| Pré-requisito | Aula 3.3 (transações e ACID) · Aulas 12.2 e 12.4 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V01` [01:30–03:30] (o checkout do monólito numa transação só; a atomicidade) e [05:01–06:31] (o checkout dividido entre serviços perde o tudo-ou-nada) · S3 insights I1-23, I2-60 · DDIA cap. 7 (o significado de cada letra; o C é da aplicação; "ACID" varia entre bancos) · Pritchett, *BASE: An Acid Alternative*, ACM Queue, 2008 · Shapiro et al., *Conflict-free Replicated Data Types*, 2011 (contadores convergem com operações comutativas; G-Counter, A3) · Fox, Gribble, Chawathe, Brewer e Gauthier, *Cluster-Based Scalable Network Services*, SOSP 1997 (origem do nome BASE, A5) · docs do Postgres, *Asynchronous Commit* (janela de até 3 × `wal_writer_delay`, A2) · docs do Postgres, `synchronous_commit` |
| Precisão ensinada (⚠) | o "C" do ACID é uma propriedade da aplicação (o banco só garante as regras que estiverem escritas como restrição); o "I" do ACID quase nunca é serializável por padrão (aula 12.2); BASE não é um padrão nem uma garantia técnica, é uma postura de projeto; a escolha é por operação, e um mesmo sistema usa os dois |
| Aplicação de referência | contador de curtidas (BASE serve) × transferência entre contas (ACID) — ver `../../APLICACOES-DE-REFERENCIA.md` |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada uma com ponteiro. Mapa do assunto, objetivos e banco completo (15 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): o D depende da configuração; BASE só converge com operações comutativas (o contador que lê e grava o total perde curtidas); bloco novo "Com a IA"; testes 1 e 2 viram cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: ⚠ precisão na narração do §4 (o "mais um" só converge se for contado uma vez só, mesmo com mensagem repetida; 828 → 844 palavras); "Para aprofundar" com A1 (isolamento, durabilidade e restrições: onde ver no Postgres), A2 (`synchronous_commit = off`: janela de ~600 ms, conta, `SET LOCAL` por operação), A3 (contador que converge com mensagens repetidas), A4 (chamada externa e rollback), A5 (ACID/BASE ≠ relacional/NoSQL; origem do nome); glossário + 2 termos; ponteiros no teste |
| Produção (vídeo) | não produzida |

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

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "marque cada operação como ACID ou BASE, com o motivo". Ao lado, um cartão "confira", com dois itens: "chamada de pagamento ou e-mail dentro da transação, como se fosse desfeita junto? ✗" e "trocar de banco 'para escalar' uma operação de dinheiro? ✗". A moldura de transação aparece com o envelope do e-mail do lado de fora.

**NARRAÇÃO:**
Com a IA, peça para ela marcar cada operação do seu sistema como ACID ou BASE, com o motivo. E confira dois erros comuns.
O primeiro é a chamada externa dentro da transação: a IA abre a transação, grava, chama o pagamento ou manda o e-mail, e confirma, como se a chamada fosse desfeita junto se algo falhar. Não é. A moldura só cobre o banco.
O segundo é sugerir trocar de banco "para escalar" uma operação de dinheiro. Antes de abrir mão do ACID, meça se o banco atual realmente não aguenta.

### 8. Fechamento (≈ 15 s)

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

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional. Não entra no vídeo, mas é conteúdo da aula: o banco de perguntas pode apontar para estes itens.

**A1 · As perguntas que você faz ao seu banco, e onde ver a resposta (Postgres).**
"Este banco tem ACID" diz pouco sozinho (§5). Três perguntas, com o comando de cada uma:
- **Qual o isolamento padrão?** `SHOW default_transaction_isolation;` No Postgres, a resposta de fábrica é `read committed`, o degrau mais baixo da escada da aula 12.2.
- **Confirmou e caiu: sobrevive?** `SHOW synchronous_commit;` O padrão é `on`: o banco só diz "confirmado" depois de gravar o registro no disco. Se vier `off`, veja o A2.
- **Quais regras estão escritas como restrição?** No `psql`, `\d produtos` mostra a tabela e, embaixo, as seções `Indexes` (onde aparecem os `UNIQUE`), `Check constraints` (os `CHECK`) e `Foreign-key constraints` (as chaves estrangeiras). Regra que não aparece ali depende só do seu código: é o "C" que é seu (§2).

**A2 · Quanto o D pode perder com `synchronous_commit = off`.**
Com `off`, o banco responde "confirmado" antes de o registro chegar ao disco, e o grava logo depois. Pela documentação do Postgres, a janela de risco é de até **três vezes** o ajuste `wal_writer_delay`, cujo padrão é 200 ms: até ~600 ms de transações confirmadas podem sumir se a máquina cair. O banco não fica corrompido; só perde o finalzinho.
A conta: **confirmações por segundo × janela**. Com 1.500 confirmações por segundo e 0,6 s de janela, uma queda pode apagar até 900 transações que o usuário viu como "pronto".
E a escolha pode ser **por operação**: dentro de uma transação, `SET LOCAL synchronous_commit = off;` vale só para ela. Curtidas podem ganhar velocidade assim; a transferência continua com `on`. Não confunda com `fsync = off`, que pode **corromper** o banco numa queda e não se usa em produção.

**A3 · O contador que converge mesmo com mensagens repetidas.**
"Cada cópia recebe mais um" converge porque a soma não depende da ordem (§4). Mas, se a mensagem "mais um" chegar duas vezes, e na rede ela chega (entrega pelo menos uma vez, aula 7.5 §4), a cópia soma duas vezes e passa do total certo.
A estrutura que resolve, descrita por Shapiro e colegas em 2011, guarda uma **parcela por cópia**. Cada cópia só soma na própria parcela. Quando duas cópias trocam o estado, cada parcela fica com o **maior** valor visto, e o total é a soma das parcelas.
Exemplo com três cópias, A, B e C. A cópia A tem `{A: 5, B: 3, C: 0}`; a cópia B tem `{A: 4, B: 6, C: 0}`. Na junção, fica `{A: 5, B: 6, C: 0}`, total 11. Se a mesma mensagem chegar de novo, o "maior valor" não muda nada: repetir a junção não soma de novo. É comutativo (qualquer ordem) **e** idempotente (repetir não muda), as duas coisas que o BASE precisa para convergir sozinho.

**A4 · Por que a chamada externa não volta atrás com o rollback.**
A sequência que a IA costuma escrever: abrir a transação, gravar o pedido, chamar o gateway de pagamento, mandar o e-mail, confirmar. Se a confirmação falhar (uma restrição recusou, a conexão caiu), o banco desfaz o pedido, mas o cartão já foi cobrado e o e-mail já saiu. A moldura de transação cobre **só o que está dentro do banco** (§2, §7). Duas consequências práticas: chamada externa não fica dentro da transação, segurando travas enquanto espera a rede; e "gravar no banco e avisar outro sistema" é um problema próprio, com solução própria, que é o assunto da próxima aula.

**A5 · ACID e BASE não são "relacional × NoSQL".**
O nome BASE aparece em 1997, num artigo de Fox, Brewer e colegas sobre serviços de rede em cluster, e foi popularizado em 2008 por Pritchett como "uma alternativa ao ACID". Desde então a fronteira ficou menos nítida: vários bancos não relacionais passaram a oferecer transações ACID (o MongoDB, para vários documentos, desde a versão 4.0, de 2018; o DynamoDB, com transações, também desde 2018), e um Postgres com réplicas assíncronas entrega leituras eventuais nas réplicas. Por isso a pergunta da aula é por **operação**: de que promessas esta operação precisa, e qual configuração as entrega?
