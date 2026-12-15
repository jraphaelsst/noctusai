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
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 14 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): correção de precisão: o Shopify é uma plataforma de comércio eletrônico com um monólito modular no centro, não "uma loja"; lei de Conway; o preço da rede em números típicos (microssegundos × ~1 ms; 99,9% em 10 chamadas em sequência ≈ 99,0%); bloco novo "Com a IA"; teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A3 (montar a verificação automática de fronteiras, que o exercício pedia sem ensinar: ferramentas por linguagem, um teste com `ast` e a fronteira dos dados; o preço da rede em conta, tempo em série × paralelo e disponibilidade com minutos por mês; escalar por papel passo a passo); teste da aula com ponteiros, pergunta 3 (memória do Prime Video) trocada por uma de decidir; glossário: verificação de fronteiras, escalar por papel; narração sem mudança |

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

1. Cinco serviços separados leem e escrevem no mesmo banco e precisam ser publicados juntos. Isso é microsserviços? Por quê? *(→ §2)*
2. Uma startup de seis pessoas, com um produto novo, quer começar com microsserviços "para escalar os pagamentos". O que você responde, e o que precisaria ser verdade para começar com serviços? *(→ §3, §5, A3)*
3. No seu monólito modular, três módulos pedem para virar serviço: (a) "busca", que precisa de um motor de busca e recebe 20 vezes mais pedidos que o resto; (b) "clientes", porque "o código está feio"; (c) "relatórios", porque um colega leu que microsserviços são modernos. Qual você extrai, e por quê? *(→ §5)*

<details><summary>Respostas</summary>

1. Não. É um monólito distribuído: microsserviço se define por publicação e manutenção independentes, e banco compartilhado ou publicação conjunta tiram essa independência (§2).
2. Comece pelo monólito modular: o domínio ainda é pouco conhecido e as fronteiras vão mudar; microsserviços cobram rede, rastreamento e consistência desde o dia 1; e com seis pessoas não há o problema de muitos times (§3). Escalar os pagamentos não exige serviço separado: o mesmo programa roda num grupo de máquinas só para esse papel (§3, A3). Começar com serviços exigiria as três coisas juntas: carga grande medida no dia 1, domínio conhecido e um time que já opera sistemas distribuídos (§5).
3. Só a busca: tem dois sinais da §5, um banco de outro tipo e uma carga muito diferente do resto. "Código feio" é dívida, e se paga dentro do módulo (aula 9.3); "é moderno" não é sinal nenhum (§5).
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
| Verificação de fronteiras | teste ou regra automática que falha quando um módulo importa algo de dentro de outro sem passar pela porta pública |
| Escalar por papel | rodar o mesmo programa em grupos de máquinas com papéis diferentes (ex.: um grupo só para pagamentos), cada grupo do seu tamanho |

## Para aprofundar (leitura, fora do vídeo)

### A1 — Como montar a verificação automática de fronteiras

A regra a verificar é uma frase: **um módulo só importa de outro pela porta pública dele.** Se a porta pública de `catalogo` é o arquivo `modulos/catalogo/api.py`, então `pedidos` pode importar `modulos.catalogo.api`, e nada mais de dentro de `catalogo`.

Há ferramenta pronta para quase toda linguagem:

| Linguagem | Ferramenta | Como funciona |
|---|---|---|
| Python | import-linter | você escreve "contratos" num arquivo de configuração (por exemplo, "estes módulos são independentes" ou "proibido importar isto daqui") e roda o comando na esteira |
| JavaScript / TypeScript | regra `no-restricted-imports` do ESLint, ou dependency-cruiser | padrões de caminho proibidos, conferidos pelo linter a cada mudança |
| Java | ArchUnit | regras de arquitetura escritas como testes |
| Ruby | Packwerk | a ferramenta que o Shopify publicou para o seu monólito modular (2020) |

Sem ferramenta, um teste curto resolve o caso simples. Este, em Python, lê cada arquivo, procura as importações e falha se um módulo entrar em outro sem ser pela `api`:

