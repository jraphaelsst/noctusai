# Escola digital NoctusAI: pesquisa de modelo de negócio

> Pesquisa web feita em 2026-12-04, com fontes abertas e classificadas por nível.
> **Nível A**: fonte oficial, regulador, artigo revisado por pares, documento entregue à SEC ou página da própria empresa sobre o próprio preço. **Nível B**: relatório de associação ou consultoria do setor, ou imprensa que reproduz fonte oficial. **Nível C**: blog ou agregador.
> ⚠️ marca número incerto, conflitante ou não verificado na fonte primária. Preço de concorrente muda com promoção (a coleta caiu na semana da Cyber Monday). Trate os preços como faixa, não como tabela.
> Isto não é parecer jurídico nem contábil. Os itens §4 marcados "decidir com profissional" vão para o `legal-advisor` / `accountant` e, quando exigido, para um advogado (OAB) ou contador (CRC).

---

## 0 · As 10 recomendações principais

1. **Comece vendendo o curso 1 como "passe de 12 meses", em pagamento único** (à vista no Pix com desconto ou parcelado em 12x no cartão). Não comece com assinatura. Com um único curso não existe catálogo que justifique pagar todo mês. Além disso, a assinatura de educação é a vertical com maior churn no benchmark da Recurly (§3). A assinatura "todos os cursos" só entra quando houver pelo menos 3 cursos.
2. **Hipótese de preço a testar: R$ 497 à vista no Pix contra R$ 697** (12x de cerca de R$ 49 a R$ 69). É menos que um ano de Alura ou Rocketseat, que vendem catálogo inteiro, e acima do "curso de R$ 97" típico de infoproduto. Valide antes de fixar o preço (§6).
3. **Freemium no topo do funil**: o Módulo 0 inteiro fica aberto, com tutor de IA limitado por número de perguntas. É a prova do método interativo. A referência é o Duolingo, que converte cerca de 9% dos usuários ativos mensais em pagantes (§3), mas o número é de app de consumo e não deve ser tomado como meta.
4. **O diferencial é aprender fazendo, com tutor que guia em vez de dar a resposta.** A evidência é forte e revisada por pares: fazer rende mais de 6 vezes o ganho de assistir ou ler; a aprendizagem ativa reduz reprovação de 33,8% para 21,8%; um tutor de IA bem estruturado mais que dobrou o ganho mediano em um ensaio clínico randomizado de Harvard (§1.3). Dá para vender isso, mas sem prometer resultado.
5. **Conclusão é a métrica-mãe.** Em MOOC, só 3% a 6% dos inscritos concluem. Entre os que pagam, a taxa sobe para 44% a 56% (§3). Meça desde o primeiro dia a conclusão por lição, por módulo e por nível, além dos aprendizes ativos por semana.
6. **A aquisição deve ser orgânica e de comunidade**: conteúdo de system design no YouTube e no LinkedIn, aulas abertas e indicação. **Afiliados só depois** de a taxa de reembolso estar medida e baixa. Na plataforma do curso é o produtor quem define a comissão, em geral de 20% a 80% (§3), o que comprime a margem.
7. **Venda B2B (licença por equipe) a partir da fase 2.** É o canal com melhor LTV e menor churn para conteúdo técnico. Os concorrentes (Coursera for Teams, Alura e Educative Enterprise) já operam esse modelo.
8. **Cumpra a parte jurídica antes de vender** (§4): página com CNPJ, endereço e canal de atendimento; resumo do contrato antes da compra; arrependimento em 7 dias pelo mesmo meio da compra, com estorno imediato (CDC art. 49 + Decreto 7.962/2013); certificado de "curso livre" **sem** a expressão "reconhecido pelo MEC"; aviso de privacidade conforme a LGPD; **venda só para maiores de 18 anos na fase 1**, para não entrar no regime do ECA Digital (Lei 15.211/2025, em vigor desde março de 2026).
9. **Defina o enquadramento tributário com contador antes da primeira nota.** Escola livre fica no Anexo III do Simples (LC 123, art. 18 §5º-B, I). Software segue outra regra, com Fator R. NFS-e no padrão nacional. A reforma tributária (IBS/CBS) está em transição (§4.5).
10. **Cada aula gerada por IA precisa de dono, de data de revisão e de gatilho de atualização.** Conteúdo desatualizado mata cursos técnicos. A IA barateia a produção, mas cria um custo variável por aluno (as consultas ao tutor), que precisa de teto e de acompanhamento por aprendiz ativo (§5).

---

## 1 · Mercado

