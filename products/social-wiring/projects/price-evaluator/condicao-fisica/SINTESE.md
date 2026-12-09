# Avaliação técnica da condição física — síntese (padrão construtivo + estado de conservação + fotos)

> **Data:** 2026-12-09 · **Governado por:** [`BRIEF.md`](BRIEF.md) (R1–R8) · **Estado:** pesquisa concluída, aguardando decisões do dono (§8).
> **Apêndices com todas as fontes** (URL exata, camada, data, status por afirmação):
> [`RESEARCH-padrao.md`](RESEARCH-padrao.md) · [`RESEARCH-conservacao.md`](RESEARCH-conservacao.md) · [`RESEARCH-confiabilidade.md`](RESEARCH-confiabilidade.md) · [`RESEARCH-fotos.md`](RESEARCH-fotos.md).
> Esta síntese não traz número novo: todo número aqui está num apêndice, com fonte; o que é proposta nossa está marcado **[proposta]**.

## 0. Resposta curta (confiança: alta nas tabelas e fórmulas; média nos limiares do checklist)

1. **O método oficial existe, é público e é completo para casas.** É o estudo IBAPE/SP *Valores de Edificações de Imóveis Urbanos — Unidades Isoladas*, atualização 2019 (índices de Casa vigentes desde 01/11/2017), PDF oficial gratuito: https://www.ibape-sp.org.br/wp-content/uploads/2025/12/1622144809-1571834643-veiu-0410-baixa.pdf (T1, lido e conferido em 2026-12-09). Ele traz: as **8 classes de padrão** com coeficientes mín/médio/máx, a **vida referencial e o residual** por classe, os **9 estados de conservação (A–I)** com depreciação oficial, a **Tabela de Ross-Heidecke** e as fórmulas.
2. **A norma deixa um ponto para o julgamento do avaliador.** A nota do Quadro 1 diz que as descrições dos estados são "referência geral, cabendo ao avaliador a ponderação". O nosso trabalho é exatamente **trocar essa ponderação por um checklist de fatos observáveis com foto + uma regra fixa**. As tabelas e as fórmulas continuam 100 % oficiais.
3. **Isso funciona, segundo a evidência:** fatos observáveis são reprodutíveis entre avaliadores (kappa 0,86–1,00 na English Housing Survey; 85–91 % de concordância em quartos e banheiros nos dados dos EUA), e notas globais de condição não são (32 % de concordância em condição, 26 % em qualidade, em 3,5 milhões de avaliações dos EUA). A indústria dos EUA foi nessa direção com o UAD 3.6 (obrigatório desde 02/11/2026).
4. **A escala de hoje (migração 264) está fora da norma:** faltam 3 classes de padrão e 3 estados de conservação, e não existe a posição dentro do intervalo do padrão (vale cerca de ±12 % no valor da edificação).
5. **Lacunas reais:** apartamento **não** está no estudo de 2019 (está no "Índice de Unidades Padronizadas", não obtido); as NBR 14653-2, 12721, 16747 e 13752 são pagas e não foram lidas.

## 1. O método oficial, em uma página

**Fórmulas (VEIU 2019, §3.2; `verified` no original):**

| Grandeza | Fórmula | De onde vêm os números |
|---|---|---|
| Valor da edificação | **Vb = CUB × Pc × Ac × Foc** | CUB = R8-N do Sinduscon-SP do mês, **sem** desoneração (base de calibração do estudo: mai/2015 = 1.205,27) |
| Coeficiente de padrão | **Pc** ∈ [mín; máx] da classe | Tabela de coeficientes (§2 abaixo) |
| Fator de adequação ao obsoletismo e conservação | **Foc = R + K·(1 − R)** | R da Tabela 1 (20 % para todas as classes de casa) |
| Coeficiente de Ross-Heidecke | **K = (1 − Ec)·[1 − (x + x²)/2]**, com **x = Ie/Ir** | Ec do Quadro 1; Ir da Tabela 1; Ie = idade estimada (§3) |
| Valor do imóvel (evolutivo) | **Vi = (Vt + Vb) × Fam** | Vt pelo comparativo de terrenos; Fam (fator de mercado) inferido na região — **nada da amostra do estudo é de Cotia** |
| Padrão no método comparativo | **Fpadrão = Pc(avaliando) / Pc(comparável)**, aplicado só à parcela da edificação | conferido nas planilhas do coautor do estudo |

