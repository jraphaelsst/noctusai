# Linha de design do curso System Design

> **v1.6, 2026-12-05: padrão de tela P22 "Com a IA" registrado (o bloco novo de toda aula).
> Aplicada por recomendação (dono avalia).**
> **v1.5, 2026-12-04: variantes "Função" e "Monólito modular" do Servidor (API) registradas.
> Aplicada por recomendação (o dono delegou; avalia depois).**
> v1.4, 2026-12-04: **peças dos módulos 1–4 promovidas, balanceador, variantes, cor de sucesso
> corrigida e padrões de tela. Aplicada por recomendação (o dono delegou; avalia depois).**
> v1.3, 2026-12-04, aprendida nas aulas 0.1 (v2) e 0.2 (v1). **Toda aula deste curso segue
> esta linha**, em lote ou sozinha, na primeira produção ou numa edição depois.
> Os valores exatos ficam em [`linha-de-design.json`](linha-de-design.json): o kit de
> produção **lê** esse arquivo e não copia os valores. Este documento explica o porquê de
> cada regra. Mudar a linha = mudar os dois arquivos no mesmo commit, subir a versão e
> listar as aulas que precisam ser re-renderizadas (§9).

## 1 · Identidade em uma frase

Fundo papel claro, tinta escura, **peças coloridas e fixas** para cada conceito de
arquitetura, tudo desenhado por código. Sem foto, sem marca real, sem música. A voz
explica num ritmo vivo, a tela se mexe o tempo todo e mostra o que acabou de ser dito. A
aula é dinâmica, nunca lenta nem parada; quem quer pensar pausa o player, e as checagens
interativas são as pausas de verdade.

## 2 · Cores

| Papel | Cor | Uso |
|---|---|---|
| fundo | `#F5F3EE` | papel claro, sempre |
| tinta | `#1F2A37` | texto e traço principal |
| cinza / cinza claro / linha | `#8A93A0` / `#C9CDD3` / `#B8BEC7` | texto secundário, peça apagada, ligações |
| acento | `#C2410C` | **o app do aluno** e a ênfase de texto; nunca é cor de peça |
| alerta | `#D23C3C` | só erro, risco ou custo |
| luz | `#F2C14E` | o dado em movimento (o ponto amarelo que corre entre as peças) |
| derivado | `#6B7684` | cópias e dados derivados, sempre com contorno tracejado |
| sucesso | `#208860` | o ✓ de confirmação (até a v1.3 era `#4E9A47`, a mesma cor da peça lote) |

**Checagem de cor nova (v1.4).** Uma cor só entra se tiver ΔE00 (CIEDE2000) ≥ 12 contra toda
cor da linha (papéis e peças), ≥ 8 nas simulações de deuteranopia e protanopia (Machado et
al., 2009) e contraste do glifo branco ≥ 4,5 num tile (≥ 3 numa marca pequena). O limiar 12
vem do par mais próximo que a linha já aceitava (acento × alerta, 11,8). Pares antigos abaixo
do limiar daltônico (lote × alerta, arquivos × derivado, busca × cinza) ficam como estão,
porque mudar re-renderiza aulas aprovadas; neles o ícone e o rótulo desambiguam.

## 3 · Peças: o vocabulário visual do curso

Uma **peça** é um conceito de arquitetura que volta em várias aulas. Ela tem um ícone, uma
cor e um rótulo, iguais do começo ao fim do curso, para que o aluno reconheça "o banco"
em qualquer aula sem ler.

| Peça | Ícone | Cor | Estreia |
|---|---|---|---|
| Banco de dados | cilindro | `#3B6FD8` | 0.1 |
| Cache | chip | `#E09A2D` | 0.1 |
| Busca | lupa | `#1F9E8F` | 0.1 |
| Fila | fila | `#7B5EA7` | 0.1 |
| Processamento em lote | lote | `#4E9A47` | 0.1 |
| Armazenamento de arquivos | pasta | `#B04A8E` | 0.2 |
| Cliente | tela (celular ou navegador) | `#3AA0D8` | 1.4 |
| Servidor (API) — rótulo "API" quando o foco é o contrato | caixa com `{ }` | `#8C6A3F` | 1.4 |
| DNS | catálogo de endereços | `#E0708A` | 1.5 |
| Rede | não é tile: linha cinza com o ponto de dado correndo | `#B8BEC7` (cor "linha") | 1.4 |
| Balanceador | garfo de setas (uma entrada, três saídas) | `#2F5D50` | 6.4 |

