# Pesquisa — Padrão construtivo objetivo (IBAPE-SP VEIU × CUB × checklist)

Escopo deste relatório: R1, R2 (tabela de padrão), R3 (passos de cálculo do padrão), R5 (checklist de padrão), R6 (escala da migração 264), conforme `BRIEF-avaliacao-tecnica.md` §3/§4/§6. Data de leitura de todas as fontes: **2026-12-09**. Pesquisa só de leitura; nenhum arquivo do repositório foi alterado.

Legenda de status: `verified` (≥2 fontes independentes, incluindo uma primária, ou leitura direta da fonte primária com texto bruto) · `contested` · `unverified` · `unreachable` · `house-proposal`.
Legenda de leitura: **[bruto]** = texto extraído do PDF original com `pdftotext` (as citações são literais) · **[paráfrase]** = resumo do WebFetch (não é citação literal).

---

## 0. Resposta curta (confiança)

1. **A fonte oficial existe, é pública e foi lida no original** — IBAPE/SP, *Valores de Edificações de Imóveis Urbanos — Unidades Isoladas*, **edição 2019** (PDF gerado em 04/10/2019; prefácio de 19/05/2019). Índices da Casa com validade **a partir de 01/11/2017**; edição anterior: 2017; antes: 2007 e 2002. Confiança **alta**.
2. **Casa tem 8 padrões, não 5**: 2.1 Rústico, 2.2 Proletário, 2.3 Econômico, 2.4 Simples, 2.5 Médio, 2.6 Superior, 2.7 Fino, 2.8 Luxo. Cada um tem intervalo de Pc (mín/médio/máx), vida referencial Ir e valor residual R. Os números estão na §2. Confiança **alta** (leitura bruta da fonte primária).
3. **Apartamento NÃO está no VEIU 2019.** O IBAPE/SP tirou Apartamento e Escritório do estudo e os levou para outra publicação, o *Índice de Unidades Padronizadas* (IUP), que serve **só** ao método comparativo e não serve ao evolutivo. Não achei o texto nem as tabelas do IUP: status `unreachable`. Para apartamentos, a escala e os coeficientes oficiais estão pendentes (§2.4).
4. **A base é o CUB R8-N do Sinduscon-SP.** O VEIU 2019 escreve "CUB-SP" e calibrou os índices com maio/2015 = R$ 1.205,27/m² (rodapé do Quadro A3; o corpo do texto diz 1.205,79, um erro de digitação interno). Esse valor é exatamente o **R8-N** de maio/2015 sem desoneração. O Diretor Técnico do IBAPE/SP rotula a coluna como "R8N" ao aplicar o estudo. Status `verified`.
5. **A norma não diz como escolher a posição dentro do intervalo** (mín/médio/máx). O VEIU diz apenas que o Pc é "definido com base na sua similaridade com os padrões deste estudo". Os limites são o intervalo de confiança de 80% da amostra. Por isso, qualquer regra determinística de posição é **proposta da casa**: proponho uma na §4.
6. **Existe regra oficial e publicada para resolver itens mistos, mas ela é estrangeira**: o Fannie Mae/Freddie Mac UAD 3.6 diz "the property must meet the majority of the criteria listed but does not have to meet all criteria". No Brasil, a regra pública mais próxima é a da PMSP (Lei 10.235/86, art. 15): enquadrar no padrão "cujas características mais se assemelhem". O VEIU 3.6.1 manda observar "o conjunto". Minha recomendação é uma **mediana ordinal dos itens do checklist**, uma regra de predominância que é proposta da casa ancorada nessas três fontes.

---

## 1. Fontes (registro)

