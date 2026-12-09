# Pesquisa: estado de conservação objetivo (Ross-Heidecke / IBAPE-SP) — R1, R2 (Ross-Heidecke, Ir, R), R3, R5, R6 e R8

Data de leitura de todas as fontes: **2026-12-09**. Pesquisa só de leitura; nenhum arquivo do repositório foi alterado.
Legenda de status: `verified` (≥2 fontes independentes, incluindo uma primária ou um laudo que reproduz a tabela oficial) · `contested` · `unverified` · `unreachable` · `house-proposal` (proposta da casa, não é norma).
Camadas: T1 norma/estudo oficial · T2 institucional · T3 especialista (COBREAP/COBRAC/Contecc, laudos de engenheiros, dissertações) · T4 comercial (só sinal).
Observação de método: os PDFs foram baixados e convertidos com `pdftotext`; as tabelas abaixo foram **copiadas do texto extraído**, não parafraseadas. Onde houve paráfrase (WebFetch), isso está dito.

---

## 0. Resposta curta (confiança: alta para as tabelas e fórmulas; média para o rubric, que é proposta da casa)

1. **O estudo oficial em vigor é o IBAPE/SP "Valores de Edificações de Imóveis Urbanos — Unidades Isoladas", atualização 2019** (Câmara de Avaliações 2016/2017 e 2018/2019). Os índices de Casa valem a partir de 01/11/2017. Não achei edição posterior a 2019 (busca em 2026-12-09). [S1] `verified` (S1 + S3, S5, S6).
2. **A escala oficial tem 9 estados (A a I), e não 6.** A Tabela 2 (coeficiente K) tem colunas só para A–H; o I ("sem valor", 100 %) é a ruína. Os percentuais são 0,00 · 0,32 · 2,52 · 8,09 · 18,10 · 33,20 · 52,60 · 75,20 · 100,00. Sua memória estava certa nos números; faltava o estado I. [S1, S2, S3, S4] `verified`.
3. **Fórmula oficial:** `Foc = R + K·(1 − R)` e `K = (1 − Ec)·{1 − [Ie/Ir + (Ie/Ir)²]/2}`. Recalculei com a fórmula fechada as 400 células da Tabela 2 oficial (50 linhas × 8 estados): **todas batem** até a 4ª casa decimal. [S1] `verified`.
4. **Ir e R para casas:** rústico e proletário 60 anos; econômico, simples, médio e superior 70 anos; fino e luxo 60 anos; R = 20 % em todos. [S1, S2] `verified`. **Apartamentos saíram do estudo de 2019.** O Ir/R de apartamento (60 anos; 50 anos para fino e luxo; R 20 %) só existe na edição antiga e nos laudos que a usam. [S2, S6] `contested`. Fica para decisão do dono.
5. **Idade (Ie):** pelo estudo, Ie é a idade estimada **pelo obsoletismo** (arquitetura, funcionalidade, materiais dos revestimentos). Ie **nunca pode passar da idade real**. O estado de conservação **não entra** na fixação de Ie. [S1 §3.2.6–3.2.7] `verified` (texto primário; laudos S5 e S15 usam "idade aparente").
6. **Escala da migração 264:** está **incompleta** (faltam D, F e H). Além disso, os nomes não seguem o texto oficial. O ajuste é trocar para os 9 códigos A–I com os rótulos oficiais (§8).
7. **Objetividade:** o próprio Quadro 1 já descreve cada estado pela **intervenção necessária**: pintura, fissuras, estrutura, instalações, revestimentos, impermeabilização ou telhado. Isso permite um checklist em que cada dimensão aponta um estado mínimo e o pior deles vence (§6, `house-proposal` fiel ao texto oficial). Há evidência T1 (English Housing Survey) de que perguntas factuais e categóricas têm concordância quase perfeita entre vistoriadores, e opiniões sobre "condição" têm concordância baixa (§5.3).

---

## 1. Fontes