### 1.1 Tamanho e crescimento

| Indicador | Valor | Nível | Observação |
|---|---|---|---|
| E-learning no Brasil (IMARC) | US$ 8,0 bi (2025) → US$ 15,2 bi (2034), crescimento anual composto de 7,41% | B | ⚠️ Inclui K-12, ensino superior, corporativo e governo. A página tem erro de template. Outras consultorias publicam bases bem menores. **Não use como TAM** |
| Creator economy BR (IMARC, citado pela plataforma do curso) | US$ 5,47 bi (2025) → US$ 33,58 bi (2034) | C | Dado de segunda mão via blog da plataforma do curso |
| Produtos digitais movimentados no BR (Reglab, via plataforma do curso) | R$ 20 bi em 2024, alta de 43% sobre 2023 | C | ⚠️ Metodologia não exposta |
| Ocupações geradas por produtos digitais (FGV + plataforma do curso, 2ª ed.) | 389 mil ou mais (2024) | B | Estudo encomendado pela plataforma do curso |
| Receita média mensal do criador que vive de produto digital (FGV + plataforma do curso, 1ª ed.) | R$ 11.959 por mês (dados de 2023) | B | É receita, não lucro |
| Produtores ativos na plataforma do curso | cerca de 250 mil (2025) | C | Dado da empresa, via blog |

**Leitura:** o mercado de infoprodutos no Brasil é grande, e o país já tem o hábito de comprar curso online, Pix e parcelado. Para uma escola técnica e nichada, o que importa é a demanda por habilidade técnica (§1.2), não o tamanho total do mercado.

### 1.2 Demanda por qualificação técnica (Brasscom, 2026, nível B)
- O macrossetor de TIC tem **cerca de 2,108 milhões de profissionais**. Entre 2023 e 2025 entraram **111,1 mil profissionais** a mais, mas **55,6% desse crescimento veio por MEI ou informalidade**, não por CLT.
- Oferta: **200,7 mil formados em cursos superiores de TIC (2022–2024)**, sendo 111,0 mil só em 2024.
- A conclusão da própria Brasscom: "não falta gente, nem vaga". O gargalo está na transição para o emprego e na **aderência e velocidade de atualização das habilidades** (citando o Fórum Econômico Mundial). Empresas priorizam "experiência prévia, perfis mais aderentes".
- ⚠️ O "déficit de 797 mil profissionais até 2025", muito citado, é uma projeção da Brasscom de 2021. Os relatórios de 2025–2026 já não o reafirmam. **Não use esse número no marketing.**
- **Implicação:** system design é justamente a habilidade "de senioridade" que separa júnior de pleno ou sênior e aparece em entrevistas técnicas. A Alura vende "system design" como item do pacote de empregabilidade dos planos Pro e Ultra Lab (nível A). O posicionamento "do zero ao arquiteto", com foco em carreira, combina com o gargalo que a Brasscom descreve.

### 1.3 Concorrentes: posicionamento e preço

| Plataforma | Modelo | Preço observado (2026-12) | Nível | Nota |
|---|---|---|---|---|
| **Alura** | Assinatura de catálogo (Plus, Pro, Ultra Lab; 12 ou 24 meses) | ⚠️ preço não carregou na página oficial. 12x sem juros, NuPay em 24x, Pix com 5% de desconto | A (condições) | 2.352 cursos e 37 carreiras; IA "Luri"; cancelamento grátis em 7 dias |
| **Rocketseat ONE** | Acesso anual | **R$ 659,10 à vista no Pix ou boleto, ou 6x R$ 128,16** (promoção Cyber Monday, "70% OFF") | A | Tutor de IA, mais de 100 projetos, comunidade; **garantia de 15 dias** |
| **DIO** | Gratuito (bootcamps com prazo) + PRO/Global vitalício | PRO vitalício **12x R$ 99,90**; Global **12x R$ 249,90** (promoção) | A | O gratuito com bootcamp patrocinado é o motor de aquisição |
| **Coursera Plus** | Assinatura | **R$ 191 por mês** (página em BRL); plano anual com "40% de desconto" | A | 7 dias de teste grátis no mensal; reembolso em até 14 dias no anual |
| **Udemy** | Marketplace por curso + Personal Plan | ⚠️ preço em BRL não verificado (página bloqueada) | — | Promoção permanente que puxa o preço percebido para baixo |
| **Codecademy** | Freemium + assinatura | Plus **US$ 14,99 por mês** (US$ 11,99 no anual); Pro **US$ 19,99** (US$ 15,99 no anual) | A | Interativo no navegador |
| **Educative** | Assinatura "Unlimited" | ⚠️ preço não exibido na página | A (recursos) | Texto interativo + IA: entrevista simulada, feedback de código, tutor |
| **Scrimba** | Freemium + Pro | ⚠️ preço não exibido; tem **preço regional (PPP) automático** | A | "Screencast interativo", em que o aluno edita o código do vídeo |
| **Brilliant** | Freemium + Premium | ⚠️ preço não exibido; varia por região | A | Tutor "Koji": 94% tentaram de novo após a dica, 66% acertaram sem ver a resposta (sinal de comportamento, não prova) |
| **plataforma do curso / Kiwify / Eduzz** | Checkout + área de membros + afiliados | taxas em §3.4 | A/C | São infraestrutura de venda, não escola |

