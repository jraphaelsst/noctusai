# Banco de perguntas — Aula 14.1 — O mapa dos serviços de nuvem

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula. Preços são de exemplo: o aluno é avaliado pela conta e pelo raciocínio, nunca por lembrar um preço.

## Mapa do assunto

**1. Conceitos**
- conceito primeiro, nome do produto depois → §1, §3
- escala de computação: máquina virtual → contêiner gerenciado → função → §2
- serviços gerenciados (banco, cache, fila, armazenamento) → §2
- responsabilidade compartilhada → §2
- tabela de equivalência AWS × Google Cloud × Azure → §3, A5
- modelos de cobrança: por hora, por chamada e milissegundo, por GB guardado, por GB que sai → §4
- custos que surpreendem: saída, entre zonas, NAT, logs, backup, horas do time → §4, §8
- dependência do fornecedor e padrões abertos → §5
- alerta de orçamento → §6, A2
- desconto por compromisso → A3

**2. Números e contas**
- 730 horas por mês; custo = preço/h × 730 × cópias → §4, A1
- saída = GB × preço/GB → A1
- NAT = fixo por hora + por GB → A1
- entre zonas: cobrado nas duas pontas → A1
- três linhas: custo/mês, o que evita, o que destrava → §4

**3. Como fazer**
- traduzir cada peça em categoria e depois em serviço → §2, §3
- estimar na calculadora oficial do provedor → A2
- criar alerta de orçamento (Budgets / Orçamentos e alertas / Cost Management) → A2
- conferir nome e preço na documentação oficial → §8, A5

**4. Julgamento**
- nuvem barata para começar e para variar; carga grande e constante: faça a conta → §4, A4
- quanto mais gerenciado, menos opera e menos controla → §2
- padrões abertos onde resolvem; porta (10.5) só onde a troca é provável → §5
- compromisso só para a base constante; pico sob demanda → A3
- provisionar de verdade num projeto de brinquedo → §6

**5. Crenças erradas (e o que as refuta)**
- "nuvem é sempre mais barata" → refuta: 37signals, carga grande e constante (§4, A4)
- "o provedor cuida da segurança de tudo no serviço gerenciado" → refuta: acessos, configuração e dados são seus (§2)
- "o custo é o das máquinas" → refuta: saída, NAT, entre zonas, logs (§4)
- "alerta de orçamento corta o gasto" → refuta: avisa, não desliga (A2)
- "preço da IA está certo" → refuta: preços e nomes mudam; Cloud Functions → Cloud Run functions (§8, A5)
- "armazenamento escala de graça" → refuta: escala, e a conta escala junto (§6)

**6. Casos reais**
- o clone traduzido para a AWS → §3
- Google renomeia Cloud Functions para Cloud Run functions (2024); Microsoft anuncia a aposentadoria do Azure Cache for Redis → §3, A5
- 37signals sai da nuvem (2022–2023) → A4

**7. Ligações**
- vem de: 5.5 (estimativas), 6.5–6.8 (balanceador, cache, CDN, fila), 9.x e 10.5 (porta para trocar fornecedor), 13.2 (fila × tópico)
- vai para: 14.2 (pagar o pico), 14.3 (função), 14.4 (segurança da infraestrutura, responsabilidade compartilhada na prática), 14.5 (inventário de custo dos microsserviços)
- confunde-se com: contêiner gerenciado × função; Pub/Sub × fila (A5)

## Objetivos

