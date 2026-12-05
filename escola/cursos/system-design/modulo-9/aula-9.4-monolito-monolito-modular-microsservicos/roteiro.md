# Aula 9.4 — Monólito, monólito modular, microsserviços

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 9 · Evolução: mudar sem quebrar |
| Duração-alvo | ~5,3 min de narração (≈ 929 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno sabe por que começar pelo monólito modular, e quando (e como) extrair um serviço: distingue monólito, monólito modular, microsserviços e monólito distribuído; conhece os sinais que justificam extrair (time, carga ou tecnologia diferentes, isolamento) e a exceção que permite começar com serviços. |
| Pré-requisito | Aula 0.5 (KISS e YAGNI) · Aulas 9.1 a 9.3 · Aula 6.5 (balanceador e serviços sem estado) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V44` (núcleo: monólito × microsserviços, os três motivos para não começar com microsserviços, monólito modular com módulos e esquema por módulo, MonolithFirst) [02:02–16:01] · E1, vídeo `E1:V21` [15:00–15:30] (escalar tudo junto = monólito distribuído), [36:00–36:30] (banco compartilhado entre serviços), [40:01–40:30] (sistema que já nasce grande) · E1, vídeo `E1:V46` [09:00–09:32] (estrangular o monólito; microsserviço também apodrece) · E1, vídeo `E1:V26` [40:30–42:00] (particionar um monólito gigante) · Martin Fowler, "MonolithFirst" (2015) · Stefan Tilkov, "Don't start with a monolith" (2015, no site de Martin Fowler) · blog de engenharia do Shopify, "Deconstructing the Monolith" (2019) e a ferramenta Packwerk (2020) · blog de tecnologia do Prime Video (2023: o serviço de monitoramento de qualidade de áudio e vídeo saiu de funções orquestradas para um processo, com custo mais de 90% menor) · histórico público da migração da Netflix para microsserviços na nuvem (2008–2016) · Melvin Conway, "How Do Committees Invent?" (1968) · disponibilidade em série: produto das disponibilidades (0,999¹⁰ ≈ 0,990), conta nossa · S3 insights I2-31 a I2-35 · lacuna G14 |
| Aplicação de referência | Shopify (monólito modular em escala) · Prime Video (granularidade errada, na versão precisa) · Netflix (microsserviços com centenas de times), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): correção de precisão: o Shopify é uma plataforma de comércio eletrônico com um monólito modular no centro, não "uma loja"; lei de Conway; o preço da rede em números típicos (microssegundos × ~1 ms; 99,9% em 10 chamadas em sequência ≈ 99,0%); bloco novo "Com a IA"; teste reescrito com cenários |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: dois caminhos (≈ 25 s)

**TELA:** um mapa com dois caminhos do "início" até "sistema grande". O de cima, "microsserviços desde o dia 1", cheio de obstáculos desenhados como pedras e pontes quebradas. O de baixo, "monólito modular primeiro", mais longo e liso, com uma bifurcação no fim: "extrair quando precisar".

**NARRAÇÃO:**
Quase toda história de microsserviços que deu certo começou com um monólito que cresceu e foi dividido depois. E muitos sistemas que nasceram como microsserviços tiveram problemas sérios.
Essa observação, de Martin Fowler, tem nome: **monólito primeiro**. Esta aula explica por quê, e quando sair dele.

### 2. Três formas de organizar um sistema (≈ 1 min 20 s)

**TELA:** padrão de três colunas com posições fixas (P7 + P4). Coluna "monólito": uma peça **Servidor (API)** grande com o código embolado dentro e uma peça **Banco de dados**. Coluna "monólito modular": a mesma peça **Servidor (API)**, agora com compartimentos rotulados "catálogo", "pedidos", "pagamentos", cada um com a sua porta; o **Banco de dados** dividido em esquemas com as mesmas cores. Coluna "microsserviços": três peças **Servidor (API)** separadas, cada uma com o seu **Banco de dados**, ligadas por setas de rede. Um quarto quadro, menor, entra com ✗: três serviços separados ligados ao mesmo banco, com o rótulo "monólito distribuído".

**NARRAÇÃO:**
**O monólito** é um programa só, publicado de uma vez, com um banco. Simples de desenvolver, testar e publicar. O problema não é ser um só: é quando tudo chama tudo e o código vira um emaranhado.
**O monólito modular** continua sendo um programa só, mas dividido em módulos com fronteira: catálogo, pedidos, pagamentos. Cada módulo tem a sua parte do banco e uma porta de entrada. Os outros só falam com ele por essa porta.
**Os microsserviços** separam cada parte num programa próprio, com o seu banco e o seu time, publicado no seu ritmo, conversando pela rede.
Um cuidado de precisão: o que define um microsserviço não é ser pequeno nem estar separado. É poder ser **publicado e mantido de forma independente**. Serviços separados que dividem o mesmo banco, ou que precisam ser publicados juntos, são um **monólito distribuído**: os problemas da rede sem a independência.

### 3. Por que começar pelo modular (≈ 1 min 25 s)

**TELA:** uma loja on-line no começo: três serviços desenhados cedo, "produtos", "pedidos", "clientes". Com o tempo, entram "estoque" (ligado a produtos por muitas linhas) e "promoções" (cruzando produtos e pedidos). As setas entre os serviços se multiplicam e ficam vermelhas. Ao lado, a mesma mudança no monólito modular: só as fronteiras internas se movem.

**NARRAÇÃO:**
Três motivos.
**Primeiro: no começo, você ainda não conhece o domínio.** Numa loja, parece óbvio separar produtos, pedidos e clientes. Depois descobre que o estoque é colado nos produtos e que as promoções cruzam produtos e pedidos. Mover uma fronteira dentro de um programa é refatorar. Mover entre serviços, com bancos separados, é um projeto.
**Segundo: microsserviços cobram desde o primeiro dia.** Rede que falha, rastreamento entre serviços, publicação de cada um, consistência entre bancos.
**Terceiro: eles resolvem, antes de tudo, um problema de times.** Com dez pessoas, um programa bem dividido basta. Com dezenas de times pisando no mesmo código, a separação começa a se pagar. Isso tem nome, a **lei de Conway**: o desenho do sistema tende a copiar o jeito como os times conversam. Por isso, a fronteira de um serviço costuma ser também a fronteira de um time.
E um argumento comum que não se sustenta: "no monólito não dá para escalar só os pagamentos". Dá sim: o mesmo programa roda em grupos de máquinas com papéis diferentes, um só para pagamentos, outro para o site.

### 4. Três casos reais (≈ 50 s)

**TELA:** três cartões. "Shopify": um monólito grande com compartimentos e uma cerca entre eles, rotulada "verificação automática de fronteiras". "Netflix": dezenas de peças **Servidor (API)** pequenas, cada uma com um time. "Prime Video": uma única peça que passava por muitas funções separadas, com uma seta de custo enorme, vira um processo só; a seta de custo encolhe ("−90%").

**NARRAÇÃO:**
**O Shopify** roda uma das maiores plataformas de comércio eletrônico do mundo com um monólito modular no centro, com uma ferramenta que confere automaticamente as fronteiras entre os módulos.
**A Netflix** usa microsserviços, e faz sentido: centenas de times, carga gigante, e anos de migração com uma plataforma pronta para isso.
**O Prime Video** virou manchete como "a Amazon voltou ao monólito". A versão precisa é menor: **um componente**, o que monitora a qualidade do vídeo, estava dividido em pedaços pequenos demais, num caminho de dados muito pesado. Juntaram esse componente num processo só, e o custo dele caiu mais de noventa por cento. A lição é sobre a granularidade errada, não sobre microsserviços em geral.

### 5. Quando e como extrair um serviço (≈ 50 s)

**TELA:** o monólito modular da seção 2. Um módulo, "busca", acende com três etiquetas: "time próprio", "carga diferente", "outro tipo de banco". Ele sai do monólito pela mesma porta que já tinha, ganha a sua peça **Banco de dados** e passa a receber as mudanças por uma peça **Fila**.

**NARRAÇÃO:**
Extraia um módulo quando um número ou um time pedir: um time que precisa publicar no seu ritmo, uma carga muito diferente do resto, um banco de outro tipo, como o motor de busca, ou isolamento de falha e de segurança.
O como você já conhece: a fronteira do módulo já está limpa, os dados dele já são só dele, e o estrangulamento da aula anterior faz a troca aos poucos.
Existe uma exceção: começar com serviços pode estar certo quando a carga grande já está **medida** no primeiro dia, o domínio é conhecido e o time já opera sistemas distribuídos. As três coisas juntas.

### 6. O que você abre mão (≈ 1 min 40 s)

**TELA:** uma balança. Prato "monólito modular": "fronteira por disciplina", "um deploy para todos". Prato "microsserviços": "independência", "rede, rastreamento e consistência entre bancos". Depois, uma página que faz 10 chamadas internas, em fila. Em cima, "dentro do programa: menos de 1 µs". Embaixo, "pela rede: ~1 ms cada" e a conta "99,9% × 10 chamadas ≈ 99,0%"; o selo de disponibilidade da página desce de "99,9%" para "99,0%" (valores típicos).

**NARRAÇÃO:**
No monólito modular, a fronteira existe por disciplina, e todos publicam juntos. Nos microsserviços, você ganha independência e paga com rede, rastreamento e consistência entre bancos.
Veja o preço da rede em números típicos. Dentro do programa, chamar outro módulo custa menos de um microssegundo e quase nunca falha. Pela rede, cada chamada custa por volta de um milissegundo, e pode falhar. E a conta das dependências em série, da aula sete ponto três, vale aqui: se uma página depende de dez serviços em sequência, cada um no ar noventa e nove vírgula nove por cento do tempo, a página fica no ar uns noventa e nove por cento. A falha que era rara virou dez vezes mais frequente.

### 7. Da prática (≈ 50 s)

**TELA:** uma estrutura de pastas "modulos/catalogo", "modulos/pedidos". Uma seta de importação atravessa da pasta de pedidos direto para dentro de catálogo e é barrada por um portão automático, com ✗ na cor de alerta: "importação fora da porta pública".

**NARRAÇÃO:**
Quem trabalha com isso recomenda o caminho do monólito modular: módulos bem definidos, cada um com o seu esquema no banco, e microsserviços só quando houver necessidade.
O que somamos: pasta não impede importação. Num monólito modular de verdade, uma verificação automática barra qualquer importação que fure a porta pública de um módulo. Sem isso, a fronteira apodrece em silêncio.
E outra diferença: há quem diga que, para particionar o banco de um sistema grande, é preciso quebrá-lo em microsserviços antes. Não é obrigatório. Num monólito modular, dá para particionar por módulo, ou pelo cliente, num app que atende várias empresas.

### 8. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "para cada serviço que você propõe, diga o sinal que justifica a separação: time, carga, tipo de banco ou isolamento, com o número". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "seis serviços e uma fila para um cadastro simples? ✗" e "importação direto de dentro de outro módulo, furando a porta pública? ✗".

**NARRAÇÃO:**
Com a IA, peça que cada serviço proposto venha com o sinal que o justifica, e com o número.
E confira dois erros comuns. Assistentes costumam gerar uma arquitetura de microsserviços completa para um cadastro simples, porque é o desenho que mais aparece em exemplos. E, no dia a dia, importam uma função de dentro de outro módulo, porque é o caminho mais curto. É para isso que serve a verificação automática de fronteiras.

### 9. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o cartão "Prova do Nível 2".

**NARRAÇÃO:**
Resumindo: comece pelo monólito modular, com fronteiras verificadas. Extraia um serviço quando um número ou um time pedir.
Isso fecha o Nível dois. A seguir, a prova do nível, e depois o Nível três, que começa decompondo sistemas pelo domínio.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Cinco serviços separados leem e escrevem no mesmo banco e precisam ser publicados juntos. Isso é microsserviços? Por quê?
2. Uma startup de seis pessoas, com um produto novo, quer começar com microsserviços "para escalar os pagamentos". O que você responde, e o que precisaria ser verdade para começar com serviços?
3. Qual foi a lição precisa do caso do Prime Video?

<details><summary>Respostas</summary>

1. Não. É um monólito distribuído: microsserviço se define por publicação e manutenção independentes, e banco compartilhado ou publicação conjunta tiram essa independência.
2. Comece pelo monólito modular: o domínio ainda é pouco conhecido e as fronteiras vão mudar; microsserviços cobram rede, rastreamento e consistência desde o dia 1; e com seis pessoas não há o problema de muitos times. Escalar os pagamentos não exige serviço separado: o mesmo programa roda num grupo de máquinas só para esse papel. Começar com serviços exigiria as três coisas juntas: carga grande medida no dia 1, domínio conhecido e um time que já opera sistemas distribuídos.
3. Um componente estava dividido em pedaços pequenos demais num caminho de dados muito pesado. Juntá-lo num processo cortou o custo dele em mais de 90%. A lição é sobre granularidade, não "microsserviços não prestam".
</details>

---

## Exercício (≈ 40 min, fora do vídeo) · projeto-espinha

**Capacidade nova do seu projeto neste módulo: fronteiras de módulo verificadas automaticamente.**

1. Desenhe o seu projeto em módulos (três a cinco), cada um com o nome do que faz no negócio, não da camada técnica ("pedidos", não "controllers").
2. Para cada módulo, escreva a porta pública: as funções que os outros podem chamar. Todo o resto é interno.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, uma verificação automática que falhe quando um módulo importar algo de dentro de outro sem passar pela porta pública (um teste ou uma regra do seu linter). Antes de aceitar, quebre uma fronteira de propósito e confirme que a verificação falha. Uma verificação que nunca falha não verifica nada.
4. Escolha o módulo que você extrairia primeiro, se precisasse. Escreva o número ou o fato que justificaria a extração, e diga por que ele ainda não aconteceu.

Depois desta aula vem a **prova do Nível 2**: perfil de carga, estimativa e um desenho com cache, fila e balanceador para um sistema de médio porte, cada peça justificada com números.

## Frase-resumo

> **Comece pelo monólito modular, com fronteiras verificadas. Extraia um serviço quando um número ou um time pedir.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Monólito | um programa só, publicado de uma vez, em geral com um banco |
| Monólito modular | um programa só, dividido em módulos com fronteira e porta pública |
| Microsserviços | partes do sistema em programas próprios, publicados e mantidos de forma independente |
| Monólito distribuído | serviços separados que ainda dependem uns dos outros para publicar ou dividem o banco |
| Porta pública (de um módulo) | o conjunto de funções que os outros módulos podem chamar |
| Lei de Conway | o desenho de um sistema tende a copiar a estrutura de comunicação dos times que o constroem |
| Granularidade | o tamanho de cada pedaço em que o sistema foi dividido |
| Extrair um serviço | tirar um módulo do monólito e colocá-lo num programa próprio, com dados próprios |
| Monólito primeiro (*MonolithFirst*) | começar pelo monólito e dividir quando a necessidade aparecer |
