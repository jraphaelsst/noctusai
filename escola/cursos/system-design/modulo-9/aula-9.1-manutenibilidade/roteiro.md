# Aula 9.1 — Manutenibilidade: operar, simplificar, evoluir

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 9 · Evolução: mudar sem quebrar |
| Duração-alvo | ~4,8 min de narração (≈ 834 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica por que simplicidade e capacidade de evoluir também são requisitos: separa os três pilares da manutenibilidade (operar, simplificar, evoluir), reconhece os quatro sintomas de um código apodrecendo e escreve um requisito de manutenibilidade que dá para medir (incluindo tempo de entrega da mudança e taxa de falha de mudança). |
| Pré-requisito | Aula 0.5 (KISS e YAGNI) · Aula 5.2 (requisitos funcionais e não funcionais) |
| Fontes (internas, não narradas) | DDIA cap. 1 ("Maintainability": operabilidade, simplicidade, evolutividade; complexidade acidental; a maior parte do custo de software está na manutenção) · Robert C. Martin, "Design Principles and Design Patterns" (2000: rigidez, fragilidade, imobilidade, viscosidade) · E1, vídeo `E1:V46` [01:00–07:31] (os quatro sintomas com exemplos de desconto, frete e impostos) · E1, vídeo `E1:V45` [03:01–03:31] (flexibilidade como o oposto da rigidez) · S3 insight I1-57 · pesquisa DORA / *Accelerate* (Forsgren, Humble e Kim, 2018: tempo de entrega da mudança, taxa de falha de mudança, tempo para restaurar) · caixa de ferramentas do estudo do especialista, item 38 (vocabulário de apodrecimento para revisão; curar viscosidade tornando o caminho certo o barato) · decisão §2 #37 do mapa (abstrair quando há IO que não controlamos e duas implementações hoje) |
| Aplicação de referência | o sistema interno de comissões de uma empresa, que ninguém quer tocar (simulado; ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): viscosidade do desenho × do ambiente (como no texto de Martin); três números de entrega (tempo de entrega da mudança, taxa de falha de mudança, tempo para restaurar); os sintomas como vocabulário de revisão; curar a viscosidade deixando o caminho certo barato; bloco novo "Com a IA"; teste reescrito com cenários |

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

### 7. Com a IA (≈ 35 s)

**TELA:** um cartão "peça à IA": "antes de mudar esta regra, liste todos os lugares onde ela vive hoje". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "a regra copiada para um sétimo lugar, em vez de reusar a que existe? ✗" e "interface e fábrica com uma implementação só, 'para o futuro'? ✗".

**NARRAÇÃO:**
Com a IA, antes de pedir a mudança, peça a lista de todos os lugares onde a regra vive hoje. É a medida da rigidez, e evita a cópia nova.
E confira dois erros comuns. O assistente escreve a regra de novo num lugar novo, em vez de reusar a que existe, e a rigidez cresce. Ou faz o contrário: cria camadas e interfaces com uma implementação só, para um futuro que talvez não venha.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: manter é a maior parte do custo. Operar, simplificar e evoluir são requisitos, e os quatro sintomas avisam quando o sistema está piorando.
Na próxima aula: como mudar o formato do dado sem quebrar quem ainda usa o antigo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Para criar um tipo novo de comissão, o time precisa editar seis arquivos, e como os testes levam quarenta minutos, quase ninguém roda os testes antes de publicar. Quais dois sintomas aparecem aqui, e que número você acompanharia?
2. "Mudei o cálculo do frete e o pagamento parou de funcionar." Qual dos quatro sintomas é esse?
3. Reescreva "o sistema deve ser fácil de manter" como um requisito que dê para medir.

<details><summary>Respostas</summary>

1. Rigidez (uma mudança pequena mexe em seis lugares) e viscosidade do ambiente (o jeito certo, rodar os testes, ficou caro, então o time pula). Números possíveis: o tempo de entrega da mudança e a taxa de falha de mudança.
2. Fragilidade: uma mudança quebra algo sem relação aparente, por uma dependência escondida.
3. Por exemplo: "uma regra de comissão nova entra em produção em até dois dias úteis, com teste automático". O importante é ter um número e um jeito de medir.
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