| ID | Fonte (URL exata) | Camada | Lida em | Status / observação |
|---|---|---|---|---|
| S1 | IBAPE/SP, *Valores de Edificações de Imóveis Urbanos — Unidades Isoladas*, atualização 2019. É o texto integral, juntado como "Anexo 02" de um laudo do processo TJSP 1002855-68.2019.8.26.0001 (fls. 281 em diante): https://cdn1.megaleiloes.com.br/batches/63473/megaleiloes_laudo_J63473_210330-161013.pdf | T1 (estudo oficial) por meio de um laudo T3 | 2026-12-09 | `verified`. É cópia do estudo dentro de processo judicial, não o PDF do IBAPE. **Atualização do orquestrador (2026-12-09): P1 fechada** — o original é público no IBAPE-SP (https://www.ibape-sp.org.br/wp-content/uploads/2025/12/1622144809-1571834643-veiu-0410-baixa.pdf, T1, lido em 2026-12-09); Quadro 1, Tabela 1 e Tabela 2 conferidos no original e idênticos à cópia judicial. |
| S2 | Doubek Lopes, J. T., *Depreciação de Edificações*, XVIII COBREAP (IBAPE/IBAPE-MG): https://biblioteca.ibape-nacional.com.br/wp-content/uploads/2015/11/Palestra_EstudosDepreciacaoVidasUteisBens.pdf | T3 | 2026-12-09 | Reproduz a escala, a Tabela K (3 casas decimais) e o Ir/R da edição antiga, **com apartamentos**. **Contém erros nos exemplos** (ver §3.5). |
| S3 | TJSP/CAJUFA, relatório "Novo Centro Administrativo do Estado de SP", 2025, item 2.7: https://www.tjsp.jus.br/Download/SecaoDireitoPublico/Pdf/Cajufa/CENTRO-ADMINISTRATIVO-DO-ESTADO-DE-SP-2025.pdf | T2 | 2026-12-09 | Mesma escala A–I e a mesma fórmula `Foc = R + K x (1-R)`. Usa R-8N = R$ 2.085,95/m² e o padrão "Edificações – Valores de Venda – 2002 (Adequação)". |
| S4 | Anais COBRAC 2018 (UFSC), artigo de análise comparativa de Ross-Heidecke em Florianópolis, Tabela 2: https://ojs.sites.ufsc.br/index.php/cobrac/article/download/10843/9274/39986 | T3 | 2026-12-09 | As descrições dos estados ("adaptado de PEREIRA 2013") são idênticas às do Quadro 1 de S1. O artigo também diz que estados além de "e" são difíceis de identificar só por foto. |
| S5 | Laudo pericial do processo TJSP 1004687-16.2018.8.26.0020 (fls. 405 e seguintes): https://static.suporteleiloes.com.br/leilaobrasil/leiloes/lotes/anexos/64833a3067753.pdf | T3 | 2026-12-09 | Casa simples, Ie (idade aparente) 35, Ir 70, Ie/Ir 50 %, estado C, K = 0,6093, Foc 0,6874 e `VB = Área × R8N × Pc × Foc`. |
| S6 | Laudo do processo TJSP 0220266-11.2006.8.26.0100: https://cdn1.megaleiloes.com.br/batches/98855/megaleiloes_laudo_J98855_240417-102823.pdf | T3 | 2026-12-09 | Apartamento com Ir 60 e R 0,2. Em 74 %, estado "e", K = 0,292 (a fórmula dá 0,2917). |
| S7 | Silveira, F. L., dissertação (UPV/FEST, 2021), *Proposta para método de cálculo da depreciação… Ross-Heidecke*: https://biblioteca.ibape-nacional.com.br/wp-content/uploads/2022/06/Dissertação_Felipe-Lopes-Silveira_final_-09-Maio-21.pdf | T3 | 2026-12-09 | Traz a estrutura de custo por sistema (projeto padrão SINAPI), o Ross-Heidecke por elemento e a VUP da NBR 15575-1 reproduzida. Cita também a lista de anomalias elétricas do IBAPE-SP (2020). |
| S8 | Contecc 2022, *Avaliação de imóveis comerciais com a influência de manifestações patológicas utilizando o método de Ross-Heidecke*: https://www.confea.org.br/midias/uploads-imce/Contecc%202022/Civil/AVALIA%C3%87%C3%83O%20DE%20IM%C3%93VEIS%20COMERCIAIS%20COM%20A%20INFLU%C3%8ANCIA%20DE%20MANIFESTA%C3%87%C3%95ES%20PATOLOGICAS%20UTILIZANDO%20O%20M%C3%89TODO%20DE%20ROSS-HEIDECKE.pdf | T3 | 2026-12-09 | Aplica a "ficha de apuração detalhada" com pesos por etapa e um estado por etapa. |
| S9 | IBAPE Nacional, *Norma de Inspeção Predial*, 30/06/2025: https://biblioteca.ibape-nacional.com.br/wp-content/uploads/2025/06/norma-de-inspecao-predial-ibape-2025-1.pdf | T1 (norma IBAPE) | 2026-12-09 | Classificação por origem e Prioridades 1, 2 e 3. |
| S10 | Contecc 2022, *A inspeção predial conforme a NBR 16747:2020…*: https://www.confea.org.br/midias/uploads-imce/Contecc%202022/Civil/A%20INSPE%C3%87%C3%83O%20PREDIAL%20CONFORME%20A%20NBR%2016747_2020%20E%20SUA%20IMPORT%C3%82NCIA%20NA%20PREVEN%C3%87%C3%83O%20DE%20CAT%C3%81STROFES.pdf | T3 | 2026-12-09 | Confirma que a NBR 16747 usa anomalias endógena, exógena e funcional, falhas, e prioridades 1, 2 e 3. |
| S11 | Fannie Mae / Freddie Mac, *UAD Specification — Condition and Quality Rating Definitions*, v1.0, 29/04/2025 (cópia do Appendix F-1 do UAD 3.6): https://sf.freddiemac.com/docs/pdf/uad-condition-quality-ratings-definitions.pdf | T1 | 2026-12-09 | C1–C6 com critérios e exemplos. |
| S12 | Freddie Mac, *Q&A with Freddie Mac's Chief Appraiser… Quality and Condition Ratings*, 13/11/2024: https://sf.freddiemac.com/articles/insights/qa-with-freddie-macs-chief-appraiser-getting-it-right-with-property-quality-and-condition-ratings | T2 | 2026-12-09 | Lido via WebFetch (paráfrase com citações curtas). |
| S13 | RICS, *Description of the RICS Home Survey – Level 2*: https://www.rics.org/content/dam/ricsglobal/documents/standards/description_of_the_rics_home_survey_level_2.pdf | T1 | 2026-12-09 | Condition ratings 1, 2 e 3 (e NI). |
| S14 | UK DCLG, *English Housing Survey — Surveyor variability: a summary of the 2009-10 Surveyor Variability Study* (2013): https://assets.publishing.service.gov.uk/media/5a7b972140f0b62826a048e4/Surveyor_variability.pdf | T1 | 2026-12-09 | 300 imóveis revistoriados por um segundo vistoriador; kappa medido para 75 variáveis. |
| S15 | Laudo de avaliação da Prefeitura de SP, Av. Cândido José Xavier: https://capital.sp.gov.br/documents/d/desestatizacao_projetos/laudo_ava___08-_cod-_31___av-_candido_jose_xavier_r02 | T3 | 2026-12-09 | Usa "idade aparente" e estados "f"-6 e "e"-5. Valor da edificação = Ac × Foc × CUB × BDI. |
| S16 | Helene, P. (PhD Engenharia), *Fissuras — inspetor*: https://www.phd.eng.br/wp-content/uploads/2025/05/PHfFissurasInspetor1.pdf | T3 | 2026-12-09 | Diz que "trinca" e "rachadura" são termos leigos para fissura. |
| — | ABNT NBR 16747:2020, NBR 15575-1:2013 (VUP), NBR 9575 (abertura de fissura) | T1 | — | `unreachable` (normas pagas). Usei o fallback por S9, S10 e S7 e abri a pendência **P2: comprar as normas**. |
| — | Fannie Mae *Quality Insider* dez/2025 | T2 | 2026-12-09 | `unreachable` (HTTP 403). Não citado. |
| — | ASTM E2018, Building/Facility Condition Index | T1 | — | **Não pesquisado** por falta de tempo. Não citado. |

---

## 2. Tabela oficial (R1, R2) — IBAPE/SP VEIU Unidades Isoladas 2019 [S1]

### 2.1 Fórmulas (texto de S1, §3.2)

- `VB = CUB-SP × Pc × Ac × Foc` (Equação 5). VB é o valor **de venda** da benfeitoria, porque já embute o fator de comercialização médio. CUB-SP é o CUB do Sinduscon-SP pela NBR 12.721. Os laudos usam **R8N** [S3, S5]. O texto que li em S1 diz só "CUB-SP" (o Pc foi calibrado com CUB-SP de maio/2015 = R$ 1.205,79/m²). Status: R8N é `verified` na prática (S3, S5), mas não está literal no trecho lido de S1.
- `Foc = R + K × (1 − R)` (Equação 6). R é o residual pelo padrão (Tabela 1).
- `K = (1 − Ec) × {1 − [Ie/Ir + (Ie/Ir)²] / 2}` (Equação 7). O termo de Ross é `α = ½·[x + x²]`, com `x = Ie/Ir`, e então `K = (1 − α)·(1 − Ec)`.
- Valor do imóvel: `VI = (VT + VB) × FAM` (Equação 8). FAM é o fator de ajuste ao mercado, inferido na região.
- Enquadramento: usar o VEIU-2019 permite **Grau II** no item "estimativa dos custos de reedição" (S1 §3.5.2, Tabela 4). Para depreciação na quantificação de custo, chega ao Grau II do item 3 da Tabela 6 da NBR 14653-2:2011 (S1 §3.5.1).

