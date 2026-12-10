# BRIEF — Avaliação técnica da condição física do imóvel (padrão construtivo + estado de conservação)

## 1. Objetivo
Definir um método **técnico, oficial e reproduzível** para classificar o **padrão construtivo** e o **estado de conservação** de cada imóvel captado pela One Consultoria, de modo que:
- dois corretores que visitam o mesmo imóvel cheguem ao **mesmo resultado**;
- o resultado entre **direto** nos cálculos oficiais do avaliador de preço (NBR 14653 / IBAPE-SP), sem ajuste de opinião;
- toda nota seja **auditável**: cada classe se explica por itens observados e por fotos.

"Técnico" aqui quer dizer: norma ou estudo oficial → critério observável → regra determinística → número. Opinião não entra em nenhum passo.

## 2. Contexto (já decidido — não reabrir)
- Produto: social-wiring, grupo Imóveis; projeto `products/social-wiring/projects/price-evaluator/`.
- Segmentos: casa em condomínio, terreno, apartamento; **só venda**; Granja Viana / Cotia-SP.
- Motor A já recomendado: comparáveis + tratamento por fatores (NBR 14653-2, fatores IBAPE-SP), Ross-Heidecke para depreciação.
- Já existe (migração 264, `imovel_dados`): `padrao_construtivo` ∈ {simples, medio, superior, fino, luxo}, `estado_conservacao` ∈ {novo, entre_novo_e_regular, regular, reparos_simples, reparos_importantes, sem_valor} — dropdowns com dica de uma linha = **opinião**. O método novo substitui o "chute" por evidência e pode corrigir as escalas se elas divergirem da norma.

## 3. Requisitos obrigatórios
R1. **Método oficial respeitado**: escalas, classes, nomes e limites exatamente como no estudo oficial vigente (IBAPE-SP "Valores de Edificações de Imóveis Urbanos" — edição identificada; ABNT NBR 14653-1/-2; NBR 12721/CUB; NBR 16747 e NBR 15575 onde couber).
R2. **Coeficientes oficiais completos**: tabela de padrão (mín/médio/máx relativos ao R8N) por classe e subclasse; tabela Ross-Heidecke (estados a–h, % de depreciação, termo de Ross); vida útil referencial (Ir) e valor residual (R) por classe.
R3. **Métodos de cálculo explícitos**: fórmula de cada passo (custo de reprodução, Foc, K, idade aparente, fator de padrão na homogeneização), com exemplo resolvido passo a passo.
R4. **Métricas**: concordância entre avaliadores (kappa ponderado, ICC — fórmula e faixas de aceite com fonte), validação de constructo (o rubric explica resíduos de preço?), e como a NBR 14653-2 trata variáveis qualitativas (códigos alocados × dicotômicas) no grau de fundamentação.
R5. **Rubric operacional**: checklist por sistema construtivo que o corretor preenche na visita (itens observáveis, respostas fechadas, foto obrigatória por item crítico) → regra determinística → classe e estado.
R6. **Correção da escala atual**: dizer se as escalas da migração 264 estão incompletas ou erradas frente à norma e o que muda.
R7. **Protocolo fotográfico padronizado** (pedido do dono, 2026-12-09): método único de fotografar para que (a) as fotos sustentem cada item do checklist com resultado consistente entre corretores, e (b) vistorias em dois momentos (antes/depois — ex.: captação × entrega das chaves, antes × depois de reforma) sejam comparáveis foto a foto. Cobrir: sequência obrigatória de tomadas por ambiente/sistema, enquadramento e ponto de vista repetível (posição, altura, orientação, lente/zoom), iluminação, escala/referência de medida, foto de defeito (geral + detalhe + escala), metadados (data/hora, GPS, EXIF, autor, integridade/hash), nomenclatura, requisitos mínimos do aparelho, e o método de re-fotografia para o "depois" (mesmo ponto, sobreposição com a foto anterior). Base em norma/prática oficial (NBR 16747 registro fotográfico, normas IBAPE de inspeção/vistoria, laudo de vistoria da Lei 8.245/91 art. 22/23 como prática consolidada, requisitos de foto do Fannie Mae/UAD 3.6, documentação forense/técnica de fotos de patologias).

