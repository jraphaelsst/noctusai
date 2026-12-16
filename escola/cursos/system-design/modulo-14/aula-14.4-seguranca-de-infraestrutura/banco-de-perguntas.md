# Banco de perguntas — Aula 14.4 — Segurança de infraestrutura

> Documento interno (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y` = aula anterior. Os números das perguntas são diferentes dos números dos exemplos da aula.

## Mapa do assunto

**1. Conceitos**
- rede privada; único IP público no balanceador → §2
- regras de acesso entre peças; menor privilégio na rede → §2
- acesso administrativo por VPN → §2
- cofre de segredos → §2, A3
- borda: DDoS, mitigação, CDN → §3
- WAF: padrões de ataque e limite por origem → §3
- sala de espera virtual: lotes, posição sorteada → §3
- criptografia em repouso: o que protege e o que não protege → §4
- camadas para o servidor rodando: credencial por serviço, vida curta, acesso por linha, cifra de campo → §4, A2
- proliferação de cópias derivadas; minimização (LGPD art. 6º, III) → §6
- inventário de cópias por categoria de dado; eventos e logs com identificador; backup vence e reaplica exclusões → §6, A6
- papel (*role*) e credenciais temporárias → A2
- amplificação → A5

**2. Números e contas**
- GitHub, 2018: ~1,35 Tbps; minutos fora → §3, A5
- volume do ataque = envio do atacante × fator de amplificação → A5
- exclusão completa = maior prazo entre as cópias que não se apagam na hora → A6

**3. Como fazer**
- ler a regra de entrada (`0.0.0.0/0` × grupo da API); opção de acesso público; teste de fora → A1
- ler uma permissão (`Action`, `Resource`, asterisco) → A2
- guardar segredos no cofre; trocar o segredo vazado; procurar segredos no repositório → A3
- montar o inventário por categoria com prazo e caminho de exclusão → A6, exercício

**4. Julgamento**
- defesa em camadas: rede, borda, disco, servidor rodando, dados → §2–§6
- o custo: depurar mais trabalhoso, regras para manter, falso positivo do WAF, mitigação paga → §5
- prazo de guarda legal é do jurídico → A6

**5. Crenças erradas (e o que as refuta)**
- "senha forte e HTTPS bastam" → refuta: robô acha a porta aberta e testa senhas (§1)
- "criptografia em repouso protege de invasor" → refuta: servidor ligado lê tudo; Capital One 2019 (§4, A4)
- "dá para aguentar DDoS com mais servidores" → refuta: 1,35 Tbps no GitHub; só a borda absorve (§3, A5)
- "apaguei a linha, apaguei o cliente" → refuta: backup, logs, cache, índice, exportação (§6)
- "segredo apagado do arquivo está resolvido" → refuta: continua no histórico do git (A3)
- "regra aberta só para testar não faz mal" → refuta: fica (§8)
- "'senha incorreta' no teste de fora quer dizer que está protegido" → refuta: a porta está aberta (A1)

**6. Casos reais**
- GitHub, 28/02/2018, DDoS de ~1,35 Tbps por amplificação → §3, A5
- Capital One, 2019: WAF mal configurado + papel com permissão larga → A4
- venda de ingressos de show grande: sala de espera → §3
- conta excluída que continua nas cópias (exemplo genérico) → §6

**7. Ligações**
- vem de: 4.2 (o que o TLS não protege), 4.4 (fronteira de confiança), 6.5 (balanceador), 6.7 (CDN), 13.1 (marca de exclusão; restaurar backup reaplica exclusões), 13.5 (evento com ids, não dados pessoais), 14.1 (responsabilidade compartilhada)
- vai para: 14.5 (gateway como portão dos microsserviços)
- confunde-se com: criptografia em trânsito (TLS, 4.2) × em repouso; WAF × firewall de rede (regra de acesso)

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar a defesa em camadas (rede, borda, disco, servidor rodando) e o papel de cada uma.
- **O2** desenhar a rede de um sistema e encontrar uma exposição indevida lendo regras e testando de fora.
- **O3** diferenciar o que a criptografia em repouso protege do que exige outras camadas.
- **O4** ler e reduzir uma permissão (menor privilégio) e decidir o que fazer com um segredo vazado.
- **O5** decidir a defesa de borda (mitigação, WAF, sala de espera) para um cenário e calcular a ordem de grandeza de um ataque.
- **O6** montar o inventário de cópias por categoria e calcular quando uma exclusão está completa.
- **O7** criticar configurações e código (log com dado pessoal, regra aberta, asterisco).

## Banco de perguntas

Formato: **nº · objetivo · tipo · ponteiro**.

**P1 · O1 · explicar · → §2, §3, §4**
Explique por que "senha forte e HTTPS em tudo" não basta, citando as três camadas desta aula.
- *Gabarito:* senha e HTTPS protegem quem chama a API. A rede decide quem consegue sequer chegar até as peças (o banco nem é alcançável); a borda absorve volume e barra pedidos de ataque antes do portão; o disco cifrado protege a mídia e o backup. Cada camada pega o que a outra deixa passar.
- *Erro típico:* tratar as camadas como alternativas ("com WAF não preciso de rede privada").

**P2 · O2 · decidir · → §2**
Desenho: balanceador, 3 servidores da API, 2 workers, Postgres, Redis, painel de administração. Quem tem endereço público, e de quem o Redis aceita conexão?
- *Gabarito:* só o balanceador é público. O Redis aceita só dos servidores da API e dos workers que o usam, na porta dele. O painel de administração fica na rede privada, acessado por VPN.
- *Erro típico:* deixar o painel público "com senha". Painel aberto na internet é alvo direto.

**P3 · O2 · interpretar · → A1**
Regras de entrada do grupo do banco: (1) `TCP 5432 · origem sg-api`; (2) `TCP 5432 · origem 0.0.0.0/0 · "teste do João"`; (3) `TCP 22 · origem 203.0.113.7/32`. O que está errado?
- *Gabarito:* a regra 2 abre o banco para qualquer endereço da internet; deve sair. A 3 abre acesso administrativo (SSH) para um endereço só; melhor por VPN, e ainda assim é uma exceção a registrar. A 1 está certa.
- *Erro típico:* achar a 3 a mais grave. Ela é restrita a um endereço; a 2 é a porta aberta para o mundo.

**P4 · O2 · interpretar · → A1**
De casa, você roda `psql -h <endereço do banco> -U app` e recebe `password authentication failed`. Está protegido?
- *Gabarito:* não: a porta respondeu, ou seja, o banco é alcançável da internet; só a senha está segurando. O resultado certo é não conseguir chegar (tempo esgotado).
- *Erro típico:* "deu erro, então está protegido". O erro diz que a porta está aberta.

**P5 · O3 · diferenciar · → §4**
De qual destes a criptografia em repouso protege: (a) um disco descartado sem apagar; (b) um backup copiado por engano para um balde público; (c) um invasor com shell no servidor da API; (d) a chave de serviço do banco vazada num log?
- *Gabarito:* protege em (a) e (b), se a chave estiver fora (no serviço de chaves) e o balde não tiver acesso a ela. Não protege em (c) nem (d): o sistema rodando e a credencial vazada leem como o próprio sistema.
- *Erro típico:* marcar (d) "porque o banco é cifrado". A credencial decifra como o sistema.

**P6 · O3 · refutar · → A4**
"Nossos dados estão cifrados em repouso; mesmo que entrem no servidor, não leem nada." Responda com um caso real.
- *Gabarito:* Capital One, 2019: pelo WAF mal configurado, quem invadiu obteve as credenciais temporárias do papel do servidor, que podia ler muitos baldes; os dados estavam cifrados em repouso e foram lidos mesmo assim, porque a credencial lia como o sistema. Protegem o servidor rodando: menor privilégio, credencial curta, acesso por linha, cifra de campo.
- *Erro típico:* responder só com teoria. O caso mostra as duas falhas juntas.

**P7 · O4 · interpretar · → A2**
Permissão do serviço de miniaturas: `{"Action": "s3:*", "Resource": "*"}`. O que ela permite e como fica no menor privilégio, se o serviço só lê `originais/` e grava `miniaturas/` do balde `loja-fotos`?
- *Gabarito:* permite qualquer ação em qualquer balde da conta (inclusive apagar e mudar permissões). Menor privilégio: `s3:GetObject` em `arn:aws:s3:::loja-fotos/originais/*` e `s3:PutObject` em `arn:aws:s3:::loja-fotos/miniaturas/*`.
- *Erro típico:* trocar só o `Resource` e manter `s3:*`. Ainda pode apagar e mudar permissões dentro do balde.

**P8 · O4 · decidir · → A3**
A senha do banco de produção foi encontrada num commit de três meses atrás; alguém já removeu o arquivo. O que você faz, e em que ordem?
- *Gabarito:* trocar a senha já (nova senha no cofre, antiga invalidada) e reiniciar os serviços com a nova; depois, conferir acessos suspeitos desde o commit; por fim, limpar o histórico se for o caso e ligar uma ferramenta que procura segredos antes de cada envio.
- *Erro típico:* só limpar o histórico. A senha continua válida e já está em cópias que você não controla.

**P9 · O4 · achar · → A3, §2**
Onde, num projeto na AWS, deve morar a senha do banco, e como a aplicação a obtém?
- *Gabarito:* no cofre de segredos (AWS Secrets Manager); a aplicação busca o segredo quando liga, usando a credencial do próprio papel, e o acesso fica registrado.
- *Erro típico:* "numa variável de ambiente no repositório" ou "numa tabela do mesmo banco". Fora do código e fora do que ela protege.

**P10 · O5 · calcular · → A5**
Um atacante consegue enviar 40 megabits por segundo de pedidos forjados a servidores que amplificam 25 mil vezes. Qual a ordem de grandeza do tráfego que chega à vítima?
- *Gabarito:* 40 × 25.000 = 1.000.000 Mbps = 1 Tbps.
- *Erro típico:* somar em vez de multiplicar, ou achar que 40 Mbps "não derruba ninguém". A amplificação é que torna o ataque enorme.

**P11 · O5 · decidir · → §3**
Para cada ameaça, que defesa: (a) 500 Gbps de tráfego de lixo; (b) pedidos que tentam injeção de SQL no formulário de busca; (c) 2 milhões de pessoas e robôs disputando 30 mil ingressos às 10h.
- *Gabarito:* (a) mitigação de DDoS na borda do provedor ou CDN; (b) WAF (e, claro, consultas parametrizadas no código); (c) sala de espera virtual, com posição sorteada e lotes.
- *Erro típico:* WAF para (a). Volume desse tamanho precisa ser absorvido antes; o WAF lê pedido a pedido.

**P12 · O6 · calcular · → A6**
Cópias da categoria "documento" (CPF): banco (apaga na hora), cache (2 h), logs (30 dias), backup (35 dias), planilha exportada mensalmente para o financeiro (12 meses). Quando a exclusão de um cliente está completa? O que você muda?
- *Gabarito:* no maior prazo das cópias que não se apagam na hora: 12 meses, por causa da planilha. Mudar: a planilha leva identificador em vez do CPF (ou ganha caminho de exclusão), e os logs param de gravar o CPF; aí o prazo vira 35 dias (backup).
- *Erro típico:* responder 35 dias (o backup). Esquece a exportação, que é a mais longa.

**P13 · O6 · decidir · → §6**
O evento `cliente_cadastrado` leva nome, e-mail e CPF e é consumido por 4 serviços. O que você muda, e por quê?
- *Gabarito:* o evento leva o id do cliente; quem precisar de dados pessoais consulta a fonte. Cada cópia em payload de evento é mais um lugar para vazar e para apagar (aula 13.5 §3).
- *Erro típico:* cifrar o evento e manter os dados. Diminui o risco, mas mantém as cópias e o problema de exclusão.

**P14 · O6 · diferenciar · → §6**
Diferencie minimização de inventário de cópias. Por que a aula pede os dois?
- *Gabarito:* minimização é não coletar o que não precisa (o dado nem nasce); inventário é saber onde vai parar o que você coleta, por quanto tempo e como se apaga. Um reduz o volume do problema; o outro controla o que sobra.
- *Erro típico:* "com inventário não preciso minimizar". Inventário de dado desnecessário é trabalho e risco à toa.

**P15 · O7 · interpretar · → §8**
Linha de log gerada pelo código da IA: `INFO pedido recebido {"cliente": "Ana Lima", "email": "ana@exemplo.com", "cartao_token": "tok_8f…", "itens": 3}`. O que está errado e como fica?
- *Gabarito:* grava dados pessoais e um token no log, que é copiado, retido e lido por muita gente. Fica com identificadores e o mínimo para depurar: `pedido recebido {"pedido_id": 8812, "cliente_id": 77, "itens": 3}`.
- *Erro típico:* mascarar só o e-mail. O token e o nome continuam.

**P16 · O7 · decidir · → §5**
O WAF passou a bloquear clientes legítimos de uma empresa parceira que mandam pedidos grandes. Desligar o WAF?
- *Gabarito:* não: ajustar a regra que gera o falso positivo (exceção para aquela rota ou origem, limite adequado), registrar o motivo e acompanhar. Falso positivo é um custo esperado do WAF, que se ajusta.
- *Erro típico:* desligar "até resolver". Remove a camada para todos por causa de um ajuste.

**P17 · O7 · interpretar · → §8, A1, A6**
O inventário da IA para a categoria "contato": banco (enquanto a conta existir), cache 1 h, logs 15 dias, exportação para análise 90 dias, backup 30 dias; conclusão: "a exclusão fica completa em 30 dias". Na mesma resposta, ela sugere a regra `5432 ← 0.0.0.0/0` "só para testar a conexão". O que você corrige nos dois?
- *Gabarito:* a exclusão só está completa no maior prazo entre as cópias que não se apagam na hora: 90 dias, por causa da exportação; para prometer menos, a exportação leva só identificadores ou ganha um caminho de exclusão imediato (A6). A regra abre o banco para qualquer endereço da internet; a origem é o grupo dos servidores da API, e a conferência é o teste de fora, que deve esgotar o tempo (A1). Revisar a saída da IA é o passo da §8.
- *Erro típico:* usar o prazo do backup porque "é o que costuma demorar mais". A conta é o maior prazo da lista, qualquer que seja o lugar.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3, P4 · O3: P5, P6 · O4: P7, P8, P9 · O5: P10, P11 · O6: P12, P13, P14 · O7: P15, P16, P17.
- **Toda pergunta aponta seção que existe e ensina aquilo:** leitura de regra e teste de fora em A1; permissão e papel em A2; cofre e segredo vazado em A3; Capital One em A4; amplificação em A5; inventário e prazo em A6; evento com ids também na 13.5 §3 (anterior).
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 1 (P1) · calcular 2 (P10, P12) · achar 1 (P9) · diferenciar 2 (P5, P14) · decidir 5 (P2, P8, P11, P13, P16) · refutar 1 (P6) · interpretar 5 (P3, P4, P7, P15, P17). **Total: 17.**

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas, objetivos O1–O7 e 16 perguntas. "Para aprofundar" novo: A1 (conferir a exposição: regra de entrada, `0.0.0.0/0`, acesso público, teste de fora), A2 (ler uma permissão; papel e credenciais temporárias), A3 (cofres; segredo vazado se troca), A4 (caso Capital One, 2019), A5 (amplificação e o ataque ao GitHub, 2018), A6 (inventário por categoria e a conta do prazo de exclusão). Glossário: `0.0.0.0/0`, papel, amplificação, trocar o segredo. Teste com ponteiros. Narração inalterada. Nenhum erro de precisão no conteúdo narrado (GitHub 2018, ~1,3 Tbps, conferido).
- **Conferido em 2026-12-15:** os números do caso Capital One (comunicado da empresa, 29/7/2019) e o fator de ~51 mil (Cloudflare, 27/2/2018: 51.200×; o relatório do GitHub cita "até 51.000"). Seguem atribuídos às fontes na narração.
- **Lacunas que ficaram:** segurança de contêineres e da cadeia de suprimentos (imagens, dependências) não é ensinada nem cobrada aqui.
- **2026-12-15 (decisão do dono):** "Para aprofundar" virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2… (os ponteiros `→ An` continuam valendo); sem teto de tempo. Narração: 1936 palavras, 967 delas na seção nova.
- **2026-12-15 — checagem de fatos:** 7 confirmados (Capital One: julho de 2019, ~100 mi EUA, ~6 mi Canadá, dados cifrados e decifrados pelo acesso; GitHub: 28/2/2018, 1,35 Tbps, minutos fora; Cloudflare ~51 mil×), 1 ajustado ("os dados estavam cifrados em repouso" → "cifrados; a empresa disse que o acesso também permitiu decifrá-los", como no comunicado), 0 sem fonte. O caminho WAF → credencial do papel vem de fonte secundária (Krebs), sem documento oficial lido. Regra §8: "uma invasora" → "alguém de fora" (roteiro) e "a invasora" → "quem invadiu" (P5).
- **2026-12-15 (Com a IA vira demonstração):** a ordem passou a ser Da prática → Aprofundando → Com a IA; a §8 "Com a IA" agora tem IA1 (o básico com a IA) e IA2 (aprofundando com a IA), com os erros típicos da versão anterior mantidos. P17 acrescentada (interpretar a saída da IA, → §8, A1, A6); total 17. Ponteiros `→ §8` existentes continuam válidos. Narração: 2.114 palavras (241 no Com a IA, antes 72).