**O que diferencia as plataformas interativas** (Brilliant, Scrimba, Educative, Codecademy): o aluno **faz algo a cada poucos minutos** (manipula, responde, edita código), com feedback imediato. As mais recentes acrescentam um tutor de IA que dá pista em vez de entregar a resposta. Nenhuma delas publica dado auditado de conversão ou retenção. A evidência vem da pesquisa acadêmica:

| Evidência | Resultado | Nível |
|---|---|---|
| Koedinger et al., L@S 2015 ("Doer effect") | O ganho de aprendizagem por fazer mais (+1 DP) é **mais de 6 vezes** o de assistir ou ler mais. É correlacional, com métodos de inferência causal, em um único MOOC | A |
| Freeman et al., PNAS 2014 (meta-análise de 225 estudos) | Aprendizagem ativa: **+0,47 DP** nas provas; reprovação de **21,8% contra 33,8%** com aula expositiva | A |
| Kestin et al., Scientific Reports 2025 (ensaio randomizado cruzado, física em Harvard, cerca de 194 alunos) | Tutor de IA **estruturado** (instruções pedagógicas e andaimes, não o ChatGPT genérico) teve ganho mediano **mais que o dobro** do da aula ativa presencial, em menos tempo | A (⚠️ só aberta a cobertura de Harvard e a busca; o texto da Nature bloqueou) |

**Implicação de produto:** a interatividade e o tutor só funcionam se o tutor **guiar sem dar a resposta**. O design do tutor é parte do produto e precisa de avaliação própria, não de um "chat genérico".

---

## 2 · Modelos de receita

| Modelo | A favor | Contra | Encaixe na escola |
|---|---|---|---|
| **Pagamento único por curso** (acesso por tempo limitado ou vitalício) | Simples; o caixa entra na hora; é o padrão do infoproduto no Brasil; parcelado em 12x | Receita não recorrente; precisa lançar curso novo para crescer | **Fase 1** (1 curso) |
| **Assinatura "todos os cursos"** | Receita recorrente; aumenta o LTV com o catálogo | Exige catálogo; churn de educação é o maior do benchmark (§3.2); pressão por novidade todo mês | **Fase 3** (≥ 3 a 5 cursos) |
| **Freemium + pago** | Funil barato; prova o método | Custo do tutor de IA no gratuito; conversão baixa (cerca de 9% no Duolingo, que é app de consumo) | Desde a fase 1: Módulo 0 aberto |
| **Turmas (coortes)** | Conclusão maior (53,4% contra 41,9% na Ruzuku); permite preço mais alto | Exige operação ao vivo e agenda | Teste na fase 2 como edição premium do curso 1 |
| **B2B / licença por equipe** | Ticket alto, renovação anual, pouco reembolso | Ciclo de venda longo; exige painel do gestor e relatórios | Fase 2 em diante |
| **Certificado como venda adicional** | Margem alta | Certificado de curso livre tem valor limitado (§4.2); cobrar à parte gera atrito | Certificado incluso; uma "prova final com projeto avaliado" pode virar venda adicional |
| **Pacotes** | Aumenta o ticket médio | Só com 2 ou mais cursos | Fase 2 (System Design + curso 2 não combinam como pacote: o público é diferente) |

**Parcelamento e Pix**:
- **Pix**: 154 milhões de pessoas físicas usuárias (89% dos adultos), cerca de 80 bilhões de transações em 2025 (+25,7%); compras de pessoa para empresa foram **45% das transações em outubro de 2026** (BCB via Agência Gov, nível A). Pix à vista com desconto (a Alura dá 5%) é o padrão.
- **Parcelado sem juros**: ⚠️ cerca de 50% a mais de 60% das compras no cartão, com média de 7,5 parcelas no e-commerce (Febraban e GMattos, 2023, via imprensa, nível B/C, dado antigo). Ofereça **12x**. Defina quem paga os juros: a plataforma do curso deixa repassar ao comprador; no gateway próprio, o custo de antecipação é da NoctusAI.

