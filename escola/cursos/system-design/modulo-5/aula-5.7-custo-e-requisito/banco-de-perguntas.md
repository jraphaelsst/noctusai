# Banco de perguntas — Aula 5.7 — Custo é requisito

Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha da aula 5.7 em `../../GRADE.md` ("comparar custo de nuvem vs servidor próprio e de elasticidade vs capacidade fixa") e com a ficha do módulo. Ponteiros: `→ §n` = seção do `roteiro.md`; `→ An` = parte rotulada da seção narrada "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### 1. Conceitos
- custo como requisito não funcional, com número por mês e por unidade → §2, A1
- as três escolhas: nuvem × servidor próprio, elástico × capacidade fixa, gerenciado × operado → §2
- instância-hora → §3
- elasticidade e o tempo de reação (minutos), aumento agendado, limite de máquinas da conta → §3
- compromisso (reserva) → §3, A2
- custo total (fatura + horas de gente + máquinas compradas) → §3, A3
- aprisionamento ao fornecedor → §4, A3
- o que não encolhe na fatura (dado guardado, tráfego de saída, mínimo do gerenciado, registros e métricas, capacidade esquecida) → §5, §7
- CDN e taxa de acerto → §5, A4

### 2. Números e contas
- fixo: 7 × 730 h = 5.110 instância-hora; elástico: 2 × 730 + 5 × 72 = 1.820 (≈ 36%) → §3
- custo por unidade = custo do mês ÷ unidades → A1
- ponto de equilíbrio: compromisso vence quando u > 1 − d → A2
- custo total gerenciado × operado (fatura + horas × valor da hora) → A3
- pedidos que chegam à origem = total × (1 − taxa de acerto) → A4

### 3. Como fazer
- ler o relatório de custos do provedor agrupado por serviço e por hora; etiquetas; alerta de orçamento → A1
- montar a estimativa de custo linha por linha, com fonte e data de cada preço → §7
- ler a taxa de acerto no painel da CDN → A4
- registrar o requisito de custo na ficha de números → exercício (passo 7), A1–A3

### 4. Julgamento
- carga que varia ou desconhecida → elasticidade; grande e estável → capacidade fixa com desconto → §3, A2
- melhor fatura costuma ser a mistura: compromisso na base, elástico no morro → A2
- pico com hora marcada → aumento agendado, não esperar a elasticidade → §3
- time pequeno → gerenciado → §3, A3
- servidor próprio só com carga grande, estável e conhecida → §3, A3
- economizar demais derruba outro requisito (instância de folga) → §4

### 5. Crenças erradas (com o caso que refuta)
- "nuvem é pague só pelo que usa" → o que não encolhe de madrugada (§5)
- "elasticidade é sempre mais barata" → carga alta e estável, compromisso ou servidor próprio (§3)
- "a elasticidade segura qualquer pico" → reage em minutos; abertura da Black Friday (§3)
- "operar o próprio banco é mais barato" → horas de gente na conta (§3, A3)
- "fatura subiu, então está pior" → custo por unidade caiu (§2, A1)
- "o custo é só a hora de máquina" → saída, armazenamento, registros (§7)

### 6. Casos reais
- plataforma de vídeo servindo pedaços do armazenamento × CDN na frente (E1) → §5
- banco distribuído operado pelo time × gerenciado (E1) → §5
- Dropbox sai da AWS para infraestrutura própria (2015–2016; prospecto de 2018: custo de infraestrutura −US$ 39,5 mi em 2016 e −US$ 35,1 mi em 2017, ≈ US$ 75 mi em dois anos) → A3
- desconto anunciado pela AWS ("até 72%" sobre o sob demanda, compromisso de 1 ou 3 anos; página lida em 2026-12-15) → A2

### 7. Ligações
- vem de: requisito não funcional com número (aula 5.2); instâncias, teto e folga (aula 5.4 §4); volume e banda do guardanapo (aula 5.5); espaço do pré-cálculo (aula 5.6)
- vai para: CDN (aula 6.7); escalar vertical × horizontal (aula 6.4); módulo 14 (nuvem, custo e segurança de arquitetura)
- confunde-se com: preço da unidade × custo total (A3); custo por mês × custo por unidade (§2)

### Lacunas que ficaram
- Nenhum preço real de provedor é ensinado (muda; a aula ensina a pedir com fonte e data). O "até 72%" da AWS vem da página pública de Savings Plans, lida em 2026-12-15 (o número é dela, não ensinado como preço).
- O efeito da CDN sobre o preço por byte depende da tabela do provedor; A4 diz para comparar, sem número.