### 2.2 Tabela 1 — Vida referencial (Ir) e valor residual (R) [S1] `verified` (S1 + S2)

| Grupo | Padrão | Ir (anos) | R |
|---|---|---|---|
| 1. Barraco | 1.1 Rústico / 1.2 Simples | 5 / 10 | 0 % / 0 % |
| 2. Casa | 2.1 Rústico | 60 | 20 % |
| | 2.2 Proletário | 60 | 20 % |
| | 2.3 Econômico | 70 | 20 % |
| | 2.4 Simples | 70 | 20 % |
| | **2.5 Médio** | **70** | **20 %** |
| | **2.6 Superior** | **70** | **20 %** |
| | **2.7 Fino** | **60** | **20 %** |
| | **2.8 Luxo** | **60** | **20 %** |
| 3. Galpão | 3.1 Econômico / 3.2 Simples / 3.3 Médio / 3.4 Superior | 60 / 60 / 80 / 80 | 20 % |
| 4. Cobertura | 4.1 Simples / 4.2 Médio / 4.3 Superior | 20 / 20 / 30 | 10 % |

**Apartamento (fora do VEIU 2019).** S1 diz literalmente que a edição retirou "Apartamentos e Escritórios (denominadas unidades padronizadas), que serão tratadas em estudo distinto". A edição antiga reproduzida em S2 tinha apartamentos econômico, simples, médio e superior com 60 anos, e fino e luxo com 50 anos, todos com R 20 %. O laudo S6 (apartamento, Ir 60, R 0,2) segue essa edição antiga. Status `contested`: é tabela de edição superada. Decisão D3.

Índices Pc de casa (só para o exemplo; a tabela completa de padrão é de outro agente): Médio 1,903 / 2,154 / 2,355; Superior 2,356 / 2,656 / 3,008; Fino 3,331 / 3,865 / 4,399; Luxo mínimo 4,843 (mín / médio / máx) [S1]. S5 usa 1,497 para casa simples, igual ao médio de S1.

### 2.3 Quadro 1 — Estado de conservação (Ec), texto oficial [S1] `verified` (S1 + S4 idênticos; percentuais também em S2 e S3)

| Ref. | Estado da edificação | Ec (%) | Características (texto oficial, com os erros de digitação do original corrigidos) |
|---|---|---|---|
| A | Nova | 0,00 | Edificação nova ou com reforma geral e substancial, com menos de dois anos, que apresente apenas sinais de desgaste natural da pintura externa. |
| B | Entre nova e regular | 0,32 | Edificação nova ou com reforma geral e substancial, com menos de dois anos, que apresente necessidade apenas de uma demão leve de pintura para recompor a sua aparência. |
| C | Regular | 2,52 | Edificação seminova ou com reforma geral e substancial entre 2 e 5 anos, cujo estado geral possa ser recuperado apenas com reparos de eventuais fissuras superficiais localizadas e/ou pintura externa e interna. |
| D | Entre regular e necessitando de reparos simples | 8,09 | Edificação seminova ou com reforma geral e substancial entre 2 e 5 anos, cujo estado geral possa ser recuperado com reparo de fissuras e trincas localizadas e superficiais e pintura interna e externa. |
| E | Necessitando de reparos simples | 18,10 | Edificação cujo estado geral possa ser recuperado com pintura interna e externa, após reparos de fissuras e trincas superficiais generalizadas, sem recuperação do sistema estrutural. Eventualmente, revisão do sistema hidráulico e elétrico. |
| F | Necessitando de reparos simples a importantes | 33,20 | … pintura interna e externa, após reparos de fissuras e trincas, com estabilização e/ou recuperação localizada do sistema estrutural. As instalações hidráulicas e elétricas possam ser restauradas mediante a revisão e com substituição eventual de algumas peças desgastadas naturalmente. Eventualmente possa ser necessária a substituição dos revestimentos de pisos e paredes, de um, ou de outro cômodo. Revisão da impermeabilização ou substituição de telhas da cobertura. |
| G | Necessitando de reparos importantes | 52,60 | … pintura interna e externa, com substituição de panos de regularização da alvenaria, reparos de fissuras e trincas, com estabilização e/ou recuperação de grande parte do sistema estrutural. As instalações hidráulicas e elétricas possam ser restauradas mediante a substituição das peças aparentes. A substituição dos revestimentos de pisos e paredes, da maioria dos cômodos, se faz necessária. Substituição ou reparos importantes na impermeabilização ou no telhado. |
| H | Necessitando de reparos importantes a edificação sem valor | 75,20 | … estabilização e/ou recuperação do sistema estrutural, substituição da regularização da alvenaria, reparos de fissuras e trincas. Substituição das instalações hidráulicas e elétricas. Substituição dos revestimentos de pisos e paredes. Substituição da impermeabilização ou do telhado. |
| I | Sem valor | 100,00 | Edificação em estado de ruína. |

NOTA oficial: "As características … devem ser tomadas como referência geral, cabendo ao avaliador a ponderação das observações colhidas em vistoria." É justamente essa ponderação livre que o rubric da §6 substitui por regra.

S1 §3.2.8 (o que a vistoria deve olhar): "condições aparentes de: sistema estrutural, de cobertura, hidráulico e elétrico; paredes, pisos e forros, inclusive seus revestimentos. Deve sopesar os custos para recuperação total da edificação."

### 2.4 Tabela 2 — Coeficiente de Ross-Heidecke K [S1], conferida célula a célula com a Equação 7

Para consultar: entra-se na linha com Ie/Ir (%) e na coluna com o estado. S2 traz a mesma tabela com 3 casas decimais (edição antiga), e os valores coincidem nos arredondamentos.

