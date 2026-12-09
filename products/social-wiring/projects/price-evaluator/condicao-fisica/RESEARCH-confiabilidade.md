# Confiabilidade, auditoria e validação de um checklist de padrão e conservação

**Escopo:** como tornar o checklist (rubric) de padrão construtivo e estado de conservação **confiável, auditável e validado**, e como formar os corretores para aplicá-lo. Cobre R4 (métricas, fórmulas, limiares de aceite, tratamento das variáveis qualitativas na NBR 14653-2), o protocolo de validação e R8 (treinamento e calibração dos avaliadores). As classes e coeficientes oficiais (IBAPE-SP, Ross-Heidecke) não fazem parte deste relatório.
**Data de leitura de todas as fontes:** 2026-12-09.
**Convenções:** T1 = norma, estudo oficial ou artigo revisado por pares · T2 = institucional ou working paper · T3 = especialista reconhecido · T4 = comercial (só sinal). Status: `verified` (lido na fonte) · `contested` · `unverified` · `house-proposal`. Onde o texto diz "(paráfrase WebFetch)", o conteúdo veio do resumo da ferramenta e não de leitura literal. Trechos marcados como "lido no PDF" foram extraídos com pdftotext e lidos diretamente.

---

## 0. Resposta curta (confiança: alta para a direção, média para os limiares)

1. **Nota holística é pouco reprodutível. Item observável e contável é muito reprodutível.** Esse é o achado mais sólido.
   - Nos EUA, 3,5 milhões de pedidos de empréstimo (2013–2017) mostram que appraisers diferentes deram a **mesma nota de condição (C1–C6) em só 32,3%** dos imóveis e a mesma nota de qualidade (Q1–Q6) em 26,2%. Para itens contáveis a concordância foi muito maior: **85,2% no número de quartos e 90,7% no de banheiros**.
   - No English Housing Survey (300 re-vistorias), itens factuais tiveram kappa de 0,86 a 1,00. As medidas de "opinião" sobre condição ficaram entre as de pior concordância.
   - Conclusão: o checklist deve perguntar **fatos observáveis** ("forro com mancha de umidade? sim/não", "nº de banheiros com bancada de pedra natural") e derivar a classe **por regra**. Não deve perguntar "qual o estado?".
2. **A indústria americana caminhou exatamente nessa direção.** A UAD 3.6 e o novo URAR, obrigatórios em 2 de novembro de 2026, trazem:
   - notas separadas de interior e exterior;
   - status de atualização e de condição por componente;
   - defeitos, danos e deficiências (DDD) registrados como dados discretos;
   - lista de fotos obrigatórias por seção (todas as cozinhas, todos os banheiros, áreas principais);
   - critério de qualidade por "maioria dos critérios listados";
   - medição pela ANSI Z765-2021.
   O programa de *property data collection* põe **coletores treinados que não são avaliadores** para colher fatos e fotos, e o avaliador decide a partir desses dados. Na prática, é o papel que o corretor terá na One.
3. **A visão computacional ainda não substitui o humano.** Os estudos lidos chegam a cerca de 60–65% de acurácia em 3 classes de condição. Serve como **verificação cruzada** (sinalizar divergência), não como fonte da verdade.
4. **Aceite proposto:** kappa ponderado quadrático ≥ 0,80 na classe final e ≥ 0,60 em cada item crítico, com IC95% do ICC(2,1) ≥ 0,75 para escores contínuos. Os limiares vêm de McHugh 2012, Koo & Li 2016 e Krippendorff via Artstein & Poesio 2008. O nível exato é **house-proposal**, porque não existe norma imobiliária que fixe esse valor.
5. **NBR 14653-2: a classe sai do checklist e entra no cálculo como variável qualitativa.** Pelo texto do 2º Projeto de Revisão (2010), a ordem de preferência é:
   1. variáveis dicotômicas;
   2. proxies (CUB para padrão, coeficiente de depreciação para conservação);
   3. códigos ajustados;
   4. códigos alocados (escala 1, 2, 3… com critério explicitado, sem extrapolação).
   O texto final de 2011 é pago e não foi lido (`unreachable`). A afirmação, vista em fonte secundária, de que **códigos alocados limitam o laudo ao grau II** ficou `unverified`.

---

## 1. Evidência sobre concordância entre avaliadores (SQ1)

