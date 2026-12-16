# Método de análise — FIIs para renda mensal isenta (camada M1 do agente)

> Pesquisa de 2026-12-15 (run `corretora-escola-2026-12-15`); todas as fontes lidas nessa data. Tiers: **T1** lei/regulador/documento do próprio fundo · **T2** B3, ANBIMA, CFA · **T2v** publicado no Bora Investir (B3), escrito por colunista — sinal · **T4** sites de mercado — só sinal · **[análise]** raciocínio nosso · **[não verificado]**. **Limiares de mercado são convenção, não regra.** Nada aqui é recomendação; tributação confirmar com contador (CRC).

## 0 · Onde estão os juros hoje (é a régua de todo FII)

| Indicador | Valor | Fonte |
|---|---|---|
| Selic meta | **13,75% a.a.** (mantida no Copom 283, 09/12/2026) | https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/ultimos/3?formato=json (T1) |
| CDI | **13,65% a.a.** (14/12/2026) | https://api.bcb.gov.br/dados/serie/bcdata.sgs.4389/dados/ultimos/1?formato=json (T1) |
| IPCA 12 meses | **4,82%** (até nov/2026) | https://api.bcb.gov.br/dados/serie/bcdata.sgs.13522/dados/ultimos/2?formato=json (T1) |
| Tesouro IPCA+ (juro real) | **~7,7–7,9%** — **[não verificado hoje]**, conferir em tesourodireto.com.br | https://bpmoney.com.br/tag/Tesouro-IPCA/ (T4) |
| Selic real implícita | **~8,5%** [análise: 1,1375/1,0482 − 1] | — |

Juro real alto = régua alta: o FII precisa pagar um **prêmio** sobre CDI e IPCA+, porque tem risco de preço, de crédito e de vacância.

## 1 · O que é um "bom investimento"

Não existe bom investimento absoluto: é bom **em relação ao objetivo e às restrições de quem investe**.
- **CVM (Res. 30, art. 3):** objetivo (prazo, preferência de risco, finalidade), situação financeira (renda, patrimônio, necessidade futura de caixa) e conhecimento. https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol030consolid.pdf (T1)
- **CFA — Investment Policy Statement (IPS):** objetivos de retorno e de risco dentro de restrições (liquidez, horizonte, circunstâncias, impostos, regras). Liquidez e horizonte pesam mais. https://rpc.cfainstitute.org/sites/default/files/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf (T2) · Standard III(C) recomenda IPS escrito: https://www.cfainstitute.org/standards/professionals/code-ethics-standards/standards-of-practice-iii-c (T2)

| | Renda (FII, ações pagadoras) | Proteção de patrimônio |
|---|---|---|
| Meta | fluxo de caixa recorrente (mensal no FII) | manter poder de compra, pouca queda |
| Métrica principal | yield **recorrente e sustentável** | retorno real, queda máxima, volatilidade, moeda |
| Instrumentos | FII papel e tijolo, ações pagadoras | Tesouro IPCA+ até o vencimento, Tesouro Selic, ativos em moeda forte |
| Risco principal | preço da cota oscila (é renda variável), corte de provento, armadilha de yield, crédito | marcação a mercado se vender antes, custo de oportunidade |

**Três ideias-base para ensinar:** retorno real = (1+nominal)/(1+IPCA) − 1 · custo de oportunidade (CDI e IPCA+) · diversificação (segmento, gestor, devedor, locatário). [análise] · B3 sobre DY mínimo: https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/existe-um-dividend-yield-minimo-para-investir-em-fiis/ (T2v)

## 2 · Âncoras legais do FII (T1)

