# Módulo 00 — Antes de começar: como estudar este curso

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | antes do Nível 1 (para todos os alunos, inclusive quem vai pular níveis pela prova) |
| Objetivo do módulo | Ao final, o aluno sabe como o curso funciona (níveis, formato da aula, teste opcional, prova de nível), escolheu o seu **projeto-espinha**, sabe estudar sem travar com uma IA como tutora ("explique antes de aceitar"), sabe em que ordem procurar as fontes e como questionar um especialista, e sabe o que cada papel decide num sistema. |
| Pré-requisito | nenhum |
| Aulas | 3 |
| Duração total de narração | ≈ 33,5 min de roteiro, sem teto por aula (soma das fichas: 1.977 + 1.844 + 2.038 = 5.859 palavras a ~175 palavras/min), mais as pausas de interação; nenhuma aula produzida nesta fase (só conteúdo, decisão do dono 2026-12-15) |
| Aplicações de referência | o próprio curso e a escola (00.1) · o aluno com uma IA tutora no próprio projeto (00.2) · venda de ingressos de um show grande e o checkout de um e-commerce (00.3) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | canal do especialista (E1) (vídeos de estudo, carreira e papéis; ver "Fontes do especialista (E1)") · S3 insights I1-01 a I1-13 (I1-03 entra na 00.2 em 2026-12-05), I1-92, I2-01 a I2-07, I2-79 · pesquisa sobre aprendizagem: Roediger e Karpicke (2006), Cepeda et al. (2006), Dunlosky et al. (2013) · `../../../METODOLOGIA.md` §0–§4 |
| Fio condutor | o **projeto-espinha** do aluno (tile na cor de acento, que a linha de design reserva para "o app do aluno"): nasce na 00.1, ganha um jeito de ser estudado na 00.2 e os primeiros requisitos na 00.3 |
| Próximo módulo | 0 · Como pensar em sistemas |
| Status | roteiros v0 das 3 aulas prontos (2026-12-04), revisados e enriquecidos em 2026-12-05 (aplicada por recomendação, dono avalia); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [00.1](aula-00.1-como-este-curso-funciona/roteiro.md) | Como este curso funciona | três níveis (17 módulos + o 00), formato da aula com o bloco "Com a IA", teste opcional, prova de nível; o projeto-espinha; com IA, qualquer IA; a IA infla o projeto | ~11,3 min | v0 | não produzida |
| [00.2](aula-00.2-como-estudar-sem-travar/roteiro.md) | Como estudar sem travar | necessidade primeiro; fazer, quebrar, seguir em frente; prática de recuperação, repetição espaçada e ilusão de fluência; ordem das fontes e material pelo momento; "explique antes de aceitar"; a IA como tutora (pista, não resposta; conferir na fonte) | ~10,5 min | v0 | não produzida |
| [00.3](aula-00.3-os-papeis-dev-arquiteto-de-software-e-de-solucoes/roteiro.md) | Os papéis: dev, arquiteto de software, arquiteto de soluções | funcionais × não funcionais (atributos de qualidade, sempre com número); a fila de espera virtual; baixo × alto nível; arquitetura é habilidade, não cargo; como questionar um especialista; certificação como nota lateral; requisito × solução com a IA | ~11,6 min | v0 | não produzida |

## Termos que o módulo introduz

