# Banco de perguntas — Aula 14.5 — Microsserviços na prática: gateway, descoberta, comunicação

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- gateway de API: rotear, conferir token, limite de taxa, terminar TLS → §2, A2
- gateway sem regra de negócio; cada serviço confere a autorização por recurso → §2, A2 (vem da 4.1)
- descoberta de serviços: registro vivo; DNS interno; verificação de saúde → §3, A3
- comunicação síncrona (HTTP, gRPC) × assíncrona (evento, fila) → §4
- disponibilidade em cadeia se multiplica; amplificação de retry → §4, A1
- orçamento de tempo propagado → A1
- inventário de custo de um serviço separado → §5, A4
- microsserviço = deploy e dono independentes → §6
- monólito distribuído → §8, A5

**2. Números e contas**
- produto das disponibilidades; horas fora por mês (× 730 h) → §4, A1
- chamadas no último serviço = tentativas ^ camadas → §4, A1
- tempo limite de cada salto ≤ o que sobra do orçamento → A1
- inventário em dinheiro e horas de gente → A4

**3. Como fazer**
- tabela de rotas e limites no gateway; 429 + `Retry-After` → A2
- nome de DNS interno; rota de saúde que testa o que importa → A3
- inventário de custo antes de separar → §5, A4
- achar escrita compartilhada (`information_schema.role_table_grants`) → A5
- tempo limite, retry numa camada só, disjuntor → §4; aula 7.4

**4. Julgamento**
- "preciso da resposta para continuar" → síncrono; "aviso um fato" → assíncrono → §4
- começar por módulos de um deploy; separar só com motivo (busca no caso dos ingressos) → §6
- separação que não paga cada linha do inventário não se paga → §5
- agrupar por domínio em escala (Uber) → §6, A6

**5. Crenças erradas (e o que as refuta)**
- "microsserviço = muitas caixas" → refuta: é deploy e dono independentes (§6)
- "gateway é o lugar das regras de negócio" → refuta: vira monólito escondido na porta (§2)
- "o gateway confere o token, então o serviço não precisa autorizar" → refuta: autorização por recurso continua no serviço (§2, A2)
- "retry em todas as camadas deixa mais resiliente" → refuta: 27 chamadas no serviço que já sofre (§4)
- "cinco serviços a 99,9% dão 99,9%" → refuta: 99,5%, ~3,6 h fora por mês (§4)
- "microsserviço é obrigatório num desenho de entrevista" → refuta: módulos de um deploy, separação com motivo (§6)
- "dois serviços na mesma base é microsserviço" → refuta: monólito distribuído (§8)

**6. Casos reais**
- Netflix: Eureka (2012) e Zuul (2013) no Netflix OSS → §2, §3, A6
- Uber: ~2.200 microsserviços críticos; agrupamento por domínio (2020) → §6, A6
- venda de ingressos: só a busca justifica separação → §6

**7. Ligações**
- vem de: 4.1 (autenticação × autorização), 6.8 (fila), 6.9 (amplificação de retry), 7.3 (disponibilidade em série), 7.4 (tempo limite, retry, disjuntor, 429), 7.5 (idempotência), 7.6 (rastreio), 9.4 (monólito modular), módulo 10 (contextos), 13.5 (eventos), 14.1–14.4
- vai para: módulo 15 (projetos de ponta a ponta)
- confunde-se com: gateway × balanceador (o balanceador reparte entre cópias de um serviço; o gateway escolhe o serviço e aplica regras de entrada); descoberta × DNS público

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar o papel do gateway e da descoberta, e o que não deve ficar no gateway.
- **O2** decidir entre comunicação síncrona e assíncrona para cada interação.
- **O3** calcular a disponibilidade de uma cadeia, a amplificação de retry e o orçamento de tempo de cada salto.
- **O4** montar o inventário de custo de um serviço e decidir se a separação se paga.
- **O5** encontrar sinais de monólito distribuído e configurar as peças na prática (rotas, 429, saúde).
- **O6** criticar desenhos (da IA ou de outros) que separam demais ou ligam tudo em cadeia síncrona.

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §2**
Explique o que o gateway resolve para o app do celular e por que regra de negócio não deve morar nele.
- *Gabarito:* um endereço só (roteia para o serviço certo), token conferido uma vez, limite de taxa e TLS terminado num lugar. Regra de negócio no gateway faz todas as mudanças passarem por ele: vira um monólito escondido na porta, com todos os times dependendo dele.
- *Erro típico:* "o gateway deixa mais rápido". Ele acrescenta um salto; o ganho é simplicidade e controle na entrada.

