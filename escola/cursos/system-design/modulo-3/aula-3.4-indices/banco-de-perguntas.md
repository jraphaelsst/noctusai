# Banco de perguntas — Aula 3.4 — Índices: como o banco acha as coisas rápido

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- varredura completa × índice → §2
- índice como estrutura separada, em ordem, mantida pelo banco (uma cópia derivada) → §2; aula 3.1 §4
- árvore B; poucos níveis → §2, A2
- intervalo e prefixo pela árvore; `text_pattern_ops` com ordenação diferente de C → §2, §3, A3
- índice único → §3
- curinga no começo derruba a árvore → §3
- índice composto e a ordem das colunas → §3, A3
- índice invertido; GIN; `pg_trgm` → §3, §5, glossário
- plano de execução; `EXPLAIN`; `EXPLAIN ANALYZE`; custo estimado × tempo real → §5, A1
- cada índice é uma escrita a mais; espaço → §4, A2
- criação concorrente → §7, A4
- seletividade; índice de expressão → A3
- índice de chave estrangeira; índice sem uso → A4

**2. Números e contas**
- níveis da árvore (500, 250 mil, 125 milhões, 62,5 bilhões) → A2
- varredura linear por busca × buscas por segundo → §5, A2
- gravações por linha nova = 1 + número de índices → A2
- laboratório: 5 ms × 139 ms × 0,3 ms → §5

**3. Como fazer**
- criar índice único, composto, de expressão, com `text_pattern_ops` → §3, A3
- ler o plano no SQLite (`EXPLAIN QUERY PLAN`, `SCAN` × `SEARCH`) e medir com `.timer on` → A1
- ler o `EXPLAIN ANALYZE` do PostgreSQL (tipo de acesso, estimado × medido, `Rows Removed by Filter`) → A1, §5
- listar índices (`.indexes`, `\d`) → A1
- achar índice sem uso (`pg_stat_user_indexes.idx_scan`) → A4
- criar índice em produção (`CONCURRENTLY`, fora de transação, conferir `INVALID`) → §7, A4

**4. Julgamento**
- poucos índices, bem escolhidos, onde o sistema busca, filtra, ordena ou junta → §4
- medir antes e depois; comparar tempo real → §5
- ordem das colunas: igualdade primeiro, ordenação ou intervalo depois → §3
- quando o índice não ajuda (seletividade, tabela pequena, função, composto sem a primeira coluna) → A3
- quando apagar um índice → A4

**5. Crenças erradas (e o caso que refuta)**
- "indexar tudo, por garantia" → cada índice é uma escrita a mais (§4, teste 2)
- "o custo do plano é tempo" → é estimativa (§5, A1)
- "a varredura cresce de forma explosiva" → cresce em linha reta (§5, A2)
- "a busca por texto do banco é sempre mais rápida que o LIKE" → 139 ms sem índice × 5 ms (§5)
- "índice no arroba ajuda a buscar 'contém'" → o curinga no começo (§3, teste 3)
- "índice (a, b) serve para filtrar só por b" → lista telefônica (§3)
- "índice sempre deixa mais rápido" → status com 90% de entregues (A3)
- "chave estrangeira já vem indexada" → no PostgreSQL, não (A4; exercício 6)

**6. Casos reais**
- abrir um perfil do Instagram pelo arroba (comportamento observável) → §1, §3
- laboratório com `EXPLAIN ANALYZE` de quem trabalha com isso (10 mil produtos) → §5
- *lacuna que fica:* nenhum caso público datado de queda causada por índice faltando ou por `CREATE INDEX` que travou produção

