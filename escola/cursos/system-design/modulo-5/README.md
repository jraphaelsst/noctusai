# Módulo 5 — Requisitos e estimativas: decidir com números

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 2 · Sistemas que aguentam |
| Objetivo do módulo | Ao final, o aluno transforma um pedido vago num conjunto de números que decide a arquitetura: faz as perguntas certas, separa requisitos funcionais de não funcionais (com número), nomeia o parâmetro de carga que manda, estima pelo guardanapo com fator de pico e tráfego de fundo, calcula quantas instâncias o pico pede, decide de que lado colocar o trabalho (leitura ou escrita) e trata custo como requisito. |
| Pré-requisito | Nível 1 completo (módulos 0 a 4) ou a prova do Nível 1 |
| Aulas | 7 |
| Duração total de narração | ≈ 25,7 min de roteiro (soma das fichas: 639 + 632 + 631 + 623 + 718 + 622 + 626 = 4.491 palavras a ~175 palavras/min), mais as pausas de interação |
| Aplicações de referência | Uber (5.1, 5.2) · venda de ingressos (5.2, sala de espera na 5.4) · Twitter/X, WhatsApp, YouTube (5.3) · checkout de Black Friday (5.4) · encurtador de URL, YouTube, armazenamento de arquivos (5.5) · Twitter/X e encurtador (5.6) · startup pequena e plataforma de vídeo com CDN (5.7) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | Renato Augusto (primeira fonte, "Da prática" e casos; ids abaixo) · DDIA cap. 1 (S1: parâmetros de carga, o caso Twitter, vocabulário de requisitos) · S2 K3, K4 · S3 L05 (capacity planning, insights I2-01, I2-41 a I2-45, I2-71, I2-74) e L03 (I1-90) · lei de Little e modelo de fila simples (livro-texto) · blog de engenharia do WhatsApp (2012) |
| Fio condutor | **decidir com números**: cada aula acrescenta uma linha à "ficha de números" do sistema; a 5.7 fecha com essa ficha montada para o projeto-espinha do aluno |
| Próximo módulo | 6 · Desempenho |
| Status | roteiros v0 das 7 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [5.1](aula-5.1-comece-pelas-perguntas/roteiro.md) | Comece pelas perguntas, não pela tecnologia | pergunta zero ("o que este problema testa?"), a prancheta de perguntas, suposições explícitas; entrevista × cliente real | ~3,7 min | v0 | não produzida |
| [5.2](aula-5.2-requisitos-funcionais-e-nao-funcionais/roteiro.md) | Requisitos funcionais e não funcionais | o que faz × como se comporta; não funcional com número; disponibilidade como contrato (99,5% ≈ 7 min 12 s por dia) | ~3,6 min | v0 | não produzida |
| [5.3](aula-5.3-escalar-o-que-perfil-de-carga/roteiro.md) | "Escalar o quê?": o perfil de carga | os 4 parâmetros de carga, um app para cada; a ficha do perfil de carga; quantidade × custo por requisição | ~3,6 min | v0 | não produzida |
| [5.4](aula-5.4-capacity-planning/roteiro.md) | Capacity planning | vazão, concorrência (lei de Little), utilização, saturação, taxa de erro; teto de utilização; instâncias para o pico; amplificação | ~3,6 min | v0 | não produzida |
| [5.5](aula-5.5-estimativas-de-guardanapo/roteiro.md) | Estimativas de guardanapo | por dia → por segundo → × leitura → × retenção → × pico; tráfego de fundo; média × teto; capacidade ≠ prazo (G10) | ~4,1 min | v0 | não produzida |
| [5.6](aula-5.6-leitura-vs-escrita/roteiro.md) | Leitura vs escrita (o caso Twitter) | trabalhar na leitura × na escrita; fan-out; proporção escolhe o lado, distribuição cria a exceção; meça a proporção | ~3,6 min | v0 | não produzida |
| [5.7](aula-5.7-custo-e-requisito/roteiro.md) | Custo é requisito | custo por mês e por unidade; nuvem × próprio, elástico × fixo, gerenciado × operado; o que não encolhe na fatura; exercício do projeto-espinha | ~3,6 min | v0 | não produzida |

A numeração do módulo 5 não muda na v2 da grade (as mudanças G1–G4 e G6–G15 não tocam neste módulo, exceto G10, que muda o objetivo da 5.5).

## Termos que o módulo introduz