**Qual modelo serve para quem começa com 1 curso e cresce para N?** Pagamento único com acesso de 12 meses no começo. Com 3 ou mais cursos, acrescentar a assinatura "todos os cursos" sem tirar a compra avulsa: quem comprou avulso recebe crédito para migrar. O B2B corre em paralelo desde a fase 2. É o caminho que Rocketseat e DIO seguem hoje: acesso anual ou vitalício, mais conteúdo gratuito como funil.

---

## 3 · Benchmarks de unit economics

### 3.1 Conclusão
| Segmento | Conclusão | Fonte (nível) |
|---|---|---|
| MOOC: todos os participantes (edX HarvardX/MITx, 2013–2018) | **3,1% a 5,9%** | Reich e Ruipérez-Valiente, Science 2019, Tabela S3 (A) |
| MOOC: quem declarou intenção de concluir | **11,5% a 17,7%** | idem (A) |
| MOOC: quem **pagou** a trilha verificada | **44,2% a 56,4%** | idem (A) |
| Plataforma de cursos (27 mil cursos, 1,3 milhão de matrículas): turma com calendário, gotejamento sob demanda e acesso aberto | **53,4%**, **42,9%** e **41,9%** | Ruzuku 2026, observacional, sem controles (C) |
| Turma contra ritmo próprio, "85% ou mais contra menos de 10%" | ⚠️ circula em blogs, **sem fonte primária**. Não usar | C |

Pagar é o maior previsor isolado de conclusão. 52% dos inscritos em MOOC nunca abrem o material (mesmo estudo da Science). Por isso a **ativação** (primeira lição concluída) é a primeira métrica.

### 3.2 Churn de assinatura de educação
- Recurly (dados de julho de 2026, nível B): educação tem **churn total de 4,99%** (3,30% voluntário e 1,69% involuntário), **o maior entre as verticais** (SaaS: 3,22%). ⚠️ A página chama o número de "mediana anual". Pelo tamanho, quase certamente é **mensal**; confirme antes de usar. A sazonalidade de fim de ano letivo pesa.
- Implicação: cerca de 5% ao mês dá uma vida média de cerca de 20 meses. O churn involuntário (cartão recusado) é um terço do total. Por isso, na assinatura, vale ter **recuperação de cobrança** e **Pix Automático**.

### 3.3 Reembolso
- CDC art. 49: **7 dias** de arrependimento na compra fora do estabelecimento, com **devolução imediata e corrigida** (nível A). Concorrentes oferecem mais: Rocketseat dá 15 dias; a plataforma do curso deixa o produtor escolher 7, 15, 21 ou 30 dias (nível A, help center, conteúdo parcial).
- ⚠️ **Não achei benchmark público confiável de taxa de reembolso** para curso online no Brasil. Meça a sua própria por canal (afiliado costuma reembolsar mais, mas é hipótese, não dado).
- Mitigação legítima: a primeira semana precisa entregar valor percebido (ativação, primeiro projeto). Não dá para limitar o direito de arrependimento.

### 3.4 Custo da venda (plataforma)
| Plataforma | Taxa por venda | Liberação | Nível |
|---|---|---|---|
| plataforma do curso | **9,9% + R$ 2,49** (⚠️ a própria página também mostra R$ 1; o novo valor vale desde 21/09/2026, segundo um blog). Faixa de 6 dígitos: até 8,9%. Antecipação: 3,59% em 2 dias, 2,19% em 14 dias; padrão de 30 dias sem custo | 30 dias | A/C |
| Kiwify | 8,99% + R$ 2,49 | Cartão em 15 dias; Pix em 2 dias | C |
| Eduzz (Básico) | 4,9% + R$ 2,49 (parcelamento 3,49%) | 30 dias | C |

Num ingresso de R$ 497 na plataforma do curso, a taxa fica em cerca de R$ 51,70 (10,4%). ⚠️ **As taxas de gateway próprio** (Pagar.me, Mercado Pago, Stripe, Asaas) **não foram pesquisadas**: cotar antes de decidir. Como a NoctusAI tem plataforma própria de aulas interativas, a escolha é entre **checkout próprio** (mais margem, mais trabalho de antifraude e emissão de nota) e **plataforma do curso/Kiwify só como checkout e afiliados**. ⚠️ Confirmar se aceitam entrega em área de membros externa.

