# Aula 8.1 — Relacional vs documento

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 8 · Modelos de dados e armazenamento |
| Duração-alvo | ~3,7 min de narração (≈ 649 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe quando um documento inteiro faz mais sentido que várias tabelas (dado em árvore, lido inteiro, com esquema que varia) e quando o relacional vence (dado que se liga a outros), e usa o JSONB como meio-termo. |
| Pré-requisito | Aula 3.2 (banco relacional e SQL) · Aula 3.4 (índices) |
| Fontes (internas, não narradas) | DDIA cap. 2 (o currículo do LinkedIn como documento; localidade; um-para-muitos × muitos-para-um; esquema na escrita × esquema na leitura) · documentação do PostgreSQL (tipos JSON e JSONB, índice GIN sobre JSONB) · Renato Augusto, YouTube `FfigYiI2fKc` [15:01–16:30] (atributos variados de catálogo levando a banco de documento) · Renato Augusto, YouTube `jzMghF8n26E` [10:00–11:01] (muitos tipos de operação com dados diferentes, uma tabela por tipo seria um pesadelo) |
| Aplicação de referência | perfil do LinkedIn (o currículo como documento) · catálogo de loja com atributos variados (notebook × camiseta), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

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

### 4. O meio-termo: JSONB num catálogo de loja (≈ 1 min)

**TELA:** uma tabela "produtos" com as colunas "preço", "estoque" e "categoria", iguais para todas as linhas. Uma quarta coluna, "atributos", mostra conteúdos diferentes: no notebook, `{memória, tela, processador}`; na camiseta, `{cor, tecido, tamanho}`. Valores de exemplo. Um índice aparece embaixo da coluna "atributos", com o rótulo "índice GIN".

**NARRAÇÃO:**
Um caso clássico: o catálogo de uma loja. Um notebook tem memória, tela e processador. Uma camiseta tem cor, tecido e tamanho.
Criar uma coluna para cada atributo possível deixa a tabela cheia de campos vazios. Criar uma tabela por categoria vira um pesadelo de manutenção.
Muita gente conclui: então é caso de banco de documento. Existe um meio-termo, e ele resolve a maior parte dos casos.
Os bancos relacionais atuais guardam documentos dentro de uma coluna. No PostgreSQL, o tipo se chama **JSONB**. O que todo produto tem, como preço e estoque, fica em colunas normais, com o banco conferindo. O que varia por categoria fica no JSONB. E dá para criar índice dentro do JSONB, para buscar, por exemplo, todos os notebooks com dezesseis gigas de memória.
Você ganha a flexibilidade do documento sem perder as junções, as transações e as regras do relacional.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma balança. No prato "documento": "leitura inteira rápida", "esquema flexível", "junção fraca", "cópias para corrigir". No prato "relacional": "junções", "regras no banco", "migração para mudar a forma".

**NARRAÇÃO:**
A troca: o documento lê a árvore inteira de uma vez e aceita formas variadas, mas sofre quando o dado começa a se ligar, porque a junção vai parar no seu código, ou vira cópia.
O relacional liga bem e protege a forma do dado, mas mudar essa forma pede migração.

### 6. Da prática (≈ 45 s)

**TELA:** o cartão "frequência de acesso" com um ✗ na cor de alerta. Ao lado, dois cartões com ✓: "esquema que varia de verdade" e "leitura no formato da árvore". Embaixo, uma tabela "operações" com a coluna "tipo" (depósito, saque, Pix) e a coluna "dados" em JSONB.

**NARRAÇÃO:**
Quem trabalha com isso costuma indicar banco de documento para o catálogo com atributos variados, e o motivo é bom. Mas às vezes vem junto outro motivo, "o dado é acessado com muita frequência", e esse não serve. Frequência se resolve com índice e cache, em qualquer modelo. Os motivos de verdade são dois: o esquema varia de verdade, e a leitura acontece no formato da árvore.
Outro caso da prática: uma conta com depósitos, saques e Pix, cada operação com dados diferentes. Uma tabela por tipo vira um emaranhado. Uma tabela só, com uma coluna de tipo e os detalhes no JSONB, resolve sem trocar de banco.

### 7. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: árvore lida inteira pede documento; dado que se liga pede relacional. E, no meio, o JSONB resolve muita coisa.
Na próxima aula: os outros tipos de banco, e a escada da busca.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Num perfil profissional, "cargos" e "empresa" são relações de tipos diferentes. Qual é um-para-muitos e qual é muitos-para-um? Qual das duas complica a vida do documento?
2. "Banco de documento não tem esquema." Por que essa frase está errada?
3. Um colega quer trocar o banco relacional por um de documento "porque o catálogo é muito acessado". O que você responde?

<details><summary>Respostas</summary>

1. Os cargos de um perfil são um-para-muitos (pertencem só àquele perfil). A empresa é muitos-para-um (milhares de perfis apontam para ela). A muitos-para-um complica o documento: ou a junção vai para o código, ou o nome vira cópia em milhares de lugares.
2. O esquema continua existindo, só que na leitura: quem garante a forma do dado é o código que lê, não o banco.
3. Frequência de acesso se resolve com índice e cache. Os motivos para documento são esquema que varia de verdade e leitura no formato da árvore. E, se for só o catálogo variado, o JSONB resolve dentro do relacional.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha uma tela do app que você usa no curso (ou do projeto que você está construindo). Liste os dados que ela mostra.
2. Para cada dado, marque: pertence só a esse item (um-para-muitos) ou é compartilhado com outros (muitos-para-um)?
3. Proponha um modelo: o que vira coluna, o que vira tabela própria e o que vira JSONB. Justifique cada escolha em uma linha.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para escrever o `CREATE TABLE` do seu modelo e uma consulta que filtre por um atributo dentro do JSONB. Antes de aceitar, explique para você mesmo por que cada coluna está onde está, e confira se a IA criou o índice que a consulta usa.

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