## Objetivos

Ao final, o aluno consegue:
- **O1** escrever o custo como requisito, com número por mês e por unidade, e interpretar a evolução dos dois;
- **O2** calcular instância-hora com capacidade fixa e com elasticidade;
- **O3** decidir entre elasticidade e compromisso pela forma da carga, com a conta do ponto de equilíbrio;
- **O4** planejar um pico com hora marcada (aumento agendado, limite da conta);
- **O5** comparar o custo total de gerenciado × operado e de nuvem × servidor próprio;
- **O6** encontrar, na fatura, o que pesa e o que não encolhe, incluindo o efeito da CDN;
- **O7** criticar "pague só pelo que usa" e uma estimativa de custo incompleta.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que o requisito de custo precisa de um número **por unidade** (por pedido, por usuário ativo), e não só do número por mês.
- *Gabarito:* o custo por mês cresce quando o negócio cresce, e isso pode ser bom. O custo por unidade mostra se o custo cresce **mais rápido** que a receita; é ele que diz se o desenho continua pagável quando o negócio dobrar.
- *Erro típico:* "o mensal basta, é o que a empresa paga". Ele sozinho não separa crescimento saudável de desperdício.

**P2 · O1 · calcular · → A1**
Em março, a nuvem custou R$ 9.000 e a loja vendeu 60.000 pedidos. Em abril, custou R$ 12.000 com 70.000 pedidos. O custo por pedido melhorou ou piorou?
- *Gabarito:* março: 9.000 ÷ 60.000 = **R$ 0,15**; abril: 12.000 ÷ 70.000 ≈ **R$ 0,17**. Piorou: a fatura subiu 33% e os pedidos só 17%. É hora de abrir o relatório por serviço.
- *Erro típico:* "os pedidos subiram, então tudo bem a fatura subir". Subiram menos que a fatura.

**P3 · O2 · calcular · → §3**
Um site de ingressos precisa de 3 instâncias no dia a dia e de 10 durante um festival de 4 dias (96 horas) no mês. Compare capacidade fixa e elasticidade em instância-hora (mês de 730 h).
- *Gabarito:* fixa: 10 × 730 = **7.300**. Elástica: 3 × 730 + 7 × 96 = 2.190 + 672 = **2.862**, uns **39%** da fixa.
- *Erro típico:* multiplicar 10 instâncias pelas 96 horas e somar às 3 do mês (3 × 730 + 10 × 96 = 3.150): conta as 3 da base duas vezes no festival.

**P4 · O3 · calcular · → A2**
O provedor oferece 30% de desconto num compromisso de 1 ano. Um serviço precisa de uma máquina 18 horas por dia. Compensa o compromisso?
- *Gabarito:* u = 18 ÷ 24 = **75%**; 1 − d = **70%**. Como 75% > 70%, o compromisso sai um pouco mais barato (paga 70% do preço cheio, contra 75% sob demanda). A vantagem é pequena: se o uso cair para menos de 70%, vira prejuízo.
- *Erro típico:* "a máquina não fica ligada o dia todo, então elástico é sempre melhor". A conta depende do desconto.

**P5 · O3 · decidir · → §3, A2**
Um sistema de folha de pagamento roda pesado 2 dias por mês e fica quase parado no resto. Que combinação você escolhe?
- *Gabarito:* uma base pequena (o mínimo que fica ligado o mês todo), com compromisso se ela é necessária 100% do tempo, e a capacidade dos 2 dias sob demanda, elástica. Como os 2 dias têm data marcada, um aumento agendado antes deles.
- *Erro típico:* capacidade fixa do tamanho do pico "para não arriscar": paga o pico 28 dias por mês sem uso.

**P6 · O4 · decidir · → §3**
A venda de ingressos de um show abre às 10h. A elasticidade automática está configurada. O que mais você faz, e por quê?
- *Gabarito:* agenda o aumento de capacidade antes das 10h (por exemplo, 9h40), porque a elasticidade reage em minutos: a máquina nova precisa ligar, aquecer e passar na verificação de saúde. E confere se o limite de máquinas da conta no provedor comporta o pico.
- *Erro típico:* confiar só na elasticidade automática. Ela chega atrasada ao primeiro minuto, que é o pior.