**P2 · O1 · diferenciar · → §2, §3**
Diferencie gateway de API e balanceador.
- *Gabarito:* o balanceador reparte os pedidos entre cópias de um mesmo serviço. O gateway escolhe **qual** serviço atende cada pedido (pela rota) e aplica regras de entrada (token, limite de taxa). Muitas vezes há um balanceador atrás do gateway, para cada serviço.
- *Erro típico:* "são a mesma coisa". O balanceador não sabe de rotas nem de token.

**P3 · O1 · decidir · → A2; aula 4.1**
O gateway confere o token e repassa `usuario_id = 77` ao serviço de pedidos. O pedido `GET /pedidos/9001` é do usuário 52. O serviço de pedidos pode devolver?
- *Gabarito:* não, a menos que 77 tenha permissão sobre pedidos de 52. O gateway autenticou (quem é); o serviço autoriza (pode mexer **neste** pedido?), conferindo o dono do recurso.
- *Erro típico:* "o token é válido, então pode". Token válido não dá acesso a recurso de outro usuário.

**P4 · O2 · decidir · → §4**
Para cada interação do serviço de assinaturas, síncrono ou assíncrono: (a) conferir com o pagamento se o cartão foi aprovado antes de ativar; (b) avisar o serviço de e-mail que a assinatura foi ativada; (c) atualizar o painel de métricas de receita.
- *Gabarito:* (a) síncrono: a resposta é necessária para continuar. (b) e (c) assíncrono: são avisos de um fato; publica "assinatura ativada" e cada um consome no seu ritmo, idempotente.
- *Erro típico:* (b) síncrono "para garantir o e-mail". O e-mail fora do ar passaria a impedir a ativação.

**P5 · O3 · calcular · → §4, A1**
Uma cadeia síncrona tem 6 serviços, cada um com 99,9%. Qual a disponibilidade da cadeia e quantas horas fora por mês (730 h)?
- *Gabarito:* 0,999⁶ ≈ 99,4%; 0,6% × 730 ≈ 4,4 h (cerca de 4 h 22 min).
- *Erro típico:* responder 99,9% ("todos têm 99,9%"). Em série, multiplica.

**P6 · O3 · calcular · → §4, A1**
Quatro camadas, cada uma tentando até 2 vezes (a original e mais uma). Quantas chamadas, no pior caso, o último serviço recebe por pedido do cliente? E se só a primeira camada repetir?
- *Gabarito:* 2⁴ = 16. Com retry só na primeira camada: 2.
- *Erro típico:* somar (2 + 2 + 2 + 2 = 8). As tentativas se multiplicam camada a camada.

**P7 · O3 · decidir · → A1; aula 7.4 A1**
O gateway dá 3 s ao cliente. Pedidos gasta 200 ms e chama estoque; estoque gasta 300 ms e chama o fornecedor externo. Todos os tempos limite estão configurados em 3 s. O que está errado e como você ajusta?
- *Gabarito:* cada salto ignora o tempo já gasto: o fornecedor pode responder depois de o cliente desistir, e a cadeia trabalha para ninguém. Ajuste: passar o prazo adiante; o tempo limite do estoque → fornecedor fica abaixo do que sobra (algo como 3.000 − 200 − 300 − folga ≈ 2 s ou menos), e quem recebe um prazo vencido não começa o trabalho.
- *Erro típico:* aumentar todos para 5 s. Só prende recursos por mais tempo.