- **Regra dos 95%:** distribuir ≥ 95% do lucro **em regime de caixa**, apurado **semestralmente** (30/06 e 31/12) — Lei 8.668 art. 10 § único. Pagar todo mês é prática, não obrigação; o gestor "lineariza" com reserva. https://www.planalto.gov.br/ccivil_03/leis/l8668.htm
- **Bandeira de governança:** FII é tributado como empresa se investe em empreendimento de incorporador/construtor/sócio que tenha **> 25% das cotas** — Lei 9.779 art. 2. https://www.planalto.gov.br/ccivil_03/leis/l9779.htm
- **Calendário de informação (Res. CVM 175, Anexo III, art. 36):** informe mensal em 15 dias, trimestral em 45, anual em 90 (+ demonstrações auditadas), ata de AGO em 8 dias — tudo no **Fundos.NET**. https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid_Anexo03.pdf
- **Conflito de interesses (Anexo III, art. 31):** comprar/alugar imóvel do gestor ou parte relacionada exige aprovação prévia e específica da assembleia. Mesma fonte.
- **Classificação ANBIMA:** mandato (Tijolo, Papel/TVM, Híbrido…) × gestão (ativa/passiva) × segmento. https://www.anbima.com.br/pt_br/noticias/fundos-imobiliarios-ganham-classificacao-inedita-no-mercado.htm (T2)

## 3 · Métricas para todo FII

| Métrica | O que mede | Como ler | Cuidado | Fonte |
|---|---|---|---|---|
| **DY** (proventos 12m ÷ preço) | yield em caixa no preço de hoje | comparar com CDI/IPCA+ **depois do gross-up** (§7) | **armadilha de yield**: DY alto por queda de preço ou por evento único (venda de imóvel, renda mínima garantida acabando, contrato atípico renegociado). Não há DY mínimo universal | B3 DY mínimo (T2v) |
| **Recorrência** | se o provento vem de aluguel/juros recorrentes | 12–24 meses de provento por cota × resultado caixa | o último pagamento pode ter ganho não recorrente | https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/como-avaliar-a-carteira-de-um-fii-de-tijolo/ (T2v) |
| **Resultado × distribuição** | sustentabilidade do provento | distribuir **acima** do resultado por muito tempo = consumindo reserva → corte à frente | regra é semestral | Lei 8.668 (T1) |
| **P/VP** | ágio/desconto sobre o patrimônio | < 1 desconto; > 1 caro | VP depende de laudo (tijolo) ou marcação (papel); P/VP baixo pode ser problema real. IFIX ~0,89x no início de 2026 [T4] | https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/seguranca-em-fiis-como-analisar-alem-dos-numeros/ (T2v) |
| **VP/cota** | patrimônio por cota | tendência; erosão é alerta | data dos laudos | CVM 175 Anexo III (T1) |
| **Liquidez diária** | facilidade de sair | convenção ~R$ 1 mi/dia [convenção, não verificado] | baixa liquidez = spread maior | — |
| **Nº de cotistas** | base | **≥ 100 é condição legal da isenção** | base pequena arrisca a isenção | Lei 11.033 art. 3 (T1) |
| **Taxas** | custo recorrente | comparar com pares (MXRF11: 0,90% a.a.) | performance: benchmark e marca d'água | regulamento no FNET (T1) |
| **Governança** | partes relacionadas | atas de AGE com voto de conflito | art. 31 Anexo III | T1 |

## 4 · Tijolo (lajes, logística, shopping, renda urbana, agro)

| Métrica | Como ler | Cuidado | Fonte |
|---|---|---|---|
| **Vacância física** (área vaga ÷ total) | a **tendência**; vacância longa = localização ou gestão | vacância pode ser upside se alugar; pese o tempo contra o CDI | B3 tijolo (T2v) |
| **Vacância financeira** (aluguel perdido ÷ potencial) | pesa pelo valor; costuma ser > física quando o espaço caro está vago | sem definição T1/T2 [convenção] | — |
| **Inadimplência** | aluguel não recebido | um locatário inadimplente num fundo monoativo para o provento | Caderno CVM 6 (2010, só conceito): https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/cadernos/cvm-caderno-6.pdf (T1) |
| **WALT** (prazo médio restante dos contratos) | visibilidade de renda; mais longo = mais estável | [convenção] | — |
| **Típico × atípico** | típico permite revisional; atípico (built-to-suit, sale-leaseback) trava saída/revisão | atípico = renda previsível mas risco concentrado | B3 DY (T2v) |
| **Revisional e indexador** (IPCA × IGP-M) | muitas revisões à frente podem mexer na renda para os dois lados | IGP-M e IPCA divergem (out/26: 5,24% × 4,63%) | B3 tijolo (T2v) |
| **Concentração** (locatário, imóvel, região) | exemplo B3: um locatário com ~80% da receita é fator de risco | fundos monoativo | B3 tijolo (T2v) |
| **Crédito do locatário** | preferir grau de investimento/listadas, diversificar setores | logística cheia de varejistas = risco setorial | B3 tijolo (T2v) |
| **Cap rate** (NOI ÷ valor do imóvel) | comparar com o juro real da NTN-B | juro alto puxa cap rate para cima e valor para baixo | https://renovainvest.com.br/blog/fii-papel/ (T4) |
| **Alavancagem** ("obrigações por aquisição de imóveis") | dívida e o indexador dela | dívida em CDI dói com Selic alta [limiar não verificado] | demonstrações no FNET (T1) |

