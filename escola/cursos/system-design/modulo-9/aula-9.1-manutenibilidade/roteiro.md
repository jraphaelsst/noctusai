# Aula 9.1 — Manutenibilidade: operar, simplificar, evoluir

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 9 · Evolução: mudar sem quebrar |
| Duração-alvo | ~11,2 min de narração (≈ 1959 palavras a ~175 palavras/min, sem teto de tempo), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica por que simplicidade e capacidade de evoluir também são requisitos: separa os três pilares da manutenibilidade (operar, simplificar, evoluir), reconhece os quatro sintomas de um código apodrecendo e escreve um requisito de manutenibilidade que dá para medir (incluindo tempo de entrega da mudança e taxa de falha de mudança). |
| Pré-requisito | Aula 0.5 (KISS e YAGNI) · Aula 5.2 (requisitos funcionais e não funcionais) |
| Fontes (internas, não narradas) | DDIA cap. 1 ("Maintainability": operabilidade, simplicidade, evolutividade; complexidade acidental; a maior parte do custo de software está na manutenção) · Robert C. Martin, "Design Principles and Design Patterns" (2000: rigidez, fragilidade, imobilidade, viscosidade) · E1, vídeo `E1:V46` [01:00–07:31] (os quatro sintomas com exemplos de desconto, frete e impostos) · E1, vídeo `E1:V45` [03:01–03:31] (flexibilidade como o oposto da rigidez) · S3 insight I1-57 · pesquisa DORA / *Accelerate* (Forsgren, Humble e Kim, 2018: tempo de entrega da mudança, taxa de falha de mudança, tempo para restaurar) · caixa de ferramentas do estudo do especialista, item 38 (vocabulário de apodrecimento para revisão; curar viscosidade tornando o caminho certo o barato) · decisão §2 #37 do mapa (abstrair quando há IO que não controlamos e duas implementações hoje) |
| Aplicação de referência | o sistema interno de comissões de uma empresa, que ninguém quer tocar (simulado; ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 16 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): viscosidade do desenho × do ambiente (como no texto de Martin); três números de entrega (tempo de entrega da mudança, taxa de falha de mudança, tempo para restaurar); os sintomas como vocabulário de revisão; curar a viscosidade deixando o caminho certo barato; bloco novo "Com a IA"; teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 15 perguntas; "Para aprofundar" A1–A4 (medir os números de entrega com git e registro de publicações, incluindo o quarto número DORA, a frequência de publicação; sinais para achar os quatro sintomas; complexidade essencial × acidental; as quatro partes do requisito de manutenibilidade); teste da aula com ponteiros, pergunta 2 trocada por uma de interpretar; glossário: complexidade essencial, frequência de publicação, mediana; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura: o sistema que ninguém quer tocar (≈ 30 s)

**TELA:** um quadro de luz antigo, com fios cruzados, emendas e etiquetas escritas à mão: "não mexer", "?". Em cima, o rótulo "sistema de comissões, 2016" (simulado). Uma linha do tempo embaixo: "lançamento" ocupa um pedaço pequeno; "manutenção" ocupa o resto da linha.

**NARRAÇÃO:**
Toda empresa tem um: o sistema interno que ninguém quer tocar. Aqui, o de comissões dos vendedores. Ele funciona, mais ou menos. Mas cada regra nova leva semanas, e cada mudança quebra alguma coisa.
Repare na linha do tempo. A maior parte do custo de um software não está em construir a primeira versão. Está em **manter**: corrigir, adaptar, operar, mudar, por anos.
Por isso, ser fácil de manter não é capricho. É requisito.

### 2. Os três pilares (≈ 1 min 10 s)

**TELA:** três cartões entram, um por vez, sobre o quadro de luz. "Operar": um painel com luzes verdes e um botão "publicar versão". "Simplificar": o emaranhado de fios vira três caixas com rótulo. "Evoluir": uma caixa nova ("regra de comissão por equipe") encaixa sem mexer nas outras.

**NARRAÇÃO:**
**Manutenibilidade** se divide em três pilares.
**Operar.** O time de operação consegue manter o sistema rodando? Dá para ver o que ele está fazendo, publicar uma versão nova sem medo e voltar atrás se der errado? Um sistema que só funciona enquanto alguém olha para ele é difícil de operar.
**Simplificar.** Existe a complexidade que vem do problema: comissão tem regras de verdade. E existe a complexidade **acidental**, que o código criou: atalhos, duplicações, nomes que mentem. A boa abstração esconde detalhe e tira a acidental. A ruim só muda o detalhe de lugar.
**Evoluir.** Quando o negócio muda, e ele sempre muda, quanto custa a mudança? Um sistema evoluível aceita regra nova num lugar só. No sistema de comissões, uma regra nova por equipe deveria ser uma peça nova, e não uma edição espalhada em seis arquivos.