### 3.5 CAC e canais
- **Afiliados** (cultura plataforma do curso): o produtor define a comissão, em geral de 20% a 80%, e escolhe a regra de atribuição, por exemplo último clique (help center da plataforma do curso, nível A, e guia, nível C). É um canal de custo variável, mas atrai público de "lançamento" e pode puxar o reembolso para cima.
- **Orgânico técnico** (YouTube, LinkedIn, comunidades, GitHub): é o canal que Rocketseat, DIO e Alura (programas de influenciadores) usam. ⚠️ Não há dado público de CAC por canal no Brasil. Meça o seu: CAC = (anúncios + comissões + conteúdo) / novos pagantes, por canal.
- **LTV** (fase 1, pagamento único) = ticket líquido × (1 − reembolso) + vendas adicionais. Na assinatura: margem mensal / churn mensal. **Meta interna: LTV/CAC ≥ 3**, regra de mercado de SaaS, não de educação: trate como heurística.

---

## 4 · Jurídico e regulatório (Brasil)

### 4.1 Curso livre não precisa de autorização do MEC
- Nota do MEC (Ascom, com a Seres, setembro de 2026, reproduzida pela imprensa, nível B): cursos livres "pertencem à categoria de educação não formal", "não estão submetidos a qualquer tipo de atividade regulatória" e "não podem conceder qualquer tipo de diploma, mas sim certificados". Anunciá-los como "autorizado" ou "reconhecido pelo MEC" é **propaganda enganosa** pelo CDC.
- Base normativa citada: LDB (Lei 9.394/1996) e **Decreto 5.154/2004**, art. 1º, I e art. 3º ("formação inicial e continuada de trabalhadores"), em vigor (Planalto, nível A).

### 4.2 Certificado
- **Pode**: "certificado de conclusão de curso livre", com carga horária, conteúdo, data e código de verificação público.
- **Não pode**: falar em MEC, diploma, "pós", "técnico" ou habilitação para profissão regulamentada. Para o curso 2 (imobiliário), **o certificado não substitui o registro CRECI**: deixe isso explícito.
- Credibilidade vem de **avaliação real** (projeto corrigido, prova supervisionada), não do papel.

### 4.3 CDC + Decreto 7.962/2013 (comércio eletrônico, nível A)
- **Art. 2º**: identificar CNPJ, endereço físico e eletrônico, características essenciais, preço com todos os encargos, forma de pagamento, prazo e restrições da oferta.
- **Art. 4º**: resumo do contrato **antes** da compra, destacando cláusulas que limitam direitos; confirmação imediata; contrato disponível depois da compra; atendimento eletrônico com **resposta em até 5 dias**; pagamento seguro.
- **Art. 5º**: informar com destaque como desistir; desistência **pelo mesmo meio da compra**; aviso imediato à operadora para **estorno**; confirmação imediata do pedido.
- **CDC art. 49**: 7 dias, devolução imediata e corrigida.

### 4.4 LGPD e menores
- LGPD art. 9º (transparência) e art. 18 (direitos do titular: acesso, correção, portabilidade, eliminação). Art. 33: transferência internacional, que vale para provedores de LLM e hospedagem no exterior (nível A).
- **Menores**: LGPD art. 14 (melhor interesse; para criança, consentimento específico de um dos pais). O **Enunciado CD/ANPD nº 1/2023** admite as bases dos arts. 7º e 11 "desde que observado e prevalecente o seu melhor interesse" (nível B, texto citado). O **ECA Digital (Lei 15.211/2025)** vale desde março de 2026 para serviços digitais com acesso provável por menores: verificação de idade "confiável", supervisão parental, limites de dados, proibição de perfilamento publicitário, multa de até R$ 50 milhões, fiscalização pela ANPD (Agência Câmara, nível B).
- **Recomendação**: na fase 1, **termos com 18 anos ou mais** e checkout com CPF de adulto. Adolescentes (vestibulandos, técnicos) só depois de projeto específico com o `legal-advisor`.
- **Dados do tutor de IA**: as perguntas do aluno são dado pessoal. Defina a finalidade, a retenção e se haverá treino ou avaliação com esses dados; registre no aviso de privacidade. **Decidir com profissional**: base legal, encarregado (DPO) e contrato com o provedor de LLM.