**P8 · O4 · calcular · → A4; aula 14.1 A1**
Separar o serviço "cupons": 2 cópias a US$ 0,04/h, banco gerenciado de US$ 90/mês, US$ 30/mês de pipeline e observabilidade, e 8 h de engenharia por mês a US$ 50/h. Quanto custa por mês?
- *Gabarito:* 0,04 × 730 × 2 = US$ 58,40; + 90 + 30 = US$ 178,40; + 8 × 50 = US$ 400 → US$ 578,40 por mês.
- *Erro típico:* esquecer as horas de gente. Costumam ser a maior linha.

**P9 · O4 · decidir · → §5, §6, A4**
O time de 5 pessoas quer separar "cupons" do monólito "porque fica mais organizado". Não há time próprio para cupons, a carga é pequena e o deploy é diário para todos. Separa?
- *Gabarito:* não: nenhuma linha do inventário é paga (não há dono independente, nem carga diferente, nem deploy travado). Um módulo bem separado dentro do monólito (9.4) dá a organização sem a conta.
- *Erro típico:* separar "para já estar pronto quando crescer". Paga o inventário todo mês por um problema que ainda não existe.

**P10 · O5 · achar · → A5**
Como você descobre, no PostgreSQL, se dois serviços escrevem na mesma tabela?
- *Gabarito:* dar a cada serviço um usuário de banco próprio e consultar `information_schema.role_table_grants` filtrando `INSERT`, `UPDATE`, `DELETE`; tabela com mais de um usuário que escreve é escrita compartilhada.
- *Erro típico:* olhar o diagrama da arquitetura. O diagrama mostra a intenção; as permissões mostram o que acontece.

**P11 · O5 · interpretar · → A5**
Resultado: `pedidos · svc_pedidos · INSERT/UPDATE`; `pedidos · svc_entrega · UPDATE`; `entregas · svc_entrega · INSERT/UPDATE`. O que isso indica e o que você muda?
- *Gabarito:* o serviço de entrega atualiza a tabela de pedidos, que é de outro serviço: monólito distribuído (mudar `pedidos` obriga os dois a mudar juntos). A entrega pede a mudança ao dono (chamada ou evento, por exemplo "entrega concluída" que pedidos consome) e perde a permissão de escrita.
- *Erro típico:* "é só um UPDATE, não tem problema". É exatamente o acoplamento que a separação deveria tirar.

**P12 · O5 · decidir · → A3**
A rota `/saude` do serviço de pagamento responde sempre "ok" se o processo está ligado. Uma cópia perdeu a conexão com o banco e continua recebendo pedidos, que falham. O que você muda?
- *Gabarito:* a verificação de saúde deve testar se a cópia consegue atender, inclusive alcançar o banco; assim a cópia doente sai da lista da descoberta até se recuperar.
- *Erro típico:* reiniciar a cópia à mão. Resolve esta vez; a próxima falha repete.

**P13 · O5 · interpretar · → A2**
Um parceiro reclama de respostas `429` com `Retry-After: 20` em `/pagamentos/*`. A regra do gateway é 10 pedidos por minuto por usuário. O que está acontecendo e o que o parceiro deve fazer?
- *Gabarito:* ele passou do limite de taxa da rota; o gateway pede que espere 20 s antes de tentar de novo. O parceiro deve respeitar o `Retry-After` (e espaçar os pedidos); se o volume legítimo for maior, negocia-se outro limite para ele.
- *Erro típico:* o parceiro repetir na hora, várias vezes. Agrava o bloqueio e é a amplificação que o limite quer evitar.

**P14 · O6 · refutar · → §6**
"Num desenho de entrevista, sempre comece com microsserviços e um gateway; é o que as empresas grandes fazem." Responda.
- *Gabarito:* apresente módulos de um deploy e diga qual separação tem motivo real (no caso dos ingressos, a busca, por pedir outro armazenamento). Microsserviço é deploy e dono independentes; mesmo empresas com milhares de serviços, como a Uber, passaram a agrupá-los por domínio.
- *Erro típico:* aceitar porque "mostra que sei microsserviços". Mostra que não pesou o custo.