Ao final, o aluno consegue:
- **O1** traduzir cada peça de um desenho em categoria e em serviço de um provedor, e trocar de provedor pela tabela.
- **O2** explicar o que "gerenciado" troca por controle e o que continua sendo dele (responsabilidade compartilhada).
- **O3** calcular o custo mensal de uma peça e das linhas que surpreendem (saída, NAT, entre zonas).
- **O4** encontrar a calculadora oficial e criar um alerta de orçamento, sabendo o que ele faz e não faz.
- **O5** decidir quando a nuvem compensa, quando vale desconto por compromisso e como reduzir dependência do fornecedor.
- **O6** criticar uma estimativa (sua ou da IA): preço velho, nome aposentado, linha esquecida.

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §1, §3**
Por que o curso ensina "conceito primeiro, nome do produto depois"? O que isso permite fazer?
- *Gabarito:* o desenho é feito com categorias (banco relacional, fila, cache), que existem nos três provedores. Quem entende a categoria troca de provedor lendo uma tabela, e não refaz o desenho quando um produto muda de nome.
- *Erro típico:* "para não precisar decorar os nomes". O ganho é desenhar independente de provedor, não economizar memória.

**P2 · O1 · decidir · → §3**
Um desenho tem: API em contêiner, Postgres, Redis, fila e armazenamento de arquivos. A empresa usa Google Cloud. Traduza.
- *Gabarito:* Cloud Run (contêiner), Cloud SQL (Postgres), Memorystore (Redis), Pub/Sub (fila) e Cloud Storage (arquivos).
- *Erro típico:* traduzir o contêiner como Compute Engine. Isso é máquina virtual: mais operação do que o desenho pedia.

**P3 · O2 · diferenciar · → §2**
Diferencie máquina virtual, contêiner gerenciado e função pelo que você entrega e pelo que você opera.
- *Gabarito:* máquina virtual: recebe um computador e cuida de tudo dentro dele (sistema, atualizações, processo). Contêiner gerenciado: entrega a imagem; o provedor roda, escala e substitui. Função: entrega só o código, que roda quando chega um evento.
- *Erro típico:* "função é só um contêiner menor". O que muda é quem opera e quando o código roda.

**P4 · O2 · refutar · → §2**
"Usamos banco gerenciado, então a segurança do banco é problema do provedor." Responda.
- *Gabarito:* o provedor cuida do hardware, da instalação e das atualizações. Quem tem acesso, a configuração (rede, senha, exposição pública) e o que se guarda continuam sendo seus. Um banco gerenciado aberto para a internet com senha fraca é falha sua.
- *Erro típico:* aceitar porque "o provedor é certificado". Certificação cobre a parte dele do modelo.

**P5 · O3 · calcular · → A1**
Um contêiner custa US$ 0,05 por hora e roda com 3 cópias o mês inteiro. Quanto por mês?
- *Gabarito:* 0,05 × 730 × 3 = US$ 109,50.
- *Erro típico:* usar 720 h ou esquecer as cópias. 730 é a média (8.760 ÷ 12); cada cópia cobra.

**P6 · O3 · calcular · → A1**
Workers numa rede privada baixam 1.500 GB por mês da internet pelo gateway NAT. O NAT custa US$ 0,045/h e US$ 0,045/GB. Qual o custo mensal do NAT?
- *Gabarito:* 0,045 × 730 ≈ US$ 32,85 fixos + 1.500 × 0,045 = US$ 67,50 → ≈ US$ 100,35.
- *Erro típico:* contar só a parte por hora (≈ US$ 33). A parte por GB costuma ser a maior.

**P7 · O3 · interpretar · → §4, A1**
Fatura de um app de vídeos curtos: máquinas US$ 800; banco US$ 300; armazenamento (20 TB guardados) US$ 460; transferência de saída (60 TB) US$ 5.100. O que a fatura diz e o que você investiga primeiro?
- *Gabarito:* a saída é a maior linha, de longe: entregar custa mais que guardar. Investigar CDN (servir de perto, com saída mais barata), compressão e qualidade dos vídeos entregues.
- *Erro típico:* começar trocando as máquinas por menores. Mexe na linha errada.