| # | Fonte | URL exata | Camada | Leitura | Status |
|---|---|---|---|---|---|
| S1 | IBAPE/SP — *Valores de Edificações de Imóveis Urbanos* (VEIU), edição 2019, 52 p. | https://www.ibape-sp.org.br/wp-content/uploads/2025/12/1622144809-1571834643-veiu-0410-baixa.pdf | T1 (estudo oficial da entidade técnica regional; é o que a NBR 14653-2, item 8.2.1.4.2, exige para fatores) | [bruto] PDF baixado + pdftotext | verified (fonte primária lida por inteiro) |
| S2 | Cappellano, L. H. (Diretor Técnico IBAPE/SP 2018-19, coautor do VEIU) — "Desmistificando o uso dos fatores — Norma do IBAPE/SP", IX Seminário Nacional IBAPE | https://biblioteca.ibape-nacional.com.br/wp-content/uploads/2026/03/ix-seminario-nacional-de-engenharia-de-avaliacoes-e-pericias-desmistificando-o-uso-de-fatores-cappellano.pdf | T3 (especialista reconhecido; coautor da fonte S1) | [bruto] | verified como prática; confirma R8N, Fed = razão de Pc, Foc |
| S3 | Lopes & Alonso — "Aplicação nacional do estudo Valores de Edificações de Imóveis Urbanos" (biblioteca IBAPE) | https://ibape-nacional.com.br/biblioteca/wp-content/uploads/2017/08/070.pdf | T3 | [bruto] | verified: base R8N desde 2007; reproduz a tabela de **2007** (superada) |
| S4 | Sinduscon-SP — CUB maio/2015 (republicado pelo Portal Dori) | https://portaldori.com.br/2015/06/11/sinduscon-divulga-tabelas-de-custo-unitario-basico-no-estado-de-sao-paulo-referencia-maio-de-2015/ | T2 (dado oficial Sinduscon republicado; o portal em si é T4) | [paráfrase] | verified ao cruzar com o rodapé do VEIU: R-8 Normal = 1.205,27 |
| S5 | Sinduscon-SP — "CUB paulista sobe 0,13% em setembro" (publicado em 01/10/2026) | https://sindusconsp.com.br/cub-paulista-sobe-013-em-setembro/ | T1/T2 (o próprio publicador do CUB) | [paráfrase] | verified: R8-N set/2026 = R$ 2.238,58/m², sem desoneração |
| S6 | Sinduscon-SP — CUB out/2026 (republicado pelo Portal Dori em 10/11/2026) | https://portaldori.com.br/2026/11/10/sinduscon-divulga-tabelas-de-custo-unitario-basico-no-estado-de-sao-paulo-referencia-outubro-de-2026/ | T2 via T4 | [paráfrase] | unverified (fonte única; coerente com S5: +0,32%): R-8 N out/2026 = 2.245,68 sem desoneração / 2.169,74 com desoneração |
| S7 | Fannie Mae & Freddie Mac — UAD *Condition and Quality Rating Definitions*, v1.0, 29/04/2025 (cópia do UAD 3.6, Appendix F-1, de 29/03/2023) | https://sf.freddiemac.com/docs/pdf/uad-condition-quality-ratings-definitions.pdf | T1 (guia oficial GSE) | [bruto] | verified (fonte primária) |
| S8 | São Paulo (Município) — Lei 10.235/1986, Tabela V e art. 15 (texto em legisweb) | https://www.legisweb.com.br/legislacao/?id=179602 | T1 (lei), lida via agregador | [paráfrase] | verified só o conteúdo resumido. O PDF oficial da Câmara (https://www.saopaulo.sp.leg.br/iah/fulltext/leis/L10235.pdf) é digitalização sem camada de texto, por isso não foi lido |
| S9 | Lei SP 15.044/2009 (Anexo I, nova Tabela V com padrão F) | https://okai.com.br/documento/2009-12-05/lei-nº-15-044-de-3-de-dezembro-de-2009 | T1 via agregador | — | unreachable (HTTP 403) |
| S10 | Maia, T. — Workshop "Formação de custo com base na NBR 12.721" (biblioteca IBAPE) | https://biblioteca.ibape-nacional.com.br/wp-content/uploads/2020/02/Workshop-Formação-de-custo-com-base-na-Norma-ABNT-NBR-12.721-Avaliação-de-custos-unitários-de-construção-para-incorporação-Tacito-Maia.pdf | T3 (reproduz quadros da NBR 12721) | [bruto] | verified como reprodução: R1-B/N/A, RP1Q, PIS, PP-B, acabamentos A/N/B. **R8-N não aparece no trecho reproduzido** |
| S11 | ABNT NBR 12721:2006 e NBR 14653-2:2011 (texto integral) | (venda ABNT) | T1 | — | unreachable (paga). Fallback: S10 e as citações dentro de S1 e S2. Pendência para o dono: **comprar a NBR 12721 e a NBR 14653-2** |
| S12 | IBAPE/SP — *Índice de Unidades Padronizadas* (IUP), apartamentos e escritórios | não encontrado online | T1 | — | unreachable. É citado em S2 e no trabalho https://biblioteca.ibape-nacional.com.br/wp-content/uploads/2025/12/5239.pdf como "IBAPE-SP – 2019" |

Edição vigente: não achei edição do VEIU posterior a 2019 (busca de 2026-12-09). A apresentação S2, de 2026, ainda usa os índices de 2019 (fino 3,865 / 4,399; luxo 4,843). Status `verified` para "2019 é a vigente", com a ressalva de que a busca é negativa.

**Armadilha de edição — atenção.** Muitos laudos na web reproduzem a tabela de **2007**, por exemplo "casa padrão médio 1,212 / 1,386 / 1,560" (S3). Esses números são **diferentes** dos de 2019 (médio 1,903 / 2,154 / 2,355). Misturar edições distorce o padrão em ~55%. Regra: use só a S1 e grave a edição junto com cada Pc.

---

## 2. Tabela oficial (R1, R2)

### 2.1 Fórmula oficial do valor da benfeitoria — VEIU 2019, item 3.2.1 [bruto]

> "Vb = CUB-SP x Pc x Ac x Foc [Equação 5]"
> "Pc – Índice referente à tipologia e padrão construtivo da edificação em apreço, definido com base na sua similaridade com os padrões deste estudo."

O VEIU deixa explícito que os índices já contêm o fator de comercialização médio (Introdução):
> "Os coeficientes apresentados expressam os Valores de Venda de edificações, que diferem dos seus respectivos custos de reprodução ou de reedição porque já contemplam o Fator de Comercialização médio do mercado"

Consequência: o produto **não é "custo de reprodução"**, e sim **valor de venda da benfeitoria (Vb)**. O ajuste à região e à data é feito pelo Fam (Equação 8), não por um Fc aplicado sobre o Vb.

### 2.2 Tabela de coeficientes — Grupo 2 CASA (VEIU 2019, cap. V "Tabela de Coeficientes", p. 39) [bruto] — `verified`

Validade dos índices da Casa: **a partir de 01/11/2017**. Base: CUB-SP R8-N.

| Código | Padrão | Pc mínimo | Pc médio | Pc máximo | Ir (anos) | R |
|---|---|---|---|---|---|---|
| 2.1 | Rústico | 0,409 | 0,481 | 0,553 | 60 | 20% |
| 2.2 | Proletário | 0,624 | 0,734 | 0,844 | 60 | 20% |
| 2.3 | Econômico | 0,919 | 1,070 | 1,221 | 70 | 20% |
| 2.4 | Simples | 1,251 | 1,497 | 1,743 | 70 | 20% |
| 2.5 | Médio | 1,903 | 2,154 | 2,355 | 70 | 20% |
| 2.6 | Superior | 2,356 | 2,656 | 3,008 | 70 | 20% |
| 2.7 | Fino | 3,331 | 3,865 | 4,399 | 60 | 20% |
| 2.8 | Luxo | 4,843 | — | — | 60 | 20% |

Outros grupos, para completar R2 (a mesma tabela, [bruto]):