| # | Achado | Fonte · camada · status |
|---|---|---|
| 1.1 | **Mesmo imóvel, appraisers diferentes, UAD 2013–2017 (3,5 mi de pedidos):** condição consistente em **32,3%** dos imóveis, qualidade em **26,2%**, quartos em 85,2%, banheiros em 90,7%, vista (escala de 3 pontos) em 77,0%, área (GLA) em 16,2%, terreno em 44,1%. Só 1,7% dos imóveis tiveram os 7 atributos consistentes. Na divergência de condição, o mais comum foi errar por 1 nível (56,4%); 10% erraram por mais de 2 níveis. Ajuste mediano por 1 nível de condição: US$ 12.500. Quando o **mesmo** appraiser reavalia o imóvel, a concordância sobe para 88,9% (condição) e 91,6% (qualidade). Ressalvas: parte da divergência pode vir de mudança real no imóvel entre as datas; o paper documenta também viés intencional (o subject é reportado "melhor" do que quando aparece como comparável). | Eriksen, Kuang & Zhu, "Attribute (Mis)Reporting and Appraisal Bias", AEA 2021 (working paper) · https://www.aeaweb.org/conference/2021/preliminary/paper/rFbSGyz6 · T2 · `verified` (lido no PDF, p. 14–20) |
| 1.2 | **English Housing Survey, Surveyor Variability Study 2009-10:** desenho *call-back* com 300 imóveis re-vistoriados por um segundo surveyor e 75 medidas. 28 medidas com concordância alta, 19 aceitável e **28 potencialmente baixa**. As de baixa concordância "tendiam a estar nos temas de ambiente externo e **condição do estoque** e tipicamente exigiam a **opinião** do surveyor". Kappa alto em itens factuais: tipo de domicílio 1,000, nº de pavimentos 0,977, combustível 0,977, sistema de aquecimento 0,941–0,953, tipo de parede 0,881. Kappa baixo em julgamento de defeito: falhas na estrutura do telhado −0,018, falhas na estrutura de parede 0,158, reparo urgente de parede 0,162. Alerta metodológico do próprio documento: com prevalência extrema, o kappa pode sair baixo mesmo com 92–99% de concordância observada. **Por isso, reportar sempre % de concordância junto com kappa.** Controles usados: briefing uniforme, manuais, supervisão em campo, *refresher briefings* e **calibration workbooks**; teto de vistorias por surveyor; variância correlacionada do surveyor (CSV ≥ 0,1 = variabilidade substancial). | DCLG, "English Housing Survey Technical Advice Note: Surveyor variability" (jul. 2013) · https://assets.publishing.service.gov.uk/media/5a7b972140f0b62826a048e4/Surveyor_variability.pdf · T1 · `verified` (lido no PDF) |
| 1.3 | Kempton et al. (2001) estudaram 38 surveyors num levantamento de condição habitacional em larga escala. A variabilidade dos surveyors na identificação de defeitos existe. Recomendação: mecanismo para avaliar a tendência individual de cada surveyor. Só o resumo foi lido, sem números. | Kempton, Nichol, Anumba & Dickens, *Structural Survey* 19(4) · https://www.emerald.com/insight/content/doi/10.1108/02630800110406658/full/html · T1 · `verified` (só o resumo; paráfrase WebFetch) |
| 1.4 | Fornecedor (RealView): 39% dos appraisals do 3º trimestre de 2015 tinham nota de condição ou qualidade conflitante com nota anterior do mesmo imóvel (mais de 300 mil appraisals). | Platinum Data Solutions, PR Newswire, 19/10/2015 · https://www.prnewswire.com/news-releases/property-condition-and-quality-ratings-differ-from-previously-reported-data-in-39-of-appraisals-300161540.html · T4 · `unverified` (dado do próprio fornecedor; só sinal) |
| 1.5 | Freddie Mac: no teste de *hybrid appraisal*, appraisers que usaram o relatório de dados coletado por terceiro (PDR) foram "cerca de 2 vezes mais propensos" a identificar corretamente os requisitos de elegibilidade de condição e qualidade. | Freddie Mac, "Property Data Collection: An Overview" (16/01/2026) · https://sf.freddiemac.com/articles/insights/property-data-collection-an-overview · T1 · `verified` (paráfrase WebFetch) |

**Checklist itemizado contra nota holística.** Nenhum estudo lido faz um teste controlado e direto dos dois formatos para imóveis. A evidência é convergente, mas indireta: itens factuais ou contáveis têm concordância de 85–100%, e julgamentos globais de condição ou qualidade ficam em 26–32% (1.1 e 1.2). Inferir daí que o checklist de fatos com regra determinística supera a nota holística é **house-proposal com suporte forte**. O protocolo da §5 vai medir isso nos nossos próprios dados.

---

## 2. Como a indústria dos EUA migrou para dados objetivos (SQ2)

| # | O que mudou | Fonte · camada · status |
|---|---|---|
| 2.1 | **Escala C/Q mantida, definições reescritas.** Foram adicionadas notas **separadas de Interior e Exterior**, e o *Update Status* e o *Condition Status* passam a ser registrados **por componente** "para dar dados mais granulares". A UAD 3.6 é obrigatória para relatórios submetidos ao UCDP a partir de **2 de novembro de 2026**. | Freddie Mac FAQ "UAD and Forms Redesign" · https://sf.freddiemac.com/faqs/uad-and-forms-redesign · T1 · `verified` (paráfrase WebFetch) |
| 2.2 | **Definições C1–C6 e Q1–Q6 (UAD 3.6, v1.0, 29/04/2025).** Notas absolutas, não relativas a outros imóveis. Cada classe C traz **critérios e exemplos observáveis**, por exemplo C5 "telhado significativamente gasto, empenado... sem vazamento ativo" e C6 "vazamento ativo no telhado; fundação danificada; sem cozinha ou banheiro funcional". C1 exige construção dos últimos 12 meses e C2 dos últimos 36 meses. A qualidade tem tabelas separadas Overall, Interior e Exterior, com a regra: **"o imóvel deve atender à maioria dos critérios listados, mas não precisa atender a todos"**. Essa é uma regra de decisão por contagem, que é o modelo a copiar. | Fannie Mae/Freddie Mac, UAD Condition and Quality Rating Definitions · https://sf.freddiemac.com/docs/pdf/uad-condition-quality-ratings-definitions.pdf · T1 · `verified` (lido no PDF) |
| 2.3 | **Fotos obrigatórias (Job Aid UAD 3.6, v1.0, 23/06/2026).** Fotos classificadas em obrigatórias, condicionais e opcionais, "para promover consistência, reduzir incerteza e melhorar a qualidade dos dados". Foto obrigatória ausente torna o relatório **incompleto**. Interior: **todas as cozinhas, todos os banheiros, áreas principais (sala, estar, jantar, todos os quartos)**. Condicionais: áreas abaixo do nível do solo e **qualquer atualização recente (reforma)**. Exterior: frente obrigatória, fundos condicional. Rua (*street scene*) obrigatória. Sketch ou planta obrigatórios. Os DDD são "capturados como dado discreto" e associados à seção correspondente. | Freddie Mac/Fannie Mae, UAD 3.6 Photo and Image Requirements Job Aid · https://sf.freddiemac.com/docs/pdf/uad-photo-and-image-job-aid.pdf · T1 · `verified` (lido no PDF) |
| 2.4 | **Medição:** os appraisers devem usar a **ANSI Z765-2021** para área acima e abaixo do nível do solo. Não há outras exceções além de lei estadual. A norma ANSI não pode ser usada em edifícios de apartamentos; em unidade de condomínio vale o perímetro interno. | Fannie Mae Selling Guide B4-1.3-05 (06/04/2025) · https://selling-guide.fanniemae.com/sel/b4-1.3-05/improvements-section-appraisal-report · T1 · `verified` (paráfrase WebFetch) |
| 2.5 | **Value Acceptance + Property Data.** O *property data collector* é "a pessoa que visita pessoalmente o imóvel". Requisitos: treinado profissionalmente, verificação anual de antecedentes, regras de independência, treino em *fair lending* para "entregar resultados precisos não afetados por vieses pessoais", revisão anual de credenciais e procedimento de suspensão ou desligamento. A coleta segue o **Uniform Property Dataset** e inclui fotos e planta conforme a ANSI. QC pré e pós-financiamento. Validade de 12 meses. | Fannie Mae Selling Guide B4-1.4-11 · https://selling-guide.fanniemae.com/sel/b4-1.4-11/value-acceptance-property-data · T1 · `verified` (paráfrase WebFetch) |
| 2.6 | Freddie Mac: coletores são terceiros independentes treinados "em todos os aspectos da coleta de dados e do UPD" (Guide 5603.6). Também podem coletar appraisers licenciados ou trainees. O PDR é factual, "não é opinião de valor". O vendedor responde pelo treinamento, pela supervisão e pela educação continuada quando o UPD muda. PDRs entram na amostragem de QC. | Freddie Mac (16/01/2026) · https://sf.freddiemac.com/articles/insights/property-data-collection-an-overview · T1 · `verified` (paráfrase WebFetch) |
| 2.7 | "Cerca de 120 atributos padronizados, 40–60 fotos e planta conforme a ANSI" por coleta. | Fannie Mae Perspectives "Advancing collateral valuation" · https://www.fanniemae.com/research-and-insights/perspectives/advancing-collateral-valuation · T1 · `unverified` (HTTP 403; número visto só no snippet da busca) |