**P8 · O4 · achar · → A2**
Você vai criar a primeira conta na AWS para o projeto do curso. Onde cria o alerta de orçamento e o que configura?
- *Gabarito:* em Billing and Cost Management → Budgets: um orçamento mensal (por exemplo, R$ 50 convertidos), avisos em 50%, 80% e 100% e o e-mail. Antes de criar qualquer recurso.
- *Erro típico:* procurar o alerta no serviço que vai usar (no banco, na função). Fica no painel de cobrança.

**P9 · O4 · refutar · → A2**
"Coloquei um orçamento de US$ 20; se passar, a AWS desliga tudo." Responda.
- *Gabarito:* o orçamento avisa, não desliga. Por padrão os recursos continuam cobrando. Cortar exige uma ação configurada (as *budget actions* aplicam políticas ou param certos recursos) ou alguém agindo no aviso.
- *Erro típico:* confiar no orçamento como teto. Ele é um alarme.

**P10 · O5 · decidir · → §4, A3**
Um sistema roda 6 servidores 24 horas por dia o ano inteiro, e de 2 a 10 servidores a mais em picos de algumas semanas. Onde vale desconto por compromisso?
- *Gabarito:* nos 6 da base, que rodam o ano todo. Os servidores do pico ficam sob demanda (ou escalam automaticamente, aula 14.2). Comprometer-se com 16 é pagar o ano inteiro pelo pico.
- *Erro típico:* comprometer-se com tudo "porque fica mais barato por hora". Fica mais caro no total.

**P11 · O5 · refutar · → A4**
"Nuvem é sempre mais barata que servidor próprio." Responda com um caso real.
- *Gabarito:* a 37signals (Basecamp/HEY) anunciou em 2022 a saída da nuvem pública: com carga grande, estável e time para operar, projetou economia de milhões em cinco anos (segundo a própria empresa). A conta depende do formato da carga e do time; para carga pequena e variável, a nuvem costuma ganhar.
- *Erro típico:* tirar a conclusão oposta ("nuvem é sempre mais cara"). O caso ensina a fazer a conta, não a regra inversa.

**P12 · O5 · decidir · → §5**
O time quer usar um banco exclusivo de um provedor, sem equivalente aberto, para um dado central. Outro propõe Postgres gerenciado. Que pergunta decide?
- *Gabarito:* o recurso exclusivo resolve algo que o Postgres não resolve, medido? Se não, Postgres gerenciado: padrão aberto, sai com você. Se sim, aceita a dependência sabendo o custo de sair, e isola o acesso atrás de uma porta (10.5) se a troca for provável.
- *Erro típico:* "nunca usar nada exclusivo". A regra é pesar o ganho contra o custo de sair.

**P13 · O6 · interpretar · → §8, A5**
Estimativa da IA: "Lambda: US$ 12; Cloud Functions (GCP) para o job noturno: US$ 4; Azure Cache for Redis: US$ 40; total: US$ 56". Aponte o que conferir antes de aceitar.
- *Gabarito:* nomes: Cloud Functions hoje é Cloud Run functions; Azure Cache for Redis está em aposentadoria em favor do Managed Redis. Preços: conferir cada um na calculadora oficial, na região. E o que ficou de fora: saída, NAT, entre zonas, logs, backup. Também: o desenho mistura três provedores, o que traz tráfego entre nuvens.
- *Erro típico:* conferir só a soma. A soma pode estar certa e as linhas, erradas ou incompletas.

**P14 · O3 · calcular · → §4**
Proposta: uma réplica de leitura do banco a US$ 0,18/h para tirar o relatório do banco principal; o p95 do checkout cai de 900 ms para 250 ms no horário do relatório. Escreva as três linhas.
- *Gabarito:* custo/mês: 0,18 × 730 ≈ US$ 131 (mais o tráfego entre zonas, se ficar em outra zona). Evita: checkout lento enquanto o relatório roda (p95 900 → 250 ms). Destrava: relatórios em horário comercial sem afetar vendas.
- *Erro típico:* entregar só o custo. Sem o que evita e destrava, quem aprova não tem como pesar.