| Código | Padrão | mín | médio | máx | Ir | R |
|---|---|---|---|---|---|---|
| 1.1 Barraco | Rústico | 0,091 | 0,136 | 0,177 | 5 | 0% |
| 1.2 Barraco | Simples | 0,178 | 0,203 | 0,234 | 10 | 0% |
| 3.1 Galpão | Econômico | 0,518 | 0,609 | 0,700 | 60 | 20% |
| 3.2 Galpão | Simples | 0,982 | 1,125 | 1,268 | 60 | 20% |
| 3.3 Galpão | Médio | 1,368 | 1,659 | 1,871 | 80 | 20% |
| 3.4 Galpão | Superior | 1,872 | — | — | 80 | 20% |
| 4.1 Cobertura | Simples | 0,071 | 0,142 | 0,213 | 20 | 10% |
| 4.2 Cobertura | Médio | 0,229 | 0,293 | 0,357 | 20 | 10% |
| 4.3 Cobertura | Superior | 0,333 | 0,486 | 0,639 | 30 | 10% |

O Grupo 4 trata de **coberturas acessórias** (telheiros, abrigos), não de apartamento de cobertura. Ele importa para garagem e pergolado destacados (VEIU 3.6.5).

Notas oficiais sobre a tabela (Apêndice I) [bruto]:
- O médio de cada padrão é o Pc calculado de um "Imóvel Paradigma": Pc = Vb / (CUB-SP × Ac × Foc) [Equação 12], com CUB de maio/2015.
- > "Os limites mínimos e máximos correspondem aos valores que delimitam o Intervalo de Confiança de 80% em torno da média dos índices calculados em cada amostra de controle."
- Nos padrões Médio e Superior da Casa, os limites foram ajustados para não se sobreporem. Por isso o máximo do Médio é 2,355 e o mínimo do Superior é 2,356.
- Rústico e Proletário foram definidos por tendência, com mín/máx = ±15%.
- **Luxo só tem mínimo (4,843).** No Quadro A3, o paradigma Luxo calculou Pc = **5,820**, mas esse valor **não** foi publicado como médio. Não há regra oficial para luxo acima do mínimo. Isso vira a Decisão D-P3 (§7).
- Amostra: Casa de Econômico a Médio = 216 eventos (bairros da Zona Oeste e Leste de SP); Superior a Luxo = 90 eventos (Morumbi, Alto de Pinheiros, Jardins, Boaçava). Nenhum evento é de Cotia/Granja Viana: **a validade regional exige o Fam** (Equação 8) inferido na região.

Imóveis Paradigma (Quadro A2) [bruto]. São âncoras quantitativas **oficiais** e úteis para o checklist:

| Padrão | Área de terreno (m²) | Área construída (m²) | Foc do paradigma |
|---|---|---|---|
| 2.3 Econômico | 166,01 | 97,84 | 0,699 |
| 2.4 Simples | 170,62 | 112,24 | 0,796 |
| 2.5 Médio | 177,52 | 171,49 | 0,865 |
| 2.6 Superior | 673,63 | 465,06 | 0,828 |
| 2.7 Fino | 685,96 | 515,85 | 0,833 |
| 2.8 Luxo | 1.230,89 | 799,64 | 0,814 |

### 2.3 Ross-Heidecke, Ir e R (oficiais; incluídos porque já foram lidos na mesma fonte — o estado de conservação é parte de R2)

**Fórmulas** [bruto]: Foc = R + K × (1 − R) [Equação 6]; K = (1 − Ec) × {1 − [Ie/Ir + (Ie/Ir)²] / 2} [Equação 7].

**Quadro 1 — Estado de conservação (Ec)** [bruto]: A Nova 0,00% · B Entre nova e regular 0,32% · C Regular 2,52% · D Entre regular e necessitando de reparos simples 8,09% · E Necessitando de reparos simples 18,10% · F Necessitando de reparos simples a importantes 33,20% · G Necessitando de reparos importantes 52,60% · H Necessitando de reparos importantes a edificação sem valor 75,20% · I Sem valor 100,00%.

A Tabela 2 (K pré-calculado de 2% em 2% da vida, colunas A a H) foi lida e confere com a Equação 7. Exemplo: 20% da vida, estado C → 0,8578.

Regras de idade [bruto]: 3.2.6 — Ie é a idade "estimada em razão do obsoletismo", ponderando "a arquitetura, a funcionalidade e as características dos materiais"; 3.2.7 — "não pode ser superior à sua idade real. O estado de conservação não deve ser levado em conta na fixação desta idade."

### 2.4 Apartamento — situação oficial (R1, R6) — `unreachable`

- O VEIU 2019 diz, no prefácio [bruto]: a segunda parte, "Índice de Unidades Padronizadas", trata de Apartamento e Escritório e "Permite apenas a comparação de edificações de padrões distintos, na aplicação do Método Comparativo Direto [...] Isso se deve porque o Método Evolutivo não é apropriado ao cálculo do valor mercado de venda de Unidades Imobiliárias Padronizadas".
- As classes e os coeficientes do IUP não foram obtidos (S12). Pendência para o dono: **adquirir o IUP no IBAPE/SP**.
- Sinal histórico, **sem uso**: a edição de 2007 (base R8N, superada) tinha "Aptº padrão simples s/ elev. 1,032/1,266/1,500; médio s/ elev. 1,512/1,746/1,980; médio c/ elev. 1,692/1,926/2,160; superior c/ elev. 2,172/2,406/2,640; fino 2,652/3,066/3,480" (S3, [bruto]). Status: `unverified` para uso atual, porque foi substituída. Serve apenas para mostrar que a escala de apartamento distingue **com/sem elevador**, uma dimensão que a escala da migração 264 não tem.

### 2.5 NBR 12721 / CUB como âncora (sub-questão 2)