R8. **Estrutura didática para formar os corretores** (pedido do dono, 2026-12-09): todo o conteúdo desta pesquisa é organizado para ensinar os corretores a avaliar pela One. Segue o **método da escola** (`escola/METODOLOGIA.md` §2–§4, `escola/PROCEDIMENTO.md`): aulas curtas de um conceito, na ordem pergunta de abertura → conceito → exemplo real → "o que você abre mão" → "da prática" → "com a IA" → frase-resumo → 3 perguntas de cenário → exercício aplicado → glossário. A pesquisa é o passo 1–2 do procedimento (fontes + extração); dela saem o mapa de necessidades e a grade do curso. Inclui **calibração**: conjuntos de fotos-gabarito com a classe correta (definida pela regra, não por opinião), para treinar e medir o corretor (método de treino de avaliadores baseado em evidência, ex.: *frame-of-reference training*).

**Decisões do dono (2026-12-09):**
- O curso segue o método de `escola/` (METODOLOGIA + PROCEDIMENTO), mas mora em `products/social-wiring/projects/price-evaluator/treinamento/` — é material interno da One.
- **A calibração é exceção à regra "teste nunca barra":** os quizzes das aulas continuam opcionais, mas só a classificação de corretor **calibrado** alimenta o avaliador; a de não calibrado é gravada, marcada, e aguarda revisão.

## 4. Regras de evidência
- Fontes por camada: T1 norma/estudo oficial/lei/guia oficial · T2 institucional · T3 especialista reconhecido (COBREAP, laudos de engenheiros) · T4 comercial = só sinal.
- Toda afirmação com URL exata + camada + data de leitura + status (`verified` · `contested` · `unverified` · `house-proposal`).
- Número que não foi lido em fonte primária (ou laudo que reproduz a tabela) = `unverified`, **nunca preenchido de memória**.
- Norma paga inacessível = `unreachable` + fallback nomeado + pendência "comprar a norma" para o dono.
- Separar sempre o que é **norma** do que é **proposta da casa**.

## 5. Entregáveis
D1. `RESEARCH-condicao-fisica.md` no projeto price-evaluator, com: resposta curta + confiança; tabela oficial de padrão; tabela oficial Ross-Heidecke + Ir/R; cálculos passo a passo; checklist (rubric) por sistema; regra de decisão; protocolo de validação e métricas; correção das escalas; o que mudaria a resposta.
D2. Decisões em aberto para o dono, numeradas, cada uma com recomendação.
D3. Registro das fontes no source register.
D4. **Grade do curso** "Avaliação técnica de imóveis — padrão, conservação e fotos" no formato `escola/cursos/<curso>/GRADE.md` (módulos → aulas, cada aula com objetivo, fonte e exercício) + o **programa de calibração** (conjunto-gabarito, sessão, métrica de aprovação). Roteiros das aulas-piloto só depois do dono aprovar a grade (passo 5 do procedimento).
(Implementação — migração, UI do checklist, fotos — **fica fora** deste brief; vira fatia própria após o dono aprovar D1/D2.)

## 6. Critérios de aceite
- [ ] Nenhuma etapa do cálculo depende de julgamento livre.
- [ ] Todo coeficiente tem fonte primária (ou está marcado `unverified` com plano de obtenção).
- [ ] Exemplo resolvido reproduzível à mão.
- [ ] Rubric aplicável numa visita em ≤ 15 min, com fotos.
- [ ] Métrica de aceite do rubric definida (ex.: kappa ponderado ≥ limiar com fonte).
- [ ] Escala da migração 264 confrontada com a norma.
- [ ] Todo conteúdo da pesquisa tem lugar numa aula da grade (nada fica só no documento técnico), e cada aula tem um exemplo real e um exercício.
- [ ] Protocolo fotográfico executável por um corretor com celular, que produz fotos comparáveis antes/depois do mesmo ponto de vista.

## 7. Fora de escopo
Locação, comercial/rural, valorização futura (já tratada em `RESEARCH-valorization-drivers.md`), PTAM formal, código.
