# Aula 7.1 — Falha vs defeito: falhas vão acontecer

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~4,2 min de narração (≈ 727 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno separa defeito, erro e falha, classifica um defeito como de hardware, de software ou humano e diz como cada tipo é tratado. |
| Pré-requisito | Aula 0.3 (defeito × falha, primeira vez) · Aula 1.1 (bits e números no computador) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `fybymNqbzLg` (vídeo inteiro; [11:30–15:00] a conversão sem proteção e a decisão sem justificativa; [36:02] o código reaproveitado do Ariane 4) · Renato Augusto, YouTube `4WCYIdJxTQw` (vídeo inteiro; [08:00–09:00] a segurança que passou do hardware para o software) · Renato Augusto, YouTube `vFBUWtrzz48` [06:02–07:30] (Patriot) · DDIA cap. 1, "Reliability" (pp. 5–8: defeito × falha, hardware / software / humano, dez mil discos) · Relatório da comissão de inquérito do voo 501 do Ariane 5 (J. L. Lions, 1996) · Leveson e Turner, "An Investigation of the Therac-25 Accidents" (IEEE Computer, 1993) · GAO/IMTEC-92-26 (1992), Patriot em Dhahran · Avizienis et al. (2004), cadeia defeito → erro → falha · S3 insights: nenhum específico |
| Precisão (⚠) | Números refeitos das investigações oficiais, não do vídeo: Therac-25 com 6 acidentes conhecidos e 3 mortes; Patriot com registrador de **ponto fixo de 24 bits** (não "float"), deriva de ~0,34 s em 100 h e janela de rastreio deslocada ~687 m, 28 mortos; Ariane 5: o estouro foi o defeito, mas quem transformou o erro em falha foi a política de tratamento de exceção (desligar a unidade) e a interface (o computador de bordo leu o diagnóstico como dado de voo) |
| Aplicação de referência | Ariane 5 · Therac-25 · Patriot, reais (o mapa v2 substitui as "quedas públicas" genéricas; ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** um foguete genérico desenhado em traço de tinta sobe numa linha vertical. Um contador no canto: "T + 0 s … 37 s". No 37, o foguete vira de lado e some num traço na cor de alerta. Embaixo, o título: "4 de junho de 1996".

**NARRAÇÃO:**
Quatro de junho de mil novecentos e noventa e seis. Um foguete novo, o Ariane cinco, sobe no primeiro voo. Trinta e sete segundos depois, ele vira de lado e se destrói.
A causa costuma ser contada numa frase: um número não coube na variável.
Essa frase é verdadeira. Mas ela conta só um terço da história, e os outros dois terços são o assunto desta aula.

### 2. Defeito, erro e falha (≈ 1 min 30 s)

**TELA:** três quadros em sequência, ligados por setas, com os rótulos "defeito", "erro" e "falha". Quadro 1: uma linha de código genérica "converter(velocidade) → inteiro de 16 bits", sem nenhuma proteção em volta. Quadro 2: o número "velocidade" cresce até não caber na caixinha de 16 posições; a caixinha transborda na cor de alerta e aparece o rótulo "exceção". Quadro 3: duas caixas iguais "unidade de navegação A" e "unidade de navegação B" apagam juntas; uma terceira caixa "computador de bordo" recebe um cartão "diagnóstico" e o lê como "dado de voo"; o foguete vira. Uma moldura tracejada aparece entre o quadro 1 e o 3, com o rótulo "duas chances de conter".

**NARRAÇÃO:**
Para entender, separe três palavras que no dia a dia viram uma só.
O **defeito** é a causa: um bug, um disco que queima, uma configuração errada. No Ariane, o defeito era uma linha que convertia um número grande, a velocidade horizontal, para um inteiro de dezesseis bits, sem nenhuma proteção. O código vinha do Ariane quatro, um foguete mais lento, em que esse valor nunca ficava tão grande.
O **erro** é o estado errado lá dentro. No Ariane cinco, a velocidade cresceu bem mais rápido, o número não coube, e o programa levantou uma exceção.
A **falha** é o que quem usa o sistema vê: o serviço parou, ou entregou errado. E aqui está o ponto. A regra de tratamento dizia: deu exceção, desligue a unidade. A unidade reserva rodava o mesmo programa e já tinha desligado do mesmo jeito. Sem as duas, o computador de bordo leu a mensagem de diagnóstico como se fosse dado de voo e virou os motores até o limite.
Entre o defeito e a falha, houve duas chances de conter o estrago, e as duas foram perdidas.
Por isso, **sistema confiável não é o que não tem defeito. É o que impede o defeito de virar falha.** O nome disso é **tolerância a defeitos**.

### 3. Três origens, três tratamentos (≈ 1 min 40 s)

**TELA:** três colunas: "Hardware", "Software", "Humano". Na coluna Hardware, uma grade de 10.000 pontos cinza (valores de exemplo, como no livro), e um ponto por dia piscando na cor de alerta; embaixo, "tratamento: redundância". Na coluna Software, três caixas iguais caindo ao mesmo tempo, e um relógio "100 h ligado" com um ponteiro que se desloca aos poucos (Patriot); embaixo, "tratamento: testar no cenário novo, isolar, reiniciar, medir". Na coluna Humano, um painel com a mensagem "MALFUNCTION 54" e um dedo apertando "P" quatro vezes; embaixo, "tratamento: interface clara, recuperação rápida".

**NARRAÇÃO:**
Todo defeito vem de um de três lugares, e cada lugar pede um tratamento diferente.
**Hardware.** Disco, memória, fonte, cabo. Esses defeitos são aleatórios e, em geral, independentes. Mas em escala eles são constantes: com dez mil discos, algum queima praticamente todo dia. O tratamento é a **redundância**, que é o assunto da próxima aula.
**Software.** Aqui o defeito é sistemático: está em todas as cópias ao mesmo tempo. Foi o caso do Ariane. E foi o caso do sistema antimíssil Patriot, em mil novecentos e noventa e um. O relógio interno contava décimos de segundo, e um décimo não tem representação exata em binário. O erro era minúsculo, mas crescia com o tempo ligado. Depois de cem horas, o relógio estava um terço de segundo atrasado, a janela de rastreio se deslocou cerca de setecentos metros e um míssil não foi interceptado. Vinte e oito soldados morreram.
Contra software, redundância sozinha não basta. O que ajuda: testar com os dados do cenário novo, isolar processos, deixar cair e reiniciar, e medir em produção.
**Humano.** Em estudos com grandes serviços na internet, erro de configuração feito por pessoas aparece como a causa principal das quedas. O Therac vinte e cinco, uma máquina de radioterapia, mostra o lado perverso disso. Ela tirou as travas físicas das versões anteriores e confiou tudo ao software. Quando algo dava errado, o painel mostrava uma mensagem críptica, e os operadores tinham aprendido a apertar "prosseguir". Foram seis acidentes conhecidos e três mortes.
O tratamento: interfaces que tornam o certo fácil, ambientes de teste parecidos com o real, e voltar atrás rápido.

### 4. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato, "defeitos tolerados"; no outro, "custo: máquinas extras, testes, tempo". Ao lado, uma ficha com duas listas: "toleramos" e "não toleramos (e por quê)".

**NARRAÇÃO:**
Tolerar defeitos custa: máquinas a mais, testes mais longos, mais tempo de projeto. Ninguém tolera tudo.
Então a troca é escolher **quais** defeitos você vai tolerar, e escrever quais você decidiu não tolerar, com o motivo.

### 5. Da prática (≈ 50 s)

**TELA:** uma ficha de código com sete variáveis listadas; quatro ganham um escudo, três ficam sem nada. Ao lado, um balão vazio com o rótulo "por quê?". Depois, um carimbo "já voou dezenas de vezes" sobre uma caixa de código, e uma seta para um foguete maior.

**NARRAÇÃO:**
Quem estudou esses casos a fundo costuma tirar duas lições deles.
A primeira: no Ariane, a investigação achou sete conversões arriscadas. Quatro foram protegidas, três não, e não havia uma linha no código explicando por quê. Uma decisão sem justificativa escrita vira armadilha para quem vem depois.
A segunda: "esse código já funcionou" não é argumento. O código que funcionou num sistema carrega as premissas daquele sistema. Mudou a faixa de valores, mudou o risco.
E um cuidado nosso: esses casos circulam com números errados, até em bons vídeos. Os números desta aula vêm das investigações oficiais, porque é nelas que o detalhe está certo.

### 6. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o defeito é a causa, o erro é o estado errado, a falha é o que o usuário vê. Defeitos vão acontecer; o trabalho é impedir que virem falha.
Na próxima aula: redundância, e o dia em que ela falha junto.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. No Ariane 5, qual foi o defeito, qual foi o erro e qual foi a falha?
2. Por que defeitos de software são mais perigosos que defeitos de hardware num sistema com várias cópias?
3. Um colega sobe uma configuração errada e o site cai. Que tipo de defeito é esse, e qual tratamento reduz o estrago?

<details><summary>Respostas</summary>

1. Defeito: a conversão de um número grande para um inteiro de 16 bits, sem proteção. Erro: o número não coube e o programa levantou uma exceção. Falha: as unidades de navegação desligaram e o computador de bordo leu o diagnóstico como dado de voo, desviando o foguete.
2. Porque o mesmo defeito está em todas as cópias ao mesmo tempo: quando aparece, derruba todas juntas. Defeitos de hardware costumam ser independentes.
3. Humano. Ajudam: uma interface que dificulte o erro, um ambiente de teste parecido com o real e, principalmente, voltar atrás rápido.
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Pegue o clone (ou um app seu). Liste três defeitos possíveis: um de hardware, um de software e um humano.
2. Para cada um, escreva a cadeia em uma linha: **defeito → erro → falha que o usuário veria**.
3. Para cada um, escreva onde a cadeia poderia ser cortada e qual dos três tratamentos serve.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para "listar os modos de falha" de um trecho do seu código (por exemplo, a função que salva um pedido). Depois classifique você mesmo cada item como hardware, software ou humano, e risque o que a IA inventou sem base no código.

## Frase-resumo

> **Defeito é a causa, erro é o estado errado, falha é o que o usuário vê. Defeitos vão acontecer: o trabalho é impedir que virem falha.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Defeito (*fault*) | a causa: um bug, um disco que queima, uma configuração errada |
| Erro (*error*) | o estado errado dentro do sistema, causado por um defeito |
| Falha (*failure*) | o que quem usa vê: o serviço parou ou entregou errado |
| Tolerância a defeitos | projetar para que um defeito não vire falha |
| Defeito sistemático | defeito presente em todas as cópias ao mesmo tempo (típico de software) |
| Estouro (*overflow*) | valor grande demais para o espaço reservado a ele |
| Exceção | sinal de que algo deu errado durante a execução, que o programa precisa tratar |