**O que a One pode aplicar (house-proposal):**
- Separar **quem coleta fato** (corretor) de **quem converte em classe** (regra no sistema). É a divisão de papéis entre PDC e appraiser.
- Separar notas de interior e exterior, com estado por componente: cobertura, fachada, esquadrias, pisos, revestimentos, cozinha, banheiros, instalações.
- Usar a regra de "maioria dos critérios" para o padrão.
- Montar uma lista de fotos obrigatórias por seção, sem as quais o checklist não fecha.
- Registrar defeitos como dado discreto (tipo × local × gravidade × foto).
- Definir um padrão de medição único, com equivalente nacional a escolher.
- Treinar, medir e manter um processo de suspensão.

---

## 3. Visão computacional como verificação cruzada (SQ3)

| # | Achado | Fonte · camada · status |
|---|---|---|
| 3.1 | Koch et al. (2018): 6.273 casas e 10.636 fotos externas da Áustria, notas c1–c9 dadas por appraisers e agrupadas em 3 classes. **Acurácia de 65,4%** contra baseline de 46%. No modelo de desconto de preço, R² ajustado de 0,602 com a condição verdadeira e 0,599 com a predita. | arXiv:1804.10113 · https://arxiv.org/html/1804.10113v1 · T1/T2 (workshop) · `verified` (paráfrase WebFetch) |
| 3.2 | Koch, Despotovic, Thaler & Zhang (2025/2026): fotos de portais com 3 classes padronizadas por especialistas, **≈60% de acurácia**. A classificação humana "melhora significativamente" o modelo hedônico. A da CNN também melhora, mas menos, e piora sem o ano de construção. | *J. of European Real Estate Research* 19(1) · https://www.emerald.com/jerer/article/19/1/116/1277206/From-platforms-to-price-the-impact-of-condition · T1 · `verified` (só o resumo) |
| 3.3 | "Giving Eyes to AVMs": condição interior por cômodo a partir de fotos de anúncio, com rótulos crowdsourced. No resumo visto pela busca, MAPE de 12,8% → 12,4% e R² de 67,2% → 68,7% no modelo hedônico. | *J. Real Estate Finance & Economics* (2026) · https://link.springer.com/article/10.1007/s11146-026-10071-w · T1 · `unverified` (paywall e 403; números só no snippet) |
| 3.4 | Restb.ai: escores decimais nas escalas C e Q da UAD, por componente (cozinha, banheiro, interior, exterior), em 1.271 appraisals. **Não publica acurácia contra appraisers.** Cita um modelo próprio da Fannie Mae "98% preciso", sem fonte primária. | blog.restb.ai (06/05/2025) · https://blog.restb.ai/impact-of-condition-and-quality-on-appraisal-accuracy · T4 · `unverified` (alegação de fornecedor) |
| 3.5 | Collateral Underwriter (Fannie Mae) **sinaliza** comparáveis cuja nota C ou Q difere "materialmente" do que outros appraisers reportaram e exige justificativa. É exatamente o padrão "flag, não substituição". | relatos em blogs de appraisers (via snippet da busca) · T4 · `unverified` |

**Uso recomendado (house-proposal).** Rodar um classificador de foto (por exemplo o `llm_vision_analyze` interno) sobre as fotos obrigatórias de cada seção. Quando a classe da regra e a da visão divergirem em ≥ 2 níveis, ou num item crítico com resposta oposta, o caso vai para a fila de **revisão humana**. Não se ajusta a nota automaticamente. A taxa de divergência entra como métrica de monitoramento. Os estudos lidos (60–65% em 3 classes) não sustentam usar a visão como fonte da verdade.

---

## 4. Métricas: fórmulas e limiares de aceite (R4)

### 4.1 Porcentagem de concordância
`Po = nº de imóveis com mesma resposta / N`. Reportar **sempre**, porque o kappa engana quando a prevalência é extrema (exemplo da EHS em §1.2: 96% de concordância com κ ≈ 0). Limiar usual: **80%** como mínimo ("many texts recommend 80% agreement as the minimum acceptable"). Fonte: McHugh 2012, https://pmc.ncbi.nlm.nih.gov/articles/PMC3900052/ · T1 · `verified`.

### 4.2 Kappa de Cohen (dois avaliadores, nominal)
`κ = (Po − Pe) / (1 − Pe)`, onde `Pe = Σ_k p(k|A)·p(k|B)`. Fontes: McHugh 2012 (`verified`) e a documentação do scikit-learn `cohen_kappa_score` (https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html · T3 · `verified`).

### 4.3 Kappa ponderado (escalas ordinais: padrão e conservação) — métrica principal
Forma geral de Cohen (1968), na notação de Artstein & Poesio (2008, §2.6.2):

