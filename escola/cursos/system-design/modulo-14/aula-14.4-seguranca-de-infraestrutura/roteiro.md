# Aula 14.4 — Segurança de infraestrutura

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Nuvem, custo e segurança de arquitetura |
| Duração-alvo | ~5,6 min de narração (≈ 972 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno usa rede privada (só o balanceador com IP público), regras de acesso entre peças, segredos num cofre, WAF e proteção contra DDoS na borda e criptografia em repouso; sabe o que a criptografia em repouso não protege e que camadas protegem o servidor rodando; e reduz o risco coletando só o necessário e mantendo o inventário de cópias derivadas por categoria de dado. |
| Pré-requisito | Módulo 4 (segurança básica; em especial 4.2, o que o TLS não protege, e 4.4, fronteira de confiança) · Aulas 6.5 (balanceador) e 14.1 |
| Fontes (internas, não narradas) | E1, vídeo `E1:V13` [06:31–07:10] (IP público só no balanceador; servidores numa rede privada) · E1, vídeo `E1:V17` [45:01–47:31] (sala de espera virtual: lotes, posição aleatória, robôs e vantagem geográfica) · E1, vídeo `E1:V19` [35:02–36:01] (segredo fora do banco) · seção 5 é exemplo genérico nosso (exclusão de conta e cópias derivadas no servidor) · S3 L05 1:43:30 (insight I2-69) · LGPD, Lei 13.709/2018, art. 6º, III (princípio da necessidade) · GitHub Engineering, "February 28th DDoS Incident Report" (2018) · docs públicas de mitigação de DDoS (Cloudflare Learning Center; AWS Shield) · OWASP (WAF e Top 10) · caixa de ferramentas do estudo privado, itens "ameaça AFU (a criptografia em repouso não protege o serviço rodando)" e "inventário de cópias derivadas por categoria de dado" (síntese nossa) · LGPD art. 16 (eliminação ao fim do tratamento) |
| Aplicação de referência | sala de espera de venda de ingressos (real, caso dos ingressos) · ataque DDoS público ao GitHub em 2018 (real) (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta com ponteiro; banco completo (16 perguntas) em `banco-de-perguntas.md` |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Mudanças | revisão de precisão (arquiteto), 2026-12-04 · exemplo trocado por um genérico (decisão do dono), 2026-12-04: seção 5 virou um exemplo genérico de servidor (conta excluída, cópias derivadas, minimização e prazo de retenção) · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): o que protege o servidor rodando (credencial por serviço, vida curta, acesso por linha, cifra de campo) e a chave de serviço vazada; inventário de cópias por categoria de dado, eventos com identificador e backup que vence e reaplica exclusões; bloco novo "Com a IA"; teste 3 vira cenário; exercício 3 por categoria · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto, objetivos O1–O7 e banco de 16 perguntas em `banco-de-perguntas.md`; seção "Para aprofundar" A1–A6 (conferir a exposição do banco e ler `0.0.0.0/0`, ler uma permissão com asterisco e credencial de papel, segredo vazado no git se troca, caso Capital One 2019, conta da amplificação no ataque ao GitHub 2018, inventário por categoria com a conta do prazo); ponteiros no teste; narração inalterada |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o quadro do clone. Um tile genérico de robô na internet faz uma varredura: setas tocam cada peça. Três delas respondem, na cor de alerta: o **Banco de dados** ("porta 5432 aberta"), um **Servidor (API)** e o painel de administração. Rótulo: "senha forte e HTTPS em tudo".

**NARRAÇÃO:**
O seu clone tem senha forte, HTTPS e autorização em cada rota. Mesmo assim, um robô na internet acha a porta do seu banco aberta e começa a testar senhas.
O módulo quatro cuidou de quem chama a API. Esta aula cuida do terreno em volta: **a rede, a borda e o disco**.

### 2. A rede: muralhas e um portão só (≈ 1 min 15 s)

**TELA:** um castelo visto de cima. A muralha externa é a **rede privada**. O único portão é o **Balanceador**, com o rótulo "único IP público". Dentro, os **Servidor (API)** numa área e o **Banco de dados** numa área mais interna, cada área com a sua cerca. Setas permitidas: Balanceador → Servidor; Servidor → Banco, porta 5432. Qualquer outra seta é bloqueada com ✗. No canto, uma porta pequena "acesso administrativo (VPN)". Embaixo, um cofre com o rótulo "segredos".

**NARRAÇÃO:**
A primeira defesa é a rede. Na nuvem, você cria uma **rede privada** só sua. Dentro dela, servidores e banco **não têm endereço público**. Ninguém na internet consegue nem tentar falar com eles.
O único portão é o balanceador. Ele tem o endereço público, recebe os pedidos e repassa para dentro.
Depois, cada peça ganha **regras de acesso**: o banco aceita conexão só dos servidores da API, e só na porta do banco. O servidor aceita só do balanceador. Tudo o que não está na lista é negado. É o princípio do **menor privilégio**, aplicado à rede.
E quem administra entra por uma porta separada, como uma VPN, nunca por um painel aberto na internet.
Os **segredos**, como senhas de banco e chaves de API, ficam num **cofre de segredos** do provedor. Não no código, não no repositório, não no mesmo banco que eles protegem.

### 3. A borda: WAF, DDoS e a sala de espera (≈ 1 min 20 s)

**TELA:** na frente do portão, uma camada larga com o rótulo **borda**. Uma enxurrada de pontos chega de todos os lados, com o título "DDoS". Os pontos volumosos se dissolvem na borda. Os pontos que parecem pedidos normais passam por um filtro com o rótulo **WAF** e vários são barrados. Depois, um quadro separado: uma **Fila** de tiles de usuários, com posições sorteadas, liberando lotes de "100" (valores de exemplo) para dentro do castelo.

**NARRAÇÃO:**
Antes do portão fica a **borda**.
Um **ataque de negação de serviço distribuído**, o DDoS, tenta derrubar o sistema por volume: milhares de máquinas mandando tráfego ao mesmo tempo. Em fevereiro de dois mil e dezoito, o GitHub recebeu um ataque de cerca de um vírgula três terabits por segundo. Ficou fora por poucos minutos, até um serviço de mitigação desviar o tráfego e absorver o volume.
Ninguém aguenta isso com os próprios servidores. A defesa é a borda do provedor, ou uma CDN, espalhada pelo mundo, que absorve o volume antes de ele chegar até você.
Os ataques mais espertos parecem pedidos normais. Para esses entra o **WAF**, um firewall de aplicação: ele lê cada pedido e barra padrões de ataque conhecidos, como injeção de SQL, além de limitar quantos pedidos cada origem faz por minuto.
E, para picos legítimos e cheios de robôs, existe a **sala de espera virtual**. Na venda de ingressos de um show grande, milhões de pessoas disputam poucos ingressos. A sala segura todo mundo do lado de fora, sorteia as posições e deixa entrar em lotes. O impacto cai na sala, não no seu sistema. E o sorteio tira a vantagem de quem tem robô ou mora perto do servidor.

### 4. O disco: criptografia em repouso, e o que protege o servidor ligado (≈ 1 min 15 s)

**TELA:** lado a lado, dois tiles de servidor. À esquerda, "desligado": o disco com um cadeado e a chave guardada fora, num cofre. À direita, "rodando": o mesmo disco, mas a chave está dentro da memória do servidor, e um tile de invasor dentro do servidor lê os dados com ✗ na cor de alerta. Um cartão ao lado: "chave de serviço do banco vazada: a cifra do disco não ajuda". Depois, quatro camadas se fecham em volta do servidor rodando: "credencial própria por serviço, só com o necessário" · "credenciais de vida curta" · "regras de acesso por linha no banco" · "campo sensível cifrado, chave no serviço de chaves, cada uso registrado".

**NARRAÇÃO:**
A última camada é a **criptografia em repouso**: o disco, o banco e os backups gravados cifrados, com as chaves num serviço de chaves do provedor.
Ela protege contra o disco roubado, o backup que vazou, a mídia descartada.
Mas repare no que ela **não** protege. Com o servidor rodando, a chave está carregada e o dado é legível. Quem invade o servidor ligado lê tudo, como o próprio sistema lê. E uma chave de serviço do banco que vaze lê tudo também: a cifra do disco não ajuda em nada.
Então, o que protege o sistema rodando? Outras camadas. Cada serviço com uma credencial própria, que alcança só o que ele precisa: a API não usa a senha-mestra do banco. Credenciais de vida curta, que vencem sozinhas. Regras de acesso por linha, no próprio banco. E, para os campos mais sensíveis, cifra no próprio campo, com a chave num serviço de chaves que registra cada uso. Um invasor dentro da API passa a ver só o que a API podia ver, e deixa rastro.

### 5. Da prática: a conta apagada que continua por aí (≈ 1 min 30 s)

**TELA:** um tile de cliente com o botão "excluir conta". No **Banco de dados**, a linha do cliente some e fica tracejada. Em volta, cinco tiles continuam acesos, cada um com o mesmo e-mail de exemplo: **backup da noite**, **logs da aplicação**, **Cache**, **índice de busca** e **exportação para análise**. Depois, uma tabela simples ao lado, agora por categoria de dado: linhas "contato", "documento", "financeiro", "saúde (sensível)"; colunas "onde é copiado" · "por quanto tempo" · "como se apaga dali" (valores de exemplo: backup 30 dias, logs 15 dias, cache 1 hora). Dois cartões embaixo: um evento "pedido 8812 criado" com ✓ ao lado de um evento com nome e endereço do cliente com ✗; e um backup com o rótulo "vence pelo prazo · ao restaurar, reaplicar as exclusões".

**NARRAÇÃO:**
Um caso comum em qualquer servidor. Um cliente pede para excluir a conta. Você apaga a linha dele no banco e acha que acabou.
Mas o dado dele continua no backup da noite, nos logs da aplicação, no cache, no índice de busca e na exportação que foi para a ferramenta de análise. Cada uma dessas cópias foi criada pelo próprio sistema, sem ninguém decidir guardar.
Esse problema tem nome: **proliferação de cópias derivadas**. E cada cópia é mais um lugar de onde o dado pode vazar.
A defesa tem outro nome: **minimização**, como diz a LGPD, coletar só o necessário. O que você não coleta não se espalha por logs, caches e backups.
E, para o que você precisa coletar, mantenha uma lista de onde cada dado é copiado, com um prazo de retenção para cada lugar.
Faça essa lista por **categoria de dado**, não por tabela: contato, documento, financeiro e os dados sensíveis, como os de saúde. Para cada categoria: onde ela é copiada, por quanto tempo fica e como se apaga dali.
Dois cuidados práticos. Eventos e logs carregam o identificador, não o conteúdo: "pedido oito mil oitocentos e doze criado", e não o nome e o endereço do cliente. E backup não se edita: ele vence pelo prazo de retenção, e quem restaura um backup antigo reaplica a lista de exclusões feitas depois dele.

### 6. O que você abre mão (≈ 30 s)

**TELA:** uma balança. Num prato, "acesso por VPN", "regras para manter", "WAF bloqueando um cliente legítimo". No outro, "banco invisível na internet", "ataque absorvido na borda", "disco roubado inútil".

**NARRAÇÃO:**
O custo: depurar fica mais trabalhoso, porque nada está aberto. As regras de rede precisam ser mantidas. O WAF às vezes barra um cliente legítimo e precisa de ajuste. E a mitigação de ataques grandes custa dinheiro.
Em troca, a maior parte dos ataques nem chega a tocar no seu sistema.

### 7. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA": "monte o inventário de cópias por categoria de dado e revise as regras de rede". Ao lado, um cartão "confira", com três itens: "log com o pedido inteiro, dados pessoais e tokens? ✗" · "regra de rede aberta para qualquer endereço, 'só para testar'? ✗" · "permissão com asterisco, acesso a tudo? ✗".

**NARRAÇÃO:**
Com a IA, peça o inventário de cópias por categoria de dado e uma revisão das regras de rede. E confira três erros frequentes no código e na configuração gerados.
O log que grava o pedido inteiro, com dados pessoais e tokens.
A regra de rede aberta para qualquer endereço, "só para testar", que fica.
E a permissão com asterisco, que dá ao serviço acesso a tudo, o contrário do menor privilégio.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um portão público só, a borda absorvendo o volume, segredos no cofre e dados cifrados. E guarde menos, porque cada cópia é mais um lugar para vazar.
Na próxima aula: as peças que todo desenho de microsserviços tem.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. No desenho do clone, que peça deve ter endereço público? E o banco, aceita conexão de quem? (→ §2, A1)
2. O banco é cifrado em repouso. Um invasor entra no servidor da API, que está rodando. A criptografia em repouso protege os dados nesse caso? Por quê? (→ §4, A4)
3. Um cliente pede a exclusão da conta e você apaga a linha dele no banco. Onde o dado dele provavelmente continua, o que você faz com cada lugar (inclusive o backup), e o que teria evitado parte do problema desde o começo? (→ §5, A6)

<details><summary>Respostas</summary>

1. Só o balanceador. O banco aceita conexão apenas dos servidores da API, e só na porta do banco; servidores e banco ficam numa rede privada, sem endereço público (§2; como conferir, A1).
2. Não. Com o sistema rodando, a chave está carregada e o dado é legível para quem está dentro. A criptografia em repouso protege disco roubado, backup vazado e mídia descartada. Contra o invasor dentro do servidor ligado, valem outras camadas: credencial própria por serviço com só o necessário, credenciais de vida curta, regras de acesso por linha no banco e cifra nos campos mais sensíveis, com a chave num serviço que registra cada uso (§4; o caso Capital One, A4).
3. Continua nas cópias derivadas: logs, cache, índice de busca, exportações para análise, payloads de eventos e backups. Pelo inventário por categoria de dado, cada lugar tem um caminho: apagar no índice e no cache, esperar o prazo curto dos logs (ou apagar), pedir a exclusão na ferramenta de análise; o backup não se edita, vence pelo prazo de retenção, e quem restaurar reaplica a lista de exclusões. Desde o começo: minimização (LGPD, art. 6º, III, coletar só o necessário) e eventos e logs com identificadores, não com o conteúdo. A proliferação de cópias derivadas é o problema; a minimização e o inventário são as defesas (§5; o inventário de exemplo e a conta do prazo, A6).
</details>

---

## Exercício (≈ 20 min, fora do vídeo)

Use o desenho do seu projeto-espinha (ou da loja do aluno).

1. Desenhe a **rede**: o que tem endereço público (idealmente só o balanceador) e o que fica na rede privada. Escreva a regra de acesso de cada peça ("aceita só de…, na porta…").
2. Liste os **segredos** do projeto e onde cada um está hoje. Mova para um cofre o que estiver no código ou no repositório.
3. Faça um **inventário de cópias por categoria de dado**: para cada categoria pessoal do projeto (contato, documento, financeiro), liste todos os lugares onde ela vai parar (banco, logs, cache, fila e payloads de eventos, backup, planilha exportada), por quanto tempo fica e como se apaga dali. Risque os lugares que não precisam dela e troque o conteúdo por um identificador onde der.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para procurar no código onde dados pessoais são escritos em logs. Confira cada caso e decida: mascarar, remover ou manter com motivo registrado.

## Frase-resumo

> **Um portão público só, a borda absorvendo o volume, segredos no cofre, dados cifrados. E guarde menos: cada cópia é mais um lugar para vazar.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Rede privada (VPC) | rede isolada na nuvem em que as peças não têm endereço público |
| Regra de acesso (grupo de segurança) | lista de quem pode falar com uma peça, e em que porta; o resto é negado |
| Menor privilégio | cada peça e cada pessoa recebe só o acesso de que precisa |
| VPN | túnel cifrado para quem administra entrar na rede privada |
| Cofre de segredos | serviço que guarda senhas e chaves, com acesso controlado e registrado |
| DDoS | ataque que tenta derrubar o sistema por volume, vindo de muitas máquinas |
| WAF | firewall de aplicação: lê cada pedido HTTP e barra padrões de ataque |
| Sala de espera virtual | fila na borda que segura o pico e libera usuários em lotes |
| Criptografia em repouso | dados gravados cifrados no disco, no banco e nos backups |
| Minimização de dados | coletar só o necessário para a finalidade (LGPD, art. 6º, III) |
| Cópia derivada | cópia de um dado em log, cache, índice de busca, exportação ou backup |
| Inventário de cópias por categoria | lista, para cada categoria de dado (contato, documento, financeiro, sensível), de onde ela é copiada, por quanto tempo e como se apaga |
| Credencial de vida curta | credencial que vence sozinha em minutos ou horas, para que um vazamento valha pouco |
| Cifra de campo | um campo sensível cifrado pela aplicação, com a chave fora do banco; continua protegido mesmo com o banco aberto |
| `0.0.0.0/0` | origem que quer dizer "qualquer endereço IPv4 da internet" numa regra de acesso (A1) |
| Papel (*role*) | identidade que um serviço assume para receber credenciais temporárias, em vez de guardar uma chave fixa (A2) |
| Amplificação | ataque em que pedidos pequenos a servidores de terceiros viram respostas grandes enviadas à vítima (A5) |
| Trocar o segredo (rotacionar) | gerar senha ou chave nova e invalidar a antiga; a resposta a um segredo vazado (A3) |

## Para aprofundar (leitura, fora do vídeo)

> Leitura para depois do vídeo. Cada item ensina algo que o teste, o exercício e o banco de perguntas podem cobrar.

**A1 · Como conferir se o banco está exposto.** Três lugares, do mais rápido ao mais completo.
- **A regra de acesso da peça.** Na AWS, o grupo de segurança do banco tem regras de entrada (*inbound*) com três campos: protocolo/porta, origem e descrição. Leia cada linha. `TCP 5432 · origem sg-api` (o grupo dos servidores da API) está certo. `TCP 5432 · origem 0.0.0.0/0` quer dizer **qualquer endereço da internet**: é a porta aberta da abertura da aula. (`::/0` é o mesmo para endereços IPv6.)
- **A opção de acesso público do banco gerenciado.** No RDS, a opção *Publicly accessible* diz se o banco recebe um endereço público. Para o banco da aplicação, ela fica desligada.
- **O teste de fora.** De uma rede de fora (a sua casa), tente conectar no endereço do banco: `psql -h <endereço> -U app`. O resultado certo é **não conseguir nem chegar** (tempo esgotado), e não "senha incorreta". "Senha incorreta" quer dizer que a porta está aberta e só a senha está segurando.

**A2 · Ler uma permissão: o asterisco.** Na nuvem, as permissões são documentos com "quem pode fazer o quê, em qual recurso". Compare:
```json
{"Effect": "Allow", "Action": "s3:*", "Resource": "*"}
{"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"], "Resource": "arn:aws:s3:::loja-fotos/miniaturas/*"}
```
O primeiro deixa o serviço fazer **qualquer** ação (`s3:*`, inclusive apagar e mudar permissões) em **qualquer** balde da conta (`"*"`). O segundo deixa só ler e gravar arquivos dentro de `miniaturas/` de um balde. Se a credencial do serviço vazar, o primeiro entrega a conta inteira; o segundo, uma pasta. O menor privilégio se lê nesses dois campos: `Action` e `Resource`.
Credencial de vida curta, na prática: em vez de uma chave fixa guardada no servidor, o serviço assume um **papel** (*role*) e recebe credenciais temporárias, que vencem sozinhas (na AWS, por padrão em uma hora) e são renovadas automaticamente.

**A3 · Segredos: onde ficam e o que fazer quando vazam.** Os cofres de segredos dos provedores são o AWS Secrets Manager, o Google Secret Manager e o Azure Key Vault; os serviços de chaves de criptografia são o AWS KMS, o Cloud KMS e, de novo, o Key Vault. A aplicação busca o segredo no cofre quando liga, com a própria credencial, e o acesso fica registrado.
Se um segredo foi parar no repositório, apagar o arquivo **não resolve**: ele continua no histórico do git, em toda cópia que alguém já baixou. A resposta certa é **trocar o segredo** (gerar uma senha ou chave nova e invalidar a antiga) e, só depois, limpar o histórico se for o caso. Existem ferramentas que procuram segredos no código e no histórico (o *gitleaks*, por exemplo), que podem rodar antes de cada envio.

**A4 · Caso real: o servidor rodando e a permissão larga (Capital One, 2019).** Em julho de 2019, o banco americano Capital One divulgou que uma invasora havia copiado dados de cerca de 100 milhões de pessoas nos Estados Unidos e 6 milhões no Canadá, guardados em baldes de armazenamento na nuvem [números segundo a empresa]. Pelo que foi tornado público no processo, o caminho combinou duas falhas desta aula: um WAF mal configurado permitiu que um pedido de fora fizesse o servidor buscar, por dentro, as credenciais temporárias do papel daquele servidor; e esse papel tinha permissão para listar e ler muito mais baldes do que precisava. Os dados estavam cifrados em repouso, e isso não ajudou: quem lia com a credencial do servidor lia como o próprio sistema (§4). A lição tem duas partes: menor privilégio na permissão (A2) e a criptografia em repouso não protege o servidor rodando.

**A5 · A conta do DDoS por amplificação (GitHub, 28/02/2018).** O ataque ao GitHub chegou a cerca de 1,35 terabits por segundo e usou **amplificação**: o atacante manda um pedido pequeno a servidores mal configurados da internet (no caso, servidores *memcached* abertos), fingindo ser o endereço da vítima, e esses servidores mandam respostas muito maiores para a vítima. Pesquisadores da Cloudflare mediram, naquele ano, fatores de amplificação de até cerca de 51 mil vezes com *memcached*. A conta mostra por que ninguém aguenta sozinho: com fator de 10 mil, um atacante que envia 100 megabits por segundo de pedidos gera 100 × 10.000 = 1.000.000 megabits por segundo, 1 terabit por segundo. O GitHub ficou fora por poucos minutos, até o tráfego ser desviado para o serviço de mitigação que contratava, segundo o relatório público da empresa.

**A6 · O inventário por categoria, com a conta do prazo.** Um exemplo para a categoria "contato" (e-mail e telefone) da loja:

| Onde é copiada | Por quanto tempo | Como se apaga dali |
|---|---|---|
| banco (fonte) | enquanto a conta existir | apagar a linha |
| cache | 1 hora | vence sozinho (ou apagar a chave) |
| índice de busca de clientes | até ser apagado | marca de exclusão no consumidor (aula 13.1) |
| logs da aplicação | 15 dias | vence sozinho; melhor: não gravar o e-mail |
| exportação para análise | 90 dias | pedido de exclusão na ferramenta |
| backup | 30 dias | vence; ao restaurar, reaplicar exclusões |

A pergunta "quando a exclusão está completa?" tem uma conta: é o **maior prazo** entre as cópias que não se apagam na hora. Aqui, 90 dias, por causa da exportação. Se o prazo prometido ao cliente é menor, ou a exportação passa a levar só identificadores, ou ela ganha um caminho de exclusão imediato. O prazo de guarda que a lei exige para cada categoria é decisão do jurídico (LGPD, art. 16).