| Ie/Ir | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| 2% | 0,9898 | 0,9866 | 0,9649 | 0,9097 | 0,8106 | 0,6612 | 0,4692 | 0,2455 |
| 4% | 0,9792 | 0,9761 | 0,9545 | 0,9000 | 0,8020 | 0,6541 | 0,4641 | 0,2428 |
| 6% | 0,9682 | 0,9651 | 0,9438 | 0,8899 | 0,7930 | 0,6468 | 0,4589 | 0,2401 |
| 8% | 0,9568 | 0,9537 | 0,9327 | 0,8794 | 0,7836 | 0,6391 | 0,4535 | 0,2373 |
| 10% | 0,9450 | 0,9420 | 0,9212 | 0,8685 | 0,7740 | 0,6313 | 0,4479 | 0,2344 |
| 12% | 0,9328 | 0,9298 | 0,9093 | 0,8573 | 0,7640 | 0,6231 | 0,4421 | 0,2313 |
| 14% | 0,9202 | 0,9173 | 0,8970 | 0,8458 | 0,7536 | 0,6147 | 0,4362 | 0,2282 |
| 16% | 0,9072 | 0,9043 | 0,8843 | 0,8338 | 0,7430 | 0,6060 | 0,4300 | 0,2250 |
| 18% | 0,8938 | 0,8909 | 0,8713 | 0,8215 | 0,7320 | 0,5971 | 0,4237 | 0,2217 |
| 20% | 0,8800 | 0,8772 | 0,8578 | 0,8088 | 0,7207 | 0,5878 | 0,4171 | 0,2182 |
| 22% | 0,8658 | 0,8630 | 0,8440 | 0,7958 | 0,7091 | 0,5784 | 0,4104 | 0,2147 |
| 24% | 0,8512 | 0,8485 | 0,8297 | 0,7823 | 0,6971 | 0,5686 | 0,4035 | 0,2111 |
| 26% | 0,8362 | 0,8335 | 0,8151 | 0,7686 | 0,6848 | 0,5586 | 0,3964 | 0,2074 |
| 28% | 0,8208 | 0,8182 | 0,8001 | 0,7544 | 0,6722 | 0,5483 | 0,3891 | 0,2036 |
| 30% | 0,8050 | 0,8024 | 0,7847 | 0,7399 | 0,6593 | 0,5377 | 0,3816 | 0,1996 |
| 32% | 0,7888 | 0,7863 | 0,7689 | 0,7250 | 0,6460 | 0,5269 | 0,3739 | 0,1956 |
| 34% | 0,7722 | 0,7697 | 0,7527 | 0,7097 | 0,6324 | 0,5158 | 0,3660 | 0,1915 |
| 36% | 0,7552 | 0,7528 | 0,7362 | 0,6941 | 0,6185 | 0,5045 | 0,3580 | 0,1873 |
| 38% | 0,7378 | 0,7354 | 0,7192 | 0,6781 | 0,6043 | 0,4929 | 0,3497 | 0,1830 |
| 40% | 0,7200 | 0,7177 | 0,7019 | 0,6618 | 0,5897 | 0,4810 | 0,3413 | 0,1786 |
| 42% | 0,7018 | 0,6996 | 0,6841 | 0,6450 | 0,5748 | 0,4688 | 0,3327 | 0,1740 |
| 44% | 0,6832 | 0,6810 | 0,6660 | 0,6279 | 0,5595 | 0,4564 | 0,3238 | 0,1694 |
| 46% | 0,6642 | 0,6621 | 0,6475 | 0,6105 | 0,5440 | 0,4437 | 0,3148 | 0,1647 |
| 48% | 0,6448 | 0,6427 | 0,6286 | 0,5926 | 0,5281 | 0,4307 | 0,3056 | 0,1599 |
| 50% | 0,6250 | 0,6230 | 0,6093 | 0,5744 | 0,5119 | 0,4175 | 0,2963 | 0,1550 |
| 52% | 0,6048 | 0,6029 | 0,5896 | 0,5559 | 0,4953 | 0,4040 | 0,2867 | 0,1500 |
| 54% | 0,5842 | 0,5823 | 0,5695 | 0,5369 | 0,4785 | 0,3902 | 0,2769 | 0,1449 |
| 56% | 0,5632 | 0,5614 | 0,5490 | 0,5176 | 0,4613 | 0,3762 | 0,2670 | 0,1397 |
| 58% | 0,5418 | 0,5401 | 0,5281 | 0,4980 | 0,4437 | 0,3619 | 0,2568 | 0,1344 |
| 60% | 0,5200 | 0,5183 | 0,5069 | 0,4779 | 0,4259 | 0,3474 | 0,2465 | 0,1290 |
| 62% | 0,4978 | 0,4962 | 0,4853 | 0,4575 | 0,4077 | 0,3325 | 0,2360 | 0,1235 |
| 64% | 0,4752 | 0,4737 | 0,4632 | 0,4368 | 0,3892 | 0,3174 | 0,2252 | 0,1178 |
| 66% | 0,4522 | 0,4508 | 0,4408 | 0,4156 | 0,3704 | 0,3021 | 0,2143 | 0,1121 |
| 68% | 0,4288 | 0,4274 | 0,4180 | 0,3941 | 0,3512 | 0,2864 | 0,2033 | 0,1063 |
| 70% | 0,4050 | 0,4037 | 0,3948 | 0,3722 | 0,3317 | 0,2705 | 0,1920 | 0,1004 |
| 72% | 0,3808 | 0,3796 | 0,3712 | 0,3500 | 0,3119 | 0,2544 | 0,1805 | 0,0944 |
| 74% | 0,3562 | 0,3551 | 0,3472 | 0,3274 | 0,2917 | 0,2379 | 0,1688 | 0,0883 |
| 76% | 0,3312 | 0,3301 | 0,3229 | 0,3044 | 0,2713 | 0,2212 | 0,1570 | 0,0821 |
| 78% | 0,3058 | 0,3048 | 0,2981 | 0,2811 | 0,2505 | 0,2043 | 0,1449 | 0,0758 |
| 80% | 0,2800 | 0,2791 | 0,2729 | 0,2573 | 0,2293 | 0,1870 | 0,1327 | 0,0694 |
| 82% | 0,2538 | 0,2530 | 0,2474 | 0,2333 | 0,2079 | 0,1695 | 0,1203 | 0,0629 |
| 84% | 0,2272 | 0,2265 | 0,2215 | 0,2088 | 0,1861 | 0,1518 | 0,1077 | 0,0563 |
| 86% | 0,2002 | 0,1996 | 0,1952 | 0,1840 | 0,1640 | 0,1337 | 0,0949 | 0,0496 |
| 88% | 0,1728 | 0,1722 | 0,1684 | 0,1588 | 0,1415 | 0,1154 | 0,0819 | 0,0429 |
| 90% | 0,1450 | 0,1445 | 0,1413 | 0,1333 | 0,1188 | 0,0969 | 0,0687 | 0,0360 |
| 92% | 0,1168 | 0,1164 | 0,1139 | 0,1074 | 0,0957 | 0,0780 | 0,0554 | 0,0290 |
| 94% | 0,0882 | 0,0879 | 0,0860 | 0,0811 | 0,0722 | 0,0589 | 0,0418 | 0,0219 |
| 96% | 0,0592 | 0,0590 | 0,0577 | 0,0544 | 0,0485 | 0,0395 | 0,0281 | 0,0147 |
| 98% | 0,0298 | 0,0297 | 0,0290 | 0,0274 | 0,0244 | 0,0199 | 0,0141 | 0,0074 |
| 100% | 0,0000 | 0,0000 | 0,0000 | 0,0000 | 0,0000 | 0,0000 | 0,0000 | 0,0000 |