### 3. Como saber que está piorando: os quatro sintomas (≈ 1 min 25 s)

**TELA:** uma checklist com quatro linhas, cada uma acendendo com o seu exemplo. "Rigidez: mudar o desconto mexe em 6 lugares." "Fragilidade: ajustei o frete, quebrou o pagamento." "Imobilidade: quero reaproveitar o cálculo de impostos, mas ele está grudado em tudo." "Viscosidade: o atalho é mais fácil que o jeito certo", com duas sub-etiquetas: "no desenho: 5 camadas para mexer" e "no ambiente: testes levam 40 min". Valores de exemplo.

**NARRAÇÃO:**
Existem quatro sintomas clássicos de um código que está apodrecendo. Os nomes vêm de um texto de Robert Martin, do ano dois mil.
**Rigidez:** uma mudança pequena obriga a mexer em muitos lugares. Mudar a regra de desconto mexe também no relatório financeiro e no e-mail desse relatório.
**Fragilidade:** você muda uma coisa e quebra outra, sem relação aparente. Ajustou o cálculo do frete, e pedidos começaram a ser cancelados, porque existia uma dependência escondida com o pagamento.
**Imobilidade:** você quer reaproveitar uma parte, como o cálculo de impostos, e descobre que ela está grudada em todo o resto.
**Viscosidade:** fazer do jeito certo dá mais trabalho do que fazer o atalho. Então o time faz o atalho, e o sistema piora a cada entrega. Ela tem duas formas: no desenho, quando o caminho certo pede mexer em cinco camadas; e no ambiente, quando rodar os testes leva quarenta minutos e o time passa a pular os testes.
Se você reconhece os quatro no seu sistema, ele já está doente faz tempo.

### 4. Transformar em requisito (≈ 1 min 5 s)

**TELA:** um cartão de requisito não funcional, no formato da aula 5.2: "Uma regra de comissão nova entra em produção em até 2 dias úteis, com teste automático." Ao lado, um gráfico pequeno com o tempo de cada mudança nos últimos meses, subindo. Embaixo, três mostradores pequenos: "tempo de entrega da mudança", "taxa de falha de mudança", "tempo para restaurar". Valores de exemplo.

**NARRAÇÃO:**
Como em todo requisito, manutenibilidade precisa de um número.
Por exemplo: uma regra de comissão nova entra em produção em até dois dias úteis, com teste automático. Agora dá para medir. Se o tempo de cada mudança vem subindo mês a mês, o sistema está ficando mais difícil de manter, mesmo que nenhum usuário tenha reclamado ainda.
Os outros pilares também viram número, e a pesquisa sobre times de software usa três bem conhecidos: o **tempo de entrega da mudança**, do código pronto até produção; a **taxa de falha de mudança**, quantas publicações precisaram de correção ou de voltar atrás; e o **tempo para restaurar** o serviço quando algo quebra.

### 5. O que você abre mão (≈ 40 s)

**TELA:** uma balança. Prato "manter fácil": "tempo para limpar", "testes", "revisão". Prato "abstrair demais": "camadas que ninguém usa". No meio, a regra da aula 0.5 numa etiqueta: "abstraia quando há IO que você não controla e duas implementações hoje".

**NARRAÇÃO:**
Manter fácil custa tempo agora: limpar, testar, revisar. Esse tempo disputa espaço com funcionalidade nova.
E existe o erro do outro lado: abstrair tudo "para o futuro" também cria complexidade acidental. A regra que usamos neste curso: crie a abstração quando ela embrulha algo que você não controla, como um banco ou um serviço de terceiros, e já tem duas implementações hoje. O substituto de teste conta como uma delas.

### 6. Da prática (≈ 1 min 25 s)

**TELA:** os quatro sintomas da checklist, agora lado a lado com uma palavra cada: "rigidez ↔ flexibilidade". O fio emaranhado do quadro de luz ganha uma tomada no meio: uma peça sai, outra entra. Depois, um comentário de revisão de código genérico: "isto aumenta a rigidez: a regra de desconto passa a viver em 3 lugares". Por fim, dois caminhos lado a lado: "atalho: 5 min" e "jeito certo: 2 h", e um gerador de código encurta o segundo para "jeito certo: 5 min" (valores de exemplo).

