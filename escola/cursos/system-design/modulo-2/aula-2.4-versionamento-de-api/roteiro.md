# Aula 2.4 — Versionamento de API

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · APIs: o contrato do sistema |
| Duração-alvo | ~5,3 min de narração (≈ 919 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno muda uma API sem quebrar quem já usa: separa mudança compatível de incompatível, aplica **aditiva primeiro** (acrescentar em vez de mudar), publica uma versão nova ao lado da antiga só quando a quebra é inevitável e desliga a antiga só depois de medir quem ainda usa. |
| Pré-requisito | Aulas 2.1 a 2.3 |
| Fontes (internas, não narradas) | S3 L03 (coluna 13: versionamento v1→v2) · S3 insight I1-43 · DDIA cap. 4 (compatibilidade para trás e para frente; em serviços, servidor atualizado antes dos clientes) · documentação pública do Stripe sobre versões por data (conta fixada na versão da primeira chamada; cabeçalho para escolher a versão por pedido) e o artigo de engenharia do Stripe "APIs as infrastructure: future-proofing Stripe with versioning" (2017: código na versão mais nova + módulos de transformação para versões antigas) · RFC 8594 (cabeçalho *Sunset*) · ponte opcional do "Da prática": E1, vídeo `E1:V16` [05:30–06:30] (retrocompatibilidade do Go), na versão precisa: é a promessa de compatibilidade do Go 1 (go.dev/doc/go1compat), válida para a linha 1.x, com exceções declaradas (segurança, comportamento não especificado, defeitos); não existe Go 2.0 · RFC 8594 (cabeçalho `Sunset`) e RFC 9745 (cabeçalho `Deprecation`) · documentação de versionamento do Stripe (valores novos de enum tratados como compatíveis: o cliente deve aceitar o desconhecido) · padrão "expandir e contrair" (*parallel change*, M. Fowler) · leitor tolerante (*tolerant reader*) |
| Aplicação de referência | API do Stripe (versão por data), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço. Banco completo (15 perguntas, com mapa do assunto, objetivos e gabarito) em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "aditiva primeiro" vira regra explícita (objetivo da GRADE); "Da prática" mantido, com a ponte da promessa de compatibilidade do Go 1 na versão precisa · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): valor novo numa lista fechada (enum) como mudança que engana; ciclo expandir e contrair com nome; cabeçalhos de descontinuação (`Deprecation`, `Sunset`); bloco novo "Com a IA" (comparar contratos; renomear em refatoração, unidade trocada, enum novo); teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" com A1 (classificar a mudança pela direção: pedido × resposta; cliente tolerante), A2 (expandir e contrair passo a passo, com o que o servidor consegue medir) e A3 (medir quem usa, `Deprecation`/`Sunset` com formato, desligar com erro explicado; `Stripe-Version`); precisão: o servidor não vê quais campos da resposta o cliente lê, mede quem chama (narração "ninguém mais lê o antigo" → "nenhuma versão de cliente ainda em uso lê o antigo"; TELA ajustada); teste com ponteiros; narração 914 → 919 palavras |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** na resposta da peça **API**, o campo "nome" é renomeado para "nome_completo". Um botão "publicar" é apertado. Em seguida, três celulares com o app em versões diferentes ("versão de março", "versão de junho", "versão de hoje", valores de exemplo): nos dois mais antigos, o nome do usuário some da tela.

**NARRAÇÃO:**
Você decide melhorar a sua API. O campo "nome" passa a se chamar "nome completo". Fica mais claro. Você publica.
Minutos depois, milhares de pessoas abrem o app e o nome delas sumiu da tela.
O que aconteceu? O app no celular não atualiza junto com o servidor. Tem gente usando a versão de três meses atrás, e ela ainda procura o campo "nome".

### 2. Mudança compatível e mudança incompatível (≈ 1 min 45 s)