Para Ie/Ir fora das linhas pares, o mais exato é usar a Equação 7 direto. O laudo que carrega S1 usa 47,14 % no estado E e chega a K = 0,5360; pela fórmula dá 0,5350. Recomendação `house-proposal`: **o sistema calcula pela fórmula fechada, não pela tabela**. É a mesma equação, sem erro de interpolação, e fica reproduzível.

---

## 3. Métodos de cálculo e exemplo passo a passo (R3)

### 3.1 Idade Ie (idade "aparente" ou "estimada") — regra oficial [S1 §3.2.6–3.2.7] `verified`
- Ie "é aquela estimada em razão do **obsoletismo** da construção avalianda, quando deverá ser ponderada: a arquitetura, a funcionalidade e as características dos materiais empregados nos revestimentos".
- "Ie **não pode ser superior à sua idade real**. O estado de conservação **não deve ser levado em conta** na fixação desta idade."
- Nota histórica: S2 diz que a idade aparente "é muito subjetiva" e por isso não era usada na edição antiga, que usava idade real. O VEIU 2019 passou a usar Ie estimada. É uma mudança de edição, não uma contradição.

### 3.2 Casa reformada — como fixar Ie sem opinião (`house-proposal`, apoiada em S7 e S8)
O texto oficial só dá o teto (Ie ≤ idade real) e os critérios (arquitetura, funcionalidade, materiais). Para tirar o julgamento, proponho calcular **Ie como a média das idades dos sistemas, ponderada pelo custo de cada sistema**:

`Ie = min( idade_real , Σ wᵢ · idadeᵢ )`

- `idadeᵢ` é o número de anos desde a construção ou desde a **substituição comprovada** do sistema i (nota fiscal, ART/RRT, contrato, ou foto datada da obra). Sem comprovante, vale a idade real.
- `wᵢ` é o peso do sistema no custo de construção. Uso a estrutura de custo do projeto padrão SINAPI (residência unifamiliar térrea, padrão normal) de S7, Tabela 20, que soma 100 %: preliminares 1,88 · fundações 14,65 · supraestrutura 15,55 · vedações 7,68 · revestimentos internos 13,29 · revestimentos externos 6,05 · elétrica 11,78 · hidrossanitário 3,74 · esquadrias 6,04 · louças e metais 2,11 · pintura interna 3,85 · pintura externa 2,28 · cobertura 11,10. Status `unverified` para casa de padrão superior ou fino. Esses pesos valem para um projeto padrão normal. Para padrões altos, o certo é calibrar com o CUB/NBR 12721 do padrão correspondente (pendência P3).
- Por que é compatível com S1: S1 manda ponderar "os materiais empregados nos revestimentos" e manda **não** misturar conservação. A média ponderada mede só idade e obsolescência de materiais. O estado continua vindo do checklist.
- Base T3: S7 e o método de Pimenta (2011) e Pereira (2013) aplicam o Ross-Heidecke por elemento, cada um com sua idade. A "ficha de apuração detalhada" de S2 e S8 aplica pesos de orçamento por etapa.
- Exemplo: casa de 30 anos com reforma comprovada há 4 anos em revestimentos, instalações, esquadrias, louças e pintura. Estrutura, vedações, cobertura e preliminares ficam com 30 anos, com peso somado de 50,86 %. O resto fica com 4 anos, com peso de 49,14 %. Ie = 0,5086·30 + 0,4914·4 = **17,2 anos** (≤ 30, ok).
- Reforma "geral e substancial": o Quadro 1 só libera os estados A e B (reforma com menos de 2 anos) e C e D (reforma entre 2 e 5 anos) quando a reforma é **geral e substancial**. Regra proposta (`house-proposal`): é "geral e substancial" se os sistemas reformados nos últimos 5 anos somam **≥ 40 % do peso** wᵢ e incluem obrigatoriamente instalações, revestimentos e pintura. O limiar de 40 % não tem fonte (decisão D4).

### 3.3 Exemplo resolvido (reproduzível à mão)
Casa em condomínio, Granja Viana. **Padrão 2.6 Superior** (Pc médio 2,656), Ac = 300 m², idade real 18 anos, sem reforma. Logo Ie = 18 (Ie ≤ real; o obsoletismo não reduz). Checklist → estado **E** (reparos simples, Ec = 0,181).

1. Ir e R (Tabela 1, Casa Superior): Ir = 70; R = 0,20.
2. x = Ie/Ir = 18/70 = **0,2571**.
3. Ross: α = ½·(x + x²) = ½·(0,2571 + 0,0661) = **0,1616**.
4. K = (1 − α)·(1 − Ec) = 0,8384 × 0,8190 = **0,6866**. Conferência na Tabela 2: 24 % → 0,6971 e 26 % → 0,6848; interpolando em 25,71 %, dá 0,6866 ✓.
5. Foc = R + K·(1 − R) = 0,20 + 0,6866 × 0,80 = **0,7493**.
6. VB = CUB-SP(R8N) × Pc × Ac × Foc. Para ilustrar, uso R-8N = R$ 2.085,95/m² (valor usado em S3/CAJUFA 2025; **não é o CUB vigente**, e o sistema deve ler o R8N do mês no Sinduscon-SP):
   - valor de venda "novo" = 2.085,95 × 2,656 × 300 = R$ 1.662.084,96
   - **VB = 1.662.084,96 × 0,7493 ≈ R$ 1.245.400**
7. VI = (VT + VB) × FAM, com VT pelo comparativo de terrenos e FAM inferido na região (fora do escopo deste item).

Variantes para treino (mesma casa):
- Idade real 30, sem reforma, estado E: x = 0,4286 → K = 0,5683 → Foc = **0,6546**.
- Idade real 30, reforma comprovada há 4 anos (exemplo da §3.2: Ie = 17,2; sistemas reformados = 49,14 % do peso, incluindo instalações, revestimentos e pintura, então conta como "geral e substancial" pela regra proposta). Checklist → estado C: x = 17,2/70 = 0,2461 → α = 0,1533 → K = 0,9748 × 0,8467 = 0,8254 → Foc = 0,20 + 0,8254 × 0,80 = **0,8603** (contra 0,6546 sem a reforma).

### 3.4 Variante detalhada por sistema (oficial como prática IBAPE; T3) — opcional
S2 ("Apuração detalhada da depreciação"): o avaliador monta pesos de orçamento por etapa (estrutura, alvenaria, revestimento, pintura, piso, cobertura, forro, esquadrias, hidráulica, elétrica). Classifica **cada etapa num dos 8 níveis**, pega o K parcial na Tabela 2 e calcula S = Σ peso × K. O coeficiente final é S/100. S8 aplica a ficha com pesos 10/12/16/12/12/12/12/14 e obtém S = 79,52. Esta é a forma de "nota por sistema → um número" que já tem lastro IBAPE. Recomendo usá-la como **verificação** do estado global (§6.3).

