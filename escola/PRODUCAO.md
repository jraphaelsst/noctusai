# Produção de aulas — o padrão para produzir uma aula, em lote ou sozinha

> v1, 2026-12-04, aprendido no piloto (System Design, aulas 0.1 e 0.2). Vale para todo
> curso da escola. As regras de **o que** a aula tem estão em `METODOLOGIA.md` §6; este
> arquivo diz **como** produzir, para que a centésima aula saia igual à primeira, e para
> que uma aula editada daqui a um ano volte com a mesma cara.

## 1 · Três camadas, cada uma com o seu lugar

| Camada | O que é | Onde fica | Muda quando |
|---|---|---|---|
| **Linha de design do curso** | cores, peças, tipografia, layout, movimento, legenda, voz, áudio | `cursos/<curso>/LINHA-DE-DESIGN.md` + `linha-de-design.json` (no git) | o dono aprova uma mudança; sobe a versão |
| **Kit de produção do curso** | o código que desenha, espaça, legenda, renderiza e mede; lê o JSON da linha | `_private-studies/<curso>/producao/_kit/` (fora do git, junto da mídia) | uma aula precisa de um desenho novo que outras vão usar |
| **Pasta da aula** | o roteiro congelado (sha256), a narração, o `cenas.py` (só as cenas desta aula), as saídas e o relatório | `_private-studies/<curso>/producao/aula-N.M/` | a aula é produzida ou editada |

**A regra que evita a deriva:** a pasta da aula tem **só as cenas daquela aula**. Cores,
peças, fontes, layout, regras de legenda, espaçamento e áudio vêm da linha (JSON) e do
kit. Copiar o kit para dentro da aula e editar ali é como a 0.1 e a 0.2 nasceram, e é
exatamente o que fez a 0.2 ganhar seis tamanhos de fonte soltos. Isso não se repete.

## 2 · O fluxo de uma aula (cada passo tem uma saída que se pode conferir)

| # | Passo | Saída | Checagem |
|---|---|---|---|
| 1 | **Congelar o roteiro** | `roteiro-N.M.md` + sha256 | o sha bate com o roteiro do repositório |
| 2 | **Extrair a narração** | `narracao.txt` (só os blocos NARRAÇÃO) | nada de ficha, teste, exercício ou glossário |
| 3 | **Peças novas?** | lista das peças que a aula usa | toda peça está no registro da linha; uma peça nova é registrada **antes** (cor + ícone + estreia) |
| 4 | **Voz: uma chamada de TTS** | `aula-N.M-narracao.mp3` + timings | a voz da linha; falhou → parar e relatar, sem repetir em loop |
| 5 | **Ritmo** | narração acelerada e aparada + timings | velocidade e tetos de pausa da linha; nada de silêncio inserido; corte em ≤ −60 dBFS; ppm medido dentro do alvo |
| 6 | **Storyboard** | `storyboard.md`: uma cena por bloco TELA, cada batida ancorada a um id de palavra | todo texto de tela está no roteiro |
| 7 | **Cenas** | `cenas.py` usando só sprites do kit | sem cor, fonte ou tamanho fora da linha |
| 8 | **Prévia** | quadros-chave + folha de contato | olho humano (ou agente) confere a folha antes do render completo |
| 9 | **Legendas** | `.srt` / `.vtt`, gerados dos tempos finais (sempre depois do passo 5) | checagem de sincronia (cada legenda a ≤ 0,05 s das suas palavras) + 0 violações das regras da linha |
| 10 | **Render + áudio** | `aula-N.M.mp4` + `-legendado.mp4` | LUFS, pico, duração e ritmo **medidos** |
| 11 | **Capítulos e pausas** | `capitulos.txt`, `pontos-de-pausa.json` | 1 capítulo por seção; 2 pausas no meio + 1 no fim |
| 12 | **Relatório** | `relatorio.md` com tabela medida e itens para o dono ouvir | nenhum número sem medição |
| 13 | **Registrar** | ficha da aula (linha "Produção (vídeo)") + tabela do módulo | mesmo commit para os dois |
| 14 | **Entregar** | cópia em `~/Downloads/aula-N.M-<curso>/` | — |