## 2. Tabelas oficiais (Casa — VEIU 2019)

**Padrão (Pc sobre o CUB R8-N), vida referencial (Ir) e residual (R):**

| Código | Classe | Pc mín | Pc médio | Pc máx | Ir (anos) | R |
|---|---|---:|---:|---:|---:|---:|
| 2.1 | Rústico | 0,409 | 0,481 | 0,553 | 60 | 20 % |
| 2.2 | Proletário | 0,624 | 0,734 | 0,844 | 60 | 20 % |
| 2.3 | Econômico | 0,919 | 1,070 | 1,221 | 70 | 20 % |
| 2.4 | Simples | 1,251 | 1,497 | 1,743 | 70 | 20 % |
| 2.5 | Médio | 1,903 | 2,154 | 2,355 | 70 | 20 % |
| 2.6 | Superior | 2,356 | 2,656 | 3,008 | 70 | 20 % |
| 2.7 | Fino | 3,331 | 3,865 | 4,399 | 60 | 20 % |
| 2.8 | Luxo | 4,843 | — | — | 60 | 20 % |

**Estado de conservação (Quadro 1):**

| Ref. | Estado | Depreciação Ec | Ideia central do texto oficial |
|---|---|---:|---|
| A | Nova | 0,00 % | nova ou reforma geral < 2 anos; só desgaste natural da pintura externa |
| B | Entre nova e regular | 0,32 % | idem, precisa só de uma demão leve de pintura |
| C | Regular | 2,52 % | seminova ou reforma geral de 2 a 5 anos; fissuras superficiais localizadas e/ou pintura |
| D | Entre regular e reparos simples | 8,09 % | idem; fissuras **e trincas** localizadas e superficiais + pintura |
| E | Reparos simples | 18,10 % | fissuras e trincas superficiais **generalizadas**, sem mexer na estrutura; eventual revisão hidráulica/elétrica |
| F | Reparos simples a importantes | 33,20 % | recuperação **localizada** da estrutura; troca de algumas peças; revestimento de um ou outro cômodo; impermeabilização/telhas |
| G | Reparos importantes | 52,60 % | recuperação de **grande parte** da estrutura; revestimentos da maioria dos cômodos; reparos importantes em telhado/impermeabilização |
| H | Reparos importantes a sem valor | 75,20 % | substituição de instalações, revestimentos, impermeabilização ou telhado |
| I | Sem valor | 100,00 % | ruína |

A Tabela 2 (K por idade em % da vida × estado) está completa em [`RESEARCH-conservacao.md`](RESEARCH-conservacao.md) §2.4; as 400 células foram recalculadas pela fórmula e batem.

## 3. Idade estimada (Ie) — regra oficial e a nossa forma de medir

- **Oficial (VEIU §3.2.6–3.2.7):** Ie é estimada pelo **obsoletismo** (arquitetura, funcionalidade, materiais dos revestimentos), **nunca é maior que a idade real** e **não leva em conta o estado de conservação**.
- **[proposta] Casa reformada:** `Ie = mín(idade real; Σ wᵢ·idadeᵢ)`, com idadeᵢ = anos desde a construção ou desde a **troca comprovada** do sistema i (nota fiscal, ART/RRT, contrato, foto datada), e wᵢ = peso do sistema no custo de construção (estrutura de custo SINAPI, padrão normal; pesos para padrão superior/fino pendentes). Sem comprovante, vale a idade real.
- **[proposta] Reforma "geral e substancial"** (que o Quadro 1 exige para A–D): sistemas reformados nos últimos 5 anos somam ≥ 40 % do peso e incluem instalações, revestimentos e pintura.