**7. Ligações**
- vem de: aula 3.1 (cópia derivada), aula 3.2 (`UNIQUE`, chave estrangeira, forma canônica), aula 3.3 (trava: o `CREATE INDEX` comum segura escritas)
- vai para: 3.5 (N+1), 8.2 (peça busca), 8.3 (árvore do índice de novo)
- confunde-se com: árvore B × índice invertido; custo × tempo; índice único × restrição `UNIQUE` (no PostgreSQL, a restrição cria o índice)

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar a diferença entre varredura e índice, e por que a árvore B desce poucos níveis (§2, A2)
- **O2** calcular, em ordem de grandeza, níveis da árvore, tempo de varredura e escritas por índice (A2)
- **O3** decidir a ordem das colunas de um índice composto pela consulta (§3)
- **O4** diferenciar árvore B de índice invertido e saber quando o curinga derruba a árvore (§3)
- **O5** medir com o plano de execução e ler a saída no SQLite e no PostgreSQL (§5, A1)
- **O6** decidir quantos índices manter, e quando apagar um (§4, A4)
- **O7** criticar a sugestão de índice da IA: sem medir, travando a tabela (§7, A4)
- **O8** reconhecer quando um índice não vai ajudar (A3)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que uma busca por e-mail numa tabela de 800 milhões de usuários, com índice de árvore B, lê poucas páginas, e quantas linhas a mesma busca leria sem o índice.
- *Gabarito:* a árvore guarda os e-mails em ordem, em níveis; a cada nível a busca descarta quase tudo e desce, e com centenas de entradas por página bastam uns três ou quatro níveis. Sem o índice, é varredura completa: até 800 milhões de linhas comparadas.
- *Erro típico:* "o índice guarda o resultado da busca pronto". Ele guarda os valores em ordem com o endereço da linha; a busca ainda acontece, só que descendo a árvore.

**P2 · O2 · calcular · → A2**
Suponha 300 entradas por página da árvore. Quantos níveis bastam para 20 milhões de linhas?
- *Gabarito:* 1 nível: 300; 2 níveis: 90 mil; 3 níveis: 27 milhões. Como 20 milhões < 27 milhões, **3 níveis**.
- *Erro típico:* usar a conta da busca binária (log₂ de 20 milhões ≈ 25) e dizer 25 níveis. Cada nível da árvore divide por centenas, não por 2.

**P3 · O2 · calcular · → A2, §5**
Sem índice, uma busca leva 40 ms numa tabela de 200 mil linhas. A tabela vai crescer para 6 milhões. Estime o tempo de cada busca depois do crescimento. Se o app faz 10 dessas buscas por segundo, quanto trabalho por segundo isso pede ao banco?
- *Gabarito:* 6 milhões ÷ 200 mil = 30 vezes mais linhas → ~30 × 40 ms = **~1,2 s por busca**. Com 10 por segundo: ~12 s de trabalho a cada segundo, o que o banco não consegue entregar sozinho. (Ordem de grandeza: cache e paralelismo mudam o número exato.)
- *Erro típico:* "cresce de forma explosiva, vai levar horas". A varredura cresce em linha reta.

**P4 · O2 · calcular · → A2**
A tabela de pedidos tem 5 índices e recebe 1.200 pedidos novos por minuto. Quantas gravações por minuto ela faz só para inserir esses pedidos? E se dois índices que ninguém usa forem apagados?
- *Gabarito:* cada pedido grava a linha mais 5 entradas = 6 gravações → 1.200 × 6 = **7.200 por minuto**. Com 3 índices: 1.200 × 4 = **4.800 por minuto**.
- *Erro típico:* contar só os índices (1.200 × 5 = 6.000), esquecendo a gravação da própria linha.

**P5 · O3 · decidir · → §3**
A tela de uma loja mostra "pedidos **pendentes** da **loja 9**, do mais recente para o mais antigo". Que índice composto você testaria, e com as colunas em que ordem?
- *Gabarito:* (loja_id, status, criado_em): as duas colunas filtradas por igualdade primeiro, a que ordena por último. O índice acha "loja 9, pendente" e já entrega as linhas em ordem de data.
- *Erro típico:* (criado_em, loja_id, status), "porque a data é o que ordena". Com a data na frente, a busca não consegue ir direto à loja 9.