Cliente, Servidor (API), DNS e Rede eram propostas dos módulos 1–4 e entraram no registro na
v1.4. **Balanceador:** a candidata oliva `#7E7A22` foi rejeitada. Ela passa na visão normal
(ΔE00 14,9 contra o servidor), mas fica a 2,9 do alerta e a 3,6 do acento na deuteranopia, ou
seja, o balanceador pareceria um erro. O verde-petróleo `#2F5D50` tem ΔE00 mínimo de 16,6
(contra o sucesso novo; 22,4 contra o resto da linha), 14,6 na deuteranopia, 10,7 na
protanopia (contra o alerta) e contraste 7,5 com o glifo branco.

### Variantes (v1.4; v1.5 acrescenta Função e Monólito modular)

**Só papel novo vira peça nova.** Cópia, fatia ou modo de uma peça vira **variante**: mesma
cor e mesmo ícone-base, com um detalhe que muda. Assim a paleta só ganhou uma cor (o
balanceador).

| Variante | De | Detalhe | Estreia |
|---|---|---|---|
| Gateway | Servidor (API) | portão no glifo | 14.5 (antes aparece como Servidor (API); na 13.6, Servidor (API) com rótulo "roteador") |
| Worker / consumidor | Servidor (API) | engrenagem no glifo | 6.8 |
| Réplica | Banco de dados | contorno tracejado em cor "derivado" | 7.2 |
| Partição | Banco de dados | cilindro com uma fatia marcada e rótulo P0, P1… | 11.5 |
| CDN | Armazenamento de arquivos | pasta tracejada com um ponto de borda | 6.7 |
| Log / tópico | Fila | fileira de slots numerados (P12) | 13.2 |
| Função | Servidor (API) | tile menor com um raio no glifo | 14.1 (v1.5) |
| Monólito modular | Servidor (API) | compartimentos internos separados por uma linha de cerca | 9.4 (v1.5) |

Sem peça: o **broker** é a própria fila no centro da estrela (P4); o **evento** é o ponto de
dado com uma etiqueta de nome.

Regras:
- **Uma peça nova entra no registro antes de ser desenhada**, com a aula de estreia, e a
  cor dela passa pela checagem de cor (§2). Uma variante também entra no registro antes.
- Tile de 132 px com cantos de 30 px, glifo branco e rótulo de 27 px embaixo.
- **Peça apagada** (ainda não existe ou foi desligada): cinza claro, com o rótulo em cinza.
- Quando as cinco peças originais aparecem lado a lado, ficam na **linha de peças**
  (y = 330), na ordem banco, cache, busca, fila, lote.

## 4 · Tipografia

Avenir Next, desenhada a 2× e reduzida. Os tamanhos seguem uma escala fixa
(**24 · 27 · 30 · 40 · 56 · 64 px**):

| Uso | Tamanho e peso |
|---|---|
| frase grande / título de cena | 64 heavy |
| frase-chave (com palavras no acento) | 64 heavy (56 se passar de 2 linhas) |
| cartão | 40 heavy |
| texto secundário, número | 30 demi ou heavy |
| rótulo de peça | 27 demi |
| chip de seção, cabeçalho | 24 demi / 24 medium em cinza |
| nota ("valores de exemplo") | 24 itálico em cinza |

As aulas 0.1 e 0.2 ainda usam alguns tamanhos soltos (58, 60, 62 e 66 px). Daqui para a
frente, eles são arredondados para 56 ou 64.

**Todo texto na tela vem do roteiro.** Um número ilustrativo leva a nota "valores de
exemplo".

## 5 · Layout do quadro (1920 × 1080)

```
y=54   ┌ [chip da seção]                         Aula N.M · Título ┐  ← moldura
y=110  │                                                           │
       │                    PALCO (toda a animação)                │
y=790  ├───────────────────────────────────────────────────────────┤
       │              faixa de legenda (só no legendado)           │
y=940  │                     ▔▔ base da legenda ▔▔                 │
y=950  └───────────────────────────────────────────────────────────┘
       x=96                                                   x=1824  (zona segura)
```

- A animação **nunca** desce abaixo de y = 790. Assim a legenda fixa não cobre rótulo nenhum.
  Esse era o defeito da 0.1 v2, corrigido na 0.2.
- A moldura é igual em todas as cenas: o nome da seção num chip à esquerda e "Aula N.M ·
  Título" em cinza à direita.

## 6 · Movimento

- **Cada elemento entra na palavra em que é falado** (âncora por id de palavra). Nada
  aparece antes de ser dito.
- Entrada padrão: 0,25 s, sobe 18 px, escala de 0,94 para 1, ease-out.
- Troca de cena: fade de 0,25 s (limites de 0,2 a 0,4 s, nunca acima de 0,5 s).
- **Nenhum quadro fica parado mais de ~4 s.** Sempre há movimento contínuo e suave: o palco
  deriva ou cresce devagar (até 3% por cena), o ponto de dado corre, o próximo elemento
  entra na palavra dele.