## 4. Exemplo resolvido (reproduzível à mão)

Casa em condomínio, Granja Viana, classe **2.6 Superior** na posição média (Pc = 2,656), **Ac = 300 m²**, **Ie = 15 anos**, estado **C** (Ec = 2,52 %). CUB R8-N de **set/2026 = R$ 2.238,58/m²** (confirmado no site do Sinduscon-SP pelo agente de padrão; o sistema deve sempre ler o mês vigente).

| Passo | Conta | Resultado |
|---|---|---|
| 1. Ir, R | Tabela 1, Superior | 70 anos; 0,20 |
| 2. x | 15 / 70 | 0,214286 |
| 3. Termo de Ross | 1 − (0,214286 + 0,045918)/2 | 0,869898 |
| 4. K | (1 − 0,0252) × 0,869898 | 0,847977 (Tabela 2: 20 % → 0,8578; 22 % → 0,8440 ✓) |
| 5. Foc | 0,20 + 0,847977 × 0,80 | **0,878381** |
| 6. CUB × Pc | 2.238,58 × 2,656 | R$ 5.945,67/m² |
| 7. × Ac | × 300 | R$ 1.783.700,54 (custo de reprodução "nova") |
| 8. **Vb** | × 0,878381 | **R$ 1.566.769** |
| 9. Vi | (Vt + Vb) × Fam | depende do terreno e do mercado local |

Variante para treino: a mesma casa com Ie = 18 e estado **E** → Foc = **0,7493** (perde 13 pontos de Foc só pela conservação). Mais variantes em [`RESEARCH-conservacao.md`](RESEARCH-conservacao.md) §3.3.

## 5. O checklist que substitui a opinião **[proposta, ancorada no texto oficial]**

Uma visita, **≤ 15 min** (estimativa: ainda não medida em piloto), um formulário com perguntas fechadas, foto obrigatória nos itens marcados. Duas partes, com **regras de decisão diferentes de propósito**:

| | Padrão construtivo | Estado de conservação |
|---|---|---|
| Itens | 16 itens (fachada, cobertura, esquadrias, pisos, revestimentos, banheiros, cozinha, áreas, lazer…), cada resposta aponta uma classe citando a frase da norma | 11 dimensões (estrutura/trincas, cobertura, umidade/impermeabilização, fachada, pisos, paredes/pintura, esquadrias, hidráulica, elétrica, banheiros/cozinha, áreas externas), cada resposta aponta um **estado mínimo** |
| Regra | **Mediana dos votos** (= "mais se assemelhe" da norma e a "maioria dos critérios" do UAD). Dispersão grande (IQR > 2 classes) → revisão por foto | **O pior estado vence** (máximo das dimensões). O Quadro 1 define cada estado pelos reparos que exige; um defeito grave basta |
| Posição no intervalo | s = 0,5 + (fração de votos acima − fração abaixo)/2 → interpolação linear por partes entre mín, médio e máx oficiais | — |
| Travas | autoconstrução → exclusão; anexos (edícula) com checklist próprio | A/B só com < 2 anos de construção ou reforma geral; item crítico "não inspecionado" → resultado "incompleto", sem Foc |
| Grava | edição do estudo, classe, s, Pc, votos, ids das fotos | código A–I, Ec, Ie (com idades por sistema), Ir, R, ids das fotos |

Detalhe item a item: [`RESEARCH-padrao.md`](RESEARCH-padrao.md) §4 e [`RESEARCH-conservacao.md`](RESEARCH-conservacao.md) §6. Cada aplicação do checklist vira um **evento imutável** (versão do checklist, corretor, data, respostas, hashes das fotos, classe derivada), para auditar e recalcular quando a regra mudar.

## 6. Protocolo fotográfico — "Registro Fotográfico de Condição" **[proposta, ancorada em F-fontes]**