**P6 · O3 · interpretar · → §3, A3**
Existe o índice `(cliente_id, criado_em)`. Para cada consulta, diga se ele guia a busca: (a) `WHERE cliente_id = 7`; (b) `WHERE criado_em > '2026-12-14'`; (c) `WHERE cliente_id = 7 AND criado_em > '2026-12-14' ORDER BY criado_em`.
- *Gabarito:* (a) sim, a primeira coluna foi dada. (b) não: falta a primeira coluna; no máximo o banco percorre o índice inteiro (para essa consulta, o índice certo começa pela data). (c) sim, e já ordenado: é o melhor caso.
- *Erro típico:* "(b) usa, porque a data está no índice". Como na lista telefônica, saber o nome sem o sobrenome não ajuda.

**P7 · O4 · diferenciar · → §3**
Diga qual estrutura serve para cada busca, e por quê: (a) produtos cujo código começa com "BR-"; (b) produtos cujo nome contém "inox"; (c) produtos cuja descrição tem a palavra "pressão".
- *Gabarito:* (a) árvore B: o começo é conhecido e a ordem ajuda (no PostgreSQL com ordenação diferente de C, criada com `text_pattern_ops`). (b) o curinga no começo derruba a árvore; serve um índice de trechos (`pg_trgm`). (c) índice invertido (GIN), que guarda, para cada palavra, as linhas onde ela aparece.
- *Erro típico:* "a árvore B serve para as três, é só criar". Sem o começo do texto, a ordem não ajuda.

**P8 · O5 · interpretar · → A1**
No SQLite, o plano de uma busca por arroba saiu assim antes e depois de um comando:
```
antes:   `--SCAN usuarios
depois:  `--SEARCH usuarios USING INDEX idx_usuarios_arroba (arroba=?)
```
O que mudou, e que comando provavelmente foi rodado entre os dois?
- *Gabarito:* antes, varredura completa; depois, a busca usa o índice no arroba. Entre os dois, provavelmente `CREATE INDEX` (ou `CREATE UNIQUE INDEX`) `idx_usuarios_arroba ON usuarios (arroba)`.
- *Erro típico:* "SEARCH quer dizer que ele procurou na tabela inteira". `SCAN` é a varredura; `SEARCH ... USING INDEX` é o índice.

**P9 · O5 · interpretar · → A1, §5**
Leia:
```
Seq Scan on pedidos  (cost=0.00..2456.00 rows=80 width=52) (actual time=0.020..18.410 rows=75 loops=1)
  Filter: (restaurante_id = 9)
  Rows Removed by Filter: 119925
Execution Time: 18.460 ms
```
Quanto tempo a consulta levou de verdade? O que o número 2456 significa? Que sinal indica um índice faltando, e em qual coluna?
- *Gabarito:* ~18,5 ms (`Execution Time`). O 2456 é o **custo estimado** do planejador, não tempo. O sinal é `Seq Scan` com `Rows Removed by Filter: 119925`: leu ~120 mil linhas para devolver 75. Falta índice em `restaurante_id`.
- *Erro típico:* ler o custo como tempo ("2,4 segundos") ou ignorar as linhas jogadas fora.

**P10 · O5 · achar · → A1**
Você quer saber, no terminal, que índices a tabela `pedidos` tem e quanto tempo uma consulta leva. Que comandos usa no SQLite? E no PostgreSQL?
- *Gabarito:* SQLite: `.indexes pedidos` lista os índices; `.timer on` mostra `Run Time: real ...` depois de cada consulta. PostgreSQL: `\d pedidos` no `psql` mostra os índices; `EXPLAIN ANALYZE` antes da consulta mostra o tempo real (`Execution Time`).
- *Erro típico:* medir com um cronômetro na tela do app. Isso mistura rede, servidor e navegador; o tempo do banco se mede no banco.