### 4.5 Tributos e nota fiscal (só sinalizar; **decidir com contador**)
- **Simples Nacional**: "escolas livres" ficam no **Anexo III** (LC 123/2006, art. 18 §5º-B, I). Desenvolvimento e licenciamento de software (§5º-D, IV e V) podem cair no Anexo V se a folha for menor que 28% da receita (Fator R, §§5º-J/5º-M) (Planalto, nível A; ⚠️ leitura parcial do texto consolidado). O **CNAE** (curso contra SaaS) muda o anexo: decida antes da primeira venda.
- **NFS-e no padrão nacional**: obrigatória para municípios desde janeiro de 2026 (LC 214/2025). ⚠️ Para optantes do Simples, a data citada é setembro de 2026 (Resolução CGSN 189/2026), mas não foi verificada na fonte.
- **Reforma tributária (IBS/CBS)** em transição desde 2026. ⚠️ Não verifiquei se curso livre tem redução de alíquota. Use a skill `noc-tax-params` ou o `accountant`.
- **Venda no exterior** (fase 3): exportação de serviço e moeda estrangeira. Tratar à parte.

### 4.6 Direito autoral
- **Ideias, métodos e sistemas não são protegidos** (Lei 9.610/1998, art. 8º, I). Ensinar o conceito de "consistent hashing" a partir de um livro é livre.
- **Citação** permitida "na medida justificada para o fim a atingir", com autor e fonte (art. 46, III). Diagramas e figuras dos livros **não podem ser copiados**: redesenhe a partir da ideia.
- O curso 2 é de um parceiro: **contrato de coprodução** com cessão ou licença do conteúdo, divisão de receita, exclusividade, uso de imagem e voz, e o que acontece se a parceria acabar. **Decidir com profissional.**

---

## 5 · Riscos e fossos

| O que mata edtech | Como aparece aqui | Contramedida |
|---|---|---|
| Conclusão baixa | 3% a 6% em MOOC | Interação a cada poucos minutos; trilha com metas e agenda (o planejamento de estudo já está previsto); lembretes; conclusão por lição como métrica principal |
| Conteúdo desatualizado | System design muda (nuvem, IA, preços) | Data de revisão por aula; gatilho de atualização; regenerar narração e animação a custo baixo |
| CAC alto | Mercado barulhento, promoções permanentes de Udemy e Alura | Conteúdo aberto de alta qualidade; indicação; B2B |
| Guerra de preço com catálogo | Alura e Rocketseat dão o catálogo inteiro pelo preço de um curso | Não competir por volume: competir por **profundidade e método** num tema de carreira |
| Tutor de IA errando | Resposta errada com confiança destrói a credibilidade | Tutor ancorado no conteúdo da aula, que dá pista sem dar a resposta; avaliações de regressão; caminho para "não sei" |
| Custo variável de IA | Cada pergunta custa | Teto por aluno; modelo menor por padrão; cache; medir custo por aprendiz ativo |
| Dependência de plataforma | plataforma do curso ou Kiwify decidem taxa e regras | Plataforma própria e lista de alunos própria (com consentimento) |

**Fossos possíveis**: (1) o **método interativo + tutor** com evidência própria (testes antes e depois em cada módulo); (2) **avaliação crível**, com projeto corrigido e entrevista simulada, que dá valor ao certificado; (3) **comunidade** de alunos e ex-alunos; (4) **B2B**, com relatórios para o gestor; (5) **velocidade de produção e tradução**: a pipeline de IA permite atualizar e traduzir a custo baixo, coisa que escolas de vídeo gravado não conseguem.

**O que a produção com IA muda no custo**: o custo fixo por aula cai (sem estúdio nem regravação; narração e animação regeneráveis). O gargalo passa a ser **autoria e revisão especializada**. A tradução para outros idiomas fica barata, mas a revisão por nativo continua necessária. Aparece um **custo marginal por aluno** (inferência do tutor) que o infoproduto tradicional não tem. ⚠️ Não levantei preços de LLM ou TTS: estime com o uso real do piloto.

---

## 6 · Plano em fases, métricas e hipótese de preço

### Fase 1: piloto com o curso 1 (0 a 6 meses)
- Módulo 0 aberto; Nível 1 vendido como **acesso de 12 meses** (níveis 2 e 3 incluídos à medida que forem lançados: preço de "fundador").
- 50 a 200 alunos em **turma fundadora** com data de início comum (o custo é baixo e a conclusão tende a subir).
- Venda direta (checkout próprio ou plataforma do curso); **sem afiliados** até o reembolso medido ficar abaixo de cerca de 5% (meta interna, não benchmark).
- Teste antes e depois por módulo, para gerar a evidência do método.