**P15 · O6 · interpretar · → §8**
A IA propôs: gateway → pedidos → (síncrono) estoque → (síncrono) pagamento → (síncrono) e-mail, retry de 3 em cada camada, sem tempo limite, e os serviços de pedidos e estoque lendo e gravando a mesma tabela `itens`. Aponte os problemas.
- *Gabarito:* cadeia síncrona sem tempo limite (uma lentidão trava tudo); retry em todas as camadas (amplificação); e-mail na cadeia síncrona (é aviso; deveria ser assíncrono); `itens` compartilhada (monólito distribuído). Correções: tempo limite e prazo propagado, retry numa camada, e-mail por evento, tabela com um dono.
- *Erro típico:* apontar só a falta de tempo limite. São os três erros da aula mais o e-mail na cadeia.

**P16 · O6 · interpretar · → §8, A1, A5**
A IA aprovou este desenho: gateway → pedidos → pagamento → antifraude, tudo síncrono; cada chamada com tempo limite fixo de 2 s e 3 tentativas; e os usuários de banco de pedidos e de entrega com permissão de `UPDATE` na tabela `pedidos`. Aponte os três problemas.
- *Gabarito:* (1) tempo limite fixo de 2 s em cada salto não cabe no orçamento do gateway: o cliente desiste e a cadeia continua trabalhando para ninguém; passe o prazo adiante e dê a cada salto o que sobra (A1). (2) três tentativas em três camadas chegam a 27 chamadas no antifraude, justo quando ele sofre; tente de novo numa camada só (§4). (3) dois serviços escrevendo na mesma tabela é monólito distribuído; a tabela ganha um dono só, e o outro pede a mudança por chamada ou evento (A5). Revisar a saída da IA é o passo da §8.
- *Erro típico:* achar que "tempo limite em todo salto" já resolve. Tempo limite igual em todos os saltos ignora o que sobrou do prazo.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2, P3 · O2: P4 · O3: P5, P6, P7 · O4: P8, P9 · O5: P10, P11, P12, P13 · O6: P14, P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** orçamento de tempo e contas em A1 (tempo limite pelo p99 na 7.4 A1); rotas, 429 e autorização por recurso em A2 (4.1); saúde em A3; inventário em A4 (preço por hora na 14.1 A1); permissões de escrita em A5.
- **Exercício:** o passo 5 aponta para A4; os passos 1–4 usam 14.1–14.4 (anteriores).
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 3 (P5, P6, P8) · achar 1 (P10) · diferenciar 1 (P2) · decidir 5 (P3, P4, P7, P9, P12) · refutar 1 (P14) · interpretar 4 (P11, P13, P15, P16). **Total: 16.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O6 e 15 perguntas. "Para aprofundar" novo: A1 (orçamento de tempo propagado; as duas contas com outros números), A2 (tabela de rotas, 429 e `Retry-After`; o que não vai no gateway), A3 (DNS interno e verificação de saúde), A4 (inventário de custo com números, incluindo horas de gente), A5 (achar escrita compartilhada pelas permissões), A6 (datas dos casos Netflix e Uber). Glossário: orçamento de tempo, verificação de saúde, 429. Teste com ponteiros. Narração inalterada. Contas da §4 conferidas (0,999⁵ ≈ 99,5% ≈ 3,6 h/mês; 0,999⁴ ≈ 99,6%; 3³ = 27): corretas.
- **Lacunas que ficaram:** malha de serviços (*service mesh*) e versionamento de contratos em detalhe não são ensinados nem cobrados (o versionamento de eventos está na 13.5 A5).
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1766 palavras, 925 delas na seção nova.
- **2026-12-15 — checagem de fatos:** 3 confirmados (Eureka em 2012, Zuul em 2013, Uber com ~2.200 microsserviços críticos agrupados por domínio em julho de 2020), 0 corrigidos, 0 sem fonte.
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §8 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P16 acrescentada (interpretar a saída da IA, → §8, A1, A5); total 16. Ponteiros `→ §8` existentes continuam válidos. Narração: 1.938 palavras (247 no Com a IA, antes 75).