**NARRAÇÃO:**
Quem trabalha com isso descreve os quatro sintomas com casos assim, de desconto, frete e impostos, e insiste num ponto: código flexível é o oposto do rígido. É aquele em que dá para trocar uma peça por outra sem quebrar o que já existe.
E a doença quase nunca vem de uma decisão só. Vem de muitas entregas em que o atalho parecia inofensivo.
Dois usos práticos desses nomes. Primeiro, na revisão de código: "isto aumenta a rigidez, porque a regra de desconto passa a viver em três lugares" é uma crítica que dá para discutir; "não gostei" não é.
Segundo, a cura da viscosidade. Pedir disciplina funciona pouco. O que funciona é deixar o caminho certo mais barato que o atalho: um modelo pronto, um gerador de código, uma verificação automática que já vem configurada. Na nossa opinião, quando o time vive pegando atalho, o problema está no custo do caminho, não nas pessoas.

### 7. Aprofundando (≈ 5 min 35 s)

**TELA:** os três pilares do §2 encolhem para o canto. Entra o título "Aprofundando" e quatro rótulos: A1, A2, A3, A4.

**NARRAÇÃO:**
Até aqui, o básico: os três pilares, os quatro sintomas e a ideia de transformar manutenibilidade em requisito. Agora, quatro coisas: como medir os números de entrega com o que você já tem, como achar os sintomas no seu código, a diferença entre complexidade essencial e acidental, e como escrever um requisito que dá para medir.

#### A1 — Como medir os números de entrega com o que você já tem

**TELA:** dois registros lado a lado: o **histórico de versões** (`git log`, com a hora de cada commit e merge) e o **registro de publicações** (o log da esteira de CI/CD, aula 7.7). Três cartões entram, um por número:
- **Tempo de entrega da mudança** = hora em produção − hora em que o código ficou pronto → "merge segunda 10 h · produção quarta 16 h = 2 dias e 6 h"; embaixo, uma lista do mês ordenada com a **mediana** acesa e uma mudança parada duas semanas na ponta (aula 5.2)
- **Taxa de falha de mudança** = publicações que precisaram de correção urgente, voltar à versão anterior ou desligar o recurso ÷ total do mês → "3 de 40 = 7,5%"
- **Tempo para restaurar** = do **início do problema** (primeiro alerta, aula 7.6, ou primeira reclamação) até voltar ao normal; um X sobre "quando alguém começou a trabalhar"
Uma nota de canto: "data de criação no quadro do time = tempo de espera da ideia, não tempo de entrega".

**NARRAÇÃO:**
Para medir os números de entrega, você não precisa de ferramenta especial. Dois registros que quase todo time já tem bastam: o histórico de versões, com a hora de cada commit e de cada merge, e o registro de publicações da esteira, que diz quando cada versão entrou em produção.
**Tempo de entrega da mudança**: a hora em que a mudança entrou em produção, menos a hora em que o código ficou pronto. Merge na segunda às dez, em produção na quarta às dezesseis: dois dias e seis horas.
Não olhe uma mudança só. Junte as do mês e use a **mediana**, o valor do meio da lista ordenada. Uma mudança que ficou parada duas semanas puxa a média para cima sem dizer nada sobre as outras. É a mesma ideia do percentil da aula 5.2.
**Taxa de falha de mudança**: as publicações do mês que precisaram de correção urgente, de voltar à versão anterior ou de desligar o recurso, divididas pelo total. Três de quarenta: sete e meio por cento. Conte as três formas de dar errado, não só as voltas atrás.
**Tempo para restaurar**: do **início do problema**, o primeiro alerta ou a primeira reclamação, até o serviço voltar ao normal. Não conte a partir de quando alguém começou a trabalhar no problema. O usuário sofreu desde o início.
E um cuidado: a data em que a tarefa foi criada no quadro do time mede outra coisa, quanto tempo a ideia esperou na fila. É útil, mas não é o tempo de entrega, que começa quando o código fica pronto.

**TELA:** a capa genérica de um livro, "*Accelerate* · Forsgren, Humble e Kim · 2018 · programa DORA", e os quatro números: os três da aula + **frequência de publicação**. Um gráfico em que "velocidade" e "estabilidade" sobem juntas. Etiqueta: "faixas de referência mudam a cada ano: consulte o relatório mais recente".