## 5 · Papel / recebíveis (CRI)

| Métrica | Como ler | Cuidado |
|---|---|---|
| **Indexador** (CDI+, IPCA+, INCC+) | CDI+ segue a Selic; em IPCA+ parte do provento **é inflação repassada** — não é renda real toda | Selic caindo derruba renda do CDI+ (T2v: https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/fiis-de-papel-x-tijolo-migrar-neste-novo-ciclo-de-juros/) |
| **Spread** sobre o índice | paga o risco de crédito | spread muito alto = high yield ou incorporação |
| **LTV** (dívida ÷ garantia) | menor é mais seguro | laudo da garantia pode estar velho |
| **Garantias** | alienação fiduciária, cessão de recebíveis, fundo de reserva, razão mínima, subordinação | conferir os maiores CRIs um a um |
| **Concentração por devedor** | maior CRI como % do PL | tabela de CRIs no relatório mensal |
| **High grade × high yield** | high grade: devedor corporativo sólido; high yield: incorporadora, pulverizado, permuta | high yield paga mais e dá mais calote |
| **Rating** | muitas vezes não existe; ver prospecto | [cobertura não verificada] |
| **Marcação × taxa de aquisição** | taxa de marcação > aquisição = juros subiram, VP cai | provento é caixa, VP é marcação — podem divergir |
| **Duration** | mais longa = mais sensível a juros | — |

**FoF:** parte da renda é ganho de capital com venda de cotas (menos recorrente) + taxa em dobro. **Híbrido:** ler o resultado por estratégia. [análise]

## 6 · Caso de estudo — MXRF11

Fonte: Relatório Gerencial outubro/2026, no FNET: https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true (T1, documento do próprio fundo).

- **O que é:** ANBIMA "FII TVM Gestão Ativa – TVM" = **fundo de papel (CRI) com mandato híbrido**. Meta ~80% em CRI high grade + até 20% em **permutas financeiras** (~INCC + 13% a.a., exposição a incorporação).
- **Quem:** gestor **XP Vista Asset Management**; administrador **BTG Pactual Serviços Financeiros**; taxa 0,90% a.a.; início 13/04/2012; PL R$ 5,198 bi; VP/cota R$ 9,1639; **1.617.116 cotistas**.
- **Carteira:** CRI 73,5% · FIIs 13,3% · permutas 5,8% · caixa 7,3%. Por indexador: IPCA+/INCC+ 72,75% (aquisição 8,53%, marcação 9,60%) · CDI+ 12,88%. Spread 213 bps; LTV médio 60%; maior CRI 4,86% do PL.
- **Outubro/2026:** provento R$ 0,095/cota (data-com 30/10, pago 16/11); resultado caixa R$ 0,098/cota; yield 1,07% a.m. (13,62% a.a.) a R$ 8,88; **P/VP ≈ 0,97** [análise].
- **Lição resultado × distribuição:** no 2º semestre/2026 **até outubro** (acumulado parcial — confirmar no relatório; a conta 4 meses × ~567 mi de cotas × ~R$ 0,094 bate com jul–out) distribuiu R$ 213,8 mi contra resultado de R$ 207,3 mi (acima do resultado, usando reserva de correção de R$ 0,0183/cota). O gestor diz que a inflação baixa apertou o resultado; o provento caiu de R$ 0,10 para **R$ 0,095**.
- **[análise]** ~4,8 pontos dos ~13,6% são inflação repassada: para manter o valor real do capital, reinvestir essa parte; **renda real ≈ 8–9%**.

## 7 · Imposto — o que torna a renda "isenta" (confirmar com contador)

