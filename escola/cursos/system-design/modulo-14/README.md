# Módulo 14 — Nuvem, custo e segurança de arquitetura

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Nível | 3 · Arquiteto |
| Objetivo do módulo | Ao final, o aluno leva um desenho para a nuvem com custo e segurança na conta: traduz as peças em serviços e sabe como cada um cobra (14.1), paga pelo pico só enquanto ele dura (14.2), sabe quando uma função é a peça certa (14.3), protege rede, borda e disco (14.4) e monta as peças de microsserviços sabendo o custo de cada uma (14.5). |
| Pré-requisito | Módulos 6 (desempenho), 7 (confiabilidade, em especial 7.4 e 7.5), 9 (evolução, em especial 9.4) e 10 (domínio e fronteiras) · Módulo 4 (segurança básica) |
| Aulas | 5 (numeração final 14.1 a 14.5; as mudanças G1 a G15 da grade não mexem neste módulo) |
| Duração total de narração | ≈ 53,5 min de roteiro, sem teto por aula (soma das fichas: 1.782 + 1.772 + 1.755 + 2.114 + 1.938 = 9.361 palavras a ~175 palavras/min, das quais 4.208 nas seções "Aprofundando" e 1.193 nas seções "Com a IA"), mais as pausas de interação; antes do Com a IA como demonstração (2026-12-15), ≈ 48,8 min; antes de 2026-12-15 (só o básico), ≈ 24,7 min |
| Aplicações de referência | o clone traduzido em serviços (14.1) · e-commerce na Black Friday (14.2) · miniatura de foto (simulado) e retorno do conversor de vídeo (14.3) · sala de espera de ingressos e o DDoS público ao GitHub em 2018 (14.4) · Netflix e Uber (14.5) — ver `../APLICACOES-DE-REFERENCIA.md` |
| Fontes principais | Canal do especialista (E1) (ver "Fontes do especialista (E1)" abaixo) · S3 L04 e L05 (lacunas G3, G15, G16, G20, G21; insights I1-90, I1-91, I2-34 a I2-40, I2-45, I2-69) · docs oficiais da AWS (EC2 Auto Scaling, Lambda, S3), do Google Cloud e do Azure · GitHub Engineering (incidente de DDoS, 2018) · Cloudflare Learning Center e AWS Shield (DDoS) · Apple Platform Security Guide · LGPD art. 6º, III · Netflix OSS (Zuul, Eureka) · Uber Engineering (arquitetura de microsserviços orientada a domínio, 2020) · Newman, *Building Microservices* |
| Fio condutor | o desenho do clone sai do papel: ganha etiquetas de serviço e preço (14.1), uma sanfona de servidores (14.2), funções para o trabalho esporádico (14.3), muralhas e um portão só (14.4) e, se um dia se dividir, porteiro, lista telefônica e regra de conversa (14.5) |
| Projeto-espinha | o exercício da 14.5 fecha o módulo: o projeto do aluno (padrão: a loja do aluno) ganha **o desenho traduzido em serviços de nuvem, com custo, auto-scaling e segurança de infraestrutura**, como plano no papel (inclui a decisão módulo × serviço pelo inventário de custo), fechando com uma frase de decisão e um número |
| Próximo módulo | 15 · Projetando sistemas de ponta a ponta |
| Status | roteiros v0 das 5 aulas prontos (2026-12-04); aguardando o primeiro aluno e a revisão do dono |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Status do roteiro | Produção |
|---|---|---|---|---|---|
| [14.1](aula-14.1-o-mapa-dos-servicos-de-nuvem/roteiro.md) | O mapa dos serviços de nuvem | conceito primeiro; tabela AWS / Google Cloud / Azure; como cada peça cobra (inclusive NAT, zonas, logs); custo mensal de uma mudança; responsabilidade compartilhada | ~10,2 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [14.2](aula-14.2-elasticidade-e-auto-scaling/roteiro.md) | Elasticidade e auto-scaling | mínimo, máximo e métrica do gargalo; o atraso da escala; pré-escala, margem e fila para o degrau; a conta de horas de máquina | ~10,1 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [14.3](aula-14.3-serverless/roteiro.md) | Serverless | função para trabalho curto, por evento, com carga irregular; limites; ponto de empate; fila de eventos que falharam; idempotência | ~10,0 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [14.4](aula-14.4-seguranca-de-infraestrutura/roteiro.md) | Segurança de infraestrutura | rede privada, um portão público, segredos no cofre, WAF e DDoS na borda, cifra em repouso e as camadas que protegem o servidor rodando; minimização e inventário de cópias por categoria de dado | ~12,1 min | v0 | não produzida (fase de conteúdo, sem mídia) |
| [14.5](aula-14.5-microsservicos-na-pratica/roteiro.md) | Microsserviços na prática: gateway, descoberta, comunicação | as três peças de todo desenho de microsserviços; disponibilidade em cadeia e amplificação de retry; o inventário de custo antes de separar | ~11,1 min | v0 | não produzida (fase de conteúdo, sem mídia) |

