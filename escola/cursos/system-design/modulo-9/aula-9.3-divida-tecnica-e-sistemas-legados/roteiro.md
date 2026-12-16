# Aula 9.3 — Dívida técnica e sistemas legados

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 9 · Evolução: mudar sem quebrar |
| Duração-alvo | ~10,1 min de narração (≈ 1766 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação |
| Objetivo | Ao final, o aluno trata dívida como decisão registrada, não como acidente: separa dívida intencional (registrada, com gatilho para pagar) de apodrecimento (diagnosticado pelos quatro sintomas) e paga a dívida de um legado com técnicas que têm nome (testes de caracterização, costuras, estrangulamento), reusando por biblioteca antes de criar serviço. |
| Pré-requisito | Aula 0.5 (registrar atalhos) · Aula 9.1 (os quatro sintomas) |
| Fontes (internas, não narradas) | Ward Cunningham, relato no OOPSLA 1992 (a metáfora da dívida) · Michael Feathers, *Working Effectively with Legacy Code* (2004: testes de caracterização, costuras) · Martin Fowler, "StranglerFigApplication" (2004) · relatório do comitê de investigação do Ariane 5 (Lions, 1996, seção 2.2: sete conversões em risco, quatro protegidas, sem justificativa registrada no código para as outras três) · E1, vídeo `E1:V46` (núcleo: os sintomas e as saídas: testes nas áreas sensíveis, redesenho com estrangulamento, reescrita só com plano) [04:30–10:00] · E1, vídeo `E1:V24` [06:30–09:00] (legado é o que já fatura) · E1, vídeo `E1:V30` [13:31–14:30] (as variáveis protegidas e as não protegidas) · S3 insights I1-71 a I1-73 · Ward Cunningham, vídeo "Debt Metaphor" (2009: a metáfora não é licença para código mal feito) · Adam Tornhill, *Your Code as a Crime Scene* (2015: pontos quentes = frequência de mudança × complexidade) · lacuna G9 · **Checagem de fatos 2026-12-15:** Lions (1996) §2.2: "maximum workload target of 80%", sete variáveis em risco, quatro protegidas, sem justificativa no código: https://esamultimedia.esa.int/docs/esa-x-1819eng.pdf (lido 2026-12-15); Joel Spolsky, "Things You Should Never Do, Part I" (06/04/2000): 4.0 lançada quase três anos antes, nunca houve 5.0: https://www.joelonsoftware.com/2000/04/06/things-you-should-never-do-part-i/ (lido 2026-12-15) |
| Aplicação de referência | o sistema central antigo de um banco convivendo com o app novo, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 15 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): precisão sobre a metáfora original de Cunningham (lançar com o entendimento do momento e reorganizar ao aprender; não é licença para código mal feito); priorizar a dívida que cobra juros (frequência de mudança × complexidade); bloco novo "Com a IA"; teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1–A4 (achar pontos quentes com o histórico de versões e a conta dos juros; criar uma costura por parâmetro, com código; os quatro tipos de dívida de Fowler e o registro que faltou no Ariane, com a meta de 80% de carga do processador citada no relatório; estrangulamento passo a passo com execução em paralelo, e o caso Netscape contra a reescrita); teste da aula com ponteiros, pergunta 2 trocada por uma de interpretar (tabela de pontos quentes); glossário: juros, execução em paralelo; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o legado é o que paga as contas (≈ 25 s)

**TELA:** à esquerda, um bloco cinza e grande com o rótulo "sistema central do banco, décadas" (simulado). À direita, um celular com o app novo. Entre os dois, os pontos de dado de cada Pix passam pelo bloco cinza. Um contador de valores corre sobre ele: "R$ por segundo" (valor de exemplo).

**NARRAÇÃO:**
Todo dev sonha com projeto novo, do zero. Mas repare onde passa o dinheiro: o app novo do banco é bonito, e cada transferência ainda atravessa um sistema central com décadas de idade.
**Legado é o sistema que já tem cliente e já fatura.** Por isso mexer nele vale tanto, e por isso dá medo.

### 2. Dívida técnica: escolhida ou acumulada (≈ 1 min 40 s)