- **Nome:** "Registro Fotográfico de Condição", **não** "laudo" nem "vistoria técnica". A Norma de Inspeção Predial do IBAPE (2025) exclui recebimento e entrega de obras, e "laudo" sugere engenharia com ART.
- **Base:** nenhuma norma brasileira aberta traz protocolo tomada a tomada (a do IBAPE só exige fotos que "elucidem" cada anomalia). O protocolo combina: lista mínima do Fannie Mae / UAD 3.6 Photo Job Aid; **tríade de defeito** do guia OSAC/NIST (geral → intermediária com referência fixa → close perpendicular sem escala e depois com escala em mm); **re-fotografia** do USDA/USFS (mesma distância, marcadores fixos, alinhar contra a foto **original**).
- **Regras práticas:** só lente principal 1×, sem zoom; câmera nivelada a 1,50 m; posições numeradas no croqui (P1 da soleira, P2 do canto oposto, extras de cozinha, banheiros e sistemas); cartão-escala da One; nome do arquivo gerado pelo app; EXIF + GPS + bússola + inclinação + SHA-256 no upload; rejeição automática de foto borrada, escura, com lente errada, sem escala ou posição faltando.
- **Antes/depois:** o app mostra a foto original em sobreposição semitransparente na mesma posição do croqui.
- **Tolerâncias numéricas** (rumo 10°, nível 3°, sobreposição 60 %) não têm fonte: calibrar em piloto com 3 imóveis e 3 corretores.

Detalhe: [`RESEARCH-fotos.md`](RESEARCH-fotos.md) §5.

## 7. Como saber que é "técnico" — métricas e validação

| Nível | Métrica (fórmula no apêndice) | Aceite [proposta, ancorada] |
|---|---|---|
| Classe final (padrão; conservação) | kappa ponderado quadrático κw = 1 − Do/De (2 avaliadores) ou alfa de Krippendorff ordinal (≥ 3) | **≥ 0,80**, limite inferior do IC95 % ≥ 0,70 (Krippendorff 0,80; McHugh) |
| Item crítico (sim/não) | κ + concordância Po | κ ≥ 0,60 **e** Po ≥ 90 % |
| Escores contínuos (Ie, pontuação) | ICC(2,1) concordância absoluta | limite inferior do IC95 % ≥ 0,75 (Koo & Li "bom") |
| O checklist explica preço? | hedônico ln(P) com a classe como dicotômicas; F parcial, R² ajustado, MAPE em validação cruzada; coeficientes monotônicos; tem de ganhar da "nota de opinião" antiga | F parcial significativo a 10 % (grau III da NBR, segundo o 2º Projeto de revisão) |

**Protocolo de validação V0–V5** ([`RESEARCH-confiabilidade.md`](RESEARCH-confiabilidade.md) §6): V0 gabarito com ≥ 60 casos (classe correta = saída da regra, revisada por 2 especialistas com κw ≥ 0,90) → V1 piloto por fotos (30 casos) → V2 visitas em pares (≥ 30 imóveis) → V3 validade contra preço (≥ 100 fechamentos) → V4 re-vistoria por sorteio de 5–10 % + viés por corretor → V5 revisão anual.

**NBR 14653-2 e variáveis qualitativas:** ordem de preferência (2º Projeto de Revisão, 2010, sem valor normativo): dicotômicas → proxy (CUB para padrão, depreciação para conservação) → códigos ajustados → códigos alocados (sem extrapolação). O texto final de 2011 não foi lido. **Consequência prática:** usar o Pc (proxy oficial) e o Foc, nunca um "código 1-2-3" inventado.

## 8. Decisões para o dono (numeração única desta síntese)