## 3 · Produção em lote

1. **Antes do lote:** a linha de design está na versão atual, e o kit lê essa versão.
   Liste as peças novas de **todas** as aulas do lote e registre-as de uma vez, para que
   duas aulas não inventem cores diferentes para a mesma peça.
2. **Ordem:** uma aula-guia primeiro (a mais variada do lote), revisada pelo dono pela
   folha de contato. Depois o resto em paralelo, **um agente por aula**, cada um escrevendo
   só na pasta da própria aula.
3. **Quem pode mexer no kit:** um agente só (ou o orquestrador). Um agente de aula que
   precisa de um desenho novo o desenha dentro do `cenas.py` dele e diz isso no relatório;
   o orquestrador promove o desenho para o kit depois, quando uma segunda aula precisar
   dele (regra N=2).
4. **Créditos de voz:** some os caracteres do lote e confira o saldo antes de começar (a
   0.2 gastou cerca de 3,5 mil caracteres).
5. **Revisão:** o dono recebe uma folha de contato por aula e uma tabela única com as
   medições do lote (duração, ppm, LUFS, pico, violações de legenda).

## 4 · Editar ou acrescentar uma aula depois

| Mudou | Refazer | Não refazer |
|---|---|---|
| só o visual ou o ritmo (linha nova, cena corrigida, velocidade) | passos 5–12 | chamada de TTS (reusa a narração gerada) |
| texto de tela sem mudar a fala | passos 6–12 | voz |
| a fala (o roteiro mudou) | **passos 1–14 inteiros**: nova narração, sem emendar trechos de voz | — |
| aula nova no meio do curso | fluxo inteiro; a numeração e os capítulos do módulo são atualizados | — |

Cada nova versão de vídeo ganha um número (v1, v2...) na ficha, e o relatório diz o que
mudou em relação à anterior.

## 5 · Lições do piloto que viraram regra

- **0.1:**
  - o roteiro estima mal a duração; a duração real sai da narração gerada mais as pausas;
  - legenda de 1 linha queimada no vídeo gerou 72 violações; 2 linhas com legenda fechada
    gerou 2;
  - a legenda fixa cobria rótulos → foi criada a faixa abaixo do palco.
- **0.2:**
  - um agente produziu a aula inteira em paralelo, a partir do kit da 0.1, sem ajuda;
  - o kit copiado acumulou deriva (6 tamanhos de fonte soltos, uma peça nova sem registro
    central), e daí nasceram o JSON da linha e o kit único;
  - suprimir a legenda fixa quando a frase-chave já está grande na tela evita texto
    duplicado;
  - **pausas longas deixaram a aula lenta e parada (0.1 v2 a 130 ppm, 0.2 v1 a 128).
    O dono inverteu a regra:** voz 1,10×, pausas aparadas até um teto, alvo de 165–185
    ppm e movimento contínuo na tela. A pausa para pensar é a checagem interativa, não o
    silêncio no vídeo;
  - um número enviado em algarismos ("998") arrisca leitura errada, então números vão
    por extenso no texto da narração;
  - o primeiro ponto de pausa caiu em 88 s porque só havia uma troca de seção entre o
    conceito e o exemplo. Ao escrever um roteiro, as seções são distribuídas de modo a
    dar uma checagem a cada 1,5–2,5 min.
- **0.2 v2 (aprovada):** a 175 ppm a própria fala passa de 17 caracteres/s, então o teto
  fixo da Netflix gerava 16 "violações" que só se resolviam cortando palavras. O dono
  pediu a correção na raiz: legenda sincronizada por palavra, gerada dos tempos finais,
  com teto derivado da fala. Mudar a velocidade regenera as legendas no mesmo render.

Uma lição nova entra aqui com a aula de onde veio. Se mudar o padrão, sobe a versão.