**TELA:** duas colunas. Verde, "compatível": "endpoint novo", "campo novo na resposta", "campo opcional novo no pedido". Vermelha, "incompatível": "remover ou renomear campo", "mudar o tipo (número → texto)", "campo novo obrigatório no pedido", "mudar o significado (reais → centavos)". Um selo "aditiva primeiro" cola na coluna verde: o campo "nome_completo" entra ao lado de "nome", sem tirar o antigo; mais tarde, um contador "versões do app em uso que leem 'nome': 0" aparece e só então "nome" sai, com o rótulo "expandir → contrair". Em seguida, um cartão "status: aprovado | recusado" ganha um terceiro valor, "em análise"; um celular antigo mostra um ponto de interrogação, e um celular com o caminho "valor desconhecido → mostrar 'em processamento'" segue normal. Depois, duas setas: "servidor novo entende cliente antigo" (para trás) e "cliente antigo entende resposta nova" (para frente).

**NARRAÇÃO:**
O nome técnico do que aconteceu é **mudança incompatível**, em inglês *breaking change*: uma mudança que quebra quem já usa a API.
Remover ou renomear um campo é incompatível. Mudar o tipo, de número para texto, também. Exigir um campo novo no pedido, também. E a mais traiçoeira: mudar o significado sem mudar o nome, como um valor que era em reais e passa a ser em centavos.
Outras mudanças são **compatíveis**: criar um endpoint novo, acrescentar um campo na resposta, aceitar um campo opcional novo no pedido. Com uma condição: o cliente precisa ignorar campos que não conhece. Isso também entra no contrato.
E um caso que engana: acrescentar um valor novo numa lista fechada. O status de um pagamento era "aprovado" ou "recusado", e agora aparece "em análise". Nenhum campo mudou, mas o app antigo, que só conhecia dois valores, pode travar ou mostrar errado. Só é compatível se o cliente tiver um caminho para o valor que não conhece, e isso precisa estar escrito no contrato desde o começo.
Daí a primeira regra: **aditiva primeiro**. Acrescente em vez de mudar. Quer "nome completo"? Acrescente o campo novo e mantenha o "nome" antigo funcionando. Quando os registros mostrarem que nenhuma versão de cliente ainda em uso lê o antigo, aí sim ele sai. Esse ciclo tem nome: **expandir e contrair**.
Um jeito preciso de pensar: o servidor muda primeiro e os clientes mudam depois, cada um no seu tempo. Então você precisa de compatibilidade nos dois sentidos. **Para trás**: o servidor novo entende os pedidos dos clientes antigos. **Para frente**: o cliente antigo continua lendo as respostas novas.

### 3. Versões lado a lado (≈ 1 min)

**TELA:** a peça API se divide em duas portas lado a lado, "v1" e "v2". Os celulares antigos continuam entrando pela v1; os novos, pela v2. Em cima, duas formas de marcar a versão: no endereço (`/v1/usuarios`) e num cabeçalho do pedido. Depois, uma linha do tempo: "anunciar" → "medir quem usa" → "avisar" → "data de desligamento" → "desligar". No passo "avisar", uma resposta da v1 mostra dois cabeçalhos acesos: `Deprecation` e `Sunset: <data>` (valores de exemplo).

**NARRAÇÃO:**
Às vezes a mudança incompatível é inevitável. Aí você publica uma **versão nova ao lado da antiga**. A versão um continua funcionando para quem já usa. A versão dois atende quem quer o formato novo.
A versão pode ir no endereço, como "v um" antes do recurso, que é o jeito mais comum e mais visível. Ou num cabeçalho do pedido, que deixa o endereço limpo, mas aparece menos.
E a versão antiga não vive para sempre. O caminho é: anunciar, medir nos registros quem ainda chama a versão um, avisar essas pessoas, marcar uma data e só então desligar. O aviso pode ir na própria resposta: existem cabeçalhos padrão para dizer "esta versão está descontinuada" e "será desligada nesta data".
Desligar sem medir é quebrar alguém que você nem sabia que existia.

### 4. Exemplo real: as versões por data do Stripe (≈ 1 min)

**TELA:** um calendário. Uma conta nova faz a primeira chamada num dia marcado e recebe um carimbo com essa data (valores de exemplo). A API continua ganhando versões novas no calendário, mas a conta segue no carimbo dela. Depois, dentro da API: o código na versão mais nova, e uma escada de pequenas transformações que convertem a resposta de volta, degrau por degrau, até a data da conta.