**NARRAÇÃO:**
A pesquisa que popularizou esses números, o programa DORA, resumido no livro *Accelerate*, de dois mil e dezoito, usa **quatro** números: os três da aula e a **frequência de publicação**, quantas vezes o time publica por dia, semana ou mês.
O achado mais citado do livro: os times que entregam mais rápido não são os que mais quebram. Nos dados da pesquisa, velocidade e estabilidade andaram juntas.
Os relatórios anuais trazem faixas de referência por grupo de times. Elas mudam de um ano para outro. Então, consulte o relatório mais recente, em vez de decorar valores.

#### A2 — Como achar os quatro sintomas no seu código

**TELA:** uma tabela de três colunas, "Sintoma", "Sinal que dá para procurar", "Onde olhar", linha a linha:
- Rigidez · a mesma regra em muitos arquivos; uma mudança simples toca muitos arquivos · `grep -rn "desconto" src/` (ou peça a lista à IA); `git show --stat <commit>` das mudanças recentes daquela regra
- Fragilidade · defeito numa parte que a mudança não tocou · as correções urgentes e voltas atrás do A1: "qual mudança causou isso, e ela mexia aqui?"
- Imobilidade · para usar uma peça sozinha, precisa trazer muita coisa junto · chamar a peça num teste isolado; a lista de importações no topo do arquivo
- Viscosidade · o caminho certo custa muito mais que o atalho · cronometrar os testes e a publicação; contar as camadas que uma mudança simples atravessa
Embaixo, o exemplo: "'comissão em dobro no último dia do mês': em 5 arquivos · últimas mudanças tocaram 7, 6 e 9 arquivos → rigidez com número". Etiqueta: "ponto de partida da conversa, não nota".

**NARRAÇÃO:**
Os quatro sintomas não têm medida oficial, mas cada um deixa um sinal que dá para procurar. Use esses sinais para começar a conversa, não como nota.
**Rigidez**: a mesma regra aparece em muitos arquivos, e uma mudança simples toca muitos arquivos. Busque o nome da regra no código, com o `grep` da tela, ou peça a lista à IA. E o `git show` com a opção `--stat` mostra quantos arquivos cada mudança recente daquela regra tocou.
**Fragilidade**: um defeito aparece numa parte que a mudança não tocou. Olhe as correções urgentes e as voltas atrás, e pergunte para cada uma: qual mudança causou isso, e ela mexia aqui?
**Imobilidade**: para usar uma peça sozinha, você precisa trazer muita coisa junto. Tente chamar a peça num teste isolado. Quantas outras coisas, banco, configuração, outros módulos, você precisa criar só para chamar o cálculo de impostos? A lista de importações no topo do arquivo é o primeiro sinal.
**Viscosidade**: o caminho certo custa muito mais que o atalho. Do lado do ambiente, cronometre quanto leva rodar os testes e quanto leva uma publicação. Do lado do desenho, conte quantas camadas uma mudança simples atravessa.
Um exemplo: a regra "comissão em dobro no último dia do mês" aparece em cinco arquivos, e as três últimas mudanças nela tocaram sete, seis e nove arquivos. Isso é rigidez com número. E é uma crítica que dá para discutir numa revisão.

#### A3 — Complexidade essencial × acidental, com exemplo

**TELA:** um cartão "Fred Brooks · 'No Silver Bullet' · 1986" e duas colunas:
- **Essencial** (do problema): "comissão 5% até a meta, 8% acima, com teto por equipe"
- **Acidental** (criada pelo código): "a mesma regra copiada em 3 arquivos · `taxa`, `pct` e `comissaoVend` para o mesmo valor · campo `data` guardando reais"
Embaixo, a pergunta-teste: "o usuário perceberia se essa complexidade sumisse?" → "sim: essencial · não: acidental". Rodapé: "tirar a acidental; esconder a essencial atrás de uma boa abstração".

**NARRAÇÃO:**
A divisão entre complexidade essencial e acidental vem de um texto clássico de Fred Brooks, de mil novecentos e oitenta e seis.
**Essencial** é a complexidade do problema. Se a comissão é cinco por cento até a meta e oito acima dela, com teto por equipe, o código precisa ter essas regras. Não dá para tirar sem mudar o negócio.
**Acidental** é a que o código criou. A mesma regra copiada em três arquivos. O mesmo valor chamado de três nomes diferentes. Um campo chamado `data` que guarda um valor em reais.
Um teste rápido: o usuário perceberia se essa complexidade sumisse? Se a resposta é "sim, a regra dele deixaria de funcionar", é essencial. Se é "não, só o código ficaria mais claro", é acidental.
A meta não é ter código simples a qualquer custo. É tirar a acidental, e esconder bem a essencial atrás de uma boa abstração.