- No máximo 3 piscadas por segundo. Sem zoom grande.
- Dado em movimento: o ponto "luz" (11 a 13 px) corre pela linha entre as peças.
- Ênfase: a peça "acende" (escala e anel), e as outras ficam apagadas.

## 7 · Legendas, voz, pausas e áudio

| Item | Regra |
|---|---|
| Legenda fechada | **sincronizada por palavra e gerada dos tempos finais** (depois da velocidade e do aparo): começa na primeira palavra do grupo e termina na última + 0,4 s. Texto verbatim, nada cortado para caber. Até 42 caracteres por linha, 2 linhas, de 0,83 a 7 s, intervalo 0 ou ≥ 1 s, nunca atravessa um corte. **O teto de velocidade de leitura é derivado da própria fala** (cps da fala × 1,10), não um número fixo: mudou a velocidade da voz, as legendas são regeneradas no mesmo render e seguem o ritmo. No player, acelerar o vídeo acelera voz e legenda juntas |
| Legenda fixa (só no `-legendado`) | 44 px medium, branca sobre caixa escura a 87%, centrada na faixa (base y = 940); some quando a mesma frase já está grande na tela |
| Voz | ElevenLabs "Eduardo - Streamer, Brazilian" (voz de banco), **uma chamada por aula** |
| Ritmo (dinâmico) | voz acelerada 1,10× com o tom preservado (sem nova chamada de TTS) e silêncios **aparados** até o teto: frase ≤ 0,30 s · fim de linha ≤ 0,45 s · depois de pergunta ≤ 0,60 s · troca de seção ≤ 0,80 s · antes de frase-chave ≤ 0,40 s · cauda 0,6 s · nunca abaixo de 0,12 s. Silêncio nunca é inserido. Alvo: 165 a 185 palavras por minuto, menos de 6:00 |
| Números na fala | por extenso no texto da narração (ex.: "novecentos e noventa e oito"), para a voz não errar a leitura; na tela, em algarismos |
| Áudio | −16 LUFS ±1, pico ≤ −1 dBTP, passa-altas de 75 Hz, sem música e sem efeitos |

## 8 · O que toda aula entrega

`aula-N.M.mp4` (limpo, com legenda fechada) · `aula-N.M-legendado.mp4` · `.srt` · `.vtt` ·
`capitulos.txt` (um capítulo por seção) · `pontos-de-pausa.json` (2 no meio + 1 no fim) ·
`spec.json` · `storyboard.md` · `relatorio.md` (medido) · `folha-de-contato.png` ·
`medicoes.ndjson`.

Esses arquivos ficam fora do git, em `_private-studies/system-design/producao/aula-N.M/`,
com cópia em `~/Downloads/aula-N.M-system-design/`. Na ficha técnica da aula fica a linha
"Produção (vídeo)" com a versão e as medições.

## 9 · Versão da linha e aulas a re-renderizar

| Versão | Mudança | Aulas fora da linha |
|---|---|---|
| 1.6 (2026-12-05) | aplicada por recomendação (dono avalia): padrão de tela **P22 "Com a IA"** para o bloco novo de toda aula (revisão de conteúdo v2.2 da GRADE); nenhuma peça nem cor nova | — pela linha nenhuma; **pela revisão de conteúdo, 0.1 v3 e 0.2 v2.1 mudaram de narração → nova produção com TTS** (voz de banco), e o re-render cosmético da 0.2 (v1.4) deixa de ser necessário |
| 1.5 (2026-12-04) | aplicada por recomendação (dono avalia), revisão de estrutura O7: variantes do Servidor (API) **Função** (tile menor, glifo de raio, estreia 14.1) e **Monólito modular** (compartimentos com linha de cerca, estreia 9.4); nenhuma cor nova | — (nenhuma aula produzida usa essas variantes) |
| 1.4 (2026-12-04) | aplicada por recomendação (dono avalia): Cliente, Servidor (API), DNS e Rede promovidas; peça Balanceador `#2F5D50`; variantes (gateway, worker, réplica, partição, CDN, log); **sucesso `#4E9A47` → `#208860`** (colidia com a peça lote); checagem de cor; padrões de tela P1–P21 + lista "evitar" | **0.2 v2.1**: o ✓ e a borda da pílula "alguns segundos de atraso" usam a cor sucesso → re-render cosmético, sem TTS. 0.1 v3 não usa a cor sucesso (só a peça lote, que não mudou): segue na linha |
| 1.3 (2026-12-04) | folga de cps 1,10, frase-chave longa 56 px, rampa 10 ms e regra do corte (dissolve) no JSON | — (0.1 v3 e 0.2 v2.1 já seguem) |
| 1.2 (2026-12-04) | **0.2 v2 aprovada**; valores escolhidos no kit fixados no JSON; cartão em heavy; frase-chave 64 px; **legendas sincronizadas por palavra com teto derivado da fala** | 0.2 v2 → v2.1 (só legendas) · 0.1 v2 → v3 |
| 1.1 (2026-12-04) | **ritmo invertido** (decisão do dono): voz 1,10×, pausas aparadas até um teto, alvo de 165–185 ppm, entradas e fades de 0,25 s, nenhum quadro parado > 4 s | **0.1 v2 e 0.2 v1** (lentas: 130 e 128 ppm) → re-render com a narração existente, sem TTS |
| 1.0 (2026-12-04) | primeira versão: registro de peças, palco/faixa, escala tipográfica | **0.1 v2**: a animação usa o quadro inteiro (a legenda fixa cobre rótulos) e alguns tamanhos estão soltos → re-renderizar com o kit do curso, sem nova chamada de TTS · **0.2 v1**: tamanhos soltos (cosmético) |