**NARRAÇÃO:**
O Stripe resolve isso de um jeito conhecido. As versões da API têm nome de data.
Quando uma conta faz a primeira chamada, ela fica presa à versão daquele dia. A API continua evoluindo, mas a sua integração segue vendo o comportamento antigo até você decidir atualizar. Antes de atualizar, dá para testar a versão nova pedido por pedido, informando a versão num cabeçalho.
E por dentro? Segundo o próprio time de engenharia do Stripe, o código é escrito só para a versão mais nova. Para cada mudança incompatível, existe uma pequena transformação que converte a resposta de volta para o formato anterior. Uma conta antiga recebe a resposta depois de passar pelos degraus até a data dela.
Assim eles mantêm anos de versões sem manter anos de cópias do código.

### 5. O que você abre mão (≈ 35 s)

**TELA:** uma pilha de versões vivas, cada uma com etiquetas: "testes", "documentação", "correções", "suporte". A pilha pesa sobre a peça API.

**NARRAÇÃO:**
Cada versão viva custa: testes, documentação, correções feitas em mais de um lugar, suporte para quem ficou para trás.
Por isso, versionar não é licença para quebrar. **A melhor mudança incompatível é a que você evitou.** Prefira acrescentar em vez de mudar, e crie uma versão nova só quando não houver outro jeito.

### 6. Da prática (≈ 1 min)

**TELA:** uma API recém-criada já nasce com "v1" no endereço. Depois, uma linha do tempo genérica de uma linguagem: "1.0 → 1.1 → … → 1.N", toda dentro de uma faixa "linha 1: compatível"; um marcador "2.0" aparece tracejado e é riscado. Por fim, um celular com um aviso: "atualize o app para continuar" e o rótulo "versão mínima".

**NARRAÇÃO:**
Um conselho de quem mantém APIs: ponha a versão desde o primeiro dia, mesmo na primeira API. Hoje não custa nada, e no dia em que a quebra for inevitável, o caminho já existe.
Mas, na nossa leitura, o número sozinho não protege ninguém. O que protege é a disciplina: dentro de uma versão, nada incompatível muda.
Um exemplo fora da web mostra essa disciplina. A linguagem Go promete, desde a versão um ponto zero, que um programa escrito para ela continua compilando nas versões um ponto alguma coisa seguintes. Não existe um Go dois. A promessa é exatamente essa: dentro da linha um, nada incompatível entra.
E se o seu cliente é um app de celular, conte que versões antigas vão circular por anos. Algumas equipes exigem uma versão mínima do app, mas isso é o último recurso: obriga o usuário a atualizar antes de continuar.

### 7. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA": "compare o contrato antigo com o novo e classifique cada mudança". Ao lado, um cartão "confira" com três itens que se acendem um de cada vez: "campo renomeado 'para ficar mais claro' numa refatoração ✗", "mesmo nome, outra unidade ✗" e "valor novo numa lista fechada, sem caminho para o desconhecido ✗".

**NARRAÇÃO:**
Com a IA, entregue o contrato antigo e o novo e peça a lista de mudanças, cada uma marcada como compatível ou incompatível. Comparar contratos é um trabalho em que ela ajuda muito.
Mas ela também quebra contratos sem perceber. Numa refatoração, renomeia um campo "para ficar mais claro". Muda a unidade de um valor e mantém o nome. E acrescenta um valor numa lista fechada sem pensar no app antigo. Antes de publicar, rode essa comparação em toda mudança de contrato.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: acrescente em vez de mudar. Quando a quebra for inevitável, publique a versão nova ao lado da antiga, meça quem ainda usa e só então desligue.
Na próxima aula: REST, gRPC e GraphQL, e como escolher entre eles.

---

## Teste da aula (opcional, para se autoavaliar)

> Banco completo (15 perguntas, com gabarito): `banco-de-perguntas.md`.

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Classifique como compatível ou incompatível, e diga por quê: (a) acrescentar o campo "foto" na resposta; (b) passar o campo "preço" de reais para centavos; (c) acrescentar o valor "estornado" ao campo "status" de um pagamento. (→ §2, A1)
2. A versão 1 da sua API recebe 2% do tráfego, e quase tudo vem de um único parceiro que não responde aos e-mails. A data de desligamento chegou. O que você faz? (→ §3, A3)
3. O time propõe: "a cada mês, publicamos uma /vN nova com as melhorias, e assim nunca quebramos ninguém". Por que essa proposta sai cara, e o que você faria no lugar? (→ §5, §2, A2)

<details><summary>Respostas</summary>