**P7 · O5 · calcular · → A3**
Um banco gerenciado custa R$ 3.500 por mês. Operar o mesmo banco nas suas máquinas custa R$ 1.200 de máquina mais 25 horas de trabalho por mês, a R$ 120 a hora. Qual o custo total de cada um?
- *Gabarito:* operado: 1.200 + 25 × 120 = 1.200 + 3.000 = **R$ 4.200**. Gerenciado: **R$ 3.500**. O gerenciado sai R$ 700 mais barato no total, mesmo com a fatura maior.
- *Erro típico:* comparar só a fatura (R$ 1.200 × R$ 3.500) e escolher operar.

**P8 · O5 · diferenciar · → §2, A3**
Qual a diferença entre a escolha "gerenciado × operado pelo time" e a escolha "nuvem × servidor próprio"? Dê um exemplo de cada.
- *Gabarito:* gerenciado × operado é **quem cuida** de uma peça (o banco gerenciado da nuvem × o banco que o seu time instala e opera em máquinas alugadas). Nuvem × servidor próprio é **de quem é a máquina** (alugar por uso × comprar e manter: energia, espaço, reposição). Dá para operar um banco você mesmo dentro da nuvem.
- *Erro típico:* tratar as duas como a mesma escolha ("nuvem = gerenciado"). São eixos diferentes.

**P9 · O6 · achar · → A1**
A fatura do mês veio 50% acima do esperado. Onde você olha para descobrir o culpado, e quais dois recursos do relatório te ajudam?
- *Gabarito:* no relatório de custos do provedor (Cost Explorer na AWS, relatórios de faturamento no Google Cloud, Cost Management na Azure). Agrupe **por serviço** para ver a linha que cresceu, e **por dia ou hora** para ver quando. As **etiquetas** separam projetos e ambientes (um teste esquecido ligado aparece). E deixe um **alerta de orçamento** para o próximo mês.
- *Erro típico:* olhar só o total do mês e "cortar máquinas". Sem agrupar, você não sabe se o problema é máquina, saída ou registros.

**P10 · O6 · interpretar · → §5, A1**
O relatório de custos por serviço, por hora, mostra:
| serviço | 14h | 4h |
|---|---:|---:|
| máquinas | R$ 20 | R$ 6 |
| banco gerenciado | R$ 9 | R$ 9 |
| armazenamento | R$ 4 | R$ 4 |
| tráfego de saída | R$ 7 | R$ 1 |
| registros e métricas | R$ 3 | R$ 3 |
O que encolhe de madrugada, o que não encolhe, e o que você investiga?
- *Gabarito:* encolhem as máquinas (a elasticidade funciona) e a saída (acompanha os usuários). Não encolhem o banco gerenciado (o mínimo), o armazenamento (dado guardado) e os registros. Às 4h, 16 dos R$ 23 são fixos (~70%). Investigue os registros: custo que cresce em silêncio; veja quanto se guarda e por quanto tempo.
- *Erro típico:* concluir que "a elasticidade não está funcionando" porque a conta de madrugada não zera. As máquinas desceram; o resto não desce por natureza.

**P11 · O7 · refutar · → §5**
Um colega diz: "na nuvem a gente paga só o que usa, então de madrugada, sem pedidos, a fatura vai a zero". Responda.
- *Gabarito:* "pague o que usa" vale para a parte que encolhe. Dado guardado, tráfego de saída de backups e réplicas, o mínimo do banco gerenciado, registros e métricas continuam na fatura de madrugada; e capacidade de pico esquecida ligada também.
- *Erro típico:* concordar e só desligar máquinas. A parte fixa da fatura continua.

**P12 · O7 · refutar · → §7**
Um colega pediu à IA a estimativa de custo da loja e recebeu: "3 instâncias × 730 h × US$ 0,10 = US$ 219 por mês". Ele diz: "fechado, esse é o custo". O que falta?
- *Gabarito:* falta o resto da fatura: banco (e o mínimo dele, se gerenciado), armazenamento, tráfego de saída, registros e métricas. E o preço não tem fonte nem data: tabela de preço muda, e a IA pode estar lembrando uma antiga. Peça linha por linha, com fonte e data.
- *Erro típico:* conferir só a multiplicação. A conta está certa; a lista de linhas, não.

**P13 · O6 · calcular · → A4**
Uma plataforma recebe 500 milhões de pedidos de vídeo por mês. Com CDN e taxa de acerto de 90%, quantos chegam à origem? E se uma mudança derrubar a taxa de acerto para 60%?
- *Gabarito:* 90%: 500 milhões × 10% = **50 milhões**. 60%: × 40% = **200 milhões**, 4 vezes mais pedidos (e bytes) cobrados na origem.
- *Erro típico:* achar que a queda de 90% para 60% é "só 30 pontos" e pouco muda. Na origem, o que importa é o complemento: 10% → 40%.