**P15 · O1 · decidir · → §2, §3**
O worker que converte vídeos roda 10 minutos a cada upload e os uploads chegam o dia inteiro. Contêiner gerenciado ou máquina virtual? Por quê?
- *Gabarito:* contêiner gerenciado: você entrega a imagem e o provedor roda e substitui; a máquina virtual só se justifica se o trabalho precisar de algo que o contêiner gerenciado não dá (um hardware específico, por exemplo). Menos operação pelo mesmo resultado.
- *Erro típico:* máquina virtual "para ter controle". Controle que você não usa é operação que você paga.

**P16 · O6 · interpretar · → §8, A1, A3**
A estimativa da IA para o clone: contêineres, banco com réplica, cache e 2 TB de armazenamento, total de US$ 480 por mês, e a sugestão "compre compromisso de três anos para aguentar o pico da Black Friday". O app entrega 4 TB por mês para a internet. O que falta na conta, e o que você recusa?
- *Gabarito:* falta a saída para a internet (4 TB × US$ 0,09 ≈ US$ 360, a preço de exemplo, provavelmente mais do que guardar), além do NAT, do tráfego entre zonas, dos logs e do backup (§4, A1); cada preço é refeito na calculadora oficial (A2). Recusa o compromisso para o pico: compromisso só para a base que roda o ano todo; o pico fica sob demanda (A3). Revisar a estimativa da IA é o passo da §8.
- *Erro típico:* conferir só a soma das linhas que estão lá. O erro típico da estimativa é a linha que não está.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2, P15 · O2: P3, P4 · O3: P5, P6, P7, P14 · O4: P8, P9 · O5: P10, P11, P12 · O6: P13, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** 730 h e as contas em §4 e A1; onde fica a calculadora e o alerta, e que ele não desliga, em A2; desconto por compromisso em A3; 37signals em A4; nomes que mudaram em A5.
- **Exercício:** o passo 4 (conferir na calculadora oficial) passa a apontar para A2.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 3 (P5, P6, P14) · achar 1 (P8) · diferenciar 1 (P3) · decidir 4 (P2, P10, P12, P15) · refutar 3 (P4, P9, P11) · interpretar 3 (P7, P13, P16). **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 15 perguntas. "Para aprofundar" novo: A1 (as contas: hora → mês, saída, NAT, entre zonas), A2 (calculadoras oficiais; alerta de orçamento nos três provedores; o alerta avisa e não desliga), A3 (desconto por compromisso só para a base), A4 (caso 37signals, 2022–2023), A5 (nomes que mudam; Pub/Sub × Cloud Tasks). Glossário: calculadora de preços, desconto por compromisso. Teste com ponteiros. Narração inalterada. Nenhum erro de precisão no conteúdo narrado; a tabela da §3 ganhou, em A5, a nuance de que o Pub/Sub é tópico com assinaturas.
- **Conferido em 2026-12-15 (era [não verificado]):** os preços de exemplo de A1 batem com a lista da AWS us-east-1 de dezembro de 2026; os valores do caso 37signals estão no texto do CTO (números da própria empresa). Fontes na ficha.
- **Lacunas que ficaram:** custo de suporte pago e de licenças não é ensinado nem cobrado.
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1629 palavras, 791 delas na seção nova.
- **2026-12-15 — checagem de fatos:** 8 confirmados (US$ 0,09/GB de saída, US$ 0,01/GB entre zonas, US$ 0,034/h do nó de cache, NAT US$ 0,045/h e /GB, 37signals US$ 3,2 mi em 2022 e ~US$ 7 mi em 5 anos, Cloud Run functions em 2024, aposentadoria do Azure Cache for Redis), 0 corrigidos, 0 sem fonte.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §8 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P16 acrescentada (interpretar a saída da IA, → §8, A1, A3); total 16. Ponteiros `→ §8` existentes continuam válidos. Narração: 1.782 palavras (245 no Com a IA, antes 92).