```
Do = (1/d_max) · (1/N) · Σ_i d(k_A(i), k_B(i))                     (discordância observada)
De = (1/d_max) · Σ_j Σ_l p(k_j|A) · p(k_l|B) · d(k_j, k_l)          (discordância esperada)
κw = 1 − Do / De
```
Fonte: Artstein & Poesio, *Computational Linguistics* 34(4), https://aclanthology.org/J08-4004.pdf · T1 · `verified` (lido no PDF).

Pesos de distância para uma escala de K classes, com i e j sendo as posições:
- **linear:** `d(i,j) = |i − j|`
- **quadrático:** `d(i,j) = (i − j)²`

São as definições padrão da literatura. A forma geral foi verificada; a fórmula exata dos pesos linear e quadrático e a equivalência entre o κw quadrático e o ICC (Fleiss & Cohen 1973) foram vistas em fonte secundária (snippet), não no original → `unverified (fonte primária não aberta)`.

**Recomendação:** usar o **quadrático**, porque pune mais o erro de 2 ou mais classes, que é o que move preço. Reportar também o linear e o não ponderado.

**Exemplo resolvido** (20 imóveis, 2 corretores, 3 classes; calculado com script próprio):
- Matriz A×B: `[[4,1,0],[1,6,1],[0,1,6]]`.
- Marginais A = B = (5, 8, 7).
- Não ponderado: Do = 4/20 = 0,200; De = 1 − (25+64+49)/400 = 0,655 → **κ = 0,695**.
- Linear (d_max = 2): Do = (4·1)/20/2 = 0,100; De = 0,415 → **κw = 0,759**.
- Quadrático (d_max = 4): Do = (4·1)/20/4 = 0,050; De = 0,295 → **κw = 0,831**.
- Leitura: todas as discordâncias são de 1 nível, por isso o quadrático "perdoa" mais.

### 4.4 Faixas de interpretação do kappa (com fonte)

| κ | Landis & Koch (1977) | McHugh (2012) |
|---|---|---|
| < 0 | Poor | — |
| 0,00–0,20 | Slight | None |
| 0,21–0,40 | Fair | Minimal (0,21–0,39) |
| 0,41–0,60 | Moderate | Weak (0,40–0,59) |
| 0,61–0,80 | Substantial | Moderate (0,60–0,79) |
| 0,81–1,00 | Almost perfect | Strong (0,80–0,90) · Almost perfect (> 0,90) |

- Landis & Koch: tabela reproduzida pelo documento oficial da EHS, https://assets.publishing.service.gov.uk/media/5a7b972140f0b62826a048e4/Surveyor_variability.pdf · T1 · `verified` (reprodução oficial; Biometrics 33:159–174 não aberto).
- McHugh: https://pmc.ncbi.nlm.nih.gov/articles/PMC3900052/ · T1 · `verified`. Ela afirma que "qualquer kappa abaixo de 0,60 indica concordância inadequada".
- Krippendorff, segundo Artstein & Poesio (2008): **0,80** como mínimo, com 0,67–0,80 apenas para "conclusões tentativas" (`verified`, lido no PDF).

### 4.5 ICC (escores contínuos: por exemplo pontuação 0–100 de conservação, idade aparente)
Forma **ICC(2,1)** (Shrout & Fleiss) = *two-way random, absolute agreement, single rater* (McGraw & Wong):

```
ICC(2,1) = (MSR − MSE) / [ MSR + (k − 1)·MSE + k·(MSC − MSE)/n ]
```
MSR = quadrado médio entre imóveis (linhas); MSC = quadrado médio entre avaliadores (colunas); MSE = quadrado médio do erro; n = nº de imóveis; k = nº de avaliadores. **Usar absolute agreement**, porque um corretor sistematicamente "generoso" tem de ser penalizado.

Faixas de Koo & Li, aplicadas ao **IC95%** e não ao ponto estimado: < 0,50 pobre · 0,50–0,75 moderada · 0,75–0,90 boa · > 0,90 excelente. Amostra: "pelo menos 30 amostras heterogêneas e pelo menos 3 avaliadores". Os autores admitem que "não há valores padrão de confiabilidade aceitável". Fonte: Koo & Li 2016, https://pmc.ncbi.nlm.nih.gov/articles/PMC4913118/ · T1 · `verified` (fórmula reconstruída da Tabela 3 pelo WebFetch; conferir contra o PDF antes de codificar).

### 4.6 Mais de dois avaliadores
Fleiss' kappa ou Krippendorff's α, com distância ordinal ou intervalar. O α é `α = 1 − Do/De` com uma função de distância escolhida (Artstein & Poesio, `verified`). **Recomendação: Krippendorff's α ordinal**, porque aceita dados faltantes (nem todo corretor avalia todo caso).

### 4.7 Tamanho mínimo de amostra para calibração
Bujang et al. 2024, com α = 0,05, poder de 80% e H0: κ = 0. Fonte: https://synapse.koreamed.org/articles/1516086380 · T1 · `verified` (paráfrase WebFetch, tabela transcrita).

Tamanho mínimo n para o kappa:

| Categorias | κ alvo = 0,4 | 0,5 | 0,6 | 0,7 |
|---|---|---|---|---|
| 3×3 | 29 | 18 | 12 | 9 |
| 5×5 | 15 | 9 | 7 | 5 |
| 6×6 | 13 | 8 | 6 | 4 |

Para o ICC (2 medidas, H0 = 0): R1 = 0,5 → 22; 0,6 → 15; 0,7 → 10. Recomendação dos autores: **≥ 30** no piloto.

Ressalva importante: essas tabelas testam **κ > 0**, não **κ ≥ 0,80**. Para demonstrar que κ é maior ou igual a um limiar alto com IC estreito, o n precisa ser bem maior. Por isso a proposta da casa é **n ≥ 30 casos por sessão de calibração e ≥ 50 casos na validação inicial**, com IC95% reportado (`house-proposal`). Bujang & Baharum 2017 recomendam **dobrar o n** quando as marginais forem desiguais (snippet da busca; a página está bloqueada por Anubis → `unverified`).

### 4.8 Limiares de aceite propostos para a One (house-proposal, ancorados nas fontes acima)