**TELA:** um gráfico de juros compostos: uma linha "custo de cada mudança" que sobe devagar e depois dispara. Em seguida, a tela se divide em dois cartões. Cartão "dívida intencional": uma ficha de registro com quatro linhas: "o atalho", "por quê", "quando pagar", "o gatilho" (ex.: "quando passar de 10 lojas", valor de exemplo). Cartão "apodrecimento": a checklist dos quatro sintomas da aula 9.1, acendendo sozinha.

**NARRAÇÃO:**
A expressão **dívida técnica** foi criada por Ward Cunningham, no começo dos anos noventa. A ideia: um atalho no código é como um empréstimo. Você ganha tempo agora e paga juros depois, em cada mudança que fica mais cara. Se não paga, os juros crescem.
Um detalhe de precisão: na ideia original, a dívida era lançar com o entendimento que se tinha naquele momento, e reorganizar o código conforme se aprende mais. Não era licença para escrever código mal feito.
Existem dois tipos bem diferentes.
**A dívida intencional** é uma decisão. "Vamos lançar com o cálculo simples de frete e trocar quando passarmos de dez lojas." Ela fica registrada: o atalho, o porquê, e o gatilho que manda pagar. Pode ser uma linha num arquivo de decisões, um marcador no código ou um cartão no quadro do time. O formato importa menos do que existir. Isso é engenharia.
**O apodrecimento** ninguém decidiu. Ele se acumula, entrega após entrega, e você só percebe pelos quatro sintomas: rigidez, fragilidade, imobilidade e viscosidade.
A diferença entre as duas é o registro.

### 3. Exemplo: três variáveis sem justificativa (≈ 45 s)

**TELA:** sete caixinhas lado a lado, com o rótulo "conversões com risco de estouro" (do relatório do Ariane 5). Quatro ganham um escudo: "protegida". Três ficam sem nada; uma delas acende na cor de alerta. Embaixo, um campo vazio: "justificativa no código: —".

**NARRAÇÃO:**
Volte ao Ariane cinco. A investigação encontrou sete conversões de número com risco de estouro. Quatro tinham proteção. Três ficaram sem, e uma delas derrubou o voo.
Provavelmente havia um motivo: no foguete anterior, aqueles valores não passavam do limite, e o processador era apertado. Mas **não havia nenhuma justificativa registrada no código.** Quando o software foi para um foguete novo, ninguém sabia que existia uma premissa a conferir.
Uma decisão boa, sem registro, vira dívida invisível.

### 4. Como pagar sem parar o sistema (≈ 1 min 20 s)

**TELA:** três ferramentas entram, uma por vez, sobre o bloco cinza do legado. "Testes de caracterização": uma câmera fotografa entradas e saídas do sistema como estão hoje. "Costura (*seam*)": um ponto do código ganha uma emenda onde dá para trocar o comportamento. "Estrangulamento": uma peça **Servidor (API)** nova aparece na frente do legado e recebe todos os pedidos; uma rota de cada vez passa a ir para o código novo, e o bloco cinza encolhe a cada passo.

**NARRAÇÃO:**
Pagar dívida num legado tem técnicas com nome, e vale aprender os nomes.
**Testes de caracterização.** Antes de mexer, você fotografa o que o sistema faz hoje: estas entradas produzem estas saídas, mesmo que alguma pareça errada. Esses testes não dizem o que é certo. Dizem quando você mudou algo sem querer.
**Costuras.** São pontos do código onde dá para trocar um comportamento sem editar o resto: um parâmetro, uma interface, um adaptador. É por ali que o código novo entra.
**Estrangulamento.** O nome vem de uma figueira que cresce em volta de outra árvore até substituí-la. Você põe uma camada na frente do legado. Ela recebe tudo e, aos poucos, manda cada funcionalidade para o código novo. Um dia o legado não recebe mais nada, e pode ser desligado. No banco, é assim que o app novo convive com o sistema central: ele fala com uma API nova na frente do legado, e cada função migra quando estiver pronta.
Um cuidado de precisão: para reaproveitar uma parte presa no legado, o primeiro passo é extraí-la como **módulo ou biblioteca**. Virar um serviço separado só se justifica se ela precisar rodar separada.

### 5. O que você abre mão (≈ 35 s)

**TELA:** uma balança. Prato "estrangular aos poucos": "dois sistemas por um tempo", "a camada da frente para manter". Prato "reescrever tudo do zero": "regras que ninguém documentou somem", "meses sem entregar nada novo".

