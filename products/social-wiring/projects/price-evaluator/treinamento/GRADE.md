# Grade do curso — Avaliação técnica de imóveis: padrão, conservação e fotos (v0)

> **v0, 2026-12-09.** Montada a partir da pesquisa em [`../condicao-fisica/`](../condicao-fisica/) (passos 1–2 do
> procedimento da escola: fontes + extração). **Aguarda aprovação do dono** antes de escrever os roteiros das
> aulas-piloto (passo 5). Público: corretores da One Consultoria, do zero.

## Onde este curso mora e que método segue (decisões do dono, 2026-12-09)

- **Material interno da One:** mora aqui, em `products/social-wiring/projects/price-evaluator/treinamento/`,
  e não em `escola/cursos/`.
- **Segue o método da escola sem mudanças** ([`escola/METODOLOGIA.md`](../../../../../escola/METODOLOGIA.md) §2–§4,
  [`escola/PROCEDIMENTO.md`](../../../../../escola/PROCEDIMENTO.md)): aulas de 5–10 min, um conceito por aula,
  sempre na ordem pergunta de abertura → conceito → exemplo real → "o que você abre mão" → "Da prática" →
  "Com a IA" → frase-resumo → 3 perguntas de cenário (opcionais) → exercício aplicado → glossário.
- **Uma exceção, só deste curso: a calibração habilita o corretor.** Os testes das aulas continuam
  opcionais e nunca barram ninguém. Mas a classificação de um corretor **só alimenta o avaliador de preço
  depois que ele passa na calibração** (Módulo 6). Classificação de corretor não calibrado é gravada,
  marcada `nao_certificado` e aguarda revisão.
- **Regra de ouro do curso:** a resposta certa sempre sai da **regra aplicada aos fatos**, nunca da opinião
  do instrutor. Todo feedback mostra "item X = sim por causa da foto Y → regra Z → resultado" (é o
  *frame-of-reference training*, ver [`../condicao-fisica/RESEARCH-confiabilidade.md`](../condicao-fisica/RESEARCH-confiabilidade.md) §7).
- **Exemplos reais:** casas de condomínios da Granja Viana do próprio catálogo da One, com fotos feitas no
  protocolo (com autorização do proprietário); onde não houver, um caso simulado e verossímil, marcado como tal.

## Grade

Fonte de cada aula: SP = [`RESEARCH-padrao.md`](../condicao-fisica/RESEARCH-padrao.md) · SC =
[`RESEARCH-conservacao.md`](../condicao-fisica/RESEARCH-conservacao.md) · SR =
[`RESEARCH-confiabilidade.md`](../condicao-fisica/RESEARCH-confiabilidade.md) · SF =
[`RESEARCH-fotos.md`](../condicao-fisica/RESEARCH-fotos.md) · SÍ = [`SINTESE.md`](../condicao-fisica/SINTESE.md).

### Módulo 0 — Por que medir em vez de opinar

| Aula | Objetivo (o corretor sai sabendo…) | Fonte | Exercício aplicado |
|---|---|---|---|
| 0.1 Opinião × medida | por que duas pessoas dão notas diferentes para a mesma casa, e por que fatos com foto concordam (32 % × 85–91 %) | SR §1 | dar nota "de olho" a 5 casas e comparar com os colegas |
| 0.2 Do checklist ao preço | o caminho fato → foto → regra → classe → coeficiente → valor, e onde cada parte entra no avaliador | SÍ §1 | seguir uma casa real do checklist até o Vb |
| 0.3 O que a norma é e o que ela não é | NBR 14653, IBAPE-SP e o estudo VEIU 2019; o que é oficial e o que é regra nossa; por que não chamamos de "laudo" | SÍ §0, §6; SF §1 | classificar 10 afirmações em "norma" ou "regra da One" |

### Módulo 1 — Padrão construtivo

| Aula | Objetivo | Fonte | Exercício |
|---|---|---|---|
| 1.1 As 8 classes de casa | ler a tabela oficial: classe, coeficiente mín/médio/máx, vida referencial | SP §2.2; SÍ §2 | ordenar 8 fotos de fachada pela classe |
| 1.2 Os sinais de cada classe | os sinais observáveis de Econômico a Luxo, com fotos-âncora | SP §4.5 | apontar 3 sinais em cada uma de 4 casas |
| 1.3 As confusões vizinhas | Médio × Superior, Superior × Fino: a regra que desempata | SP §4.5 | 6 pares de casas: qual é qual e por quê |
| 1.4 O checklist de padrão | os 16 itens, como cada resposta vota numa classe | SP §4.1 | preencher o checklist de uma casa a partir das fotos |
| 1.5 A mediana e a posição no intervalo | por que a maioria decide; a regra s que escolhe entre mín, médio e máx | SP §4.2–4.3 | calcular classe e Pc a partir de 16 votos dados |
| 1.6 Casos especiais | reforma antiga × original, edícula, autoconstrução, apartamento (sem tabela oficial) | SP §4.2, §4.4 | decidir o tratamento de 5 casos |

### Módulo 2 — Estado de conservação

| Aula | Objetivo | Fonte | Exercício |
|---|---|---|---|
| 2.1 Os 9 estados (A–I) | ler o Quadro 1 oficial; o que separa um estado do vizinho | SC §2.3, §7 | ligar 9 descrições aos 9 estados |
| 2.2 Fissura, trinca, estrutura | reconhecer e medir (régua, comparador): o limite que muda o estado | SC §6.2 | medir fissuras em fotos com escala |
| 2.3 Umidade, cobertura, impermeabilização | sinais de infiltração e de telhado comprometido | SC §6.2 | marcar defeitos em 8 fotos |
| 2.4 Instalações, esquadrias, acabamentos | o que se testa (torneira, tomada, janela) e como se registra | SC §6.2 | roteiro de teste num banheiro e numa cozinha |
| 2.5 O pior estado vence | por que conservação usa o máximo e padrão usa a mediana; itens críticos "não inspecionado" | SC §6.3 | derivar o estado de 5 checklists preenchidos |
| 2.6 Idade estimada e reforma | Ie oficial (≤ idade real, sem conservação); casa reformada pela média ponderada; "geral e substancial" | SC §3.1–3.2 | calcular Ie de 3 casas reformadas |