| Nível | Métrica | Aceite | Âncora |
|---|---|---|---|
| Classe final (padrão; conservação) | κw quadrático (2 avaliadores) ou α ordinal (≥ 3) | **≥ 0,80**, com limite inferior do IC95% ≥ 0,70 | Krippendorff 0,80; McHugh "strong" |
| Cada item crítico do checklist (binário) | κ + % de concordância | κ ≥ 0,60 **e** Po ≥ 90% | McHugh (< 0,60 inadequado); EHS (prevalência) |
| Escore contínuo (pontuação 0–100, idade aparente) | ICC(2,1) absolute | limite inferior do IC95% ≥ 0,75 | Koo & Li "good" |
| Corretor individual contra gabarito | κw quadrático contra o gabarito | ≥ 0,80 para certificar; 0,70–0,79 para retreino | proposta da casa (§7) |

### 4.9 Validade de constructo (o checklist explica preço?)
Confiabilidade não basta: um checklist pode ser reprodutível e ainda irrelevante para o preço. O teste é a **contribuição incremental no modelo de preço** (house-proposal; método hedônico padrão, com o mesmo raciocínio de 3.1 e 3.2):

1. Modelo base: `ln(P) = β0 + β·área + localização (bairro/condomínio) + idade + data + tipologia + ε`.
2. Modelo com a classe do checklist como **dicotômicas** (uma por classe, com uma de referência).
3. Teste F parcial no aumento de R² ajustado e comparação do MAPE em validação cruzada (k-fold). A EHS e a NBR exigem que se use o **R² ajustado** (2º Projeto NBR 14653-2, A.4).
4. **Monotonicidade:** os coeficientes têm de crescer com a classe, e cada passo de padrão tem de pesar mais do que o anterior. Inversão = escala mal construída.
5. Repetir com a **nota antiga (opinião)** no lugar do checklist. O checklist só é aprovado se tiver ganho maior ou igual ao da opinião, com menor dispersão entre corretores.
6. Resíduos do motor de fatores: correlacionar o resíduo `ln(P_obs/P_est)` com cada item do checklist. Um item com correlação significativa indica fator mal calibrado.

Escala: com centenas de negócios na Granja Viana, o modelo de validação de constructo é viável. Pela regra da NBR, `n ≥ 3(k+1)`, e cada classe precisa de `ni ≥ 3` dados se `n ≤ 30`, `ni ≥ 10% n` se `30 < n ≤ 100` e `ni ≥ 10` se `n > 100` (2º Projeto, item com essas faixas, `verified` no PDF). Classes raras (luxo, sem valor) podem ter de ser agrupadas para a validação.

---

## 5. Como a NBR 14653-2 trata variáveis qualitativas (R4)

**Fonte lida:** ABNT/CB-02, *2º Projeto de Revisão ABNT NBR 14653-2*, outubro de 2010, "**Não tem valor normativo**", https://www.galaxcms.com.br/up_arquivos/1149/21-20170124191446.pdf · T2 (projeto público de norma) · `verified` como texto do projeto. **O texto publicado (NBR 14653-2:2011) não foi lido** → `unreachable`. Fallback: o projeto de 2010. Pendência: **comprar a norma** e conferir numeração e redação.

| Tema | Texto do projeto (lido no PDF) |
|---|---|
| Definições (3.6, 3.7) | **Códigos ajustados** = "escala extraída dos elementos amostrais originais por meio de modelo de regressão, com a utilização de variáveis dicotômicas". **Códigos alocados** = "escala lógica ordenada para diferenciar as características qualitativas dos imóveis". |
| Ordem de prioridade (8.2.1.x, planejamento) | "Sempre que possível, recomenda-se a adoção de variáveis quantitativas." As diferenças qualitativas, em ordem: **a)** "tantas variáveis dicotômicas quantas forem necessárias"; **b)** variáveis *proxy*, por exemplo "custos unitários básicos [...] para expressar **padrão construtivo**" e "coeficientes de depreciação para expressar **estado de conservação**"; **c)** códigos ajustados (o modelo intermediário deve constar no laudo); **d)** códigos alocados conforme A.6. |
| A.5 Dicotômicas | "vedada a extrapolação ou interpolação"; usualmente 0/1. |
| A.6 Códigos alocados | Critérios "devem ser explicitados, com a descrição necessária e suficiente de cada código [...] de forma a permitir o claro enquadramento dos dados de mercado e do imóvel avaliando". Escala com "números naturais consecutivos em ordem crescente (1, 2, 3...)", valor inicial 1. "Recomenda-se a utilização prévia da análise de agrupamento". "**É vedada a extrapolação** de variáveis expressas por códigos alocados." |
| A.7 Códigos ajustados | Exige "pelo menos três dados por característica". "É vedada a extrapolação ou a interpolação". |
| Micronumerosidade | `n ≥ 3(k+1)`; ni (dados da mesma característica, para dicotômicas e códigos) ≥ 3 se n ≤ 30; ≥ 10% n se 30 < n ≤ 100; ≥ 10 se n > 100. |
| Tabela 1 (regressão) | Item 2, dados mínimos: **6(k+1)** grau III, **4(k+1)** grau II, **3(k+1)** grau I. Item 5, significância de cada regressor: 10% / 20% / 30%. Item 6, teste F: 1% / 2% / 5%. Item 4, extrapolação: não admitida no grau III. Tabela 2: mínimo de **16 / 10 / 6** pontos. |
| 9.2.1.3 | Na regressão é permitido "tratamento prévio [...] limitado a um único fator de homogeneização". |
| Tabela 3 (fatores) | Dados mínimos: **12 / 5 / 3**. Intervalo do conjunto de fatores: **0,80–1,25** (III), **0,50–2,00** (II), **0,40–2,50** (I, com a nota de que, com menos de 5 dados, vale 0,80–1,25). Item 3, grau III: dados "com foto e características observadas pelo autor do laudo". Tabela 4: mínimo de **10 / 6 / 4** pontos. |
| 8.2.1.4.2 e Anexo B | Fatores "calculados por metodologia científica", com validade temporal e regional, "revisados no prazo máximo de quatro anos". Publicados por entidades técnicas regionais (por exemplo IBAPE) ou deduzidos pelo avaliador com a metodologia anexada. B.2.2: cada fator do dado em relação ao avaliando deve ficar entre 0,50 e 2,00. |
| Item 10 (laudo) j) | "A escala utilizada para definir as diferenças qualitativas deve ser especificada de modo a fundamentar o correto agrupamento dos dados de mercado." |
| **Restrição "códigos alocados → no máximo grau II"** | **Não está no projeto de 2010.** Uma fonte secundária (snippet de busca) afirma que existe no texto de 2011. → `unverified` e `contested` até a leitura da norma comprada. |

