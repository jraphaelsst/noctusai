# Aula 8.1 — Relacional vs documento

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~8,8 min de narração (≈ 1544 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno sabe quando um documento inteiro faz mais sentido que várias tabelas (dado em árvore, lido inteiro, com esquema que varia) e quando o relacional vence (dado que se liga a outros), e usa o JSONB como meio-termo, sabendo o que nunca vai para dentro dele (o que se filtra, liga, soma ou garante, como preço e data) e conferindo com EXPLAIN se o índice serve à consulta. |
| Pré-requisito | Aula 3.2 (banco relacional e SQL) · Aula 3.4 (índices) |
| Fontes (internas, não narradas) | DDIA cap. 2 (o currículo do LinkedIn como documento; localidade; um-para-muitos × muitos-para-um; esquema na escrita × esquema na leitura) · documentação do PostgreSQL (tipos JSON e JSONB, índice GIN sobre JSONB) · E1, vídeo `E1:V31` [15:01–16:30] (atributos variados de catálogo levando a banco de documento) · E1, vídeo `E1:V03` [10:00–11:01] (muitos tipos de operação com dados diferentes, uma tabela por tipo seria um pesadelo) · documentação do PostgreSQL (operadores e classes de operador GIN para JSONB: `jsonb_ops` atende `@>`, não `->>` com igualdade; TOAST e reescrita do valor inteiro) · RFC 8259 §6 (números JSON e precisão de ponto flutuante) · caixa de ferramentas (privada) item 26 (dinheiro nunca é float) · **Checagem de fatos 2026-12-15:** TOAST age quando a linha passa de `TOAST_TUPLE_THRESHOLD` ("normally 2 kB"), comprimindo e/ou movendo valores para fora da linha: https://www.postgresql.org/docs/current/storage-toast.html (lido 2026-12-15) |
| Aplicação de referência | perfil do LinkedIn (o currículo como documento) · catálogo de loja com atributos variados (notebook × camiseta), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (15 perguntas, com gabarito) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A3 (JSONB na prática com `@>`, índice de expressão e leitura do EXPLAIN; cópia de propósito × cópia por engano; regra no JSONB); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: um perfil, duas formas de guardar (≈ 30 s)

**TELA:** um cartão genérico de perfil profissional: "Ana Souza · Engenheira de dados". Embaixo, três listas: "Cargos" (3 itens), "Formação" (2 itens), "Contatos" (2 itens). Valores de exemplo. O cartão se divide em dois caminhos: à esquerda, cinco tabelas pequenas ligadas por setas ("pessoas", "cargos", "formação", "contatos", "empresas"); à direita, uma ficha única, com as listas aninhadas dentro dela.

**NARRAÇÃO:**
Pense num perfil de rede profissional, como o do LinkedIn. Nome, cargos, formação, contatos.
Num banco relacional, isso vira várias tabelas: uma para a pessoa, uma para os cargos, uma para a formação, cada linha apontando para a pessoa dona dela.
Num banco de **documento**, o perfil inteiro vira uma ficha só, com as listas dentro.
As duas formas funcionam. A pergunta desta aula é: **quando cada uma faz mais sentido?**

### 2. O conceito: árvore lida inteira × dado que se liga (≈ 1 min 20 s)

**TELA:** a ficha única da direita se abre como uma árvore: o perfil no topo, os cargos, a formação e os contatos como galhos. Um ponto de dado busca a ficha inteira numa só ida à peça **Banco de dados**: rótulo "1 leitura". À esquerda, o mesmo pedido acende as cinco tabelas, uma depois da outra, com o rótulo "junção (*join*)".

**NARRAÇÃO:**
Um documento é uma **árvore**: um item principal e, pendurados nele, os itens que pertencem só a ele. Um perfil tem vários cargos, e cada cargo pertence a um perfil. Isso se chama relação **um-para-muitos**.
Quando a tela sempre mostra o perfil inteiro, o documento tem uma vantagem chamada **localidade**: tudo está guardado junto, e o banco busca de uma vez. No relacional, o banco junta as tabelas na hora da consulta. Essa junção se chama **join**.
Agora repare na empresa onde a Ana trabalhou. Milhares de perfis apontam para a mesma empresa. Isso é uma relação **muitos-para-um**. Se você copiar o nome da empresa dentro de cada documento, e a empresa mudar de nome, vai ter milhares de cópias para corrigir.
O relacional guarda a empresa uma vez só e aponta para ela. É para isso que ele existe: **dado que se liga a outros dados**.

### 3. Esquema: quem garante a forma do dado (≈ 50 s)

**TELA:** duas portas. Na porta "esquema na escrita", uma tabela recusa uma linha com um campo faltando: ✗ na cor de alerta, com o rótulo "recusado na entrada". Na porta "esquema na leitura", o documento entra de qualquer forma, e o ✗ aparece depois, no código que lê: "campo 'cargo' não encontrado".

**NARRAÇÃO:**
Outra diferença é quem garante a forma do dado.
No relacional, o banco confere a forma na hora de gravar. Isso é **esquema na escrita**: um dado fora do formato nem entra.
No documento, o banco aceita fichas de formatos diferentes, e quem lê precisa lidar com isso. Isso é **esquema na leitura**. Repare: o esquema continua existindo. Só mudou de lugar, do banco para o seu código.
Essa liberdade ajuda quando os itens realmente têm formas diferentes. E atrapalha quando cada parte do código imagina uma forma diferente para o mesmo dado.

### 4. O meio-termo: JSONB num catálogo de loja (≈ 1 min 25 s)

**TELA:** uma tabela "produtos" com as colunas "preço", "estoque" e "categoria", iguais para todas as linhas. Uma quarta coluna, "atributos", mostra conteúdos diferentes: no notebook, `{memória, tela, processador}`; na camiseta, `{cor, tecido, tamanho}`. Valores de exemplo. Um índice aparece embaixo da coluna "atributos", com o rótulo "índice GIN". Depois, uma régua com duas metades: "coluna de verdade: o que você filtra, liga, soma ou exige (preço, estoque, categoria, data)" e "JSONB: o detalhe que varia e só se mostra (memória, tecido)". Por fim, uma ficha JSONB grande com um campo pequeno "estoque" piscando; a cada mudança, a ficha inteira é copiada de novo, com o rótulo "reescreve tudo".

**NARRAÇÃO:**
Um caso clássico: o catálogo de uma loja. Um notebook tem memória, tela e processador. Uma camiseta tem cor, tecido e tamanho.
Criar uma coluna para cada atributo possível deixa a tabela cheia de campos vazios. Criar uma tabela por categoria vira um pesadelo de manutenção.
Muita gente conclui: então é caso de banco de documento. Existe um meio-termo, e ele resolve a maior parte dos casos.
Os bancos relacionais atuais guardam documentos dentro de uma coluna. No PostgreSQL, o tipo se chama **JSONB**. O que todo produto tem, como preço e estoque, fica em colunas normais, com o banco conferindo. O que varia por categoria fica no JSONB. E dá para criar índice dentro do JSONB, para buscar, por exemplo, todos os notebooks com dezesseis gigas de memória.
Você ganha a flexibilidade do documento sem perder as junções, as transações e as regras do relacional.
Mas há uma linha que não se cruza. Tudo o que você filtra com frequência, liga a outra tabela, soma ou precisa garantir, como preço, estoque e data, fica em coluna de verdade, com tipo e regra. Dentro do JSONB, o banco não impede um preço negativo nem um preço escrito como texto. E um campo que muda muito, como o estoque, não mora dentro do documento: mudar um número pequeno faz o banco gravar o documento inteiro de novo.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma balança. No prato "documento": "leitura inteira rápida", "esquema flexível", "junção fraca", "cópias para corrigir". No prato "relacional": "junções", "regras no banco", "migração para mudar a forma".

**NARRAÇÃO:**
A troca: o documento lê a árvore inteira de uma vez e aceita formas variadas, mas sofre quando o dado começa a se ligar, porque a junção vai parar no seu código, ou vira cópia.
O relacional liga bem e protege a forma do dado, mas mudar essa forma pede migração.

### 6. Da prática (≈ 55 s)

**TELA:** o cartão "frequência de acesso" com um ✗ na cor de alerta. Ao lado, dois cartões com ✓: "esquema que varia de verdade" e "leitura no formato da árvore". Embaixo, uma tabela "operações" com a coluna "tipo" (depósito, saque, Pix) e a coluna "dados" em JSONB.

**NARRAÇÃO:**
Quem trabalha com isso costuma indicar banco de documento para o catálogo com atributos variados, e o motivo é bom. Mas às vezes vem junto outro motivo, "o dado é acessado com muita frequência", e esse não serve. Frequência se resolve com índice e cache, em qualquer modelo. Os motivos de verdade são dois: o esquema varia de verdade, e a leitura acontece no formato da árvore.
Outro caso da prática: uma conta com depósitos, saques e Pix, cada operação com dados diferentes. Uma tabela por tipo vira um emaranhado. Uma tabela só, com uma coluna de tipo e os detalhes no JSONB, resolve sem trocar de banco. Com um cuidado: o valor, a data e a conta ficam em colunas normais, com o valor num tipo decimal exato. Dinheiro nunca vai solto no JSON, onde muita biblioteca lê o número como ponto flutuante e arredonda centavos.

### 7. Aprofundando (≈ 3 min)

**TELA:** o título "Aprofundando", com três etiquetas: "A1 o JSONB na prática", "A2 cópia de propósito × por engano", "A3 esquema na leitura ≠ sem regra".

**NARRAÇÃO:**
Até aqui, o básico. Agora, o catálogo da loja em SQL de verdade, a pergunta que decide quando copiar um dado, e onde a regra mora quando o esquema é flexível.

#### A1 — O JSONB na prática: criar, consultar, indexar e conferir

**TELA:** a tabela do catálogo:
```sql
CREATE TABLE produtos (
  id         bigint PRIMARY KEY,
  categoria  text    NOT NULL,
  preco      numeric(12,2) NOT NULL CHECK (preco >= 0),
  estoque    integer NOT NULL,
  atributos  jsonb   NOT NULL DEFAULT '{}'
);
CREATE INDEX produtos_atributos_gin ON produtos USING GIN (atributos);
```
As linhas de `preco` e `estoque` acendem com o rótulo "coluna com tipo e regra"; `atributos` acende com "só o que varia". Depois, as duas perguntas:
```sql
-- forma 1: "o documento contém isto?" (@>). O GIN serve.
SELECT id FROM produtos WHERE atributos @> '{"memoria_gb": 16}';

-- forma 2: extrai como texto (->>) e compara. O GIN NÃO serve.
SELECT id FROM produtos WHERE atributos->>'memoria_gb' = '16';
```
Uma legenda: "`->` extrai como JSONB · `->>` extrai como texto". Para a forma 2, o índice certo aparece: `CREATE INDEX produtos_memoria ON produtos ((atributos->>'memoria_gb'));`, com o carimbo "o índice segue a forma da pergunta". Em seguida, duas saídas de `EXPLAIN` lado a lado: "`Seq Scan on produtos` → leu tudo" e "`Bitmap Index Scan on produtos_atributos_gin` → usou o índice", e a nota "tabela pequena: o banco pode preferir ler tudo — teste com volume real". Por fim, um documento JSONB grande guardado numa caixa "comprimido, fora da linha (TOAST, > ~2 kB)": mudar um campo regrava a caixa inteira; o estoque, numa coluna ao lado, muda sozinho.

**NARRAÇÃO:**
Vamos montar o catálogo da loja em SQL do PostgreSQL.
Na tabela da tela, repare: preço e estoque são colunas com tipo e regra. "Numeric" é decimal exato, e o "check" recusa preço negativo. Só o que varia de produto para produto vai na coluna de atributos, em JSONB. E a última linha cria um índice do tipo GIN sobre esses atributos.
Agora, duas formas de perguntar "notebooks com dezesseis gigas de memória".
A primeira usa o operador "contém": o documento contém memória igual a dezesseis? O índice GIN serve para essa.
A segunda extrai o campo como texto, com a setinha dupla, e compara. O mesmo índice GIN **não** serve. Um detalhe de leitura: a setinha simples extrai o campo como JSONB; a setinha dupla extrai como texto.
Para a segunda forma ficar rápida, o índice certo é outro: um **índice de expressão**, feito exatamente sobre o campo extraído como texto. A regra: o índice tem de ser feito para a forma exata da pergunta.
Para conferir, ponha a palavra EXPLAIN antes da consulta e procure o nome do índice na saída. "Seq Scan" quer dizer que o banco leu a tabela inteira: o índice não foi usado. "Index Scan" ou "Bitmap Index Scan", com o nome do índice, quer dizer que foi.
Um cuidado ao testar: numa tabela com poucas linhas, o banco pode preferir ler tudo, mesmo com um índice que serviria, porque ler tudo sai mais barato. Teste com volume parecido com o real.
E aquele "reescreve tudo" que você ouviu antes: no PostgreSQL, quando a linha passa de uns dois quilobytes, os valores grandes, como um JSONB, são comprimidos e, se ainda não couberem, guardados fora da linha, num mecanismo chamado **TOAST**. Mudar qualquer pedaço dele grava o valor inteiro de novo. Com o estoque numa coluna própria, mudar o estoque não toca no documento.

#### A2 — Cópia de propósito × cópia por engano

**TELA:** duas cenas. "Cópia por engano": o nome de uma empresa copiado em milhares de perfis; a empresa muda de nome e as cópias ficam na cor de alerta. "Cópia de propósito": um pedido de ontem com o preço "R$ 3.000 (foto do momento)"; o catálogo muda para R$ 3.400 e o pedido continua mostrando R$ 3.000. No meio, a pergunta: "se o original mudar, a cópia deve mudar junto?". Duas saídas: "sim → aponte para o original (chave estrangeira)" e "não → a cópia é o dado certo, cabe no documento". Rótulo geral: "desnormalizar".

**NARRAÇÃO:**
Guardar o mesmo dado em mais de um lugar se chama **desnormalizar**.
Você já viu a cópia por engano: o nome da empresa copiado em milhares de perfis, que fica errado quando a empresa muda de nome.
Mas há cópia certa. O preço de um produto dentro do pedido é uma **foto daquele momento**. Se o preço do catálogo mudar amanhã, o pedido de ontem tem de continuar mostrando o preço que o cliente pagou.
A pergunta que decide é: se o original mudar, a cópia deve mudar junto?
Se sim, aponte para o original. É o jeito relacional, com chave estrangeira. Se não, a cópia é o dado certo, e cabe dentro do documento.

#### A3 — Esquema na leitura não quer dizer "sem regra"

**TELA:** a tabela de produtos ganha uma regra: `CHECK (jsonb_typeof(atributos->'memoria_gb') = 'number')`. Um produto com `"memoria_gb": "16"` (texto) bate na regra e volta recusado. Ao lado, uma coleção de um banco de documento com um selo "validação de esquema opcional (ex.: MongoDB)". Embaixo, três casas onde a regra pode morar: "no banco", "na coleção", "só no código"; a terceira tem várias setas de código gravando, e uma delas esquece a regra.

**NARRAÇÃO:**
Por fim: escolher JSONB, ou um banco de documento, não quer dizer abrir mão de regra.
No PostgreSQL, um "check" pode olhar dentro do JSONB. O da tela confere que a memória é um número, e recusa memória escrita como texto.
Bancos de documento, como o MongoDB, também têm validação de esquema opcional na coleção.
Então a escolha não é "regra ou liberdade". É **onde** a regra mora, e em quem você confia para cumpri-la. Regra só no código funciona enquanto todo código que grava lembrar dela.

### 8. Com a IA (≈ 1 min 20 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve). O pedido: "Tenho perfis de usuário com empresa, cargos e formação, e um catálogo de loja com atributos que mudam por categoria. Para cada um, relacional ou documento? Justifique." A resposta: "Perfis: documento, porque são acessados com muita frequência." · "Catálogo: relacional com JSONB para os atributos, porque o esquema varia de verdade e o preço e o estoque precisam de regra." Ao lado, um cartão "confira": "catálogo: esquema que varia + colunas com regra ✓"; "perfis: 'acessados com frequência' não é motivo (índice e cache resolvem) ✗ — a empresa se liga a muitos perfis?". Carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo é o Claude Code, mas vale para qualquer assistente.
O básico: descreva os seus dados e peça a escolha entre relacional e documento, com o motivo.
Leia o motivo, não só a escolha. No catálogo, a resposta está certa: o esquema varia de verdade, e o preço e o estoque ficam em colunas com regra. Nos perfis, ela escolheu documento porque o dado é acessado com frequência. Esse motivo não serve: frequência se resolve com índice e cache, em qualquer modelo. Pergunte o que decide: a leitura acontece no formato da árvore, ou a empresa se liga a muitos perfis?

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Crie a tabela de produtos com atributos variáveis e a busca por memória de 16 GB." A resposta mostra a tabela, com `preco` **dentro** do JSONB e um ✗ na cor de alerta: "dinheiro solto no JSON". Embaixo, a consulta `WHERE atributos->>'memoria_gb' = '16'` e um "índice GIN" em `atributos`; um balão sai do índice: "não fui usado". O terminal roda `EXPLAIN` antes da consulta e mostra `Seq Scan on produtos`. Ao lado, as duas saídas da A1: "trocar a consulta por `atributos @> '{"memoria_gb": 16}'`" ou "criar o índice de expressão sobre `(atributos->>'memoria_gb')`", e o `EXPLAIN` de novo, agora com `Bitmap Index Scan on produtos_atributos_gin`. Nota no canto: "teste com volume real".

**NARRAÇÃO:**
Agora, aprofundando. Peça à IA a tabela e a busca da parte um, e confira duas coisas.
Se ela pôs dentro do JSONB algo que deveria ser coluna, como o preço. Dinheiro vai numa coluna de decimal exato, com regra.
E se o índice criado serve para a consulta escrita. O índice GIN comum atende a pergunta "este documento contém isto?", mas não uma comparação de um campo extraído como texto. Não aceite a palavra dela: peça ao banco o plano, com o EXPLAIN, e procure o nome do índice. Aqui deu "Seq Scan": o índice não foi usado. Troque a consulta pelo "contém", ou crie o índice de expressão, e rode o EXPLAIN de novo, numa tabela com volume parecido com o real.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: árvore lida inteira pede documento; dado que se liga pede relacional. E, no meio, o JSONB resolve muita coisa.
Na próxima aula: os outros tipos de banco, e a escada da busca.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Num perfil profissional, "cargos" e "empresa" são relações de tipos diferentes. Qual é um-para-muitos e qual é muitos-para-um? Qual das duas complica a vida do documento? *(→ §2)*
2. Na tabela de operações da conta, o time guardou tudo no JSONB, inclusive o valor e a data: `{"tipo": "pix", "valor": 10.1, "data": "..."}`. Cite dois problemas desse desenho e o que vai para coluna própria. E por que "não tem esquema" não descreve bem esse JSONB? *(→ §3, §4, §6)*
3. Um colega quer trocar o banco relacional por um de documento "porque o catálogo é muito acessado". O que você responde? *(→ §6)*

<details><summary>Respostas</summary>

1. Os cargos de um perfil são um-para-muitos (pertencem só àquele perfil). A empresa é muitos-para-um (milhares de perfis apontam para ela). A muitos-para-um complica o documento: ou a junção vai para o código, ou o nome vira cópia em milhares de lugares (§2).
2. (a) O banco não confere tipo nem regra dentro do JSONB: um valor negativo ou em texto entra sem aviso. (b) O valor no JSON pode ser lido como ponto flutuante e perder centavos; e somar ou filtrar por data e valor fica mais lento e sem índice simples. Valor (decimal exato), data e conta vão para colunas próprias; só o detalhe que varia por tipo fica no JSONB. O esquema continua existindo, só que na leitura: quem garante a forma passa a ser o código que lê, não o banco (§3, §4, §6; para pôr regra no JSONB, A3).
3. Frequência de acesso se resolve com índice e cache. Os motivos para documento são esquema que varia de verdade e leitura no formato da árvore. E, se for só o catálogo variado, o JSONB resolve dentro do relacional (§6, §4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha uma tela do app que você usa no curso (ou do projeto que você está construindo). Liste os dados que ela mostra.
2. Para cada dado, marque: pertence só a esse item (um-para-muitos) ou é compartilhado com outros (muitos-para-um)?
3. Proponha um modelo: o que vira coluna, o que vira tabela própria e o que vira JSONB. Justifique cada escolha em uma linha.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para escrever o `CREATE TABLE` do seu modelo e uma consulta que filtre por um atributo dentro do JSONB. Antes de aceitar, explique para você mesmo por que cada coluna está onde está, e confira se a IA criou o índice que a consulta usa: rode `EXPLAIN` e leia a saída como na parte A1 do "Aprofundando".

## Frase-resumo

> **Árvore lida inteira pede documento; dado que se liga pede relacional. No meio, o JSONB resolve muita coisa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Banco de documento | guarda cada item como uma ficha completa (em geral JSON), com as listas dentro |
| Um-para-muitos | um item tem vários filhos que pertencem só a ele (um perfil, vários cargos) |
| Muitos-para-um | muitos itens apontam para o mesmo outro item (milhares de perfis, uma empresa) |
| Junção (*join*) | juntar linhas de tabelas diferentes na hora da consulta |
| Localidade | guardar junto o que é lido junto, para buscar numa só ida ao disco |
| Esquema na escrita | o banco confere a forma do dado na hora de gravar |
| Esquema na leitura | o banco aceita qualquer forma; o código que lê lida com ela |
| JSONB | tipo de coluna do PostgreSQL que guarda um documento JSON de forma indexável |
| Índice GIN | tipo de índice que acha valores dentro de um documento ou de uma lista |
| EXPLAIN | comando que mostra o plano de uma consulta, inclusive se ela usa um índice ou varre a tabela |
| `@>` | operador "contém" do JSONB: o documento da esquerda contém o da direita? É o que o índice GIN comum atende |
| `->` e `->>` | extraem um campo do JSONB; `->` devolve JSONB, `->>` devolve texto |
| Índice de expressão | índice sobre o resultado de uma expressão, como `(atributos->>'memoria_gb')`, em vez de sobre a coluna inteira |
| Desnormalizar | guardar uma cópia de um dado em mais de um lugar, de propósito, para ler mais rápido ou para fotografar um momento |
| TOAST | mecanismo do PostgreSQL que guarda valores grandes comprimidos, fora da linha; mudar o valor grava uma cópia nova inteira |