| # | Decisão | Recomendação |
|---|---|---|
| C1 | Adotar os **8 códigos oficiais de padrão** (2.1–2.8) para casa, no lugar dos 5 atuais | **Sim** |
| C2 | Adotar os **9 estados oficiais A–I** no lugar dos 6 atuais | **Sim** |
| C3 | Padrão e estado passam a ser **derivados do checklist**; o dropdown livre deixa de existir | **Sim** |
| C4 | Posição no intervalo pela **regra s** (§5), e não só "médio" | **Sim** — usa os 3 pontos oficiais |
| C5 | **Luxo**: fixar Pc = 4,843 (só existe o mínimo oficial) e marcar "acima do mínimo" para revisão | **Sim** |
| C6 | Padrão por **mediana**; conservação pelo **pior estado** | **Sim** |
| C7 | Trava de idade **só para A/B** (< 2 anos); C/D pela necessidade de reparo, já que o Ross desconta a idade. Divergência entre texto literal e prática dos laudos (`contested`) | **Sim**, e validar contra resíduos de preço (V3) |
| C8 | **Ie de casa reformada** pela média das idades dos sistemas ponderada por custo, com comprovante | **Sim** |
| C9 | **Apartamento**: sem Pc oficial atual; até obter o "Índice de Unidades Padronizadas", padrão de apartamento só como comparação entre o mesmo prédio ou prédios equivalentes; Ir/R da tabela antiga marcada como legado | **Sim** |
| C10 | Limiares numéricos v1 sem fonte (fissura 0,6 mm, "2 ambientes", 50 %, 40 %, divergência 0,10, tolerâncias de foto) aprovados como **v1**, recalibrados no piloto | **Sim** |
| C11 | Estado I → Foc = R (texto oficial), com alerta | **Sim** |
| C12 | CUB R8-N **sem** desoneração | **Sim** — é a base do estudo |
| C13 | Nome "Registro Fotográfico de Condição" + **cartão-escala padronizado da One** | **Sim** |
| C14 | Limiares de calibração: certifica com κw ≥ 0,80; retreino 0,70–0,79; abaixo de 0,70 capta em dupla; recalibração trimestral (10 casos), recertificação anual (30 casos) | **Sim** |

**Compras e consultas (pendências do dono):**
- Comprar: **Índice de Unidades Padronizadas (IBAPE-SP)** e **Norma IBAPE-SP 2011** (prioridade: sem eles apartamento e a validação do fator ficam sem fonte); depois NBR 14653-2:2011, NBR 12721, NBR 16747, NBR 13752, NBR 15575-1, NBR 9575.
- **Advogado (OAB):** se hash + carimbo do servidor bastam como prova ou se é preciso carimbo ICP-Brasil; cláusula de aceite do registro no contrato de captação e no termo de entrega (MP 2.200-2 art. 10 §2º); LGPD (fotos internas e GPS); quando lavrar ata notarial.

## 9. O que mudaria esta resposta

- Sair um VEIU posterior a 2019 ou uma errata (busca negativa em 2026-12-09).
- Ler a NBR 14653-2:2011 final: se ela restringir o uso de Pc como proxy ou limitar o grau com códigos alocados.
- O piloto de concordância (V1/V2) não atingir κw ≥ 0,80 com pesos iguais → recalibrar pesos dos itens por regressão sobre resíduos de preço.
- A validação contra preço (V3) mostrar coeficientes não monotônicos → escala mal construída para o mercado da Granja Viana.

## 10. Critérios de aceite do brief (§6)

| Critério | Situação |
|---|---|
| Nenhuma etapa do cálculo depende de julgamento livre | ✅ para casa (Ie e estado derivados de fatos com foto); apartamento bloqueado em C9 |
| Todo coeficiente tem fonte primária | ✅ casa (VEIU 2019 original); ⚠️ apartamento `unreachable`; limiares do checklist marcados [proposta] |
| Exemplo resolvido reproduzível à mão | ✅ §4 |
| Rubric aplicável em ≤ 15 min com fotos | ⚠️ estimado, não medido — medir no piloto V1/V2 |
| Métrica de aceite definida | ✅ §7 |
| Escala da 264 confrontada | ✅ C1/C2 |
| Todo conteúdo tem lugar numa aula | ✅ [`../treinamento/GRADE.md`](../treinamento/GRADE.md) |
| Protocolo fotográfico executável com celular, comparável antes/depois | ✅ desenho; ⚠️ tolerâncias a calibrar |