**NARRAÇÃO:**
Estrangular é lento: por um tempo, você mantém dois sistemas e a camada da frente.
A alternativa tentadora é reescrever tudo do zero. O risco: o sistema velho guarda regras que ninguém documentou, e a reescrita só descobre isso quando um cliente reclama.

### 6. Da prática (≈ 1 min 25 s)

**TELA:** uma escada de saídas, do mais leve ao mais pesado (P19): "testes nas áreas sensíveis" → "redesenho com estrangulamento" → "reescrita, só com plano". Ao lado de cada degrau, o nome técnico da aula entra como etiqueta. Depois, um gráfico de pontos: eixo horizontal "quantas vezes o arquivo mudou no último ano", eixo vertical "complexidade". O canto de cima à direita acende na cor de alerta com o rótulo "pague aqui primeiro"; o canto de cima à esquerda, "feio, mas parado", fica cinza (valores de exemplo).

**NARRAÇÃO:**
Quem trabalha com isso propõe uma escada de saídas para um código que apodreceu. Começar com testes nas áreas mais sensíveis, como barreira de contenção. Depois, se a empresa topar, redesenhar com estrangulamento. E reescrever do zero só em último caso, e nunca sem um plano.
A escada é boa. O que somamos é o nome de cada técnica, porque técnica com nome você pesquisa, aplica e ensina para o time.
E somamos uma regra para escolher por onde começar: **pague a dívida que cobra juros**. Juros só existem onde o código muda. Um módulo feio que ninguém toca há três anos quase não cobra nada. Um arquivo complicado que aparece em boa parte das entregas cobra todo dia. O histórico de versões mostra os dois: cruze quantas vezes cada arquivo mudou com o quanto ele é complexo, e comece pelo canto onde os dois são altos.

### 7. Aprofundando (≈ 4 min 45 s)

**TELA:** a escada do §4 encolhe para o canto. Entra o título "Aprofundando" e quatro rótulos: A1, A2, A3, A4.

**NARRAÇÃO:**
Até aqui, o básico: dívida escolhida ou acumulada, e como pagar sem parar o sistema. Agora, quatro coisas: como achar os pontos quentes e fazer a conta dos juros, como criar uma costura, os quatro tipos de dívida com o registro que faltou no Ariane, e o estrangulamento passo a passo.

#### A1 — Como achar os pontos quentes e fazer a conta dos juros

**TELA:** um terminal com o comando:

```
git log --since="1 year ago" --format=format: --name-only | grep -v '^$' | sort | uniq -c | sort -rn | head -20
```

A saída mostra uma lista: número de mudanças × arquivo. Ao lado, `wc -l arquivo` dá as linhas de cada um. Um gráfico de dois eixos, "mudanças no ano" × "linhas", com o canto de cima à direita marcado "ponto quente" e o canto de baixo à direita "feio, mas parado". Depois, a conta (valores de exemplo):
- arquivo A: 30 mudanças/ano × 2 h extras = **60 h por ano**
- módulo B (mais feio): 2 mudanças/ano × 5 h extras = **10 h por ano**

**NARRAÇÃO:**
Ponto quente é o arquivo que **muda muito** e é **complicado**. As duas medidas saem do que você já tem.
Primeiro, quantas vezes cada arquivo mudou no último ano. O comando da tela lista os arquivos de cada commit do último ano, conta quantas vezes cada um aparece, e mostra os vinte primeiros.
Segundo, o quanto ele é complicado. A medida mais simples é o número de linhas. É grosseira, mas costuma andar junto com medidas mais finas. Ferramentas de análise de código dão a complexidade por função, se você quiser mais precisão.
Terceiro, cruze as duas. O arquivo que está no topo das duas listas é onde a dívida cobra juros todo dia. O que é enorme, mas não mudou no ano, é "feio, mas parado".
E a conta dos juros. Se um arquivo muda trinta vezes por ano, e cada mudança leva duas horas a mais por causa da bagunça, os juros são sessenta horas por ano. Se um módulo feio muda duas vezes por ano, com cinco horas extras cada, são dez horas por ano. Arrumar o primeiro se paga muito antes, mesmo que o segundo seja mais feio.

#### A2 — Como achar e criar uma costura

**TELA:** o código "antes", sem costura:

```
def calcula_frete(pedido):
    cotacao = api_transportadora.cotar(pedido.cep, pedido.peso)  # chamada real, dentro da função
    return cotacao.valor + taxa_de_embalagem(pedido)
```

A linha da chamada real acende em vermelho. Depois, o código "depois", com costura:

```
def calcula_frete(pedido, cotador=api_transportadora):
    cotacao = cotador.cotar(pedido.cep, pedido.peso)
    return cotacao.valor + taxa_de_embalagem(pedido)
```

O parâmetro `cotador=api_transportadora` acende. Ao lado, duas setas: "produção: usa o padrão" e "teste: passa um cotador falso que devolve valor fixo". Rodapé: "outras costuras: interface com duas implementações (aula 9.1 §5) · adaptador na frente de uma biblioteca · configuração que escolhe o comportamento".

**NARRAÇÃO:**
Uma costura é um ponto onde dá para trocar um comportamento **sem editar** o trecho que você quer proteger. A mais comum, para quem começa, é o **parâmetro**.
Veja o antes. A função de frete chama a transportadora direto, lá dentro. Para testar, você teria de chamar a transportadora de verdade.
Agora o depois. Quem chama passa o cotador, e o padrão continua sendo a transportadora real. O código de produção continua igual, porque usa o padrão. E o teste passa um cotador falso, que devolve um valor fixo.
A mudança é pequena e mecânica. Isso reduz o risco de mexer num código que ainda não tem testes. Depois dela, você escreve os testes de caracterização, com o cotador falso.
E existem outras costuras: uma interface com duas implementações, a real e a de teste; um adaptador na frente de uma biblioteca; ou uma configuração que escolhe o comportamento.

#### A3 — Os quatro tipos de dívida, e o registro que faltou no Ariane

**TELA:** um cartão "Martin Fowler · 2009" e uma tabela de dois eixos:

| | Imprudente | Prudente |
|---|---|---|
| **Deliberada** | "não temos tempo para pensar no desenho" | "lançamos agora e pagamos quando passar de 10 lojas" (registrada, com gatilho) |
| **Sem perceber** | "o que é separar em camadas?" | "agora que lançamos, entendemos como devia ter sido" |

Os cantos acendem: "deliberada e prudente = a dívida intencional do §2"; "sem perceber e prudente = a metáfora original de Cunningham". Depois, um cartão de registro no formato do §2:
- **atalho:** três conversões sem proteção
- **por quê:** meta de no máximo 80% de carga do processador da unidade de navegação
- **premissa:** no Ariane 4, esses valores ficam bem abaixo de 32.767
- **gatilho:** reconferir ao reusar este software em qualquer trajetória nova
Etiqueta: "segundo o relatório de investigação do Ariane 5".

**NARRAÇÃO:**
Martin Fowler organizou a dívida em dois eixos, em dois mil e nove: deliberada ou sem perceber, e prudente ou imprudente.
Deliberada e imprudente: "não temos tempo para pensar no desenho". Deliberada e prudente: "lançamos agora e pagamos quando passar de dez lojas", registrada, com gatilho. Sem perceber e imprudente: "o que é separar em camadas?". E sem perceber, mas prudente: "agora que lançamos, entendemos como devia ter sido".
A dívida intencional desta aula é a **deliberada e prudente**. O apodrecimento costuma vir da imprudente sem perceber, e de atalhos deliberados que nunca foram registrados.
E o canto sem perceber e prudente é exatamente a metáfora original de Ward Cunningham: você só aprende o desenho certo depois de construir, e aí reorganiza.
Agora, o registro que faltou no Ariane 5. Segundo o relatório de investigação, nem todas as conversões foram protegidas porque havia uma meta de usar no máximo oitenta por cento do processador da unidade de navegação.
Um registro mínimo seria assim. Atalho: três conversões sem proteção. Por quê: a meta de oitenta por cento de carga. Premissa: no Ariane 4, esses valores ficam bem abaixo do limite. Gatilho: reconferir ao reusar este software em qualquer trajetória nova.
Com essa linha no código, quem levou o software para o Ariane 5 teria uma premissa para conferir.

#### A4 — Estrangulamento, passo a passo, e por que não reescrever do zero