## Termos que o módulo introduz

máquina virtual · contêiner gerenciado · função (serverless, FaaS) · serviço gerenciado ·
responsabilidade compartilhada · transferência de saída (*egress*) · dependência do
fornecedor (*lock-in*) · alerta de orçamento · elasticidade · auto-scaling · mínimo, máximo
e métrica-alvo · pré-escala agendada · aquecimento · rampa × degrau · encerramento gracioso
· gatilho · início a frio · concorrência · intermediário de conexões · rede privada (VPC) ·
regra de acesso (grupo de segurança) · menor privilégio · VPN · cofre de segredos · DDoS ·
WAF · sala de espera virtual · criptografia em repouso · minimização de dados · cópia
derivada · gateway de API · limite de taxa · descoberta de serviços · comunicação síncrona
e assíncrona · gRPC · rastreio distribuído · microsserviço · inventário de custo · zona de disponibilidade · gateway NAT · custo mensal
de uma mudança · janela de espera para encolher · hora de máquina · fila de eventos que
falharam · ponto de empate · inventário de cópias por categoria · credencial de vida curta ·
cifra de campo · disponibilidade em cadeia · amplificação de retry · monólito distribuído. A
definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-04: 14.1 ensina **conceito primeiro**, com a tabela AWS / Google Cloud / Azure e os rótulos da AWS como padrão do curso, pelo mercado brasileiro (mapa v2, decisão #41). Nomes de serviços conferidos com as docs em 2026-12; reconferir antes da produção (nomes mudam, como Cloud Functions → Cloud Run functions).
- 2026-12-04: ⚠ precisão na 14.1: a frase do fonte "o armazenamento escala até o limite do cartão" vira a lição de custo: escala, e a conta escala junto; alerta de orçamento antes do primeiro recurso. As regras da camada gratuita não são narradas como fixas.
- 2026-12-04: ⚠ precisão na 14.2: o fonte afirma que o auto-scaling não responde a tempo na Black Friday e que escalar na horizontal "só adia o problema". O atraso é ensinado como real; a conclusão é corrigida: horizontal continua a base, combinada com pré-escala agendada, margem e fila. A segunda lição do mesmo caso (escalar tudo por causa de um serviço = acoplamento) entra como está.
- 2026-12-04: ⚠ precisão na 14.3: "fácil, barata e escala para números astronômicos" vira "barata em volume baixo e irregular; a concorrência tem teto; com volume alto e constante, faça a conta"; liga ao caso Prime Video da 9.4. A 14.3 fecha com "e a função é idempotente" (fio "todo padrão assíncrono termina em consumidor idempotente").
- 2026-12-04: ⚠ precisão na 14.4: o curso separa o espalhamento de cópias (proliferação de cópias derivadas) da minimização da LGPD (art. 6º, III: coletar só o necessário), e liga as duas. DDoS sem fonte do especialista: docs públicas de mitigação e o relatório público do GitHub (2018).
- 2026-12-04: exemplos de casos reais sensíveis removidos; o curso usa exemplos genéricos (decisão do dono).
- 2026-12-04: ⚠ precisão na 14.5: o fonte desenha o caso de ingressos com microsserviços e gateway "obrigatórios"; o curso mantém o nosso (mapa v2, decisão #14 da análise): serviços como módulos de um deploy, separação só com motivo (no caso, a busca); microsserviço = deploy e dono independentes, não quantidade de caixas.
- 2026-12-04: segredos (14.4) em cofre do provedor, não só em variável de ambiente; o pepper do vídeo de senhas é citado só na ficha, a regra é geral.
- 2026-12-04: **O7, variante "Função"** (aplicada por recomendação (dono avalia)): a função serverless é uma variante registrada do Servidor (API) na linha de design v1.5 (tile menor, glifo de raio, estreia na 14.1). Nenhuma peça nova.
- 2026-12-05: **revisão de conteúdo e enriquecimento das 5 aulas** (aplicada por recomendação, dono avalia): cada aula ganha o bloco **"Com a IA"** (≈ 30–35 s, entre o "Da prática" e o fechamento; na 14.4, depois do "O que você abre mão", que ali vem após o "Da prática"), testes reescritos como cenários e, por aula: 14.1 custos que surpreendem + custo mensal de uma mudança em três linhas; 14.2 métrica do gargalo + encolher devagar + conta de horas de máquina; 14.3 ponto de empate + fila de eventos que falharam; 14.4 camadas que protegem o servidor rodando + inventário por categoria de dado (eventos com identificador, backup que vence e reaplica exclusões); 14.5 disponibilidade em cadeia + amplificação de retry. Nenhuma aula passa de ~5,6 min de narração.
- 2026-12-05: ⚠ precisão na 14.1: o Azure Cache for Redis está em aposentadoria anunciada; a tabela usa "Managed Redis (antes: Cache for Redis)". Reconferir nomes e preços antes da produção (a regra de 2026-12-04 continua valendo).
- 2026-12-05: **coerência entre aulas** (aplicada por recomendação, dono avalia): 14.2 refere à 5.7 ("agende o aumento antes do pico") em vez de repetir; 14.5 refere à 6.9 para a conta 3³ = 27.
- 2026-12-15: **revisão 2, destrinchar antes de perguntar** (skill `escola-conteudo-e-perguntas`; aplicada por recomendação, dono avalia): as 5 aulas ganham `banco-de-perguntas.md` (mapa do assunto em 7 camadas, objetivos, banco com os 7 tipos de pergunta, gabarito comentado, erro típico e ponteiro) e a seção "Para aprofundar (leitura, fora do vídeo)" no roteiro. Bancos: 14.1 15 · 14.2 15 · 14.3 15 · 14.4 16 · 14.5 15 perguntas (76 no módulo). Itens novos de leitura: 14.1 A1–A5 (contas de hora/mês, saída, NAT e entre zonas; calculadora e alerta de orçamento, que avisa e não desliga; desconto por compromisso; caso 37signals 2022–2023; nomes que mudam) · 14.2 A1–A5 (número de servidores e conta proporcional, conexões no máximo, ação agendada em UTC e a de volta, encerramento gracioso, gráfico desejado × em serviço) · 14.3 A1–A5 (GB-segundo e ponto de empate, linha `REPORT`, três defesas de conexão, laço/idempotência/tentativas, trabalho longo) · 14.4 A1–A6 (conferir exposição, ler permissão e papel, segredo vazado se troca, caso Capital One 2019, amplificação e GitHub 2018, inventário com a conta do prazo) · 14.5 A1–A6 (orçamento de tempo propagado, gateway com rotas e 429, DNS interno e saúde, inventário de custo com números, achar escrita compartilhada, datas Netflix e Uber). Preços de exemplo das 14.1–14.3 marcados como não verificados em 2026-12. Objetivos das fichas sem mudança. Precisão: 14.2 §5, "para de pagar por dez máquinas ligadas sem tráfego" virou "cinco" (o exemplo é mínimo 2, máximo 7), sem mudar a contagem de palavras; demais narrações sem mudança.
- 2026-12-15: **"Para aprofundar" virou a seção narrada "Aprofundando"** (decisão do dono): a aula tem o conteúdo inteiro, primeiro o básico e depois o aprofundamento, tudo narrado; não há mais leitura fora do vídeo nem teto de 6 min. Cada roteiro ganhou a seção "Aprofundando" (partes A1, A2…, os mesmos ponteiros do banco de perguntas), com TELA e NARRAÇÃO; a narração do módulo passou de ≈ 24,7 para ≈ 48,7 min. Nenhuma mídia produzida (fase de conteúdo).
- 2026-12-15: **checagem de fatos com fonte**: preços de exemplo das 14.1–14.3 conferidos na lista oficial da AWS de dezembro de 2026 (saem de "não verificados"); 37signals, Cloud Run functions, Azure Managed Redis, padrões de 300 s e 30 s, Capital One, GitHub 2018, Cloudflare, Netflix OSS e Uber confirmados. **Corrigido:** tempo máximo do AWS Lambda, de 15 para **30 min** (14.3: narração, TELA, ficha e gabarito da P1). Regra §8: a pessoa que invadiu a Capital One deixou de ser citada por gênero (14.4). URLs nas fichas.
- 2026-12-15: **ordem da aula Da prática → Aprofundando → Com a IA, e o Com a IA vira demonstração** (decisão do dono, METODOLOGIA §3): em cada aula, o "Com a IA" (antes ≈ 30 s de dicas) passa a ter IA1, o básico feito com a IA, e IA2, o Aprofundando aplicado com a IA, com os erros típicos de antes mantidos em IA2. Narração: 8.538 → 9.361 palavras (Com a IA: 370 → 1.193). Cada banco ganhou 1 pergunta de interpretar a saída da IA. Dependência corrigida: 14.2 A1 citava o Da prática pelo número antigo ("seção seis"). Na 14.4, "O que você abre mão" continua como §7, depois do Aprofundando (ordem herdada; não renumerada, por regra desta passada).

## Peças novas propostas

Nenhuma peça com cor nova. O módulo usa as peças registradas e as variantes da linha v1.5:
- **Balanceador** (14.1, 14.2, 14.4): peça nova da v1.4, já prevista;
- **Gateway** (14.5): variante do **Servidor (API)**, mesma cor, portão no glifo — estreia aqui, como o mapa previa;
- **worker** (14.1, 14.3): variante do Servidor (API) com engrenagem;
- **CDN** (14.1, 14.4): variante tracejada do Armazenamento de arquivos;
- **Função** (14.1, 14.3): **variante do Servidor (API)** registrada na linha de design v1.5 (tile menor com um raio no glifo; estreia na 14.1), não peça nova;
- elementos de cena sem cor nova: muralha / rede privada e cofre de segredos (14.4, tinta e linha), registro de serviços como lista telefônica (14.5), tiles de cópias derivadas de um dado (14.4).

## Aplicações de referência

| Aula | Aplicação | Tipo | Como a aula usa |
|---|---|---|---|
| 14.1 | o desenho do clone | real (clone) | cada peça ganha a etiqueta do serviço AWS e a tabela de equivalência |
| 14.2 | e-commerce na Black Friday | real | a sanfona de 2 a 7 servidores; o degrau das 20h e a pré-escala agendada |
| 14.3 | miniatura de foto · retorno do conversor de vídeo | simulado · real | função disparada pelo armazenamento; função como cola após o conversor |
| 14.4 | sala de espera de ingressos · DDoS ao GitHub (2018) · conta excluída que segue em backup, logs e cache | real · real · genérico | a borda que absorve; o portão único; o que a cifra em repouso não protege e as cópias derivadas |
| 14.5 | Netflix · Uber | real | gateway e descoberta como código aberto da Netflix; a Uber agrupando serviços por domínio |

Nomes de empresas aparecem só na narração; a tela desenha formas genéricas.

## Fontes do especialista (E1)

`E1:V31` (14.1) · `E1:V20` (14.1, 14.3) · `E1:V32` (14.2) · `E1:V21`
(14.2) · `E1:V13` (14.4) · `E1:V17` (14.4, 14.5) · `E1:V19` (14.4) ·
`E1:V01` (14.5) · `E1:V44` (14.5). Timestamps na ficha de
cada aula. Tudo em paráfrase nossa, nenhuma citação.