- Projetos-padrão residenciais publicados pelo Sinduscon-SP (S4, S6): **R-1** (B/N/A), **PP-4** (B/N), **R-8** (B/N/A), **PIS**, **R-16** (N/A), **RP1Q** (valor único). Não existe "R8 alto"/"R16 baixo" em todos os casos: as células vazias são oficiais.
- Descrições da NBR 12721 reproduzidas em S10 [bruto]: R1-B "1 pavimento, com 2 dormitórios, sala, banheiro, cozinha e área para tanque" (área real 58,64); R1-N "1 pavimento, 3 dormitórios, sendo um suíte com banheiro, banheiro social, sala, circulação" (106,4); R1-A "1 pavimento, 4 dormitórios, sendo um suíte com banheiro e closet, outro com banheiro, banheiro social, sala de estar, sala de jantar e sala íntima, circulação, cozinha, área de serviço completa e varanda (abrigo para automóvel)" (224,8); RP1Q "1 pavimento, 1 dormitório, sala, banheiro e cozinha" (39,56). Também há um quadro de acabamentos Alto/Normal/Baixo (portas, fechaduras, janelas, louças/metais, pisos PEI V/IV/III, fachada).
- **A descrição do R8-N não foi reproduzida em nenhuma fonte aberta**: `unreachable` (NBR 12721 paga).
- **Como os avaliadores mapeiam VEIU → CUB**: não há mapeamento de classe para classe. O VEIU usa **um único** CUB (R8-N) como unidade monetária e expressa todos os padrões como múltiplos dele (Pc). O R8-N é escala, não classe. As classes B/N/A da NBR 12721 **não** são as classes do VEIU. Status `verified` (S1 Equação 5; S2 coluna "R8N"; S3 "base R8N").
- Uso possível da NBR 12721 no nosso checklist: o quadro de acabamentos B/N/A (S10) é a **única lista oficial itemizada** de especificações (fechadura tipo II/IV/VI, PEI III/IV/V, louça/metais, esquadria de ferro/alumínio linha 25/30). Usei-o como desempate de itens no checklist (§4), marcado assim.

### 2.6 Outras escalas itemizadas (sub-questão 3)

- **PMSP — Lei 10.235/86, Tabela V** (S8, [paráfrase]). Tipo 1 (residencial horizontal), padrões A–E, com tetos de área: A até 80 m², 1 pavimento, pintura a cal, ≤2 dormitórios · B até 120 m², ≤3 dormitórios, banheiro com até 3 peças · C até 300 m², massa corrida, azulejos simples, ≤2 banheiros, quarto de empregada, abrigo para carro · D até 500 m², "preocupação com estilo", acabamento fino, ≥3 banheiros, até 4 dependências especiais e até 3 acessórias (piscina, quadra) · E acima de 500 m², projeto especial e personalizado, ≥4 dependências especiais (adega), ≥3 acessórias. Tipo 2 (vertical), padrões A–E, com área, dormitórios, banheiros, vagas e elevadores. Regra (art. 15): tipo pela **área predominante**; padrão = aquele "cujas características mais se assemelhem". A Lei 15.044/2009 acrescentou o padrão F e redescreveu os demais (S9 unreachable). **Uso**: é tabela fiscal de IPTU de São Paulo, não vale para Cotia e não está na escala do IBAPE. Serve só como precedente legal de critérios **contáveis** (tetos de área, número de banheiros, dependências).
- **UAD 3.6 Q1–Q6** (S7, [bruto]). Três dimensões (Overall / Interior / Exterior). Interior: "room size, ceilings, trim, floor material, kitchen, and bathrooms". Exterior: "doorways, fenestration, architectural details, roof design, and exterior walls". Regra de resolução: "In each category, the property must meet the majority of the criteria listed but does not have to meet all criteria." Exemplos: Q4 "constructed using standard building plans and designs that can be reproduced multiple times with minimal customization"; Q3 "semi-custom"; Q1 "individually designed, one-of-a-kind structure built to exacting standards". **Uso**: é o melhor modelo oficial de *estrutura* (dimensões por sistema + regra da maioria). As classes não se convertem nas do VEIU.
- **Caixa (laudo padrão), Marshall & Swift/CoreLogic, "ficha de classificação" do IBAPE**: não pesquisados até uma fonte aberta. Marshall & Swift é pago. Status `unverified` e não citados.

---

## 3. Cálculo passo a passo (R3)

### 3.1 Cadeia oficial — método evolutivo (casa)

1. **Classe e Pc**: a classe (2.1 a 2.8) sai do checklist (§4); o Pc sai da Tabela §2.2 (a posição no intervalo segue a regra da casa, §4.4).
2. **CUB**: R8-N, Sinduscon-SP, **sem desoneração** (o VEIU calibrou com 1.205,27, que é o valor sem desoneração), do **mês de referência da avaliação**. Deve ser gravado com o mês.
3. **Ie / Ir**: Ie = idade aparente (3.2.6/3.2.7, ≤ idade real); Ir da Tabela 1 conforme a classe.
4. **K** = (1 − Ec) × {1 − [Ie/Ir + (Ie/Ir)²]/2}.
5. **Foc** = R + K × (1 − R).
6. **Vb** = CUB × Pc × Ac × Foc.
7. **Vi** = (Vt + Vb) × Fam, com Fam inferido no mercado da região (Equação 8).

### 3.2 Exemplo resolvido (números da norma; imóvel fictício) — reproduzível à mão

Casa em condomínio, Granja Viana. Classe 2.6 Superior, posição "médio" (Pc = 2,656). Ac = 300,00 m². Idade aparente Ie = 15 anos. Estado C (Regular, Ec = 2,52%). Data de referência out/2026.