**TELA:** sete passos que entram um por um, com um desenho do legado sendo envolvido aos poucos:
1. **camada na frente** do legado (proxy, gateway de API ou módulo de roteamento), só repassando
2. **escolha uma funcionalidade** (de preferência um ponto quente, A1)
3. **caracterize** com testes (§4)
4. **escreva o código novo**
5. **compare antes de trocar:** os dois recebem a mesma entrada; só a resposta do legado vai ao usuário (**execução em paralelo**; biblioteca Scientist, GitHub, 2016) → "diferença = regra não documentada"
6. **desvie aos poucos:** 5%, depois todos, com interruptor (feature flag, aula 7.7 §5)
7. **repita** até o legado não receber nada; só então desligue
Depois, uma linha do tempo: "Netscape 4.0 → ~3 anos → 6.0 (só atualizações da linha 4 no meio) · Joel Spolsky, 'Things You Should Never Do', 2000".

**NARRAÇÃO:**
O estrangulamento tem sete passos.
Um: ponha uma camada na frente do legado, sem mudar nada. Ela só repassa todos os pedidos.
Dois: escolha uma funcionalidade. De preferência um ponto quente, ou algo que o negócio precisa mudar logo.
Três: caracterize o comportamento atual dela com testes.
Quatro: escreva o código novo para essa funcionalidade.
Cinco: compare antes de trocar. Rode os dois com a mesma entrada e compare as respostas, sem mostrar a do novo ao usuário. Isso se chama **execução em paralelo**; o GitHub publicou uma biblioteca para isso, a Scientist, em dois mil e dezesseis. Cada diferença encontrada é uma regra do legado que ninguém tinha documentado.
Seis: desvie aos poucos. Cinco por cento dos pedidos dessa funcionalidade, depois todos, com um interruptor que volta atrás.
Sete: repita, até o legado não receber mais nada. Só então desligue.
E por que não reescrever do zero? Porque o legado guarda regras que ninguém documentou. E uma reescrita fica meses sem entregar nada novo, enquanto o concorrente entrega.
O caso clássico é o do navegador Netscape. A empresa decidiu reescrever o código do zero, e passaram cerca de três anos entre a versão quatro e a versão seis, só com atualizações da linha quatro no meio. Reescrever pode valer a pena, mas só com plano, como o último degrau da escada que você viu na aula.

### 8. Com a IA (≈ 1 min 10 s)

#### IA1 — o básico com a IA

**TELA:** um terminal com o Claude Code aberto, dentro do repositório da loja (exemplo; qualquer assistente de IA serve). O pedido aparece em texto: "Escreva testes de caracterização para `calcula_frete`: fotografe o que a função faz hoje, para estas cinco entradas, mesmo que alguma saída pareça errada. Não mude a função." A resposta entra, curta (exemplo plausível):
```
def test_frete_cep_vazio_hoje_devolve_zero():
    assert calcula_frete(Pedido(cep="", peso=2)) == 0   # comportamento atual
```
Ao lado, um cartão "confira" com três itens que ganham ✓ um a um: "não mudou a função", "o valor esperado é o que ela devolve hoje", "o nome do teste diz 'hoje'".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. No curso, o exemplo é o Claude Code; qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Peça testes de caracterização: fotografar o que a função faz hoje, sem mudar a função.
Confira com a aula. Ela não mexeu no código. O valor esperado é o que a função devolve hoje, mesmo um frete zero para um CEP vazio, que parece errado. Rode os testes: eles precisam passar no código atual, sem nenhuma mudança. Se algum falhar, ele não está fotografando.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Liste os 10 arquivos que mais mudaram no último ano, cruze com o tamanho, e diga onde a dívida cobra juros. Para o primeiro, crie uma costura para testar sem chamar a transportadora, e proponha o plano de troca." A resposta (exemplo) entra; três trechos ganham ✗, com a correção ao lado:
- "`assert calcula_frete(Pedido(cep='', peso=2)) == None  # o certo seria recusar`" ✗ "o teste opina em vez de fotografar (§4)"
- "comece pelo `legado/fiscal.py`, o mais complexo" ✗ "mudou 2 vezes no ano: feio, mas parado; os juros estão no ponto quente (A1)"
- "plano: reescrever o módulo de frete do zero" ✗ "sem conhecer as regras que o legado guarda; estrangule (A4)"