#### A4 — Como escrever um requisito de manutenibilidade que dá para medir

**TELA:** quatro partes que se preenchem (no espírito da aula 5.2):
1. **o que muda**: "uma regra de comissão nova", "uma publicação"
2. **o limite com número**: "em até 2 dias úteis", "menos de 10%"
3. **a condição**: "com teste automático", "sem janela de manutenção"
4. **como e quando se mede**: "mediana do mês, pelo registro de publicações"
A frase completa aparece: "A mediana do tempo entre o merge e a produção, medida por mês no registro de publicações, fica abaixo de 1 dia útil; e menos de 10% das publicações do mês precisam de correção urgente ou de voltar atrás." Depois, três frases riscadas: "o sistema deve ser fácil de manter" ✗ · "mudanças em até 2 dias" ✗ · "100% das publicações sem falha" ✗.

**NARRAÇÃO:**
Um requisito de manutenibilidade bom tem quatro partes, como o requisito não funcional da aula 5.2.
O que muda: uma regra de comissão nova, uma publicação. O limite, com número: em até dois dias úteis, menos de dez por cento. A condição: com teste automático, sem janela de manutenção. E como e quando se mede: a mediana do mês, pelo registro de publicações.
Junte tudo e a frase fica assim: a mediana do tempo entre o merge e a produção, medida por mês no registro de publicações, fica abaixo de um dia útil; e menos de dez por cento das publicações do mês precisam de correção urgente ou de voltar atrás.
E três versões que **não** servem.
"O sistema deve ser fácil de manter": é um adjetivo, sem número.
"Mudanças em até dois dias": não diz quais mudanças, nem como se mede. Uma mudança rápida num mês ruim já "cumpre".
"Cem por cento das publicações sem falha": é um número que ninguém consegue cumprir, e que leva o time a esconder falha.

### 8. Com a IA (≈ 1 min 20 s)

#### IA1 — o básico com a IA

**TELA:** um terminal com o Claude Code aberto, dentro do repositório do sistema de comissões (exemplo; qualquer assistente de IA serve). O pedido aparece em texto: "Antes de mudar qualquer coisa: liste todos os lugares onde a regra de comissão vive hoje, com arquivo e linha. Não edite nada." A resposta entra, curta (exemplo plausível):
- "`comissao/calculo.py:42` · `relatorios/mensal.py:118` · `api/vendas.py:77` · `emails/resumo.py:30`"
- "A mesma regra aparece em 4 arquivos; mudar o percentual exige editar os 4."
Ao lado, um cartão "confira" com três itens que ganham ✓ um a um: "não editou nada", "listou com arquivo e linha", "chamou o espalhamento de rigidez". Um quarto item, "você abriu dois dos arquivos para confirmar", fica piscando.

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. No curso, o exemplo é o Claude Code; qualquer assistente serve. A IA executa; quem julga é você.
Primeiro, o básico. Antes de pedir a mudança, peça a lista de todos os lugares onde a regra vive hoje, sem editar nada. É a medida da rigidez, e evita a cópia nova.
Confira com a aula. Ela não mexeu no código. Deu arquivo e linha. E disse o que isso significa: a mesma regra em quatro lugares é rigidez. Abra dois desses arquivos e confirme. A lista dela é um ponto de partida, não prova.

#### IA2 — aprofundando com a IA

**TELA:** o mesmo terminal. Novo pedido: "Calcule, pelo histórico do git e pelo registro de publicações, a mediana do tempo entre o merge e a produção no último mês e a taxa de falha de mudança. Depois, escreva o requisito de manutenibilidade nas quatro partes, e faça a mudança da regra de comissão num lugar só." A resposta (exemplo) entra; quatro trechos ganham ✗, com a correção ao lado:
- "tempo de entrega médio: 4,2 dias" ✗ "média puxada por uma mudança parada; use a mediana (A1)"
- "requisito: o sistema deve ser fácil de manter" ✗ "adjetivo sem número nem jeito de medir (A4)"
- "nova função `calcular_comissao_v2()` em `api/vendas.py`" ✗ "regra escrita de novo num lugar novo: a rigidez cresceu"
- "nova interface `IEstrategiaComissao` com uma implementação" ✗ "camada para um futuro que talvez não venha (§5)"