| Passo | Cálculo | Resultado |
|---|---|---|
| CUB R8-N out/2026, sem desoneração (S6, unverified; trocar pelo valor confirmado na fonte Sinduscon) | — | R$ 2.245,68/m² |
| Ir, R (Superior) | Tabela 1 | 70 anos; 20% |
| x = Ie/Ir | 15/70 | 0,214286 |
| Termo de Ross: 1 − (x + x²)/2 | 1 − (0,214286 + 0,045918)/2 | 0,869898 |
| K = (1 − 0,0252) × 0,869898 | | 0,847977 (Tabela 2: 20% → 0,8578; 22% → 0,8440; coerente) |
| Foc = 0,20 + 0,847977 × 0,80 | | 0,878381 |
| CUB × Pc | 2.245,68 × 2,656 | R$ 5.964,53/m² |
| × Ac | × 300 | R$ 1.789.357,82 |
| **Vb** = × Foc | × 0,878381 | **R$ 1.571.738** |
| Vi = (Vt + Vb) × Fam | Vt pelo comparativo de terrenos; Fam pelo mercado local | (fora do escopo do padrão) |

### 3.3 Padrão no método comparativo (fator de homogeneização)

- VEIU 3.4.1–3.4.2 [bruto]: os índices "podem ser empregados no Método Comparativo [...] para compor variáveis proxy do padrão construtivo". No tratamento por fatores, o efeito "deve ser validado conforme procedimento definido para as variáveis obrigatórias, item 10.6.4 da Norma [...] do IBAPE/SP – 2011". A Norma IBAPE/SP 2011 é `unreachable` (texto integral). S2 confirma que "Padrão Construtivo" é fator **obrigatório, com validação simples**, aplicável a benfeitorias.
- **Forma aplicada pelo coautor do estudo** (S2, planilha [bruto]): **Fed = Pc(avaliando) / Pc(comparável)**, aplicado **à parcela da edificação** (Vuc = Vb/Ac), não ao preço total. Também **Cfoc = Foc(avaliando) / Foc(comparável)** na mesma parcela. Conferência pelos números do slide: 4,399/3,865 = 1,1382 ✓; 4,399/4,843 = 0,9083 ✓; 0,3380/0,4580 = 0,7380 ✓.
- O mesmo slide separa terreno e edificação em cada comparável pela Equação 10: Vut = (Vo × Ff / Fam − Vb)/At.
- **Exemplo**: avaliando Superior (Pc 2,656) contra comparável Médio (Pc 2,154) → Fed = **1,2331** sobre o R$/m² da parcela edificação do comparável. Foc do comparável (Médio, Ie 25, estado D) = 0,7571 → Cfoc = 0,8784/0,7571 = **1,1602**.
- Observação (S2): o autor usa as posições como **pontos discretos**, por exemplo 3,865 (médio do Fino), 4,399 (máx do Fino), 4,843 (mín do Luxo). Isso reforça que, na prática, a posição é escolhida por julgamento. O §4.4 a torna determinística.

### 3.4 Posição dentro do intervalo — o que a norma diz

Nada além de "similaridade" (3.2.1) e do "conjunto das especificações [...] assim como o padrão da edificação em relação ao predominante no seu entorno e a proporção adequada da área construída em relação à superfície do terreno" (3.6.1, [bruto]). Busquei regra de interpolação em laudos e artigos: não encontrei. Status: **não há regra oficial** → a regra da §4.4 é `house-proposal`.

---

## 4. Checklist operacional de padrão (R5) — `house-proposal` com itens ancorados no texto oficial

Princípio: cada opção de resposta é uma frase do VEIU 2019 (S1), tirada da descrição do padrão correspondente. Logo, o *conteúdo* de cada opção é `verified` (sourced), enquanto a *forma* (itens fechados, pesos, agregação) é `house-proposal`. Cada item gera um voto de classe entre 2.3 e 2.8. Rústico e Proletário (2.1/2.2) só entram pelo gatilho G0. Tempo estimado: ~12 min, com 10 fotos obrigatórias.

**G0 — Gatilho de exclusão** (sim/não). Há autoconstrução evidente, com desaprumos, desníveis, pé-direito aquém do usual, fiação exposta ou instalações incompletas? Se sim, a classificação sai do checklist e vai para 2.1/2.2, com revisão manual por foto. Fonte: descrições de 2.1/2.2.

### 4.1 Itens (um voto por item; 📷 = foto obrigatória)