### Fase 2: 2 a 3 cursos (6 a 18 meses)
- Curso 2 (imobiliário, parceiro) em coprodução: público diferente, então funil e marca próprios dentro da escola.
- **Licença B2B** do curso 1 para times de engenharia (por assento, anual).
- Afiliados seletivos (criadores técnicos) com comissão de 20% a 40%.

### Fase 3: escala (18 meses em diante)
- Com 3 a 5 cursos, **assinatura "todos os cursos"**, mantendo a compra avulsa.
- Tradução (espanhol e inglês) com preço regional, como o PPP do Scrimba.

### Métricas desde o primeiro dia (todas como eventos, conforme a arquitetura de mensuração)
| Métrica | Definição | Por quê |
|---|---|---|
| Ativação | % de compradores que concluem a 1ª lição em 48 h | 52% dos inscritos em MOOC nunca entram |
| Conclusão por lição, módulo e nível | % concluído / iniciado, além do funil de abandono por lição | Métrica-mãe; mostra qual aula perde gente |
| Aprendizes ativos por semana (WAL) | Alunos com 1 ou mais lição ou checagem na semana | Retenção real |
| Acerto nas checagens | % de acerto na 1ª tentativa e após pista do tutor | Qualidade do ensino (é o sinal que o Brilliant publica) |
| Uso do tutor | Perguntas por aluno ativo, % resolvidas sem dar a resposta, custo por aluno ativo | Valor e custo de IA |
| Ganho de aprendizagem | Teste depois − teste antes por módulo | Prova do método para marketing e B2B |
| NPS por nível | Ao fim de cada nível | Indicação |
| Reembolso | % em 7 dias, por canal | Saúde da oferta e do canal |
| CAC por canal e LTV | §3.5 | Economia |

### Hipótese de preço (testar com landing page + lista de espera + pré-venda)
| Oferta | H1 | H2 | Âncora de comparação |
|---|---|---|---|
| Curso 1, acesso de 12 meses | **R$ 497 no Pix / 12x R$ 49,70** | **R$ 697 / 12x R$ 69,70** | Rocketseat anual R$ 659 (promoção); DIO vitalício 12x R$ 99,90 |
| Turma fundadora (com encontros ao vivo) | +R$ 200 a R$ 300 sobre H1 | — | Prêmio de coorte |
| B2B por assento por ano | R$ 600 a R$ 900, com desconto por volume | — | Teams da Coursera e da Alura (preço sob consulta) |
| Assinatura "todos os cursos" (fase 3) | R$ 59 a R$ 79 por mês, ou anual com cerca de 35% de desconto | — | Coursera Plus R$ 191 por mês; Codecademy US$ 12 a US$ 16 por mês no anual |

Critério de decisão: escolher o preço com **maior receita por visitante** que mantenha **reembolso ≤ 5%** e **ativação ≥ 60%** (metas internas a calibrar no piloto).

---

## Fontes (acesso em 2026-12-04)