**Implicações para o checklist (house-proposal):**
- **Motor A (fatores IBAPE):** a classe sai do checklist e escolhe o coeficiente oficial de padrão e de depreciação (Ross-Heidecke). Aí entra como fator, sem código. O que a NBR exige é a escala **explicitada e reprodutível**, o que o checklist entrega, e as fotos "observadas pelo autor", que o protocolo fotográfico cobre (grau III, item 3).
- **Motor de regressão (validação ou futuro):** registrar a classe para que possa entrar como **dicotômicas** (preferência a) ou como **proxy** (CUB para padrão, coeficiente de depreciação para conservação, preferência b). Os dois são preferidos pela norma aos códigos alocados. Guardar também os itens brutos, para que códigos ajustados possam ser estimados quando houver ≥ 3 dados por classe.
- **Nunca extrapolar:** se o avaliando é "luxo" e a amostra não tem luxo, o sistema tem de bloquear ou rebaixar o grau, e não estimar.

---

## 6. Protocolo de validação para uma imobiliária pequena (10–20 corretores, centenas de negócios) — house-proposal

| Fase | O quê | Métrica e aceite | Quando |
|---|---|---|---|
| **V0. Gabarito** | Montar um banco de **≥ 60 casos** (fotos padronizadas + dados do checklist) cobrindo todas as classes, com ≥ 5 casos por classe de conservação e de padrão. A classe correta sai da **regra aplicada aos fatos** e é revisada por 2 avaliadores independentes (engenheiro avaliador ou corretor-mestre). Divergência entre eles = item ambíguo → reescrever o item. | κw entre os 2 revisores ≥ 0,90 | antes do lançamento |
| **V1. Piloto de confiabilidade (fotos)** | Todos os corretores preenchem o checklist em **30 casos** do banco (ordem aleatória, às cegas). | α ordinal ≥ 0,80 na classe; κ ≥ 0,60 e Po ≥ 90% em cada item crítico. Item reprovado → reescrever ou trocar por medida mais objetiva. | semana 1–2 |
| **V2. Teste in loco (pares)** | **≥ 30 imóveis** visitados por 2 corretores independentes no mesmo dia (como no *call-back* da EHS). Captura o que foto não mostra: umidade, funcionamento, cheiro. | κw quadrático ≥ 0,80 (limite inferior do IC95% ≥ 0,70); ICC(2,1) do escore com limite inferior do IC95% ≥ 0,75 | mês 1–3 |
| **V3. Validade de constructo** | Rodar §4.9 com ≥ 100 negócios fechados (preço real). | Ganho de R² ajustado com F parcial significativo (α = 10%, como no grau III, item 5 da Tabela 1); coeficientes monotônicos; checklist ≥ opinião antiga | mês 3–6 |
| **V4. Monitoramento contínuo** | (a) **5–10%** das captações sorteadas para re-vistoria por outro corretor; (b) concordância com o classificador de fotos (§3) como sinal; (c) por corretor, a tendência média (viés) contra o gabarito ou o par. É a ideia de variância correlacionada do surveyor da EHS. | Alerta se a tendência do corretor ≥ 0,5 classe ou se o κ móvel de 90 dias < 0,70 | contínuo, revisão trimestral |
| **V5. Revisão da escala** | Anual, ou quando os fatores IBAPE forem revistos (a NBR fala em ≤ 4 anos para fatores). | — | anual |

Cada aplicação do checklist grava evento imutável com versão do checklist, corretor, data, respostas, hashes das fotos e classe derivada. É o que permite auditar e recalcular quando a regra mudar.

---

## 7. Formação dos corretores como avaliadores (R8)

### 7.1 O que a evidência diz sobre treinar avaliadores

| # | Achado | Fonte · camada · status |
|---|---|---|
| 7.1.1 | O **Frame-of-Reference (FOR) training** foi proposto por **Bernardin & Buckley (1981)** "como alternativa ao *rater error training* em resposta aos resultados inconsistentes" deste. Protocolo descrito (Pulakos 1984/1986): ler as definições das dimensões e as âncoras da escala; discutir comportamentos que ilustram cada nível; praticar com casos mistos; dar **feedback explicando por que o caso recebe a nota-alvo** em cada dimensão (cerca de 45 min no estudo). | Gorman, Jackson, Meriac, Himmler & Contreras (2024), *Industrial and Organizational Psychology* 17(2):206–219 · https://www.cambridge.org/core/product/9A52F6415E2EA4385BA30D5B2B20A410/core-reader · T1 · `verified` (paráfrase WebFetch) |
| 7.1.2 | **Roch, Woehr, Mishra & Kieszczynska (2012)**, *J. Occupational and Organizational Psychology* 85(2):370–395, atualizam a meta-análise de Woehr & Huffcutt (1994) com "mais de quatro vezes" o número de estudos. Concluem que o FOR "é um método eficaz de melhorar a acurácia". O *differential accuracy* de Borman e a acurácia comportamental são os tipos mais melhorados. | resumo via busca; Wiley devolveu 403 · https://bpspsychub.onlinelibrary.wiley.com/doi/10.1111/j.2044-8325.2011.02045.x · T1 · `verified` só a conclusão qualitativa |
| 7.1.3 | **Tamanhos de efeito:** d ≈ 0,50 (Roch et al.) e d ≈ 0,83 (Woehr & Huffcutt 1994) para o FOR na acurácia. | slide de conferência visto só no snippet da busca · `unverified` (artigos com paywall; **não usar até ler o original**) |
| 7.1.4 | **Rater error training (RET)**, que ensina a "evitar halo e leniência", reduz os erros de distribuição, mas **não melhora a acurácia**. Essa é uma afirmação comum na literatura. | só snippet de dissertação · `unverified` |