| # | Sistema | Pergunta (fechada) | Opção → voto (frase-fonte do VEIU 2019) |
|---|---|---|---|
| P1 | Implantação | Isolamento da casa | geminada dos dois lados → 2.4 ("podendo ser geminadas, inclusive de ambos os lados") · geminada de um lado → 2.5 · isolada → 2.6 ("em geral isoladas") · totalmente isolada em terreno ≥ ~680 m² → 2.7 · totalmente isolada em terreno ≥ ~1.200 m² → 2.8 (limites de terreno = paradigmas do Quadro A2, **proposta**) |
| P2 | Programa | Dormitórios / suítes | ≤1 dormitório → 2.3/2.4 · 2–3 dormitórios, até 1 suíte → 2.5 · ≥3 dormitórios com ≥1 suíte → 2.6 · ≥4 dormitórios, geralmente suítes → 2.7 · ≥4 suítes, uma master → 2.8 |
| P3 | Programa | Salas/ambientes sociais | sala única → 2.4/2.5 · sala para 2+ ambientes + lavabo → 2.6 · 3+ ambientes (estar, jantar, escritório...) → 2.7 · 4+ ambientes, incluindo adega → 2.8 |
| P4 | Programa | Vagas cobertas | cobertura simples para 1 veículo → 2.4 · 1+ veículos → 2.5 · 2+ → 2.6 · ≥3 → 2.7 · ≥4 → 2.8 |
| P5 | Programa | Dependência de serviço | nenhuma → 2.4 · dependência de empregada → 2.5 · dependências de serviço completas → 2.6/2.7 · completas com mais de 1 dormitório → 2.8 |
| P6 📷 | Área externa | Tratamento | cimentado/caco/cerâmica comum → 2.4 · cerâmica comum + jardim → 2.5 · ajardinada, pedras/cerâmicas especiais, eventualmente piscina ou churrasqueira → 2.6 · paisagismo de projeto + piscina/quadra/churrasqueira → 2.7 · projeto paisagístico especial + lazer completo (piscina, vestiário, quadra) → 2.8 |
| P7 📷 | Fachada | Acabamento da fachada principal | látex sobre reboco → 2.4 · látex + pedras/pastilhas na principal → 2.5 · massa corrida/textura acrílica/pedras, "detalhes personalizados" → 2.6 · pedras especiais "com detalhes definindo um estilo arquitetônico" → 2.7 · "tratamentos arquitetônicos especiais" → 2.8 |
| P8 📷 | Cobertura | Tipo | fibrocimento/barro com forro, ou laje pré-moldada → 2.4/2.5 · laje maciça impermeabilizada com proteção térmica, ou telha de barro → 2.6 · telha cerâmica ou ardósia, ou laje com projeto específico → 2.7/2.8 |
| P9 | Estrutura | Tipo | estrutura simples de concreto + alvenaria → 2.4 · mista concreto/alvenaria → 2.5/2.6 · "estrutura completa de concreto armado" → 2.7 |
| P10 📷 | Piso (sala) | Material | cerâmica comum/taco/carpete → 2.4 · cerâmica esmaltada/vinílico/pedra comum → 2.5 · placas de mármore/granito "com dimensões padronizadas", assoalho → 2.6 · mármore/granito, assoalhos → 2.7 · material nobre sob encomenda/desenhado → 2.8 |
| P11 📷 | Paredes (áreas secas) | Acabamento | pintura sobre reboco → 2.4 · látex sobre massa corrida/gesso → 2.5 · acrílica sobre massa corrida/gesso → 2.6 · acrílica + papel decorado/tecido/porcelanato → 2.7 · personalizado por projeto → 2.8 |
| P12 📷 | Banheiro principal | Peças/metais | peças comuns, metais simples → 2.4 · padrão comercial, aquecedor individual → 2.5 · peças e metais "de qualidade", aquecimento central possível → 2.6 · "metais nobres, hidromassagem, aquecimento central" → 2.7 · sob encomenda → 2.8 |
| P13 | Elétrica | Pontos/circuitos | pontos básicos, poucas tomadas → 2.4 · "alguns circuitos independentes" → 2.5 · "diversos pontos [...] circuitos independentes", segurança eventual → 2.6 · "projetadas especialmente", pontos de ar-condicionado, segurança → 2.7 |
| P14 📷 | Esquadrias | Material/projeto | madeira/ferro/alumínio "de padrão popular" → 2.4 · portas lisas, alumínio "de padrão comercial" → 2.5 · "trabalhos e projetos especiais" → 2.6 · "detalhes de projeto específico [...] ferragens especiais" → 2.7 · fabricadas por encomenda → 2.8. Desempate pelo quadro A/N/B da NBR 12721 (S10): ferro chapa 18 = B · alumínio anodizado linha 25 = N · linha 30 = A |
| P15 📷 | Forro | Acabamento | pintura sobre laje/madeira comum → 2.4 · massa corrida/gesso/madeira → 2.5/2.6 · acrílica sobre massa corrida/gesso → 2.7 |
| P16 | Área construída | m² (documento) | ~112 → 2.4 · ~171 → 2.5 · ~465 → 2.6 · ~516 → 2.7 · ~800 → 2.8. Corte no ponto médio entre os paradigmas do Quadro A2: <142 → 2.4 · 142–318 → 2.5 · 318–490 → 2.6 · 490–658 → 2.7 · ≥658 → 2.8 (**proposta**) |

Fotos obrigatórias (📷): P6, P7, P8, P10, P11, P12, P14, P15 (8 itens), mais a planta/matrícula para P2–P5/P16 e uma foto geral do entorno (VEIU 3.6.1, "padrão [...] predominante no seu entorno"). Duas fotos extras de contexto completam as 10. Itens com voto de faixa ("2.4/2.5") votam na classe mais baixa da faixa, por conservadorismo. Isso é `house-proposal`.

### 4.2 Regra de decisão — classe (`house-proposal`)

1. Registrar os votos v₁..v₁₆ (ordinais 3..8 = 2.3..2.8). Peso igual por item (não existe peso oficial publicado).
2. **Classe = mediana ordinal** dos votos. Com número par de votos, usar a **mediana inferior**. Isso equivale à "maioria" do UAD (S7) e ao "conjunto"/"mais se assemelhem" (VEIU 3.6.1; PMSP art. 15), e é robusto a 1–2 itens destoantes.
3. **Trava de dispersão**: se o intervalo interquartil dos votos for maior que 2 classes, o imóvel é misto e vai para revisão por foto, com o motivo gravado. Exemplo: casa Simples com piscina e porcelanato novo.
4. **Construção antiga reformada**: o VEIU 3.6.2 manda considerar "características originais da época". Os itens P10–P15 recebem a pergunta extra "original ou reformado?", e itens reformados entram com o voto da reforma **só se** a reforma for "geral e substancial". Isso é proposta: o critério de "geral e substancial" vem do Quadro 1.
5. **Edificações distintas no lote** (edícula, casa de caseiro): cada uma tem seu próprio checklist (VEIU 3.6.4). Garagem ou abrigo destacado usa o Grupo 4 (3.6.5).

### 4.3 Classe → Pc (posição no intervalo) (`house-proposal`)

- u = fração de votos **acima** da classe final; d = fração **abaixo**; s = 0,5 + (u − d)/2 ∈ [0,1].
- Pc linear por partes: s ≤ 0,5 → Pc = mín + (médio − mín)·2s; s > 0,5 → Pc = médio + (máx − médio)·2(s − 0,5). Usa os três pontos oficiais; o intervalo não é simétrico.
  - Exemplo Superior: s = 0 → 2,356 · 0,25 → 2,506 · 0,5 → 2,656 · 0,75 → 2,832 · 1 → 3,008.
- **Luxo** (só mínimo oficial): Pc = 4,843 fixo. Isso é conservador e está pendente da decisão D-P3.
- Gravar: edição VEIU, classe, s, Pc, votos e IDs das fotos. Todo número fica reproduzível.