**Isenção do provento para pessoa física** — Lei 11.033 art. 3, III e § 1 (redação da Lei 14.754/2023): https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm (T1). Precisa de **tudo**:
1. cotas negociadas **exclusivamente em bolsa ou balcão organizado**;
2. fundo com **≥ 100 cotistas**;
3. a pessoa tem **< 10% das cotas** e recebe ≤ 10% do rendimento;
4. grupo de pessoas ligadas < 30%.
(Fundo novo tem 180 dias para chegar a 100 cotistas; quem desenquadra tem 30 dias para voltar.)

**Venda de cotas:** ganho de capital **20%** (Lei 8.668 art. 18, T1).

**O que mudou em 2025–2026:**
- **MP 1.303/2025 caducou** (propunha 5% no provento de FII) — https://www2.camara.leg.br/legin/fed/atodecpm/2025/atodeclaratoriodopresidentedamesa-67-14-outubro-2025-798130-publicacaooriginal-176721-cn.html (T1).
- **Lei 15.270/2025** (vigente desde 01/01/2026): dividendo de **empresa** > R$ 50 mil/mês retém 10%; IRPFM sobre renda anual > R$ 600 mil. **Provento de FII fica fora da base do IRPFM** se cumprir bolsa + ≥ 100 cotistas. https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15270.htm (T1)
- 🔴 **NOVO, aguardando sanção — PL 6.155/2026** (aprovado 10–11/12/2026; prazo de sanção até 04/01/2027): **5% de IR na fonte em LCI, LCA, LIG, RCI, RCA emitidos a partir de 2027**; emissões até 31/12/2026 seguem isentas. Emenda do Senado leva o imposto à **renda que FII/Fiagro tira desses papéis** — é imposto **dentro do fundo**: o provento continua isento para a pessoa física, mas a renda distribuível de fundos de papel cai nos papéis novos. Fontes T1: https://www12.senado.leg.br/noticias/materias/2026/12/11/ajuste-fiscal-que-taxa-big-techs-vai-a-sancao · https://www.camara.leg.br/noticias/1328526-camara-conclui-votacao-de-projeto-do-ajuste-fiscal-que-taxa-big-techs-texto-segue-para-sancao · https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=2662639
  - **Contestado:** a imprensa diz que **CRI e CRA** também entram (https://www.seudinheiro.com/2026/renda-fixa/imposto-de-renda-em-lci-e-lca-chega-tambem-aos-fiis-entenda-quem-paga-quanto-e-a-partir-de-quando-rejk/, T4); as páginas oficiais de Câmara e Senado citam só LCI/LCA/RCI/RCA/LIG. **Resolve: texto sancionado + vetos.** Pesa muito para carteira de papel como MXRF11.

**Gross-up (comparar isento com tributado):** equivalente bruto = yield isento ÷ (1 − alíquota). Renda fixa tributada: 22,5% (até 180 d) · 20% · 17,5% · **15% (> 720 d)** [tabela da Lei 11.033 art. 1, não recitada da página].
- MXRF11 out/26: 13,62% ÷ 0,85 = **16,0% bruto ≈ 117% do CDI** (o próprio fundo informa 117,41%).
- Tesouro IPCA+: (1,078 × 1,0482) − 1 ≈ 13,0% bruto → ~11,1% líquido, **contratado até o vencimento**.
- **Não é maçã com maçã:** yield de FII não é contratado (preço cai, provento corta, parte é inflação). A comparação justa é **retorno real total do FII × juro real do IPCA+ + prêmio de risco**.

## 8 · Renda mensal — a mecânica

- O fundo anuncia o provento com **data-com** e **data de pagamento**. Precisa ter a cota no fechamento da data-com; depois ela negocia "ex". O pagamento cai dias a ~2 semanas depois, na conta da corretora (MXRF11: data-com 30/10 → pago 16/11). https://borainvestir.b3.com.br/colunistas/professor-mira/como-receber-renda-passiva-com-fundos-imobiliarios/ (T2v) · agenda semanal B3: https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/dividendos-dos-fiis-confira-a-agenda-dos-fundos-que-pagam-na-semana-de-16-marco/ (T2)
- **Escalonar:** combinar fundos com pagamento em semanas diferentes espalha o dinheiro no mês [análise; datas no aviso de cada fundo no FNET].
- **Suavização:** como a regra é semestral, o gestor suaviza com reserva — legítimo, mas distribuição acima do resultado de forma persistente avisa corte.

## 9 · Papel × tijolo com Selic alta

Não existe prescrição de regulador ou academia para a divisão — abaixo é opinião de mercado (T4/T2v) ou análise.
- **Papel:** ganha com CDI e IPCA altos (em 2025 papel bateu tijolo). Riscos: crédito, marcação negativa se juros sobem, renda cai quando a Selic cair (CDI+), e o PL 6.155 nos papéis novos.
- **Tijolo:** sofre duas vezes com Selic alta (cap rate sobe, valor cai) → descontos fundos (lajes até ~28% abaixo do VP, segundo coluna B3/Clube FII). Ganha quando os juros caem; menos risco de crédito.
- Opiniões encontradas: "50/50 em 2026, inclinando para tijolo com a Selic caindo" (Renova, T4, promocional); rebalancear aos poucos e girar CDI → IPCA dentro do papel (T2v).
- **[análise] Esqueleto para a carteira do dono** (não é recomendação; vem depois da política M2): (1) papel high grade para o yield de hoje, dividido entre indexadores; (2) tijolo em logística, renda urbana e shopping para durabilidade e crescimento real (WALT longo, bons locatários); (3) teto por fundo e por gestor; (4) reavaliar após a sanção/veto do PL 6.155.

## 10 · Gestão e pessoas

| O que olhar | Onde (oficial) | Tier |
|---|---|---|
| Gestor/administrador do FII: taxas, política, votos de conflito, partes relacionadas | regulamento, atas AGO/AGE, informes no **Fundos.NET** https://fnet.bmfbovespa.com.br | T1 |
| Histórico e patrimônio sob gestão do gestor | ANBIMA Data https://data.anbima.com.br/ | T2 |
| **Punições na CVM** de gestor, administrador, diretores | julgados https://conteudo.cvm.gov.br/sancionadores/index.html · pesquisa https://conteudo.cvm.gov.br/decisoes/pesquisa/pesquisa.html · a julgar https://www.gov.br/pt-br/servicos/consultar-lista-de-processos-administrativos-sancionadores-pas-a-serem-julgados-pelo-colegiado-da-cvm | T1 |
| **Empresas — Formulário de Referência** (Res. CVM 80, Anexo C): §6 controle · §7 administradores, currículos, **7.3 condenações criminais/CVM/BCB**, 7.5 parentesco · §8 remuneração · §10 rotatividade · **§11 partes relacionadas** | https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/001/resol080consolid.pdf · dados: https://dados.cvm.gov.br/dataset/cia_aberta-doc-fre | T1 |
| Alinhamento (insiders) | informes mensais da Res. CVM 44 art. 11 [não verificado]; FRE §6 e §8 | T1 |
| Qualidade do relatório gerencial | relatório deve mostrar imóveis e perspectivas; relatório incompreensível pesa contra | B3 tijolo (T2v) |
| **Bandeiras vermelhas** [análise] | cotista relacionado > 25% investindo nos próprios projetos; AGEs de conflito frequentes; distribuição acima do resultado persistente; laudos velhos; troca de gestor/administrador | — |

## 11 · Em aberto

1. **PL 6.155/2026:** texto sancionado e vetos (até 04/01/2027) — CRI/CRA entram? Tratamento da renda do FII. **Contador.**
2. **Lei 15.270:** contador confirma para a situação do dono.
3. Juro real do Tesouro IPCA+ hoje.
4. Sem fonte T1/T2: vacância financeira, WALT, cap rate, limiar de liquidez, convenções de dívida para ações, Res. CVM 44.
5. Academia rasa — candidatos não lidos: https://periodicos.usp.br/rcf/article/download/212527/194591/627608 · https://www.maxwell.vrac.puc-rio.br/51661/51661.PDF
6. Ações (fase posterior): métricas DY, payout, P/L, ROE/ROIC, FCL, dívida líquida/EBITDA, cobertura de juros, dívida indexada a CDI — precisa de passada T1/T2 antes de ensinar.