**NARRAÇÃO:**
Agora, aprofundando. Peça os números de entrega tirados do histórico, o requisito nas quatro partes e a mudança da regra num lugar só.
Na revisão, os erros típicos. Nos números: média no lugar da mediana, puxada por uma mudança que ficou parada duas semanas. No requisito: o adjetivo de sempre, "fácil de manter", sem limite nem jeito de medir.
E na mudança, dois erros opostos. O assistente escreve a regra de novo num lugar novo, em vez de reusar a que existe, e a rigidez cresce. Ou faz o contrário: cria camadas e interfaces com uma implementação só, para um futuro que talvez não venha. Rode de novo a lista do início: depois da mudança, a regra precisa viver em menos lugares, não em mais.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: manter é a maior parte do custo. Operar, simplificar e evoluir são requisitos, e os quatro sintomas avisam quando o sistema está piorando.
Na próxima aula: como mudar o formato do dado sem quebrar quem ainda usa o antigo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Para criar um tipo novo de comissão, o time precisa editar seis arquivos, e como os testes levam quarenta minutos, quase ninguém roda os testes antes de publicar. Quais dois sintomas aparecem aqui, e que número você acompanharia? *(→ §3, §4)*
2. Nos últimos cinco meses, a mediana do tempo de entrega de uma regra nova foi 1 dia, 1,5, 2, 3 e 4 dias; a taxa de falha de mudança foi 5%, 5%, 6%, 9% e 12%. O requisito é "regra nova em até 2 dias úteis". O que esses números dizem, e o que você faz? *(→ §4, A1)*
3. Reescreva "o sistema deve ser fácil de manter" como um requisito que dê para medir. *(→ §4, A4)*

<details><summary>Respostas</summary>

1. Rigidez (uma mudança pequena mexe em seis lugares) e viscosidade do ambiente (o jeito certo, rodar os testes, ficou caro, então o time pula) (§3). Números possíveis: o tempo de entrega da mudança e a taxa de falha de mudança (§4).
2. O sistema está ficando mais difícil de mudar e as mudanças estão quebrando mais: as duas linhas pioram juntas, e o requisito foi descumprido a partir do quarto mês, sem nenhum usuário reclamar (§4). A taxa de falha mais que dobrou. O próximo passo é procurar a causa com os sinais dos sintomas (A2): onde a rigidez ou a viscosidade cresceram (A1 explica de onde vêm esses números).
3. Por exemplo: "uma regra de comissão nova entra em produção em até dois dias úteis, com teste automático, medido pela mediana do mês no registro de publicações". O importante é ter o que muda, um número, a condição e como se mede (§4, A4).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Pegue um sistema em que você já mexeu (ou o seu projeto do curso). Para cada um dos quatro sintomas, escreva um exemplo real ou diga "não encontrei".
2. Escreva um requisito de manutenibilidade com número para esse sistema.
3. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para apontar no seu código o trecho com mais sinais de rigidez ou fragilidade. Antes de aceitar, confira você mesmo: abra o trecho, siga quem chama quem e diga se concorda e por quê.

## Frase-resumo

> **Manter é a maior parte do custo. Operar, simplificar e evoluir são requisitos, e os quatro sintomas avisam quando o sistema está piorando.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Manutenibilidade | o quanto é fácil manter um sistema rodando e mudar o que ele faz |
| Operabilidade | facilidade de manter o sistema rodando: ver o que acontece, publicar, voltar atrás |
| Complexidade acidental | complexidade criada pela solução, não pelo problema |
| Evolutividade | facilidade de mudar o sistema quando o negócio muda |
| Rigidez | uma mudança pequena obriga a mexer em muitos lugares |
| Fragilidade | uma mudança quebra algo sem relação aparente |
| Imobilidade | uma parte não pode ser reaproveitada porque está grudada no resto |
| Viscosidade | o atalho é mais fácil que o jeito certo, por causa do desenho ou do ambiente (testes e publicação lentos) |
| Tempo de entrega da mudança | quanto tempo uma mudança pronta leva até chegar em produção |
| Taxa de falha de mudança | a fração das publicações que precisou de correção ou de voltar atrás |
| Tempo para restaurar | quanto tempo o serviço leva para voltar ao normal depois de uma falha |
| Complexidade essencial | complexidade que vem do próprio problema (a regra de comissão de verdade); some só se o problema mudar |
| Frequência de publicação | quantas vezes por período o time coloca uma versão nova em produção; o quarto número da pesquisa DORA |
| Mediana | o valor do meio quando você ordena os números; metade fica abaixo, metade acima (não é puxada por um caso extremo, como a média) |