**Consequência para o curso (house-proposal):** treinar por **FOR**: definição de cada item e de cada classe + exemplos-âncora fotográficos por nível + prática + feedback contra o gabarito com a explicação da regra. **Não** basta alertar sobre vieses (o RET).

### 7.2 Como órgãos de inspeção e avaliação treinam e certificam

| Órgão | Prática | Fonte · camada · status |
|---|---|---|
| ASHI (EUA) | Para ser ASHI Certified Inspector: passar no **National Home Inspector Examination (NHIE)**, prova da EBPHI "desenvolvida e mantida segundo padrões psicométricos aceitos" e "legalmente defensável"; ter **relatórios verificados** quanto à conformidade com o Standard of Practice; comprovar **≥ 250 inspeções pagas** ("quase um ano de trabalho"); fazer **20 h/ano** de educação continuada. | ASHI ACI Handbook 2024 · https://www.homeinspector.org/wp-content/uploads/2025/01/2024_AE_ACI_Handbook_7.22.24.pdf · T2 · `verified` (lido no PDF) |
| NHIE | Nota de corte: escalonada 500 numa escala de 200–800; 200 questões. | site oficial com 403; dado só em notícia antiga e em guia de terceiros · `unverified` |
| InterNACHI | Prova online e requisitos | https://www.nachi.org/certification.htm devolveu 403 · `unreachable` |
| IBAPE Nacional | Certificação em Engenharia de Avaliações conforme a **ABNT NBR ISO/IEC 17024** (certificação de pessoas). Comissão de exame com ≥ 3 examinadores já certificados. Exige **experiência mínima de 2 anos**. **Aprovação com ≥ 60%** no exame. **Validade de 3 anos** com recertificação. | Regulamento de Certificação Profissional 2025 · https://ibape-nacional.com.br/site/wp-content/uploads/2025/09/REGULAMENTO-CERTIFICACAO-PROFISSIONAL-2025-1.pdf · T2 · `verified` (lido no PDF) |
| IBAPE (cursos) | Curso Básico de Inspeção Predial baseado na NBR 16747:2020 e na Norma IBAPE 2025 (por exemplo IBAPE-SC, 25 e 26/06/2026). | https://portal.crea-sc.org.br/agenda_evento/curso-basico-de-inspecao-predial-promove-atualizacao-tecnica-em-balneario-camboriu/ · T2 · `unverified` (visto só no snippet) |
| Fannie Mae / Freddie Mac (PDC) | Coletor treinado em "todos os aspectos da coleta e do UPD"; verificação anual de antecedentes; revisão anual de credenciais; QC por amostragem; procedimento de suspensão; educação continuada a cada mudança do dataset. | §2.5 e §2.6 · T1 · `verified` |
| EHS (Reino Unido) | Briefing uniforme, manuais, supervisão em campo, *refresher briefings*, **calibration workbooks**, teto de casos por surveyor. | §1.2 · T1 · `verified` |

Padrão comum entre todos: **prova de conhecimento + verificação de trabalho real + prazo de validade com recertificação + educação continuada + supervisão e QC por amostragem.**

### 7.3 Programa de calibração proposto (house-proposal)

1. **Gabarito.** Use o banco V0 (§6): ≥ 60 casos com fotos no protocolo padrão. A classe correta é **sempre a saída da regra aplicada aos fatos** e é revisada por 2 especialistas (κw ≥ 0,90 entre eles). Cada caso guarda a explicação "item X = sim por causa da foto Y → regra Z → classe".
2. **Formação (FOR).**
   - Uma aula por sistema ou item, no formato da escola: definição + 2–3 âncoras fotográficas por nível + armadilhas.
   - Depois, um bloco de prática com 15 casos e feedback imediato.
   - O feedback mostra a regra, não a opinião do instrutor.
3. **Prova de certificação.**
   - **30 casos** inéditos, sorteados e estratificados por classe. A base é Koo & Li (≥ 30); para 5–6 categorias e κ ≥ 0,6, Bujang pede n ≥ 6–7, e 30 dá margem para IC.
   - **Aprovado:** κw quadrático ≥ 0,80 contra o gabarito na classe final **e** ≥ 90% de acerto nos itens críticos (umidade ou infiltração, trincas, cobertura, instalações).
   - **Faixa de retreino:** 0,70–0,79 → refaz o módulo dos itens errados e nova prova em até 15 dias.
   - **Reprovado:** < 0,70 → não pode captar sozinho. Capta em dupla com um corretor certificado até passar.
4. **Recalibração.**
   - **Trimestral:** 10 casos novos, para medir deriva. Esse é o *refresher* da EHS.
   - **Recertificação anual:** 30 casos.
   - **Fora de ciclo**, sempre que a versão do checklist mudar ou que o monitoramento V4 sinalizar o corretor (viés ≥ 0,5 classe ou κ de 90 dias < 0,70).
5. **Corretor que falha.**
   - Primeira falha: retreino direcionado aos itens errados.
   - Segunda falha consecutiva: captações dele passam a exigir **revisão obrigatória** (segundo corretor ou revisão pelas fotos) antes de alimentar o avaliador de preço.
   - O sistema registra a classe com a flag `nao_certificado`. É a mesma lógica de "suspensão" exigida pela Fannie Mae para coletores.
6. **Métricas do programa:** taxa de aprovação na primeira tentativa, κ médio por item (os piores itens são reescritos), tempo de preenchimento (meta ≤ 15 min) e tendência individual por corretor.

---

## 8. Riscos e o que mudaria esta resposta

- **Texto final da NBR 14653-2:2011.** Se confirmar "códigos alocados → máximo grau II", o checklist deve alimentar dicotômicas ou proxy e nunca código alocado.
- **Tamanhos de efeito do FOR** (Roch 2012 e Woehr & Huffcutt 1994): ainda não lidos. A recomendação de usar FOR não depende do número exato.
- **Prevalência:** se quase tudo cair em 1–2 classes (como na UAD, onde cerca de 86% está em C3/C4 segundo a Restb.ai, T4), o kappa fica instável. Nesse caso, estratificar o gabarito e reportar sempre Po + κ + IC.
- **Viés intencional:** Eriksen et al. mostram que appraisers inflaram atributos do subject. O corretor tem conflito de interesse (captação e preço). Mitigação: fato com foto obrigatória + classe derivada pelo sistema + re-vistoria amostral + flag do classificador de fotos.