**NARRAÇÃO:**
Agora, aprofundando. Peça o levantamento de quais arquivos mais mudam no histórico, cruzado com o tamanho, a costura no primeiro deles e o plano de troca. As tarefas são rápidas para ela.
Na revisão, três erros típicos. Primeiro, o teste escrito com o comportamento que o assistente acha certo, e não com o atual. Aí o teste deixa de fotografar e passa a opinar. Segundo, começar pelo arquivo mais feio, e não pelo que cobra juros: o que quase não muda pode esperar. Terceiro, propor reescrever do zero logo de cara, sem conhecer as regras que o legado guarda. Peça o estrangulamento, com a execução em paralelo para achar essas regras.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: dívida boa é decisão registrada, com gatilho para pagar. Apodrecimento se diagnostica pelos sintomas e se paga aos poucos, com técnica que tem nome.
Na próxima aula: monólito, monólito modular e microsserviços.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Há dois anos, o time lançou um cálculo de frete fixo "só por enquanto", sem registrar nada. Hoje o frete aparece em metade das entregas e cada ajuste quebra algo. Isso começou como que tipo de dívida, o que faltou, e por que agora ela é prioridade? *(→ §2, §6)*
2. O levantamento do último ano mostra quatro arquivos: `comissao.py` (mudou 48 vezes, 2.100 linhas), `relatorio_legado.py` (2 vezes, 4.800 linhas), `checkout.py` (35 vezes, 300 linhas) e `config.py` (60 vezes, 80 linhas). Por qual você começa a pagar a dívida, e por que não pelo maior? *(→ §6, A1)*
3. Você quer reaproveitar o cálculo de impostos que está preso no legado. Qual é o primeiro passo, e quando ele viraria um serviço separado? *(→ §4)*

<details><summary>Respostas</summary>

1. Começou como uma escolha, mas sem registro (o atalho, o porquê, o gatilho), então ninguém sabia quando pagar, e ela virou apodrecimento, visível pelos sintomas (fragilidade) (§2). Agora é prioridade porque cobra juros: o código muda muito e é complicado (§6). Dívida intencional é decidida e registrada; apodrecimento se acumula sem decisão (§2).
2. Por `comissao.py`: muda muito **e** é grande, então cobra juros em quase toda entrega (§6, A1). `relatorio_legado.py` é o maior, mas quase não muda: é "feio, mas parado", com juros baixos. `config.py` muda muito mas é pequeno e simples; `checkout.py` vem logo depois de `comissao.py`.
3. Extrair como módulo ou biblioteca, com testes de caracterização antes. Ele só viraria serviço se precisasse rodar separado (escala, time ou isolamento diferentes) (§4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Liste três atalhos que existem hoje no seu projeto. Para cada um, escreva o registro de dívida: o atalho, o porquê, quando pagar e o gatilho (um número ou um evento).
2. Escolha a parte mais frágil do seu projeto e escreva três testes de caracterização para ela, só descrevendo entradas e saídas atuais.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para gerar esses testes de caracterização a partir do código. Antes de aceitar, rode os testes contra o código atual: todos precisam passar sem você mudar nada. Se algum falhar, ele não está caracterizando, está opinando.

## Frase-resumo

> **Dívida boa é decisão registrada, com gatilho para pagar. Apodrecimento se diagnostica pelos sintomas e se paga aos poucos, com técnica que tem nome.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Sistema legado | sistema antigo que continua em uso, com clientes e receita |
| Dívida técnica | atalho que economiza tempo agora e encarece as mudanças depois |
| Dívida intencional | atalho escolhido e registrado, com o motivo e o gatilho para pagar |
| Ponto quente (*hotspot*) | arquivo que muda muito e é complexo; é onde a dívida cobra mais juros |
| Apodrecimento | piora acumulada do código sem decisão de ninguém |
| Teste de caracterização | teste que fotografa o comportamento atual antes de mexer |
| Costura (*seam*) | ponto onde dá para trocar um comportamento sem editar o resto do código |
| Estrangulamento (*strangler fig*) | substituir o legado aos poucos, com uma camada na frente que desvia cada funcionalidade para o novo |
| Juros (da dívida) | o tempo extra que cada mudança custa por causa do atalho; só existe onde o código muda |
| Execução em paralelo | rodar o código velho e o novo com a mesma entrada e comparar as respostas, antes de desviar o tráfego de verdade para o novo |