Quando a linha mudar, some a versão, diga o que mudou e liste as aulas que ficaram fora.
O re-render reusa a narração já gerada: mudar o visual não gasta crédito de voz.

## 10 · Padrões de tela (v1.4; v1.6 acrescenta P22)

Padrões que os roteiros usam nos blocos TELA. Descrevem a forma, não o conteúdo; tudo é
desenhado com as nossas peças, cores e o ponto de dado. Origem e aulas de cada um:
`MAPA-DE-NECESSIDADES.md` §4.1.

| # | Padrão | Em uma frase |
|---|---|---|
| P1 | Um quadro que cresce | um desenho só, "arquitetura atual"; peças paradas no lugar, uma nova por passo |
| P2 | Halo de gargalo que se move | a peça saturada ganha halo de alerta; com a solução, o halo pula para a próxima |
| P3 | Mesmo molde, N variantes | desenho base fixo; só a parte que muda se mexe |
| P4 | Antes/depois com posições fixas | mesmas peças nos mesmos lugares; só as ligações mudam |
| P5 | A mesma tabela, uma mudança por quadro | a tabela ganha uma coluna ou muda uma célula por quadro |
| P6 | Estrutura anotada por partes | uma string ou um número dividido em pedaços coloridos, com seta |
| P7 | Lado a lado de estados | dois ou três estados do mesmo objeto, com o que muda aceso |
| P8 | O ponto que sempre vai ao mesmo destino | o ponto de dado escolhendo um nó por algoritmo |
| P9 | Linha do tempo com etiquetas de horário | eventos numa linha horizontal; é o nosso trace |
| P10 | Altura do cartão como custo | dois cartões; a altura é o custo, sem números |
| P11 | Linha com o ponto de não retorno | passos numa linha, pivô aceso, desfazer à esquerda, retry à direita |
| P12 | Fileira de slots numerados | log como posições numeradas com o ponteiro de cada consumidor |
| P13 | Linhas de vida | cliente e servidor como duas verticais, mensagens como setas |
| P14 | Marca de falha com nome | ✗ grande em alerta sobre a seta que falhou, com o nome do erro |
| P15 | Trilho de etapas | as etapas do roteiro de entrevista numa faixa no topo |
| P16 | Lista de problemas do desenho ingênuo | lista numerada de problemas riscados conforme o desenho melhora |
| P17 | LOCAL × REMOTO | quadro dividido: cópia local tracejada × fonte da verdade no servidor |
| P18 | Régua de consistência | régua disponível ↔ consistente com ONE / QUORUM / ALL |
| P19 | A escada de degraus | cada degrau é uma solução com o seu custo; a aula sobe do primeiro |
| P20 | Moldura de transação | retângulo tracejado em volta do que entra na mesma transação |
| P21 | Anel de contagem regressiva | anel em volta da peça que esvazia até zero (TTL, reserva) |
| P22 | Com a IA: pedido e conferência | dois cartões lado a lado, "peça à IA" (o pedido) e "confira" (os 1–3 erros típicos, acesos um por vez); variante: uma janela de chat genérica, sem marca, com a resposta da IA e marca de falha (P14) nas linhas com problema, ao lado da correção. A IA é o tile neutro "IA", nunca o logo de um produto |

**Evitar:** logo ou tela real de produto; foto de arquivo; recorte de pessoa real (a
"celebridade" vira um tile genérico de usuário-estrela); cartão escuro com palavra em
vermelho (no papel claro, o equivalente é o título em tinta); o diagrama de três círculos
"escolha 2 de 3" do CAP; emoji de fogo (vira o halo de alerta do P2).