### 3.5 Erros em S2 — não copiar
- Exemplo Heidecke: escreve "reparos importantes – 'g' = 18,10 %". O correto é g = 52,60 % (18,10 % é o E).
- Exemplo Ross-Heidecke: calcula "0,733" e diz que o fator é 0,733, depois "1 – 0,533 = 0,466". Com R = 0,20 e K = 0,333 (42 %, G), o certo é Foc = 0,20 + 0,333 × 0,80 = **0,466**. O 0,733 é a **depreciação**, não o fator.

---

## 4. Inspeção predial (NBR 16747 / IBAPE) — níveis oficiais

- **Norma IBAPE de Inspeção Predial (30/06/2025)** [S9] `verified` (S9 + S10):
  - Origem: (a) anomalia construtiva ou endógena (projeto, material, execução); (b) anomalia exógena (fatores externos ou terceiros); (c) anomalia funcional (fim de vida útil ou obsolescência); (d) falha de uso, operação ou manutenção.
  - **Patamares de prioridade:** **P1** quando a perda de desempenho compromete saúde, segurança, funcionalidade com risco de paralisação, vida útil ou durabilidade, aumento expressivo de custo, ou meio ambiente. **P2** quando compromete parcialmente a funcionalidade, sem prejuízo à operação, à saúde ou à segurança. **P3** quando cabe em ações planejadas, sem comprometer a vida útil.
  - A vistoria é "predominantemente sensorial", com testes de funcionamento por simples acionamento, sem ensaios. Uso: regular ou irregular. Manutenção: atende ou não atende (NBR 5674).
- **NBR 16747:2020**: mesma classificação e prioridades 1, 2 e 3 [S10]. Texto da norma `unreachable` (paga).
- "Grau de risco crítico/médio/mínimo": é da norma IBAPE-SP antiga (2003/2012) e foi substituído pelos patamares de prioridade. Não abri a norma antiga, então status `unverified`. **Não usar.**
- **Não existe pontuação oficial** que converta prioridades em estado de Heidecke. A ponte da §6 é `house-proposal`.
- **VUP (NBR 15575-1:2013)**, reproduzida em S7 (T3; norma `unreachable`): estrutura 50; vedação externa 40; vedação interna 20; estrutura de cobertura 20; telhamento 13; calhas aparentes 4; revestimento interno aderido 13; revestimento de fachada 8; piso externo 13; pintura interna 3; pintura de fachada 8; impermeabilização de áreas internas, piscina e coberturas utilizáveis 20; impermeabilização de caixa d'água e jardineiras 8; esquadrias externas 20; esquadrias internas 8; instalações embutidas 8 a 13; instalações aparentes e louças/metais 3; equipamentos 8 a 13 (anos, VUP mínima). Uso: só na variante por sistema (§3.4) e no Ie ponderado (§3.2).

## 5. Métodos internacionais e confiabilidade entre avaliadores

### 5.1 UAD / Fannie Mae e Freddie Mac (C1–C6) [S11] `verified` (T1)
A escala C1–C6 continua; o UAD 3.6 reescreveu as definições e agora pede **condição externa, condição interna e condição por cozinha e banheiro**, além da geral. A avaliação é "on an absolute basis", não em relação aos vizinhos. Critérios-chave:
- C1: 100 % nova, concluída há menos de 12 meses, nunca ocupada.
- C2: construída ou totalmente reformada "to the studs" há até 36 meses, sem manutenção pendente.
- C3: bem conservada, desgaste mínimo, ou a maioria dos componentes atualizada (telhado novo, mecânica, pisos, cozinha ou banho reformados).
- C4: manutenção pendente menor ou cosmética, componentes no meio da vida útil (ex.: danos leves em paredes ou rodapés, piso gasto, cozinha ou banho datados mas funcionais).
- C5: desgaste significativo, itens a reparar "in the near future" (telhado muito gasto sem vazamento ativo, pisos muito danificados).
- C6: imprópria para uso (vazamento ativo no telhado, fundação falhando, sem cozinha ou banho funcional).

A Freddie Mac (S12, 13/11/2024, paráfrase) diz que as fronteiras mais confundidas são **C3/C4 e C4/C5**. Lição para nós: o UAD separa **idade/atualização** (C1–C3) de **manutenção pendente** (C4–C6), como o Quadro 1 separa "nova/reforma < 2 ou 2–5 anos" (A–D) de "necessidade de reparo" (E–I). O UAD também usa **exemplos observáveis** por nível, que é o modelo que copio na §6.

### 5.2 RICS Home Survey [S13] `verified` (T1)
- **3**: defeitos sérios e/ou que precisam de reparo, troca ou investigação urgente.
- **2**: defeitos a reparar ou substituir, mas não sérios nem urgentes.
- **1**: nenhum reparo necessário agora.
- **NI**: não inspecionado.

É uma escala **por elemento**, como o checklist proposto. A categoria NI vale a pena copiar ("não visto") para não forçar chute.

### 5.3 Evidência de confiabilidade [S14] `verified` (T1, uma fonte primária)
No English Housing Survey, 300 imóveis foram revistoriados por um segundo vistoriador, com kappa medido para 75 medidas:
- Itens **factuais e categóricos** têm concordância quase perfeita: tipo de imóvel κ = 1,000; número de pavimentos 0,977; combustível 0,977; isolamento do telhado 0,890; tipo de parede 0,881.
- As 28 medidas com concordância potencialmente baixa estão em **estado de conservação e entorno**, "typically required a surveyor's opinion". Exemplos: "Urgent repair – wall structure" κ = 0,162, "Faults – wall structure" 0,158, "Doorsets… Part M" 0,072, com 35,7 % de acordo observado.
- A resposta deles foi treinamento com **calibration workbooks** e módulo de identificação de reparos.

Leitura: o kappa sobe quando a pergunta é factual ("existe X? em quantos cômodos?") e cai quando pede juízo ("precisa de reparo urgente?"). Isso sustenta trocar o dropdown por perguntas observáveis e contáveis. Ainda não encontrei estudo com kappa da **classe Heidecke** em si (`unverified`). As faixas de aceite de kappa e ICC são do R4 (outro agente).

---

## 6. Rubric operacional (R5) — `house-proposal`, fiel ao Quadro 1

### 6.1 Princípio
O Quadro 1 define cada estado pela **pior intervenção necessária** em sete dimensões: idade/reforma, pintura, fissuras, estrutura, instalações, revestimentos, impermeabilização/telhado. Logo:

**Estado = o pior dos "estados mínimos" que cada dimensão exige** (regra do máximo), mais a trava de idade de A–D.

O corretor só responde perguntas fechadas e contáveis. Ninguém escolhe o estado.

### 6.2 Checklist (≤ 15 min; foto por item; NI permitido, mas bloqueia a conclusão se for item crítico ★)