**P14 · O1 · decidir · → §4 (base: aula 5.4 §4)**
Para caber no teto de custo, alguém propõe cortar a instância de folga do checkout. O que você responde?
- *Gabarito:* cortar a folga reduz a conta e também a disponibilidade: se uma instância cair no pico, as restantes passam do teto de utilização. Antes de cortar, procure o que não encolhe (registros, saída, capacidade esquecida) e o compromisso para a base. Se ainda assim faltar dinheiro, a troca de disponibilidade por custo é uma decisão de requisito, escrita, não um corte silencioso.
- *Erro típico:* tratar custo como o único requisito. Economizar demais derruba outro.

**P15 · O7 · interpretar · → §7**
A IA entregou: "Custo mensal da loja: 2 instâncias × 730 h × R$ 0,50 = R$ 730. Recomendo compromisso de 1 ano para as 7 instâncias, incluindo as 5 da Black Friday, com 40% de desconto." Aponte três problemas.
- *Gabarito:* (1) só a hora de máquina: faltam tráfego de saída, armazenamento, o mínimo do banco gerenciado e o custo de guardar registros e métricas (§5, A1); (2) preço sem fonte nem data: a tabela muda, e a IA pode estar lembrando uma antiga; (3) compromisso nas 5 extras: elas são necessárias uns 10% do mês, e com 40% de desconto o compromisso só vence se u > 60% (A2). Base com compromisso, morro sob demanda.
- *Erro típico:* discutir só se R$ 0,50 é caro ou barato. O erro maior está no que a conta não contou.

### Conferência nos dois sentidos

- **Todo objetivo tem pergunta:** O1: P1, P2, P14 · O2: P3 · O3: P4, P5 · O4: P6 · O5: P7, P8 · O6: P9, P10, P13 · O7: P11, P12, P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** o "como fazer" de P9 e P10 está no A1 (relatório por serviço e por hora, etiquetas, alerta); a conta de P4 no A2; a de P7 no A3; a de P13 no A4. P14 usa a instância de folga da aula 5.4 §4 (anterior), retomada no §4 desta aula.
- **Todo item do mapa tem seção:** sim; o valor do Dropbox foi conferido no S-1 em 2026-12-15 e não é cobrado em pergunta.
- **Ponteiros para outras aulas:** só aula 5.4 (anterior).
- **Contagem por tipo:** explicar 1 (P1) · calcular 5 (P2, P3, P4, P7, P13) · achar 1 (P9) · diferenciar 1 (P8) · decidir 3 (P5, P6, P14) · refutar 2 (P11, P12) · interpretar 2 (P10, P15). **Total: 15.**
- **Teste da aula no roteiro:** mantidas as 3 perguntas (custo por unidade, carga estável, o que não encolhe), com ponteiros (§2, A1 · §3, A2 · §5, §7, A1).
- **Exercício (ficha de números):** cada passo usa uma aula anterior do módulo (5.1 a 5.6) ou esta; o passo 7 agora aponta as contas do A1–A3.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O7; banco de 14 perguntas. "Para aprofundar" novo: A1 (custo por unidade; relatório de custos por serviço e por hora, etiquetas, alerta de orçamento), A2 (quando o compromisso vence a elasticidade: u > 1 − d; mistura base + morro), A3 (custo total de gerenciado × operado e de nuvem × servidor próprio; caso Dropbox; aprisionamento), A4 (CDN e taxa de acerto). Glossário: aprisionamento ao fornecedor, custo total, taxa de acerto, alerta de orçamento. Narração sem mudança (751 palavras). Contas do §3 conferidas (5.110 e 1.820 instância-hora, ≈ 36%): nenhum erro de precisão no conteúdo existente.
- Lacunas que ficaram: ver acima (preços reais, preço por byte da CDN).
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- 2026-12-15 — checagem de fatos: 3 confirmados (Dropbox 2015–2016; Dropbox ≈ US$ 75 mi em dois anos no S-1, agora narrado; AWS "até 72%"), 1 corrigido ("em planos de 3 anos" → "com compromisso de 1 ou 3 anos", com mês da leitura, porque a página não liga o 72% a um prazo), 0 sem fonte
- **2026-12-15 (ordem nova da aula):** o Com a IA (§7) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §7 continuam válidos. Pergunta nova P15 (interpretar a saída da IA no IA2, → §7). Dependência corrigida: a TELA do A2 citava "(§7)" (o Com a IA) como fonte da regra "consulte a tabela do dia, com fonte e data"; o ponteiro saiu, porque o próprio A2 ensina isso.