**P11 · O6 · decidir · → A4, §4**
Em `pg_stat_user_indexes`, o índice `idx_pedidos_cupom` aparece com `idx_scan = 0` depois de quatro meses. A tabela recebe muitos pedidos por segundo. O que você confere antes de apagá-lo, e por que vale a pena apagar?
- *Gabarito:* confira se ele não é `UNIQUE` (aí protege uma regra), se nenhum relatório raro (fechamento do mês, auditoria anual) depende dele e se as estatísticas não foram zeradas há pouco. Vale apagar porque cada pedido novo paga uma gravação a mais nele e ele ocupa espaço, sem servir a nenhuma consulta.
- *Erro típico:* "deixa, índice não atrapalha ninguém". Cada índice é uma escrita a mais na tabela mais escrita da loja.

**P12 · O7 · refutar · → §7, A4**
A IA sugeriu rodar `CREATE INDEX idx_pedidos_restaurante ON pedidos (restaurante_id);` agora, em produção, numa tabela de 80 milhões de linhas, "porque é rápido". Responda e diga como fazer.
- *Gabarito:* o `CREATE INDEX` comum bloqueia as escritas na tabela até terminar, e com 80 milhões de linhas isso pode levar muito tempo: a loja para de receber pedidos. Use `CREATE INDEX CONCURRENTLY`, fora de uma transação, e no fim confira com `\d pedidos` que o índice não ficou `INVALID` (se ficou, apague e rode de novo).
- *Erro típico:* "rodar de madrugada resolve". Diminui o estrago, mas ainda trava as escritas de quem estiver comprando.

**P13 · O8 · refutar · → A3**
Um colega diz: "criei índice na coluna `status` e a consulta `WHERE status = 'entregue'` continua com `Seq Scan`. O banco está com defeito." A tabela tem 3 status, e 92% dos pedidos estão entregues. Responda.
- *Gabarito:* não é defeito: a condição devolve 92% da tabela. Ler a tabela em sequência é mais barato que pular de entrada em entrada pelo índice, e o banco escolheu a varredura de propósito, pela seletividade. O mesmo índice pode servir para `status = 'pendente'`, se os pendentes forem poucos.
- *Erro típico:* forçar o uso do índice. Para uma condição pouco seletiva, isso deixa a consulta mais lenta.

**P14 · O8 · decidir · → A3; aula 3.2 §3**
O login faz `WHERE lower(email) = lower(:digitado)` e é lento, mesmo com índice na coluna `email`. Por quê? Dê as duas saídas e diga qual prefere.
- *Gabarito:* o índice guarda o e-mail como foi gravado; a consulta procura pelo resultado de `lower()`, que não está no índice. Saídas: (1) índice de expressão, `CREATE INDEX ON clientes (lower(email));`; (2) gravar o e-mail já em minúsculas, na forma canônica, convertido na entrada (aula 3.2), e buscar por igualdade simples. A (2) resolve a causa e também evita duplicados que diferem só nas maiúsculas, com um `UNIQUE`.
- *Erro típico:* "trocar para `LIKE`". Não muda nada: a coluna continua envolvida por uma função ou o curinga continua no começo.

**P15 · O5 · refutar · → §5**
"Troquei o `LIKE '%anel%'` pela busca por texto do banco, que entende palavras. Então ficou mais rápida, nem preciso medir." Responda com o laboratório da aula.
- *Gabarito:* no laboratório, a busca por texto **sem índice** ficou mais lenta (139 ms) que o `LIKE` (~5 ms), porque o banco quebra o texto de cada linha em palavras a cada busca. Só com o índice invertido (GIN) caiu para 0,3 ms. A ferramenta certa sem o índice pode ser pior que a errada: meça.
- *Erro típico:* aceitar "a ferramenta certa é sempre mais rápida". O índice é que muda a ordem de grandeza.

**P16 · O6 · decidir · → A4**
A tela do restaurante mostra "pedidos do restaurante 9", e de vez em quando um restaurante é apagado. A coluna `pedidos.restaurante_id` tem chave estrangeira, mas nenhum índice. O PostgreSQL já cuidou disso? Você cria o índice?
- *Gabarito:* não cuidou: o PostgreSQL indexa sozinho a chave primária e o `UNIQUE`, não a chave estrangeira. Crie, porque há uma consulta real que filtra por ela (a tela do restaurante), e porque, sem índice, apagar um restaurante obriga o banco a varrer `pedidos` atrás de quem aponta para ele.
- *Erro típico:* "a chave estrangeira já é um índice". Ela é uma regra; o índice é outra estrutura.