### 4.4 Apartamento (`house-proposal`, bloqueado)

Pode-se usar a mesma estrutura de itens (P7 → fachada do prédio; P1/P5/P6 → itens do condomínio: elevadores, lazer, vagas). **Não existe tabela oficial de Pc atual** (IUP inacessível). Até a compra do IUP, o padrão do apartamento entra **só** como variável proxy no comparativo, entre comparáveis do mesmo prédio ou de prédios equivalentes. Nenhum Pc é inventado.

---

### 4.5 Guia didático por classe (R8 — ensinar o corretor)

Como ler: (a) frase simples, que é **reescrita da casa** do texto VEIU; (b) sinais observáveis, que são **trechos do VEIU 2019 (S1, [bruto])**; (c) confusão típica e regra de desempate, que é **`house-proposal`**, apoiada nos itens do checklist §4.1 e no Quadro A2.

| Classe | (a) Em uma frase | (b) Sinais observáveis (VEIU 2019) | (c) Confusão típica → desempate (`house-proposal`) |
|---|---|---|---|
| 2.1 Rústico | Casa feita sem projeto nem mão de obra qualificada, só com o indispensável. | "sem estrutura portante"; paredes "sem revestimentos internos ou externos"; "fiação exposta"; "encanamentos aparentes"; esquadrias "geralmente reaproveitadas" | × Proletário → se houver **algum** revestimento (chapisco/reboco/azulejo em faixas) ou estrutura de concreto, mesmo improvisada, é 2.2 |
| 2.2 Proletário | Autoconstrução em etapas, com cômodos somados e poucos acabamentos. | "construídas em etapas, compondo uma série de cômodos sem funções definidas"; "estrutura de concreto improvisada"; "desaprumos, desníveis e falta de arremates"; fachada "sem revestimentos ou com chapisco"; fiações "geralmente [...] aparentes" | × Econômico → instalação elétrica/hidráulica **embutida e completa** e distribuição sala-cozinha-banheiro definida = 2.3; senão 2.2 |
| 2.3 Econômico | Casa básica, sem projeto arquitetônico, com acabamento só em alguns cômodos. | "satisfazendo distribuição interna básica"; acabamentos "restritos a alguns cômodos"; piso "cimentado, cerâmica ou caco de cerâmica"; fachada "com emboço ou reboco"; esquadrias de "alumínio com perfis econômicos e/ou ferro comum" | × Simples → revestimento **interno e externo em toda a casa**, com forro = 2.4; se faltar revestimento em algum cômodo = 2.3 |
| 2.4 Simples | Casa de projeto simples, toda revestida, com materiais econômicos. | "podendo ser geminadas, inclusive de ambos os lados"; "sala, um ou mais dormitórios, banheiro, cozinha"; "cobertura simples para um veículo"; piso "cerâmica comum, taco"; esquadrias "de padrão popular" | × Médio → é Médio se houver ≥2 de 3: **dependência de empregada**, **pedra/pastilha na fachada principal**, **azulejo até o teto em todas as áreas molhadas + massa corrida**. Desempate final: área construída <142 m² → 2.4 (corte entre os paradigmas 112/171 m²) |
| 2.5 Médio | Casa de série bem acabada, com alguma preocupação de projeto, mas com materiais padronizados. | "geminadas de um dos lados" ou isoladas; "dois ou três dormitórios (eventualmente uma suíte)"; "dependências para empregada"; "pintura a látex sobre massa corrida ou gesso"; acabamentos "de boa qualidade, porém padronizados e fabricados em série" | × Superior → é Superior se houver ≥3 de 4: **lavabo**, **≥1 suíte com ≥3 dormitórios**, **garagem para 2+**, **algum item "sob encomenda"** (esquadria ou fachada personalizada). Desempate final: área construída <318 m² → 2.5 |
| 2.6 Superior | Casa isolada, com projeto planejado e detalhes personalizados, materiais bons e alguns sob encomenda. | "em geral isoladas"; "três ou mais dormitórios (pelo menos uma suíte)", "lavabo social"; "garagem para dois ou mais veículos"; "eventualmente dotada de piscina ou churrasqueira"; mármore/granito "com dimensões padronizadas" | × Fino → é Fino se houver ≥3 de 5: **≥4 dormitórios, geralmente suítes**, **garagem ≥3**, **paisagismo de projeto**, **"metais nobres, hidromassagem, aquecimento central"**, **fachada com "estilo arquitetônico" definido**. Desempate final: área construída <490 m² → 2.6. Esta é a fronteira mais frequente na Granja Viana (por inferência: no Quadro A2, Superior e Fino diferem pouco em área, 465 × 516 m²) |
| 2.7 Fino | Casa grande e totalmente isolada, de projeto peculiar, com materiais especiais geralmente encomendados. | "terrenos de grandes proporções, totalmente isoladas"; "quatro ou mais dormitórios (geralmente suítes)"; "garagem para no mínimo três veículos"; "estrutura completa de concreto armado"; "ferragens especiais" | × Luxo → é Luxo se houver ≥3 de 5: **≥4 suítes com master**, **dependências de empregados com >1 dormitório**, **garagem ≥4**, **lazer completo (piscina + vestiário + quadra)**, **adega**. Desempate final: terreno <~1.200 m² **ou** área <658 m² → 2.7 |
| 2.8 Luxo | Casa de projeto exclusivo, em que quase tudo foi desenhado e feito sob encomenda. | "projeto arquitetônico exclusivo"; "quatro ou mais suítes, sendo uma máster"; "dependências completas para empregados (mais de um dormitório)"; "garagem para quatro ou mais veículos"; "área de lazer completa, tais como piscinas, vestiários, quadras de esportes"; "adega" | Teto da escala. Na dúvida com Fino, aplicar a regra acima. Acima de 4,843, ver D-P3 |