```
import ast, pathlib

def test_fronteiras_entre_modulos():
    erros = []
    for arquivo in pathlib.Path("modulos").rglob("*.py"):
        dono = arquivo.parts[1]                      # modulos/<dono>/...
        for no in ast.walk(ast.parse(arquivo.read_text())):
            if isinstance(no, ast.ImportFrom) and (no.module or "").startswith("modulos."):
                partes = no.module.split(".")       # ["modulos", "<outro>", "<arquivo>"]
                if partes[1] != dono and partes[2:3] != ["api"]:
                    erros.append(f"{arquivo}: importa {no.module}")
    assert erros == [], erros
```

O exemplo cobre só a forma `from modulos.x.y import z`; uma versão completa trata também `import modulos.x.y`. Ele lê o código como árvore (`ast`), não como texto, para não confundir uma importação com um comentário.

**Prove que a verificação funciona.** Quebre uma fronteira de propósito (importe `modulos.catalogo.repositorio` dentro de `pedidos`), rode e veja falhar. Depois desfaça. Uma verificação que nunca falhou pode não estar olhando nada.

**Os dados também têm fronteira.** Cada módulo fica com a sua parte do banco, por exemplo um esquema por módulo no PostgreSQL (`pedidos.*`, `catalogo.*`). A regra é a mesma: `pedidos` não faz consulta nas tabelas de `catalogo`; se precisa de um dado de produto, chama a porta pública de `catalogo`. Dá para reforçar com permissão: um usuário de banco por módulo, com acesso só ao próprio esquema.

### A2 — O preço da rede, em conta

Duas contas mostram o que muda quando uma chamada entre módulos vira uma chamada entre serviços. Os valores são típicos, não medidos no seu sistema.

**Tempo.** Uma chamada de função dentro do programa leva menos de um microssegundo. Uma chamada pela rede, dentro do mesmo data center, leva por volta de um milissegundo, contando a ida, a volta e a conversão do dado para texto ou binário e de volta. Chamadas **em sequência** somam: uma página que faz 15 chamadas internas, uma depois da outra, gasta menos de 15 µs dentro do programa e uns 15 ms pela rede. Chamadas **em paralelo** custam mais ou menos o tempo da mais lenta, mas aí o código precisa lidar com várias respostas e várias falhas.

**Disponibilidade.** Em série, as disponibilidades se multiplicam (aula 7.3 §5). Uma página que depende de 8 serviços, cada um com 99,9%, fica com 0,999⁸ ≈ 99,2%. Num mês de 30 dias, 99,9% permite uns 43 minutos fora do ar; 99,2% permite cerca de 5 horas e 45 minutos (0,8% de 720 horas). E cada chamada pela rede pode precisar de tempo limite e de retentativa, que, mal configurada, multiplica a carga (aula 7.4).

### A3 — Escalar por papel, sem quebrar o programa

"No monólito não dá para escalar só os pagamentos" é falso. O jeito:

1. **Um só artefato.** A mesma imagem do programa (construída uma vez, aula 7.7 §2) vai para todas as máquinas.
2. **Uma configuração escolhe o papel.** Uma variável como `PAPEL=pagamentos` faz a máquina atender só as rotas de pagamento (ou só rodar os workers de pagamento); `PAPEL=site` atende o resto.
3. **O balanceador separa pelo caminho.** Além de escolher entre cópias iguais (aula 6.5), o balanceador pode olhar o caminho do pedido: tudo que começa com `/pagamentos` vai para o grupo de pagamentos, o resto vai para o grupo do site.
4. **Cada grupo cresce sozinho.** Na Black Friday, o grupo de pagamentos vai de 3 para 12 máquinas; o do site, de 4 para 6.

O que continua junto: todos publicam a mesma versão ao mesmo tempo, e um defeito no código comum atinge os dois grupos. Se esses dois pontos virarem problema medido (o time de pagamentos precisa publicar no seu ritmo, ou uma falha do site não pode tocar os pagamentos), aí é sinal para extrair, pela §5.