Colunas: nível observado → estado mínimo implicado. A coluna "Foto" diz o que o protocolo fotográfico (R7, outro agente) precisa cobrir: **G** = foto geral do ambiente ou sistema; **D** = foto de detalhe do defeito com escala (régua ou cartão fissurômetro).

| # | Dimensão (base no Quadro 1) | Pergunta fechada / nível observável | Estado mínimo | Foto |
|---|---|---|---|---|
| 1 | Idade / reforma geral e substancial ★ | Habite-se ou reforma geral (§3.2) há < 2 anos / 2–5 anos / > 5 anos | trava: A e B só se < 2; C e D só se ≤ 5 (ver D2) | documento + fachada G |
| 2 | Pintura (int. e ext.) | só desgaste natural da externa / precisa 1 demão leve / precisa repintura int. ou ext. | A / B / C | fachada G + 1 por ambiente G |
| 3 | Fissuras em paredes e forros, sem indício estrutural ★ | nenhuma / abertura < 0,6 mm em ≤ 2 ambientes / ≥ 0,6 mm em ≤ 2 ambientes / em ≥ 3 ambientes ou fachada inteira | A / C / D / E | D com fissurômetro em cada uma |
| 4 | Estrutura ★ (fissura inclinada a 45° ou em pilar, viga ou laje; armadura exposta; desaprumo; recalque) | nenhum sinal / sinal em 1 elemento ou 1 ambiente / em vários elementos (grande parte) / generalizado | ≤ E / F / G / H | D + G de cada um |
| 5 | Panos de regularização (reboco) | íntegros / estufado ou soltando em ≥ 1 pano / em toda a edificação | — / G / H | D |
| 6 | Hidráulica (teste: abrir torneiras e chuveiro, dar descarga, procurar mancha sob pias) ★ | tudo funciona / 1–2 vazamentos ou peças com defeito / várias peças aparentes a trocar (louças, metais, registros) / tubulação embutida a trocar (ex.: galvanizado com ferrugem) | ≤ D / E–F (1 peça = E, 2+ = F) / G / H | D de cada vazamento; G do aquecedor |
| 7 | Elétrica (teste: acender tudo, abrir o quadro) ★ | tudo funciona, quadro com disjuntores identificados / pontos com defeito / várias tomadas, interruptores ou quadro a trocar / fiação a trocar (fio de pano, fiação exposta generalizada, emendas aparentes) | ≤ D / E–F / G / H | G do quadro aberto + D de cada defeito |
| 8 | Revestimentos de piso e parede | íntegros / substituir em 1–2 cômodos / na maioria (> 50 % dos cômodos) / em todos | ≤ E / F / G / H | D por cômodo afetado |
| 9 | Cobertura e impermeabilização ★ (umidade, mofo, mancha no forro, telha quebrada, calha) | sem sinal / mancha seca, telhas pontuais, revisão / infiltração ativa ou em ≥ 2 ambientes, madeiramento atacado em parte / trocar telhado ou impermeabilização inteira | ≤ E / F / G / H | D de cada mancha + G do telhado (externa ou drone se seguro) |
| 10 | Esquadrias (não citadas no Quadro 1, tratadas como "peças") | funcionam / regulagem e vedação / trocar 1–2 unidades / trocar a maioria | ≤ D / E / F / G | D |
| 11 | Ruína | edificação recuperável? sim / não | — / I | G de todas as fachadas |

Fora do estado Heidecke, mas registrado para outros fatores: **piscina, deck, muros e áreas externas**. S1 §3.6.4–3.6.5 manda avaliar partes de padrão diferente pelo padrão respectivo e tratar coberturas acessórias à parte. Os sinais de **obsolescência** (planta, banheiros datados) alimentam o **Ie**, não o estado.

Limiares numéricos (0,6 mm; 2 ambientes; 50 %; 40 %) são `house-proposal`. O 0,6 mm aparece atribuído à NBR 15575 em fontes secundárias que **não abri**, e outros citam 0,5 mm (NBR 9575). Status `unverified` (P2). S16 lembra que "trinca" é termo leigo, então o checklist **mede a abertura** em vez de nomear "fissura" ou "trinca".

### 6.3 Regra de decisão determinística (`house-proposal`)
1. Para cada dimensão, pegar o estado mínimo da tabela.
2. `estado = máximo(dimensões 2–11)`, na ordem A < B < … < I.
3. Trava de idade (dimensão 1): se o resultado for A ou B e a reforma ou habite-se tiver ≥ 2 anos, subir para C. Se for C ou D e ≥ 5 anos, ver D2 (recomendação: **não** subir; ver §8 e D2).
4. Item ★ marcado NI → status "incompleto", sem Foc.
5. Verificação (opcional): rodar a variante por sistema (§3.4) com o estado de cada sistema. Se Foc_por_sistema e Foc_global divergirem mais de 0,10, o caso vai para revisão (limiar `house-proposal`).
6. Gravar evidências: respostas, fotos (ids) e versão do rubric e do estudo (VEIU 2019). O cálculo fica auditável.

---

## 7. R8 — cada estado para quem está começando (`house-proposal` salvo onde indicado; a base de cada linha é o Quadro 1 de S1)

