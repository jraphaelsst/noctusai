# Linha de design do curso System Design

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
| sucesso | `#4E9A47` | o ✓ de confirmação |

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

**Peças propostas (módulos 1–4, aguardando o dono)** — no JSON em `pecas_propostas`:

| Peça | Ícone | Cor proposta | Estreia |
|---|---|---|---|
| Cliente | tela (celular ou navegador) | `#3AA0D8` | 1.4 |
| Servidor (API) — rótulo "API" quando o foco é o contrato | caixa com `{ }` | `#8C6A3F` | 1.4 |
| DNS | catálogo de endereços | `#E0708A` | 1.5 |
| Rede | não é tile: linha cinza com o ponto de dado correndo | `#B8BEC7` | 1.4 |

Regras:
- **Uma peça nova entra no registro antes de ser desenhada**, com a aula de estreia, e a
  cor dela não pode colidir com o acento, o alerta ou outra peça. As próximas peças
  prováveis são servidor/API, balanceador, CDN, réplica e partição; cada uma ganha cor e
  ícone na primeira aula em que aparecer.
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
| 1.3 (2026-12-04) | folga de cps 1,10, frase-chave longa 56 px, rampa 10 ms e regra do corte (dissolve) no JSON | — (0.1 v3 e 0.2 v2.1 já seguem) |
| 1.2 (2026-12-04) | **0.2 v2 aprovada**; valores escolhidos no kit fixados no JSON; cartão em heavy; frase-chave 64 px; **legendas sincronizadas por palavra com teto derivado da fala** | 0.2 v2 → v2.1 (só legendas) · 0.1 v2 → v3 |
| 1.1 (2026-12-04) | **ritmo invertido** (decisão do dono): voz 1,10×, pausas aparadas até um teto, alvo de 165–185 ppm, entradas e fades de 0,25 s, nenhum quadro parado > 4 s | **0.1 v2 e 0.2 v1** (lentas: 130 e 128 ppm) → re-render com a narração existente, sem TTS |
| 1.0 (2026-12-04) | primeira versão: registro de peças, palco/faixa, escala tipográfica | **0.1 v2**: a animação usa o quadro inteiro (a legenda fixa cobre rótulos) e alguns tamanhos estão soltos → re-renderizar com o kit do curso, sem nova chamada de TTS · **0.2 v1**: tamanhos soltos (cosmético) |

Quando a linha mudar, some a versão, diga o que mudou e liste as aulas que ficaram fora.
O re-render reusa a narração já gerada: mudar o visual não gasta crédito de voz.
