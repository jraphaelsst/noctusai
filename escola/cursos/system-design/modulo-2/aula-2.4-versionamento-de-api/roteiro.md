# Aula 2.4 — Versionamento de API

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · APIs: o contrato do sistema |
| Duração-alvo | ~4,1 min de narração (≈ 722 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno muda uma API sem quebrar quem já usa: separa mudança compatível de incompatível, aplica **aditiva primeiro** (acrescentar em vez de mudar), publica uma versão nova ao lado da antiga só quando a quebra é inevitável e desliga a antiga só depois de medir quem ainda usa. |
| Pré-requisito | Aulas 2.1 a 2.3 |
| Fontes (internas, não narradas) | S3 L03 (coluna 13: versionamento v1→v2) · S3 insight I1-43 · DDIA cap. 4 (compatibilidade para trás e para frente; em serviços, servidor atualizado antes dos clientes) · documentação pública do Stripe sobre versões por data (conta fixada na versão da primeira chamada; cabeçalho para escolher a versão por pedido) e o artigo de engenharia do Stripe "APIs as infrastructure: future-proofing Stripe with versioning" (2017: código na versão mais nova + módulos de transformação para versões antigas) · RFC 8594 (cabeçalho *Sunset*) · ponte opcional do "Da prática": Renato Augusto, YouTube `YzapWW6RK18` [05:30–06:30] (retrocompatibilidade do Go), na versão precisa: é a promessa de compatibilidade do Go 1 (go.dev/doc/go1compat), válida para a linha 1.x, com exceções declaradas (segurança, comportamento não especificado, defeitos); não existe Go 2.0 |
| Aplicação de referência | API do Stripe (versão por data), real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): "aditiva primeiro" vira regra explícita (objetivo da GRADE); "Da prática" mantido, com a ponte da promessa de compatibilidade do Go 1 na versão precisa |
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

### 2. Mudança compatível e mudança incompatível (≈ 1 min 20 s)

**TELA:** duas colunas. Verde, "compatível": "endpoint novo", "campo novo na resposta", "campo opcional novo no pedido". Vermelha, "incompatível": "remover ou renomear campo", "mudar o tipo (número → texto)", "campo novo obrigatório no pedido", "mudar o significado (reais → centavos)". Um selo "aditiva primeiro" cola na coluna verde: o campo "nome_completo" entra ao lado de "nome", sem tirar o antigo. Depois, duas setas: "servidor novo entende cliente antigo" (para trás) e "cliente antigo entende resposta nova" (para frente).

**NARRAÇÃO:**
O nome técnico do que aconteceu é **mudança incompatível**, em inglês *breaking change*: uma mudança que quebra quem já usa a API.
Remover ou renomear um campo é incompatível. Mudar o tipo, de número para texto, também. Exigir um campo novo no pedido, também. E a mais traiçoeira: mudar o significado sem mudar o nome, como um valor que era em reais e passa a ser em centavos.
Outras mudanças são **compatíveis**: criar um endpoint novo, acrescentar um campo na resposta, aceitar um campo opcional novo no pedido. Com uma condição: o cliente precisa ignorar campos que não conhece. Isso também entra no contrato.
Daí a primeira regra: **aditiva primeiro**. Acrescente em vez de mudar. Quer "nome completo"? Acrescente o campo novo e mantenha o "nome" antigo funcionando.
Um jeito preciso de pensar: o servidor muda primeiro e os clientes mudam depois, cada um no seu tempo. Então você precisa de compatibilidade nos dois sentidos. **Para trás**: o servidor novo entende os pedidos dos clientes antigos. **Para frente**: o cliente antigo continua lendo as respostas novas.

### 3. Versões lado a lado (≈ 1 min)

**TELA:** a peça API se divide em duas portas lado a lado, "v1" e "v2". Os celulares antigos continuam entrando pela v1; os novos, pela v2. Em cima, duas formas de marcar a versão: no endereço (`/v1/usuarios`) e num cabeçalho do pedido. Depois, uma linha do tempo: "anunciar" → "medir quem usa" → "avisar" → "data de desligamento" → "desligar".

**NARRAÇÃO:**
Às vezes a mudança incompatível é inevitável. Aí você publica uma **versão nova ao lado da antiga**. A versão um continua funcionando para quem já usa. A versão dois atende quem quer o formato novo.
A versão pode ir no endereço, como "v um" antes do recurso, que é o jeito mais comum e mais visível. Ou num cabeçalho do pedido, que deixa o endereço limpo, mas aparece menos.
E a versão antiga não vive para sempre. O caminho é: anunciar, medir nos registros quem ainda chama a versão um, avisar essas pessoas, marcar uma data e só então desligar.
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

### 7. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: acrescente em vez de mudar. Quando a quebra for inevitável, publique a versão nova ao lado da antiga, meça quem ainda usa e só então desligue.
Na próxima aula: REST, gRPC e GraphQL, e como escolher entre eles.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Classifique como compatível ou incompatível: (a) acrescentar o campo "foto" na resposta; (b) passar o campo "preço" de reais para centavos; (c) tornar obrigatório um campo novo no pedido.
2. Por que acrescentar um campo na resposta só é seguro se o cliente ignorar campos que não conhece?
3. Antes de desligar a versão antiga de uma API, o que você precisa saber?

<details><summary>Respostas</summary>

1. (a) compatível; (b) incompatível: o nome é o mesmo, mas o significado mudou; (c) incompatível: clientes antigos não mandam esse campo.
2. Porque um cliente que rejeita qualquer campo desconhecido quebraria com o campo novo. Ignorar o que não conhece é parte do contrato (compatibilidade para frente).
3. Quem ainda chama a versão antiga, medido nos registros, para avisar essas pessoas e marcar uma data antes de desligar.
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
| Versão mínima | a versão mais antiga do app que o servidor ainda aceita |