---

## 9. Checklist contra os critérios do §6 do brief (os que se aplicam a esta parte)

- [x] **Nenhuma etapa do cálculo depende de julgamento livre.** As métricas e o protocolo exigem fatos → regra → classe. O gabarito vem da regra (§6 V0, §7.3). Resta um julgamento humano na revisão do gabarito, medido com κ ≥ 0,90.
- [~] **Todo coeficiente tem fonte primária ou está marcado `unverified` com plano.**
  - Lidos na fonte: kappa, κw (forma geral), ICC(2,1), Landis-Koch, McHugh, Koo-Li, Krippendorff 0,80, tamanhos de Bujang, tabelas 1 a 4 da NBR (projeto de 2010).
  - `unverified`, com plano: pesos linear e quadrático no original (Cohen 1968, Fleiss-Cohen 1973) e os d do FOR (ler os artigos); restrição de códigos alocados (comprar a NBR 14653-2:2011); NHIE e InterNACHI (acessar os sites oficiais).
- [x] **Exemplo resolvido reproduzível à mão:** κ, κw linear e κw quadrático para uma matriz 3×3 (§4.3).
- [ ] **Rubric em ≤ 15 min com fotos:** fora desta parte. Aqui só se define o tempo como métrica de monitoramento (§7.3 item 6).
- [x] **Métrica de aceite do rubric definida com fonte:** §4.8 e §7.3. Os limiares ancorados em fontes são `verified`; a escolha do nível é `house-proposal`.
- [ ] **Escala da migração 264 contra a norma:** fora desta parte.
- [x] **R8 (didática e calibração):** FOR, comparação com RET, práticas de ASHI, IBAPE, Fannie Mae e EHS, e um programa com gabarito, n, limiar, frequência e consequência (§7).

---

## 10. Registro de fontes (para o source register)

| Fonte | URL | Camada | Status |
|---|---|---|---|
| Eriksen, Kuang & Zhu, AEA 2021 | https://www.aeaweb.org/conference/2021/preliminary/paper/rFbSGyz6 | T2 | verified |
| DCLG EHS Surveyor Variability (2013) | https://assets.publishing.service.gov.uk/media/5a7b972140f0b62826a048e4/Surveyor_variability.pdf | T1 | verified |
| Kempton et al. 2001 (resumo) | https://www.emerald.com/insight/content/doi/10.1108/02630800110406658/full/html | T1 | verified (resumo) |
| Platinum Data Solutions 2015 | https://www.prnewswire.com/news-releases/property-condition-and-quality-ratings-differ-from-previously-reported-data-in-39-of-appraisals-300161540.html | T4 | unverified |
| Freddie Mac FAQ UAD | https://sf.freddiemac.com/faqs/uad-and-forms-redesign | T1 | verified |
| UAD C/Q Definitions v1.0 | https://sf.freddiemac.com/docs/pdf/uad-condition-quality-ratings-definitions.pdf | T1 | verified |
| UAD 3.6 Photo Job Aid v1.0 | https://sf.freddiemac.com/docs/pdf/uad-photo-and-image-job-aid.pdf | T1 | verified |
| Fannie Selling Guide B4-1.3-05 | https://selling-guide.fanniemae.com/sel/b4-1.3-05/improvements-section-appraisal-report | T1 | verified |
| Fannie Selling Guide B4-1.4-11 | https://selling-guide.fanniemae.com/sel/b4-1.4-11/value-acceptance-property-data | T1 | verified |
| Freddie Mac PDC Overview | https://sf.freddiemac.com/articles/insights/property-data-collection-an-overview | T1 | verified |
| Fannie Mae Perspectives | https://www.fanniemae.com/research-and-insights/perspectives/advancing-collateral-valuation | T1 | unverified (403) |
| Koch et al. 2018 | https://arxiv.org/html/1804.10113v1 | T1/T2 | verified |
| Koch et al. JERER 2026 | https://www.emerald.com/jerer/article/19/1/116/1277206/From-platforms-to-price-the-impact-of-condition | T1 | verified (resumo) |
| Giving Eyes to AVMs | https://link.springer.com/article/10.1007/s11146-026-10071-w | T1 | unverified (paywall) |
| Restb.ai blog | https://blog.restb.ai/impact-of-condition-and-quality-on-appraisal-accuracy | T4 | unverified |
| McHugh 2012 | https://pmc.ncbi.nlm.nih.gov/articles/PMC3900052/ | T1 | verified |
| Koo & Li 2016 | https://pmc.ncbi.nlm.nih.gov/articles/PMC4913118/ | T1 | verified |
| Artstein & Poesio 2008 | https://aclanthology.org/J08-4004.pdf | T1 | verified |
| scikit-learn cohen_kappa_score | https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html | T3 | verified |
| Bujang et al. 2024 | https://synapse.koreamed.org/articles/1516086380 | T1 | verified |
| Bujang & Baharum 2017 | https://riviste.unimi.it/index.php/ebph/article/view/17614 | T1 | unverified (Anubis) |
| ABNT 2º Projeto NBR 14653-2 (2010) | https://www.galaxcms.com.br/up_arquivos/1149/21-20170124191446.pdf | T2 | verified (projeto; NBR 2011 unreachable) |
| Gorman et al. 2024 (FOR) | https://www.cambridge.org/core/product/9A52F6415E2EA4385BA30D5B2B20A410/core-reader | T1 | verified |
| Roch et al. 2012 | https://bpspsychub.onlinelibrary.wiley.com/doi/10.1111/j.2044-8325.2011.02045.x | T1 | verified (conclusão qualitativa); d unverified |
| ASHI ACI Handbook 2024 | https://www.homeinspector.org/wp-content/uploads/2025/01/2024_AE_ACI_Handbook_7.22.24.pdf | T2 | verified |
| IBAPE Regulamento Certificação 2025 | https://ibape-nacional.com.br/site/wp-content/uploads/2025/09/REGULAMENTO-CERTIFICACAO-PROFISSIONAL-2025-1.pdf | T2 | verified |
| InterNACHI | https://www.nachi.org/certification.htm | T2 | unreachable (403) |