| Estado | (a) Em uma frase | (b) Defeitos típicos observáveis | (c) Confusão mais comum e regra de desempate |
|---|---|---|---|
| A Nova (0 %) | Casa recém-pronta ou recém-reformada por inteiro (menos de 2 anos), que não precisa de nada. | Só desgaste natural da pintura externa [S1]. | A × B: se **alguma parede pede uma demão** para ficar bonita, é B. |
| B Entre nova e regular (0,32 %) | Ainda nova (menos de 2 anos), mas pede uma demão leve de tinta. | Pintura marcada ou suja, sem fissura [S1]. | B × C: **se há fissura para tratar antes de pintar**, ou passou de 2 anos, é C. |
| C Regular (2,52 %) | Seminova ou reformada há 2–5 anos; resolve com pintura e retoque de fissuras finas pontuais. | Fissuras finas (< 0,6 mm) em até 2 ambientes; repintura geral [S1]. | C × D: **mediu ≥ 0,6 mm** em algum ponto (ainda localizado) → D. |
| D Entre regular e reparos simples (8,09 %) | Mesma idade de C, mas as fissuras já são mais abertas, ainda em poucos lugares. | Fissuras ou trincas ≥ 0,6 mm em até 2 ambientes, mais pintura geral [S1]. | D × E: **3 ou mais ambientes ou fachada inteira** com fissuras, ou qualquer instalação a revisar → E. |
| E Reparos simples (18,10 %) | Precisa de pintura geral depois de tratar fissuras espalhadas; talvez revisar hidráulica e elétrica; a estrutura está boa. | Fissuras generalizadas superficiais; 1 vazamento ou 1 ponto elétrico ruim [S1]. | E × F: **qualquer** troca de revestimento num cômodo, telha quebrada, revisão de impermeabilização ou sinal estrutural localizado → F. |
| F Reparos simples a importantes (33,20 %) | Além da pintura, há um ponto de estrutura a estabilizar, peças gastas a trocar, ou piso e azulejo a trocar em 1–2 cômodos. | Fissura estrutural localizada; 2+ peças hidráulicas ou elétricas a trocar; revestimento de 1–2 cômodos; telhas pontuais; impermeabilização a revisar [S1]. | F × G: **mais da metade dos cômodos** com revestimento a trocar, ou estrutura em vários elementos, ou infiltração ativa → G. |
| G Reparos importantes (52,60 %) | Reforma pesada: reboco a refazer, grande parte da estrutura a recuperar, revestimentos da maioria dos cômodos, telhado ou impermeabilização com reparo importante. | Reboco estufado; muitas fissuras estruturais; louças, metais, tomadas e quadro a trocar; infiltração ativa [S1]. | G × H: se a **tubulação ou fiação embutida** precisa ser trocada, ou telhado e impermeabilização inteiros → H. |
| H Reparos importantes a sem valor (75,20 %) | Quase refazer a casa: estrutura, reboco, instalações, revestimentos e telhado inteiros. | Tudo acima, generalizado [S1]. | H × I: **ainda dá para recuperar?** Se não (ruína), I. |
| I Sem valor (100 %) | Ruína; vale só o residual. | Colapso, edificação sem condições de recuperação [S1]. | Não entra na Tabela 2. Foc = R, e na prática o valor fica só no terreno (ver D5). |

Para a calibração (R8): montar fotos-gabarito por estado, com a classe definida **pela regra da §6.3**, e medir o kappa ponderado de cada corretor contra o gabarito. É o mesmo princípio dos "calibration workbooks" do EHS [S14].

---

## 8. R6 — a escala da migração 264 frente à norma

Hoje existem 6 valores: `novo, entre_novo_e_regular, regular, reparos_simples, reparos_importantes, sem_valor`.

| Oficial VEIU 2019 | Ec | Existe hoje? |
|---|---|---|
| A Nova | 0,00 | sim (`novo`) |
| B Entre nova e regular | 0,32 | sim |
| C Regular | 2,52 | sim |
| **D Entre regular e necessitando de reparos simples** | **8,09** | **NÃO** |
| E Necessitando de reparos simples | 18,10 | sim (`reparos_simples`) |
| **F Necessitando de reparos simples a importantes** | **33,20** | **NÃO** |
| G Necessitando de reparos importantes | 52,60 | sim (`reparos_importantes`) |
| **H Necessitando de reparos importantes a edificação sem valor** | **75,20** | **NÃO** |
| I Sem valor | 100,00 | sim |

Veredito: a escala está **incompleta**. Faltam três dos nove estados. Os saltos C→E (2,52 → 18,10) e E→G (18,10 → 52,60) obrigam o corretor a errar para mais ou para menos, justamente na faixa onde estão quase todas as casas usadas da Granja Viana.

O que muda (proposta):
1. Gravar o **código oficial A–I** junto com o rótulo oficial completo, a versão do estudo (`VEIU-2019-UI`) e os Ec.
2. O estado passa a ser **derivado** do checklist; o dropdown livre deixa de existir.
3. Gravar `idade_real` e `ie` (com o método e as idades por sistema), além de `ir` e `r` vindos da Tabela 1 conforme o padrão.
4. Para apartamentos: Ir/R fica para decisão (D3), porque o estudo de 2019 não traz.

Achado lateral (fix-on-contact, fica com o outro agente de padrão): `padrao_construtivo` na 264 não tem rústico, proletário nem econômico. Provavelmente é aceitável para o segmento, mas está fora da norma completa.

## 9. Decisões em aberto (D) e pendências (P)
- **D1** Adotar a regra do máximo (§6.3) como regra do estado. **Recomendo sim.** É a leitura mais literal do Quadro 1.
- **D2** Trava de idade de C e D (o texto diz "seminova ou reforma entre 2 e 5 anos"). Lida ao pé da letra, toda casa com mais de 5 anos sem reforma geral vai no mínimo para E. A prática diverge: S5 usa C numa casa com Ie de 35 anos. **Recomendo travar só A e B (< 2 anos)** e deixar C e D pela necessidade de reparo, já que o Ross já desconta a idade. Validar contra resíduos de preço (R4). Status `contested`.
- **D3** Apartamentos: usar a tabela antiga (60/50 anos, R 20 %) como `contested` até sair o estudo de unidades padronizadas, ou só comparativo direto sem Ross-Heidecke. **Recomendo a tabela antiga marcada como legado** e o comparativo direto como principal.
- **D4** Limiares da casa: 0,6 mm; 2 ambientes; 50 %; 40 % para reforma "geral e substancial"; divergência de 0,10. **Recomendo aprovar como v1** e recalibrar com o piloto de kappa.
- **D5** Estado I: Foc = R ou benfeitoria = 0 (custo de demolição). **Recomendo Foc = R**, como no texto, com alerta.
- **P1** ~~Comprar ou baixar o PDF original do VEIU 2019~~ **fechada em 2026-12-09**: o original é público no IBAPE-SP e foi conferido (ver S1).
- **P2** Comprar NBR 16747, NBR 15575-1 e NBR 9575 para confirmar VUP e abertura de fissura.
- **P3** Pesos de custo por sistema para padrão superior e fino (CUB/NBR 12721 ou orçamento).
- **P4** Pesquisar ASTM E2018 e BCI/FCI (não feito).

## 10. Checklist da seção 6 do brief (só os critérios que me cabem)
- [x] **Nenhuma etapa do cálculo depende de julgamento livre.** Estado pela regra do máximo, Ie pela média ponderada, Ir/R/Ec/K por tabela e fórmula. Ainda dependem de decisão do dono (não de juízo do corretor): D2 e D4.
- [x] **Todo coeficiente tem fonte primária ou está marcado.** Ec, K, Ir/R de casas e Pc: S1 (`verified`). Ir/R de apartamento: `contested` (D3). Pesos de sistema e limiares: `unverified` ou `house-proposal`, com plano em P2/P3.
- [x] **Exemplo resolvido reproduzível à mão** (§3.3, com a conferência pela Tabela 2).
- [~] **Rubric aplicável em ≤ 15 min, com fotos.** São 11 dimensões, quase todas sim/não ou contagem, com foto por item e coluna de foto para o R7. O tempo ainda **não foi medido**; precisa de piloto.
- [ ] **Métrica de aceite do rubric (kappa).** É do R4, outro agente. Aqui só deixo a evidência S14 e o desenho de calibração.
- [x] **Escala da migração 264 confrontada com a norma** (§8).