Regras gerais de desempate (`house-proposal`, ancoradas no VEIU 3.6.1–3.6.2):
1. Vale o **conjunto** (mediana do §4.2), nunca um item isolado. Uma piscina não faz uma casa Simples virar Superior.
2. Reforma parcial não muda a classe. Só reforma "geral e substancial" conta (3.6.2 + Quadro 1).
3. Classe de condomínio ≠ classe da casa. O entorno (3.6.1) é registrado em foto, mas o voto vem da casa.

## 5. Correção da escala da migração 264 (R6)

| Campo | Hoje (264) | Norma (VEIU 2019) | Diagnóstico | Mudança proposta |
|---|---|---|---|---|
| `padrao_construtivo` (casa) | simples, medio, superior, fino, luxo | 2.1 rústico, 2.2 proletário, 2.3 econômico, 2.4 simples, 2.5 médio, 2.6 superior, 2.7 fino, 2.8 luxo | **Incompleta**: faltam 3 classes (2.1–2.3). Os nomes coincidem nas 5 de cima. Também **falta a posição** no intervalo: com 5 valores, cada classe vira 1 número, e o Superior vai de 2,356 a 3,008 (±12% no Vb) | Enum com os códigos VEIU `2.1`…`2.8` (com os nomes) + campo `pc` (numérico, 3 casas) + `padrao_posicao_s` + `veiu_edicao` ("2019") + `cub_ref` (projeto R8-N, mês, com/sem desoneração) |
| `padrao_construtivo` (apartamento) | o mesmo enum | **fora do VEIU 2019**; IUP com classes próprias (2007 distinguia com/sem elevador) | **Errada para apartamento**: aplicar a escala da casa a apartamento contraria o VEIU, que retirou apartamento justamente pela ambiguidade | Separar enum por tipologia. Para apartamento, pendente do IUP; não usar Pc da casa |
| `estado_conservacao` | novo, entre_novo_e_regular, regular, reparos_simples, reparos_importantes, sem_valor (6) | Quadro 1: A, B, C, **D**, E, **F**, G, **H**, I (9) | **Incompleta**: faltam D (8,09%), F (33,20%) e H (75,20%). Os 6 atuais correspondem a A, B, C, E, G, I | Usar as 9 letras oficiais com o Ec oficial (para o sub-relatório de conservação) |
| Ir / R | não existem | Tabela 1 por classe | **Ausentes** | Derivar da classe (não editável) |

---

## 6. O que mudaria a resposta

- Sair um VEIU posterior a 2019 ou uma errata (busca negativa em 2026-12-09).
- Obter o IUP: classes e Pc de apartamento.
- Obter o texto da Norma IBAPE/SP 2011, item 10.6.4, caso ela traga uma forma de validação do fator padrão diferente da razão de Pc.
- Confirmar o R8-N de out/nov 2026 direto no Sinduscon-SP (S6 tem fonte única).
- Um teste de concordância entre corretores (R4, fora desta fatia) que mostre que pesos iguais e mediana não atingem o limiar. Nesse caso, recalibrar os pesos por regressão sobre resíduos de preço.

## 7. Decisões em aberto para o dono (padrão)

- **D-P1** — Adotar os 8 códigos VEIU (2.1–2.8) no lugar dos 5 atuais? *Recomendo: sim.* G0 mantém 2.1/2.2 fora do fluxo normal.
- **D-P2** — A posição no intervalo pela regra s (§4.3) ou só "médio"? *Recomendo: a regra s.* É determinística e usa os 3 pontos oficiais. Só "médio" desperdiça a informação do checklist.
- **D-P3** — Luxo acima de 4,843: fixar em 4,843 (conservador) ou usar 5,820 (Pc do paradigma, Quadro A3, que não foi publicado como médio)? *Recomendo: 4,843*, com flag de "acima do mínimo" para revisão.
- **D-P4** — Comprar a NBR 12721, a NBR 14653-2, a Norma IBAPE/SP 2011 e o IUP? *Recomendo: sim*, ao menos o IUP e a Norma IBAPE/SP: sem eles o apartamento e a validação do fator ficam `unreachable`.
- **D-P5** — Mediana com pesos iguais (§4.2) como regra inicial, com revisão por foto quando IQR > 2? *Recomendo: sim*, e calibrar depois com os dados de concordância.
- **D-P6** — CUB R8-N **sem** desoneração como padrão. *Recomendo: sim*: é o que o VEIU calibrou.

---

## 8. Checklist contra os critérios do §6 do brief (só os que se aplicam a esta fatia)

- [x] **Nenhuma etapa do cálculo depende de julgamento livre.** Classe pela mediana dos votos, Pc pela regra s, Ir/R/Ec pelas tabelas oficiais, Foc/K/Vb por fórmula. Exceções declaradas: G0 e IQR > 2 vão para revisão por foto (rota explícita, não "chute"). A idade aparente Ie (3.2.6) ainda tem julgamento: pertence à fatia de conservação.
- [x/parcial] **Todo coeficiente tem fonte primária ou está marcado `unverified`/`unreachable` com plano.** Casa, Barraco, Galpão e Cobertura: lidos na fonte primária (S1). Apartamento: `unreachable`, plano D-P4. R8-N out/2026: fonte única (S6), plano de confirmar no Sinduscon. Os limites de terreno e área em P1/P16 são proposta derivada do Quadro A2 (oficial).
- [x] **Exemplo resolvido reproduzível à mão** — §3.2 (Vb) e §3.3 (Fed, Cfoc), com conferência pela Tabela 2.
- [x] **Checklist aplicável em ≤ 15 min, com fotos** — 16 itens fechados + G0, 10 fotos, ~12 min estimados (estimativa da casa; medir no piloto).
- [ ] **Métrica de aceite do checklist (kappa ponderado ≥ limiar com fonte)** — fora desta fatia (R4).
- [x] **Escala da migração 264 confrontada com a norma** — §5: padrão incompleto (faltam 3 classes e a posição), apartamento sem base oficial, conservação incompleta (faltam D, F, H).
