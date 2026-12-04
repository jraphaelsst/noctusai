# Aula 0.4 — Não existe solução perfeita, existe trade-off

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 0 · Como pensar em sistemas |
| Duração-alvo | ~3,5 min de narração (≈ 500 palavras a ~140 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica qualquer escolha técnica dizendo o que ganha, o que perde e por quê, em vez de procurar "a melhor tecnologia". |
| Pré-requisito | Aulas 0.1 a 0.3 |
| Fontes (internas, não narradas) | DDIA cap. 1 (Twitter, pp. 9–11) · S2 K6, K7 · S3 insights I2-47, I2-58 |
| Aplicação de referência | WhatsApp (entrega rápida vs garantia) · Twitter/X (feed pré-calculado vs na hora), reais (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 30 s)

**TELA:** uma busca na internet: "qual o melhor banco de dados?". Os resultados se contradizem: "use X", "nunca use X", "Y é o melhor".

**NARRAÇÃO:**
Qual é o melhor banco de dados? Monólito ou microsserviços? Qual a melhor arquitetura?
Se você já pesquisou isso, achou respostas que se contradizem. E não é porque metade das pessoas está errada.
É porque a pergunta está errada.

### 2. O conceito: trade-off (≈ 1 min 30 s)

**TELA:** uma balança. Num prato, "o que eu ganho". No outro, "o que eu pago". Exemplos entram e equilibram a balança.

**NARRAÇÃO:**
Em arquitetura, toda escolha é uma troca. Em inglês: um **trade-off**.
Você ganha uma coisa e paga com outra.
Quer os dados sempre perfeitamente iguais em todos os lugares? Talvez o sistema fique mais lento, ou fora do ar quando a rede falhar.
Quer respostas mais rápidas? Talvez aceite mostrar um dado alguns segundos desatualizado.
Quer atender o mundo inteiro com velocidade? Vai pagar com mais complexidade para operar.
Por isso, o trabalho do arquiteto não é achar a solução perfeita. Ela não existe.
O trabalho é **escolher quais dores você aceita** em troca do que você precisa.
E a pergunta certa muda: não é "qual é a melhor tecnologia?". É: **qual problema eu estou resolvendo, e do que eu aceito abrir mão para resolver?**

### 3. Exemplo real: o feed do Twitter (≈ 2 min)

**TELA:** dois caminhos animados para o mesmo feed. Caminho 1: a pessoa abre o app e o sistema junta tweets de todo mundo que ela segue. Caminho 2: quando alguém tweeta, o tweet é copiado para a "caixa de entrada" de cada seguidor.

**NARRAÇÃO:**
Um caso clássico, com números publicados pelo próprio Twitter em 2012.
Os usuários postavam por volta de quatro mil e seiscentos tweets por segundo. Mas abriam o feed trezentas mil vezes por segundo.
Existiam dois jeitos de montar o feed.
**Jeito 1, trabalhar na leitura:** quando você abre o app, o sistema busca todo mundo que você segue, pega os tweets de cada um e junta tudo na hora. Postar é barato. Ler é caro.
**Jeito 2, trabalhar na escrita:** cada pessoa tem uma caixa de entrada pronta. Quando alguém posta, o tweet é copiado para a caixa de cada seguidor. Ler fica baratíssimo. Postar fica caro.
O Twitter começou no jeito 1 e não aguentou. Como as leituras eram muito mais frequentes que as postagens, mudou para o jeito 2.
Mas o jeito 2 tinha um preço: uma celebridade com trinta milhões de seguidores gera trinta milhões de cópias num único tweet.
A solução final foi **misturar**: jeito 2 para quase todo mundo, jeito 1 só para as celebridades.
Nenhum dos dois jeitos era o melhor. A resposta certa veio dos números do problema.

### 4. O que você abre mão (≈ 30 s)

**TELA:** a balança volta. No prato "o que eu pago", aparece o rótulo "explicar a escolha".

**NARRAÇÃO:**
E aqui o trade-off desta aula: pensar assim dá trabalho. Você não pode mais copiar a resposta de alguém.
Toda escolha precisa vir com a justificativa: o que eu ganho, o que eu pago e por que, neste problema, vale a pena.

### 5. Da prática (≈ 45 s)

**TELA:** alguém diz "vamos usar CQRS, é top!". Um balão de pergunta aparece por cima: "e você aceita os dados atrasarem?".

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: estude tecnologia para resolver problemas, não para colecionar nomes.
"Vamos usar essa arquitetura porque é moderna" não é motivo. Toda solução traz uma desvantagem nova junto.
Antes de adotar qualquer coisa, pergunte: qual dor isso traz, e eu estou disposto a viver com ela?
Se a resposta for "não sei", você ainda não está pronto para escolher.

### 6. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: não existe solução perfeita. Existe a troca certa para o seu problema, e quem decide são os números e os requisitos, não a moda.
Na próxima aula: o erro oposto, que é construir o que você ainda não precisa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. "Qual é o melhor banco de dados?" Por que essa pergunta não tem resposta?
2. No caso do feed de uma rede social, o que significa "fazer o trabalho na leitura" e "fazer o trabalho na escrita"?
3. Complete: uma escolha técnica só está bem justificada quando você diz o que ganha **e** ______.

<details><summary>Respostas</summary>

1. Porque "melhor" depende do problema: cada banco é bom numa coisa e paga um preço em outra.
2. Na leitura: montar o feed na hora em que a pessoa abre o app. Na escrita: montar o feed de cada seguidor já no momento em que alguém posta.
3. O que perde (o que você aceita sofrer).
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

Para cada escolha abaixo, escreva **o que se ganha** e **o que se paga**:

1. Guardar o número de curtidas num contador separado, em vez de contar as curtidas toda vez.
2. Mostrar o feed a partir de um cache, em vez de buscar no banco a cada abertura.
3. Enviar o e-mail de confirmação do pedido por uma fila, em vez de enviar na hora.

Bônus: pense numa escolha técnica que você já fez ou viu alguém fazer. Ela foi justificada com o que se ganhava **e** com o que se pagava?

## Frase-resumo

> **Não existe solução perfeita: existe a troca certa para o seu problema. Diga sempre o que ganha e o que paga.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Trade-off | a troca: ganhar uma coisa pagando com outra |
| Trabalhar na leitura | calcular o resultado na hora em que alguém pede |
| Trabalhar na escrita | calcular o resultado antes, no momento em que o dado chega |
| Fan-out | um evento que se multiplica em muitas operações (um tweet → milhões de cópias) |