1. (a) compatível, desde que o cliente ignore campos que não conhece; (b) incompatível: o nome é o mesmo, mas o significado mudou; (c) depende do contrato: só é compatível se ele já dizia que valores novos podem aparecer e os clientes têm um caminho para o valor desconhecido. Senão, apps antigos podem travar ou mostrar errado (§2; tabela completa em A1).
2. Desligar sem falar com quem ainda usa é quebrar o negócio de alguém. Antes, tente outros canais (contato comercial, aviso nos cabeçalhos de descontinuação, uma resposta de erro com a explicação por um período curto e anunciado). A data pode mudar uma vez, com prazo novo e firme; o que não pode é desligar sem ter medido e avisado (§3; como medir e avisar em A3).
3. Em um ano seriam doze versões vivas, cada uma com testes, documentação, correções em vários lugares e suporte, e clientes espalhados entre elas. No lugar: mudanças aditivas dentro da mesma versão (expandir e contrair) e versão nova só quando uma quebra for inevitável, com descontinuação medida da anterior (§5, §2; passo a passo em A2).
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

A API do clone de Twitter devolve um post assim: `id`, `texto`, `autor` (o nome do autor) e `curtidas` (um número).

O time quer três mudanças:
1. Acrescentar o campo `imagem`.
2. Trocar `autor` (um nome) por um objeto com `id`, `nome` e `foto`.
3. Passar `curtidas` para uma contagem que não inclui as curtidas de contas removidas.

Para cada mudança: ela é compatível ou incompatível? Se for incompatível, proponha um jeito de fazer **sem** criar uma versão nova (dica: acrescentar em vez de mudar). Se não houver jeito, diga o que vai para a v2.

Bônus com IA: peça a uma IA (o Claude Code ou a que você usa) para classificar as três mudanças. Ela percebeu que a terceira muda o significado sem mudar o nome?

## Frase-resumo

> **Acrescente em vez de mudar. Quando a quebra for inevitável, versão nova ao lado da antiga, meça quem usa e só então desligue.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Mudança incompatível (*breaking change*) | mudança que quebra quem já usa a API (remover, renomear, mudar tipo ou significado) |
| Mudança compatível | mudança que não quebra ninguém (acrescentar endpoint ou campo opcional) |
| Aditiva primeiro | a regra de mudar uma API acrescentando (campo, endpoint) em vez de alterar ou remover |
| Compatibilidade para trás | o servidor novo entende os pedidos dos clientes antigos |
| Compatibilidade para frente | o cliente antigo continua lendo as respostas novas, ignorando o que não conhece |
| Versionamento | publicar versões da API lado a lado para mudar sem quebrar quem usa a anterior |
| Descontinuação (*deprecation*) | anunciar que uma versão vai acabar, medir quem usa e marcar a data de desligamento |
| Expandir e contrair | acrescentar o novo ao lado do antigo, mudar os clientes, medir e só então remover o antigo |
| Lista fechada (*enum*) | campo que só aceita valores de uma lista; acrescentar um valor pode quebrar quem não sabe tratar o desconhecido |
| Cabeçalhos de descontinuação | `Deprecation` e `Sunset`: avisam, na própria resposta, que a versão vai acabar e quando |
| Versão mínima | a versão mais antiga do app que o servidor ainda aceita |
| Cliente tolerante (*tolerant reader*) | cliente que ignora campos desconhecidos e tem um caminho para valores novos de uma lista fechada (A1) |

## Para aprofundar (leitura, fora do vídeo)

> Leitura opcional, para depois do vídeo. Também é conteúdo da aula: o banco de perguntas pode apontar para estes itens (A1, A2, A3).

### A1 · Classificar uma mudança: a direção importa

A pergunta certa não é "a mudança é grande?", e sim **"quem já usa continua funcionando sem mexer em nada?"**. E a resposta muda conforme o lado: o servidor **recebe** o pedido e **manda** a resposta.