nível · prova de nível · teste da aula · checagem · Da prática · Com a IA · projeto-espinha · assistente
de IA · prática de recuperação · repetição espaçada · ilusão de fluência · documentação oficial · blog de
engenharia · IA tutora · "explique antes de aceitar" · fundamentos · requisito funcional ·
requisito não funcional (atributo de qualidade) · fila de espera virtual · dev · arquiteto de software · arquiteto de soluções · design de
baixo nível · design de alto nível · certificação de nuvem. A definição de cada um está no
glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: o **projeto-espinha** (G14, decisão #9 do mapa v2) nasce na 00.1. Os clones continuam como casos das aulas práticas; o projeto-espinha é do aluno e ganha uma capacidade por módulo, no exercício da última aula de cada módulo. O Módulo 16 é o redesenho dele.
- 2026-12-04: o "projeto impossível" do especialista (um projeto enorme, muito acima da capacidade do aluno) entra **ajustado**: o projeto pode ser grande na ambição, mas **uma peça só entra com o problema que ela resolve**; se o problema não existe, o aluno o fabrica (carga de teste, registros fictícios, instância derrubada) e a peça entra com um número. É a regra que concilia a ideia dele com a aula 0.5 (YAGNI).
- 2026-12-04: IA no curso (METODOLOGIA §0 e decisão #40): a aula mostra o Claude Code e sempre diz "ou a IA que você usa"; a regra ensinada é **"explique antes de aceitar"** (explicar e prever cada decisão da IA; teste ou conta no papel para conferir). As opiniões do especialista sobre IA como muleta não entram; entra só o ponto técnico de que o valor passou da execução para o julgamento (00.1).
- 2026-12-04: **O1, exemplo do projeto-espinha na 00.1** (aplicada por recomendação (dono avalia)): a tela e o exercício da 00.1 mostram "loja (exemplo)", o padrão do curso (a loja do aluno), no lugar da "agenda de clínica". A narração da 00.1 mudou só numa frase e foi recontada (847 palavras, igual à anterior). A agenda de clínicas continua no Módulo 16 como contraste de propósito (ver a decisão no README do Módulo 16).
- 2026-12-04: **projeto-espinha, escada canônica** (revisão de estrutura): a tabela de capacidades deste README foi trocada por um ponteiro para `../APLICACOES-DE-REFERENCIA.md`; o exercício da 00.3 fecha o passo do módulo com o chute do número de usuários.
- 2026-12-04: **flags de precisão ensinados** (⚠ do mapa v2):
  - 00.2: a "pirâmide de aprendizagem" com porcentagens não tem base em pesquisa; a aula ensina prática de recuperação e repetição espaçada (as duas técnicas de maior utilidade na revisão de Dunlosky et al., 2013). A curva do "monte" atribuída a Dunning-Kruger não é citada. O papel do sono aparece só como "ajuda a consolidar a memória", sem atribuir o aprendizado à potencialização de longo prazo "durante o sono".
  - 00.3: o número de 85% do sucesso vindo de habilidades com pessoas é tratado como mito (levantamento de opiniões de 1918, sem medição); o conselho "comunicação importa" fica. O caso vira a lição de como questionar um especialista.
  - 00.3: "arquiteto de software = baixo nível, de soluções = alto nível" é ensinado como convenção útil, com o aviso de que, em entrevista, "design de baixo nível" costuma ser modelagem de classes.
- 2026-12-04: a **ordem das fontes** ensinada ao aluno é: a aula → documentação oficial (para ferramentas) → livros e blogs de engenharia (para profundidade). A IA é tutora, não fonte: o que ela afirma de importante se confere na documentação. Para questionar um especialista, três perguntas: em que contexto vale, a que carga (medida) responde, qual o custo (regra §6.1 do mapa v2).
- 2026-12-04: certificação entra como **nota lateral** narrada de 20 s na 00.3 (decisão #41 do mapa v2), sem número de dias de estudo; nuvem continua no Módulo 14.
- 2026-12-05: **revisão de conteúdo e enriquecimento** (aplicada por recomendação, dono avalia). Bloco **"Com a IA"** (≈ 30–45 s, entre o Da prática e o Fechamento) nas 3 aulas; no Módulo 00 ele é sobre **estudar e decidir com IA**, não sobre erros de código: 00.1, a IA infla o projeto e concorda com você; 00.2, três pedidos de tutora (perguntas sem resposta, só uma pista, apontar o que falta) e os dois erros (resposta pronta; afirmação sem fonte e concordância); 00.3, a IA inventa números e confunde requisito com solução. A 00.1 também passa a citar o bloco no formato da aula. Correção: a 00.1 dizia "dezessete módulos, contando este"; são dezessete nos três níveis, mais o 00. Acréscimos: ilusão de fluência e material pelo momento (I1-03) na 00.2; atributos de qualidade, requisito só com número e a fila de espera virtual na 00.3. Testes reescritos em cenários. Narração do módulo: 2.335 → 2.811 palavras.
- 2026-12-15: **revisão 2, destrinchar antes de perguntar** (skill `escola-conteudo-e-perguntas`; METODOLOGIA §2 e §3, item 11). Cada aula ganhou `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, banco com gabarito e erro típico, conferência nos dois sentidos): 00.1 com 10 perguntas, 00.2 com 10, 00.3 com 10. Cada roteiro ganhou a seção "Para aprofundar (leitura, fora do vídeo)": 00.1 A1–A3 (teste, ponteiros e prova de nível; fabricar o problema com número; o tamanho certo do projeto-espinha), 00.2 A1–A4 (o experimento reler × lembrar; montar a revisão espaçada; o roteiro para quando travar; conferir na documentação oficial), 00.3 A1–A5 (percentil; disponibilidade em minutos; a fila virtual, a conta e o caso de 2022; os atributos de qualidade; comprar ou construir). Teste da aula mantido nas 3 aulas, agora com o ponteiro de cada pergunta. Narração: só a 00.1 mudou (uma frase sobre os ponteiros, 967 → 978 palavras). Objetivos das aulas na GRADE sem mudança. Dois pontos marcados [não verificado]: os percentuais de Roediger e Karpicke (2006) no A1 da 00.2 e os números do comunicado da Ticketmaster no A3 da 00.3.
- 2026-12-04: "direção antes de velocidade" (00.2) é marcada como opinião na narração; a proporção de estudo em fundamentos que o especialista sugere não entra (regra §6.10: conselho sim, número sem base não).
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono): nada de leitura fora do vídeo; a aula tem o conteúdo inteiro, primeiro o básico e depois o aprofundamento, tudo narrado, sem teto de 6 min (aula longa ganha capítulos e checagens). Cada roteiro ganhou a seção "Aprofundando" logo antes do Da prática, com as mesmas partes A1, A2… (os ponteiros `→ An` dos testes e bancos continuam valendo), em TELA + NARRAÇÃO; marcas [não verificado] viraram notas internas não narradas. Narração por aula, em palavras: 00.1 1.804 (Aprofundando A1–A3, 786); 00.2 1.655 (Aprofundando A1–A4, 716); 00.3 1.840 (Aprofundando A1–A5, 935). Total do módulo: 5.299 palavras (~30,3 min). Produção de mídia fica para depois: nesta fase, só esqueleto e conteúdo.
- 2026-12-15: **ordem Da prática → Aprofundando → Com a IA, e o "Com a IA" vira demonstração** (decisão do dono; METODOLOGIA §3). O "Com a IA" de cada aula, por último antes do fechamento, demonstra a aula com uma IA (o Claude Code como exemplo, "ou a IA que você usa") em duas partes com TELA e NARRAÇÃO: **IA1, o básico com a IA** (o pedido, uma resposta plausível e o que conferir) e **IA2, aprofundando com a IA** (1 a 3 partes do Aprofundando aplicadas, com os erros típicos da IA que o aluno pega na revisão; os erros da versão anterior foram todos mantidos). No Módulo 00, a demonstração é estudar e decidir com IA: 00.1, testar o tamanho do projeto-espinha (a IA infla e concorda); 00.2, a IA como tutora e a revisão espaçada (resposta pronta, afirmação sem fonte, concordância); 00.3, requisitos com número (número inventado, requisito × solução, média × percentil). Dependências corrigidas para nada ser usado antes de ensinado: 00.1 §3 (o formato da aula narrado na ordem nova); 00.2 A3 (o pedido de pista, que só o Com a IA mostrava, entra no próprio A3). Bancos: sem pergunta nova (os três bancos já tinham uma de interpretar a saída da IA). Narração por aula, em palavras: 00.1 1.977; 00.2 1.844; 00.3 2.038. Total do módulo: 5.859 palavras (~33,5 min).

### Capacidades do projeto-espinha por módulo

A escada canônica (módulo, aula, o que o projeto ganha e o número que fecha cada passo) está
em `../APLICACOES-DE-REFERENCIA.md`, seção "Fio: o projeto-espinha". Ela substitui a proposta
que estava aqui. No Módulo 00, a escolha é na 00.1 e o passo do módulo fecha na 00.3 (nome,
uma frase, quem usa, 3 funções principais e um chute do número de usuários).

## Peças novas propostas

Nenhuma. O módulo usa o tile do projeto do aluno na cor de **acento** (que a linha de
design já reserva para "o app do aluno"), as peças registradas **Cliente**, **Servidor
(API)**, **Banco de dados**, **Cache**, **Fila** e a peça nova **Balanceador** (00.3, lado
"alto nível"). Elementos de cena que não são peças: o mapa de metrô dos níveis (tinta e
cinza), a balança, a escada de fontes, os tiles genéricos "IA A / IA B / IA C" e "IA
tutora" (cinza neutro), os tiles de pessoas (genéricos, sem rosto).

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 00.1 | o próprio curso e a escola · "loja (exemplo)", a loja do aluno, como exemplo de projeto-espinha | real · simulado | o mapa do curso é o exemplo; a loja mostra como o projeto ganha uma capacidade por módulo |
| 00.2 | o aluno estudando com uma IA tutora no próprio projeto | simulado | a necessidade vem do projeto; a regra "explique antes de aceitar" é aplicada a uma estrutura gerada pela IA |
| 00.3 | venda de ingressos de um show grande · checkout de e-commerce | real (desenhado com peças genéricas) | o pico que derruba o pagamento separa funcionais de não funcionais; o checkout aparece em baixo e em alto nível |

## Fontes do especialista (E1)

Vídeos usados (créditos com timestamp na ficha de cada aula): `E1:V08` · `E1:V05`
· `E1:V24` · `E1:V23` · `E1:V58` · `E1:V02` · `E1:V36` ·
`E1:V31` · `E1:V48` · `E1:V10`.