| # | Fonte | Nível |
|---|---|---|
| 1 | Reich, J. e Ruipérez-Valiente, J. "The MOOC Pivot", *Science* 363(6423), 2019, pós-print com Tabela S3: https://webs.um.es/jruiperez/papers/journals/2019_Science_MOOCPivot_postprint.pdf | A |
| 2 | Freeman, S. et al. "Active learning increases student performance…", *PNAS* 2014: https://pmc.ncbi.nlm.nih.gov/articles/PMC4060654/ | A |
| 3 | Koedinger, K. et al. "Learning is Not a Spectator Sport", L@S 2015: https://www.doi.org/10.1145/2724660.2724681 (resumo via busca; a página da CMU recusou conexão) | A ⚠️ |
| 4 | Kestin, G. et al. "AI tutoring outperforms in-class active learning", *Sci. Rep.* 15:17458 (2025); cobertura: https://news.harvard.edu/gazette/story/2024/09/professor-tailored-ai-tutor-to-physics-course-engagement-doubled/ (o texto da Nature bloqueou) | A/B ⚠️ |
| 5 | Duolingo, Form 10-K FY2025 (SEC): https://www.sec.gov/Archives/edgar/data/1562088/000162828026012494/duol-20251231.htm | A |
| 6 | Planalto, CDC (Lei 8.078/1990), art. 49: https://www.planalto.gov.br/ccivil_03/leis/l8078compilado.htm | A |
| 7 | Planalto, Decreto 7.962/2013: https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2013/decreto/d7962.htm | A |
| 8 | Planalto, LGPD (Lei 13.709/2018): https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm | A |
| 9 | Planalto, LC 123/2006 (Simples), art. 18: https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm | A ⚠️ leitura parcial |
| 10 | Planalto, Decreto 5.154/2004: https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/decreto/d5154.htm | A |
| 11 | Planalto, Lei 9.610/1998 (direito autoral): https://www.planalto.gov.br/ccivil_03/leis/l9610.htm | A |
| 12 | Agência Gov / BCB, "Pix celebra 6 anos" (16/11/2026): https://agenciagov.ebc.com.br/noticias/202611/pix-celebra-6-anos-como-motor-de-inclusao-e-eficiencia-financeira-em-todo-o-brasil | A |
| 13 | Nota do MEC sobre cursos livres, reproduzida por Notícia Marajó (04/09/2026): https://noticiamarajo.com.br/educacao/regulacao-e-supervisao-do-mec-nao-se-aplicam-a-cursos-livres/ | B |
| 14 | Agência Câmara, ECA Digital (Lei 15.211/2025): https://www.camara.leg.br/noticias/1201525-NOVA-LEI-PROTEGE-CRIANCAS-CONTRA-ADULTIZACAO-NA-INTERNET | B |
| 15 | Lefosse, texto do Enunciado CD/ANPD nº 1/2023: https://lefosse.com/noticias/alerta/anpd-publica-enunciado-sobre-o-tratamento-de-dados-pessoais-de-criancas-e-adolescentes/ | B |
| 16 | Contábeis, NFS-e Nacional obrigatória para municípios em 2026: https://www.contabeis.com.br/noticias/71679/nfs-e-nacional-sera-obrigatoria-para-municipios-a-partir-de-2026/ | B |
| 17 | Brasscom, "Perspectivas do Mercado de Trabalho" (apresentação v9, 2026): https://brasscom.org.br/wp-content/uploads/2026/07/Relatorio-Pespectivas-do-Mercado-de-Trabalho-Apresentacao-v9.pdf | B |
| 18 | IMARC, Brazil E-Learning Market: https://www.imarcgroup.com/brazil-e-learning-market | B ⚠️ |
| 19 | Recurly, Churn rate benchmarks: https://recurly.com/research/churn-rate-benchmarks | B ⚠️ período |
| 20 | Monitor Mercantil, parcelamento sem juros (2023; GMattos/Febraban): https://monitormercantil.com.br/cartao-parcelamento-sem-juros-chega-em-media-a-75-vezes/ | B/C ⚠️ antigo |
| 21 | plataforma do curso, blog "Creator economy no Brasil" (cita FGV, IMARC e Reglab): https://www.plataforma do curso.com/pt-br/blog/creator-economy-no-brasil | C |
| 22 | plataforma do curso, página de taxas: https://plataforma do curso.com/pt-br/taxa-plataforma do curso | A (empresa) ⚠️ inconsistente |
| 23 | Vini Ensina, taxas de plataforma do curso, Kiwify e Eduzz em 2026: https://viniensina.com.br/taxas-plataformas-infoproduto/ | C |
| 24 | Ruzuku, estudo de conclusão por turma contra ritmo próprio (2026): https://www.ruzuku.com/learn/articles/cohort-vs-self-paced-completion-study | C |
| 25 | Alura, planos: https://www.alura.com.br/planos-cursos-online | A (empresa) |
| 26 | Rocketseat, assinatura: https://www.rocketseat.com.br/assinatura | A (empresa) |
| 27 | DIO, planos: https://www.dio.me/planos | A (empresa) |
| 28 | Coursera Plus (preço em BRL): https://coursera.org/courseraplus | A (empresa) |
| 29 | Codecademy, preços: https://www.codecademy.com/pricing | A (empresa) |
| 30 | Educative Unlimited: https://www.educative.io/unlimited | A (empresa) |
| 31 | Scrimba, preço regional (PPP): https://scrimba.helpscoutdocs.com/article/110-ppp-regional-pricing | A (empresa) |
| 32 | Brilliant, "Is Brilliant worth it" (dados do tutor Koji): https://brilliant.org/resources/choosing-brilliant/is-brilliant-worth-it/ | A (empresa) |

**Lacunas conhecidas** (pesquisar antes de decidir): taxas de gateway próprio; benchmark de reembolso de cursos no Brasil; CAC por canal; preços em BRL de Alura, Udemy, Brilliant e Scrimba; custo de LLM e TTS por aluno ativo; alíquota de IBS/CBS para curso livre; data de obrigatoriedade da NFS-e nacional para o Simples.