**P17 · O7 · interpretar · → §7, A1, A4**
A IA explicou um plano assim: "`Seq Scan on pedidos (cost=0.00..1834.00 rows=52) (actual time=0.015..11.920 rows=49)` · Rows Removed by Filter: 99951 — a consulta leva 1,8 segundo e o banco já usa o melhor caminho; sugiro `CREATE INDEX idx ON pedidos (cliente_id);` na próxima migração". O que está errado na leitura e na sugestão?
- *Gabarito:* na leitura, o `cost` é estimativa do planejador, não tempo: o medido é 11,9 ms. E o `Seq Scan` com 99.951 linhas removidas pelo filtro é a assinatura de um índice faltando, não do melhor caminho. A sugestão de índice em `cliente_id` faz sentido, mas, numa tabela grande em produção, o `CREATE INDEX` comum bloqueia as escritas: use `CREATE INDEX CONCURRENTLY`, fora de transação, e confira se não ficou um índice `INVALID`. Depois, meça de novo.
- *Erro típico:* aceitar o "1,8 segundo" e o "melhor caminho" porque a explicação soa técnica. O número vem do lugar errado do plano.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3, P4 · O3: P5, P6 · O4: P7 · O5: P8, P9, P10, P15 · O6: P11, P16 · O7: P12, P17 · O8: P13, P14.
- **Toda pergunta aponta seção que existe e ensina aquilo:** a leitura de `SCAN`/`SEARCH`, `.timer`, `.indexes`, `\d` e do `EXPLAIN ANALYZE` está em A1; os níveis e a varredura linear, em A2; seletividade, `lower()` e o composto sem a primeira coluna, em A3; `pg_stat_user_indexes`, `CONCURRENTLY` e a chave estrangeira sem índice, em A4.
- **Todo item do mapa tem seção:** sim; fica a lacuna de caso real datado (ver Revisão).
- **Contagem por tipo:** explicar 1 · calcular 3 · achar 1 · diferenciar 1 · decidir 4 · refutar 3 · interpretar 4. **Total: 17.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O8; banco de 16 perguntas. O roteiro ganhou "Para aprofundar" A1 (ler o plano e medir, no SQLite e no PostgreSQL), A2 (contas: níveis, varredura linear, escritas por índice), A3 (quando o índice não ajuda) e A4 (chave estrangeira sem índice, índice sem uso, cuidados do `CONCURRENTLY`). Exercício: o passo 2 pedia para "medir o tempo" sem dizer como no SQLite; agora ensina `.timer on` (A1); o passo 6 aponta para A4. Teste da aula mantido, com ponteiros. Narração sem mudança (1.032 palavras).
- **Erros de precisão corrigidos (fora da narração):** (1) a narração (§2) diz "a ordenação do português, que é a padrão"; a ordenação padrão de um banco PostgreSQL é a escolhida na criação do servidor, e a regra do `text_pattern_ops` vale para qualquer ordenação diferente de C. A3 e a resposta 3 do teste agora dizem isso. A narração ficou: o dono decide se troca por "com uma ordenação como a do português" (mesmo tamanho). (2) "Não serve para achar todo mundo chamado Ana" continua certo na prática, mas o PostgreSQL 18 passou a "pular" pela primeira coluna quando ela tem poucos valores distintos; A3 registra a nuance.
- **Lacunas que ficaram:** nenhum caso público datado de incidente por índice faltando ou por criação de índice que travou produção; os exemplos seguem de laboratório.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 2 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§7) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A1 e A4); A1 usava o EXPLAIN do "Da prática" como algo que vinha "logo a seguir": agora o §5 vem antes e a ponte diz "você viu"; os ponteiros §7 continuam valendo; nova P17 (interpretar a saída da IA, → §7, A1, A4).