### Módulo 3 — O cálculo oficial

| Aula | Objetivo | Fonte | Exercício |
|---|---|---|---|
| 3.1 CUB e coeficiente de padrão | o que é o CUB R8-N, onde buscar o mês, por que sem desoneração | SP §2.5; SÍ §1 | buscar o CUB do mês no Sinduscon-SP |
| 3.2 Ross-Heidecke na mão | x, termo de Ross, K, Foc; conferir na Tabela 2 | SC §2.4, §3.3 | resolver o exemplo da síntese §4 com calculadora |
| 3.3 Do Vb ao preço | Vb, Vi = (Vt + Vb) × Fam, e o fator de padrão no método comparativo | SP §3.1, §3.3 | comparar duas casas com o fator Pc/Pc |
| 3.4 Quanto vale um erro | o impacto em reais de errar uma classe ou um estado (ex.: C → E) | SÍ §4 | calcular a diferença de Vb de 3 erros típicos |

### Módulo 4 — O Registro Fotográfico de Condição

| Aula | Objetivo | Fonte | Exercício |
|---|---|---|---|
| 4.1 As 7 regras | lente 1×, nível a 1,50 m, posições do croqui, luz, escala, original intocado, metadados | SF §5A.1 | fotografar um cômodo seguindo as 7 regras |
| 4.2 A lista obrigatória | a sequência de tomadas por ambiente e sistema; o que o checklist exige de foto | SF §5.4; SC §6.2 | montar o croqui e a lista de uma casa |
| 4.3 Foto de defeito | a tríade: geral → intermediária → close com e sem escala | SF §5.6 | documentar 3 defeitos |
| 4.4 Antes e depois | re-fotografia pela sobreposição da foto original | SF §5.7 | exercício de 40 min: fotografar, o instrutor muda o cômodo, refazer as mesmas posições |
| 4.5 Os 12 erros típicos | como o revisor percebe cada erro; rejeições automáticas | SF §5A.2, §5.10 | revisar 20 fotos e rejeitar as erradas |
| 4.6 Prova, privacidade e contrato | o que dá valor de prova à foto; LGPD (fotos internas, GPS); o que o advogado ainda vai confirmar | SF §4 | — (aula de conhecimento) |

### Módulo 5 — A visita completa

| Aula | Objetivo | Fonte | Exercício |
|---|---|---|---|
| 5.1 A visita em 15 minutos | ordem da visita, checklist + fotos no app, sem esquecer item crítico | SÍ §5–6 | visita cronometrada numa casa real |
| 5.2 Do registro ao avaliador | o que acontece com os dados: evento imutável, classe derivada, revisão, recálculo | SÍ §5; SR §6 | ler o resultado de uma visita no SW e explicar cada número |

### Módulo 6 — Calibração (habilita o corretor)

| Etapa | O que é | Aceite | Fonte |
|---|---|---|---|
| 6.1 Prática guiada | 15 casos do gabarito com retorno imediato (mostra a regra, não a opinião) | — | SR §7.3 |
| 6.2 Prova de certificação | 30 casos inéditos, sorteados por classe | **κw quadrático ≥ 0,80** contra o gabarito na classe final **e** ≥ 90 % nos itens críticos | SR §4.8, §7.3 |
| 6.3 Retreino | 0,70–0,79 → refaz os módulos dos itens errados; nova prova em até 15 dias | — | SR §7.3 |
| 6.4 Abaixo de 0,70 | capta só em dupla com corretor certificado até passar | — | SR §7.3 |
| 6.5 Manutenção | recalibração trimestral (10 casos), recertificação anual (30), e fora de ciclo quando o checklist mudar ou o monitoramento apontar viés | κ móvel de 90 dias ≥ 0,70; viés < 0,5 classe | SR §6 V4, §7.3 |

**Gabarito (pré-requisito do Módulo 6):** ≥ 60 casos com fotos no protocolo, ≥ 5 por classe de padrão e
por estado; a classe correta sai da regra e é revisada por 2 especialistas (κw ≥ 0,90 entre eles). Caso em
que os dois divergem = item ambíguo → o item do checklist é reescrito.

## Lacunas do conteúdo (antes dos roteiros)

- **Fotos-âncora reais:** o curso precisa de fotos da Granja Viana para cada classe e estado. Elas saem das
  primeiras visitas no protocolo (com autorização do proprietário), não da internet.
- **Apartamento:** sem tabela oficial atual de padrão (ver síntese C9); a aula 1.6 ensina só o tratamento provisório.
- **Limiares v1** (fissura 0,6 mm, tolerâncias de foto…): as aulas 2.2 e 4.4 ensinam o valor v1 e dizem que ele
  será recalibrado no piloto.
- **Aula 4.6** depende da resposta do advogado.

## Próximos passos (procedimento da escola)

1. Dono aprova esta grade e as decisões C1–C14 da [`SINTESE.md`](../condicao-fisica/SINTESE.md) §8.
2. Roteiros das aulas-piloto (sugestão: 0.1, 1.4, 2.5, 3.2 e 4.4 — uma de cada tipo) + diário do aluno.
3. Revisão do dono num documento comentável.
4. Formato de entrega (vídeo, tela interativa ou presencial com o material) — a decidir com o dono.