pergunta zero · suposição explícita · funções do núcleo · requisito funcional · requisito
não funcional · atributo de qualidade · disponibilidade · SLA · escalabilidade · parâmetro de
carga · perfil de carga · conexão aberta · banda · gargalo · capacity planning · vazão ·
concorrência · lei de Little · utilização · saturação · taxa de erro · teste de carga ·
amplificação · sala de espera · estimativa de guardanapo · ordem de grandeza · fator de
pico · tráfego de fundo · retenção · teto de pior caso · estimativa de capacidade ·
estimativa de prazo · falácia do planejamento · trabalhar na leitura × na escrita ·
fan-out · proporção leitura : escrita · distribuição · solução híbrida · custo por unidade ·
servidor próprio · elasticidade · capacidade fixa · compromisso (reserva) · serviço
gerenciado · instância-hora · tráfego de saída · CDN. A definição de cada um está no
glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: o Renato é a primeira fonte do "Da prática" e dos casos (encurtador, armazenamento de arquivos, vídeo, ingressos, marketplace); tudo em paráfrase nossa, sem citação, com crédito só na linha "Fontes" de cada ficha.
- 2026-12-04 (decisão #35 do mapa): a 5.1 ensina os dois contextos: em entrevista o requisito costuma vir dado, então pergunte só o que falta e diga as suposições em voz alta; com cliente real, esclareça tudo e escreva.
- 2026-12-04 (G10, decisão #34): a 5.5 separa **estimativa de capacidade** (ordem de grandeza, certa dentro de 10×) de **estimativa de prazo** (probabilidade, dada em faixa), e todo número leva fator de pico (2× a 10×) e tráfego de fundo. O caso de prazo do Renato entra como contraste, não como regra para capacidade.
- 2026-12-04: flags de precisão ensinadas, cada uma com o porquê em uma frase:
  - 5.2: 99,5% de disponibilidade permite **≈ 7 min 12 s por dia** (0,5% de 86.400 s = 432 s), não poucos segundos; a conta diária precisa bater com a mensal (~3 h 39 min).
  - 5.5: estimar pela **média com fator de pico**, não pela média pura nem pelo teto (1 milhão × 256 GB = 256 PB por dia é teto de pior caso); contar o **tráfego de fundo** (10 milhões de agentes de sincronização a cada 30 s ≈ 333 mil pedidos/s contra 35 uploads/s); no encurtador, o que pede dividir o banco é o volume (365 bilhões de linhas, ~36,5 TB), não a vazão; e as ~1.160 operações/s por dia do encurtador são **escritas**.
  - 5.6: a maioria dos sistemas usados por pessoas é de **leitura pesada**; meça a proporção em vez de presumir.
  - 5.7: "pague só pelo que usa" vale para a parte da fatura que encolhe; dado guardado, tráfego de saída e o mínimo de serviços gerenciados continuam; elasticidade perde para capacidade fixa com desconto quando a carga é grande e estável.
- 2026-12-04: regra "decida pela conta, não pelo reflexo" (§6 regra 1 e 6 do mapa): no caso de armazenamento de arquivos, 35 escritas/s não justificam banco distribuído; a 5.5 usa isso no "Da prática".
- 2026-12-04: na 5.4, a taxa de admissão da sala de espera (TICKET) é conta nossa pela lei de Little; o modelo de fila (2× a 50%, 10× a 90%) entra explicitamente como "modelo simples", só como intuição.
- 2026-12-04: fio "decidir com números" reforçado em todas as aulas; a escada do CQRS é anunciada na 5.6 (módulo 13); o projeto-espinha (G14) recebe a capacidade do módulo no exercício da 5.7: a **ficha de números** (perguntas, requisitos, perfil de carga, guardanapo, capacidade, proporção, custo).
- 2026-12-04: nomes de apps reais só na narração; a TELA desenha formas genéricas (o "usuário-estrela" é um tile genérico, sem rosto nem nome).

## Peças novas propostas

Nenhuma. O módulo usa só peças registradas ou já aprovadas na linha de design v1.4:
Banco de dados, Cache, Fila, Armazenamento de arquivos, Cliente, Servidor (API), **Balanceador**
(5.1 e 5.4) e as variantes **CDN** (5.7) e **partição** (5.5). Elementos de cena que não são
peças: prancheta, guardanapo, mostradores, copo de água (5.4), curvas de custo, cartões cuja
altura mostra custo (padrão P10, 5.3 e 5.6), halo de alerta (P2) e ✗ de falha (P14).

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 5.1 | Uber · armazenamento de arquivos (como o Google Drive) | real | perguntas sobre comportamento revelam a maior carga (posição dos motoristas); no armazenamento de arquivos, o foco do desafio é a funcionalidade, não a escala |
| 5.2 | venda de ingressos · Uber | real | os requisitos do caso de ingressos nas duas colunas; o site que funcionava e caiu no pico; disponibilidade como cláusula de contrato |
| 5.3 | Twitter/X · WhatsApp · YouTube · página de produto de marketplace | real | um app por parâmetro de carga (leituras, conexões, banda); a assimetria de quantidade e custo no "Da prática" |
| 5.4 | checkout de e-commerce na Black Friday · sala de espera de ingressos | real (números de exemplo) | a conta de instâncias, com teto e folga; a amplificação de 1 pedido em 5 chamadas; a taxa de admissão pela lei de Little |
| 5.5 | encurtador de URL · YouTube · armazenamento de arquivos | real (enunciados de entrevista) | a estimativa completa do encurtador; pico; tráfego de fundo da sincronização; média × teto no vídeo (no exercício) |
| 5.6 | Twitter/X · encurtador · ingressos | real | as contas de 2012 do fan-out e a saída híbrida; as proporções 10:1 e 100:1 |
| 5.7 | startup pequena (a loja do aluno) · plataforma de vídeo com CDN | simulada · real | as duas curvas de custo (fixa × elástica, e o caso oposto); a CDN cortando pedidos e bytes cobrados; gerenciado × operado |

**Fontes do Renato** (ids de vídeo usados no módulo; timestamps em cada ficha):
`m_anIoKW7Jg` (encurtador: 5.1, 5.5, 5.6) · `qMPfjCH3qQU` (armazenamento de arquivos: 5.1, 5.5) ·
`FfigYiI2fKc` (arquiteto de soluções: 5.2, 5.7) · `JBivKeZVex0` (plataforma de vídeo: 5.2, 5.5, 5.7) ·
`3XSijmIZxXU` (ingressos: 5.2, 5.4, 5.6) · `8Z8JAtEEan0` (CQRS: 5.3, 5.6) ·
`8xFBQc1A4B8` (eventos: 5.4) · `sspJOwT9_Mo` (estimativa de prazo: 5.5) · `mKIltWid_L0` (caminho para arquiteto: 5.7).