| Mudança | No **pedido** (o cliente manda) | Na **resposta** (o cliente lê) |
|---|---|---|
| Acrescentar campo opcional | compatível | compatível, se o cliente ignora o que não conhece |
| Acrescentar campo obrigatório | **incompatível** (pedido antigo não tem o campo) | — |
| Remover ou renomear campo | compatível se o servidor só deixa de usar e continua aceitando; **incompatível** se passa a recusar | **incompatível** (o cliente procura o campo) |
| Tornar opcional um campo que era obrigatório | compatível (aceitar mais é seguro) | **incompatível** (o campo pode faltar e o cliente contava com ele) |
| Aceitar valores novos (ex.: um tipo de pagamento novo) | compatível | depende: só se o cliente tem um caminho para o desconhecido |
| Validar mais forte (ex.: texto até 100 caracteres, antes 500) | **incompatível** (pedido que passava passa a ser recusado) | — |
| Mudar tipo ou unidade (reais → centavos, número → texto) | **incompatível** | **incompatível** |

A regra que resume a tabela: **no pedido, aceitar mais é seguro e exigir mais quebra; na resposta, mandar a mais é seguro (com cliente tolerante) e mandar a menos quebra.**

O "cliente tolerante" (em inglês, *tolerant reader*) é o que o contrato pede do outro lado: ignorar campos que não conhece e ter um caminho para o valor desconhecido de uma lista fechada, como mostrar "em processamento" para qualquer status que o app não reconhece. O Stripe, por exemplo, diz na documentação que acrescentar valores novos a listas fechadas é uma mudança que ele considera compatível, e que a integração deve estar pronta para isso. Escreva essa regra no seu contrato desde o primeiro dia, senão você não pode contar com ela.

### A2 · Expandir e contrair, passo a passo

Exemplo (diferente do exercício): a resposta de um cliente tem `endereco` como um texto só ("Rua A, 10, Campinas"), e o app novo precisa de rua, número e cidade separados.

1. **Expandir.** Acrescente `endereco_detalhado` (um objeto com `rua`, `numero`, `cidade`) e **mantenha** `endereco` igual. O servidor preenche os dois. Nada quebra: é uma mudança aditiva.
2. **Migrar os clientes.** Lance a versão do app que lê `endereco_detalhado`. Se outros sistemas usam a API, avise-os e dê prazo.
3. **Medir.** O servidor não enxerga quais campos da resposta o cliente lê. O que ele mede é **quem chama**: a versão do app que veio no pedido, ou a chave de cada parceiro. Quando nenhuma versão de app ainda em uso, e nenhum parceiro, depender do campo antigo, ele pode sair. Para pedidos é mais fácil: dá para contar quantos ainda **mandam** o campo antigo.
4. **Contrair.** Remova `endereco`. Se ainda restar um cliente antigo, a remoção é uma quebra, e o caminho é o da versão nova (§3).

O mesmo ciclo serve para renomear: acrescentar o nome novo, manter o antigo, migrar, medir, remover. Em inglês ele também se chama *parallel change* (mudança em paralelo).

### A3 · Medir quem usa e avisar antes de desligar

**Medir.** Para cada pedido, o registro do servidor precisa guardar **qual versão** foi chamada (está no endereço `/v1/…` ou num cabeçalho) e **quem** chamou (a chave da API do parceiro, ou a versão do app, que o próprio app manda num cabeçalho combinado). Com isso, a pergunta "quem ainda usa a v1?" vira uma conta: pedidos por dia na v1, agrupados por cliente. Sem esse registro, a única forma de descobrir é desligar e ver quem reclama.

**Avisar na resposta.** Dois cabeçalhos padrão:
- `Deprecation` (RFC 9745) diz que o recurso está descontinuado, e desde quando. O valor é uma data escrita como número de segundos desde 1970, por exemplo `Deprecation: @1767225600`.
- `Sunset` (RFC 8594) diz quando ele deve deixar de responder, numa data legível: `Sunset: Thu, 31 Dec 2026 23:59:59 GMT`.

Bibliotecas e painéis de monitoramento de quem chama podem mostrar esses avisos; mas não conte só com eles: mande e-mail, avise no painel do parceiro e na documentação.

**Desligar.** Na data, o endereço antigo pode responder com um erro que explica o que fazer, por exemplo 410 ("não existe mais") com um código de erro fixo e o link para a versão nova, em vez de simplesmente sumir.

**O Stripe na prática.** A versão vai no cabeçalho `Stripe-Version` de cada pedido; sem ele, vale a versão fixada na conta, que a pessoa atualiza no painel quando decide. Desde 2024 o nome das versões ganhou também um apelido depois da data (no formato `2024-09-30.acacia`) [não verificado se o formato continua o mesmo hoje].
