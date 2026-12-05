# Aula 4.2 — HTTPS e TLS

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Segurança básica (todo sistema precisa) |
| Duração-alvo | ~5,2 min de narração (≈ 907 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno explica o que a criptografia em trânsito protege (sigilo, integridade e a identidade do servidor) e o que ela não protege (o dado antes e depois do caminho, os metadados e a honestidade do site). Sabe que a renovação do certificado precisa ser automática e que desligar a verificação derruba a garantia de identidade. |
| Pré-requisito | Aula 1.5 (IP, DNS, TCP) e aula 1.6 (HTTP) · Aula 4.1 |
| Fontes (internas, não narradas) | S3 L03 48:30–51:00 · S3 insight I1-34 · RFC 9110 (HTTP semântica, esquema https) · RFC 8446 (TLS 1.3: handshake de uma ida e volta, propriedades de segurança) · RFC 6797 (HSTS) · MDN "Transport Layer Security" e "Strict-Transport-Security" · fecho da seção 7: exemplo genérico nosso (notebook ou servidor com disco cifrado, desligado × ligado e desbloqueado; volta na 14.4) · CA/Browser Forum, Baseline Requirements (ballot SC-081: validade máxima de 200 dias a partir de 15/03/2026, 100 dias a partir de 15/03/2027, 47 dias a partir de 15/03/2029) · OWASP (certificate pinning: risco de quebra na rotação) |
| Aplicação de referência | app de banco no Wi-Fi público, real (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v1, rascunho para o primeiro aluno testar |
| Mudanças | v1 (2026-12-04): novo fecho de 30 s "e o dado parado?": a cifra do dado guardado só protege enquanto a chave não está carregada na memória (servidor desligado × rodando) · exemplo trocado por um genérico (decisão do dono), 2026-12-04: o fecho usa um notebook ou servidor genérico com disco cifrado · revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): custo da fixação de certificado (quebra na troca); validade máxima caindo (200 → 100 → 47 dias) e renovação automática obrigatória; "Da prática" ganha o servidor como cliente (TLS também nas chamadas de saída); bloco novo "Com a IA" (desligar a verificação de certificado como "correção"); pergunta 1 virou cenário |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** a peça **Cliente**, desenhada como um celular com o rótulo "app do banco", ligado a um ícone de Wi-Fi com o rótulo "Wi-Fi do café". Entre o Wi-Fi e o **Servidor (API)** do banco, o caminho passa por várias caixas cinza: "roteador", "provedor", "outra rede".

**NARRAÇÃO:**
Você está num café, no Wi-Fi aberto, e abre o app do banco para fazer um Pix.
Entre o seu celular e o servidor do banco, o seu pedido passa pelo roteador do café, pelo provedor de internet e por várias outras redes que você não conhece.
Qualquer uma delas consegue ler a sua senha? Consegue mudar o valor do Pix? E o que ela ainda consegue ver?

### 2. Sem proteção: HTTP puro (≈ 15 s)

**TELA:** o pedido (ponto amarelo) sai do celular como um cartão aberto: "senha: 123456 · valor: R$ 50" (valores de exemplo). Em cada caixa cinza do caminho, um olho aparece e lê o cartão. Na última caixa, uma mão na cor de alerta troca "R$ 50" por "R$ 500".

**NARRAÇÃO:**
No HTTP puro, o pedido viaja como um cartão-postal. Todo mundo no caminho lê o que está escrito.
E pior: quem está no meio pode **alterar** o conteúdo antes de entregar. Esse ataque tem nome: **homem no meio**, em inglês *man-in-the-middle*.

### 3. O conceito: o que o TLS garante (≈ 1 min 15 s)

**TELA:** o cartão entra num envelope lacrado com um cadeado. O caminho agora mostra o envelope fechado passando pelas caixas cinza. Três selos aparecem ao lado, um por vez: "Sigilo", "Integridade", "Identidade do servidor".

**NARRAÇÃO:**
O **HTTPS** é o mesmo HTTP, só que viajando dentro de um túnel protegido pelo **TLS**, a sigla de *Transport Layer Security*.
O TLS garante três coisas.
**Sigilo**: o conteúdo vai cifrado. Quem está no caminho vê bytes embaralhados.
**Integridade**: se alguém mexer em um único byte, o destino percebe e encerra a conexão.
**Identidade do servidor**: antes de mandar qualquer dado, o app confere um **certificado digital**. É um documento que diz "este servidor responde pelo nome do banco", assinado por uma **autoridade certificadora** em que o seu aparelho já confia. Se o certificado não bate com o nome, a conexão para.
Como isso começa? Com uma conversa rápida chamada **handshake**. Na versão atual, o TLS um ponto três, basta uma ida e volta: o cliente confere o certificado e os dois lados combinam uma chave nova, só daquela conexão. Daí em diante, tudo é cifrado com essa chave.
Alguns apps de banco vão um passo além: só aceitam um certificado específico, definido de antemão dentro do próprio app. Isso se chama **fixação de certificado**, em inglês *pinning*. Tem um preço: quando o certificado é trocado, quem não atualizou o app fica sem acesso. Por isso, os sites deixaram de usar, e os apps que usam planejam a troca com antecedência.

### 4. O que o TLS não protege (≈ 50 s)

**TELA:** o envelope chega ao servidor e é aberto. Em volta, quatro cartões com borda na cor de alerta aparecem um por vez: "o dado guardado no servidor", "o celular infectado", "quem conversa com quem, e quando", "o site falso com cadeado".

**NARRAÇÃO:**
Agora a parte que mais gente erra: o que o TLS **não** protege.
Ele protege o dado **no caminho**. Quando o dado chega ao servidor, o envelope é aberto. Se o banco de dados vazar, o TLS não ajuda; isso é trabalho de outra camada, como a criptografia do dado guardado e um bom controle de acesso.
Ele também não protege o aparelho. Um celular com programa malicioso lê o dado antes de ele entrar no envelope.
Ele não esconde tudo. Quem está no caminho ainda vê o endereço do servidor, a hora, o tamanho do tráfego e, em geral, o nome do site.
E o cadeado não quer dizer que o site é honesto. Quer dizer só que você fala, de forma privada, com o dono daquele endereço. Um site falso, com um endereço parecido, também pode ter cadeado.

### 5. O que você abre mão (≈ 40 s)

**TELA:** uma balança. No prato "o que eu pago", três rótulos pequenos: "1 ida e volta a mais", "certificado para renovar", "um pouco de processamento". No prato "o que eu ganho", um rótulo grande: "o caminho deixa de ser um risco". A balança pende para o ganho. Depois, uma régua de validade máxima de certificado encolhendo em três passos: "398 dias" → "200 dias (2026)" → "100 dias (2027)" → "47 dias (2029)", com o rótulo "renovação automática".

**NARRAÇÃO:**
O custo existe, mas é pequeno. A conexão ganha uma ida e volta a mais no começo. O servidor gasta um pouco de processamento para cifrar.
E alguém precisa cuidar dos certificados: eles vencem. Um certificado vencido derruba o acesso de todo mundo de uma vez, e isso já tirou do ar serviços grandes.
E o prazo está encurtando de propósito. Pelas regras do setor, a validade máxima caiu para duzentos dias em dois mil e vinte e seis e vai chegar a quarenta e sete dias em dois mil e vinte e nove. Renovar na mão deixou de ser opção: a renovação precisa ser automática, e monitorada.

### 6. Da prática (≈ 50 s)

**TELA:** o diagrama: Cliente → envelope lacrado → uma caixa "entrada da rede" → Servidor (API) → Banco de dados. Depois da caixa "entrada da rede", o envelope vira cartão aberto, e o trecho é marcado com um contorno na cor de alerta.

**NARRAÇÃO:**
Um conselho de quem trabalha com isso: hoje não existe motivo para um sistema na web sem HTTPS. Certificados gratuitos e renovados de forma automática existem há anos.
E um ponto de arquitetura: pergunte **onde o TLS termina**. Em muitos sistemas, o envelope é aberto na entrada da rede, e dali para dentro o tráfego segue aberto.
Na nossa opinião, a regra mais segura é cifrar também por dentro, porque a rede interna não é tão confiável quanto parece.
E lembre que o seu servidor também é cliente. Quando ele chama o gateway de pagamento, outra API ou o banco de dados em outra máquina, esse caminho também precisa de TLS, com o certificado conferido.
Para sites, há um cabeçalho chamado **HSTS** que avisa ao navegador: "aqui, só HTTPS, sempre". Assim ninguém consegue rebaixar a conexão para o HTTP puro.

### 7. E o dado parado? (≈ 30 s)

**TELA:** dois tiles lado a lado, mesmo desenho, só um detalhe muda. À esquerda, "desligado": a peça **Banco de dados** com um cadeado fechado e a chave **fora**, num cofre ao lado. À direita, "rodando": o mesmo Banco de dados, e a chave **dentro** de um retângulo "memória", com o cadeado aberto. Abaixo, uma seta aponta para "módulo 14".

**NARRAÇÃO:**
Uma última fronteira. Cifrar o dado **guardado** também tem limite. Pense num notebook ou num servidor com o disco inteiro cifrado. Desligado, ele está protegido: quem rouba o disco só vê dados embaralhados.
Mas, depois que ele é ligado e desbloqueado, a chave fica carregada na memória. Quem consegue entrar na máquina ligada lê os dados, como o próprio sistema lê. A cifra protege o disco roubado, não a máquina rodando. Isso volta no módulo catorze.

### 8. Com a IA (≈ 30 s)

**TELA:** um console genérico com o erro "certificado não confiável" na cor de alerta. Um cartão "sugestão da IA" mostra três formas genéricas da mesma ideia, cada uma com ✗: `verify=False`, `rejectUnauthorized: false`, `curl -k`, e o rótulo "conferência de identidade desligada". Ao lado, um cartão "confira" com o caminho certo, com ✓: "o nome bate com o certificado?", "a cadeia da autoridade está instalada?", "o relógio da máquina está certo?".

**NARRAÇÃO:**
Quando aparece um erro de certificado, a correção mais rápida que a IA costuma sugerir é desligar a conferência. O erro some, e junto some uma das três garantias: você passa a aceitar qualquer servidor, inclusive o homem no meio.
Não aceite essa correção, nem "só para testar", porque ela costuma ir para produção.
Peça à IA a causa do erro: o nome que não bate, a autoridade que falta instalar, o relógio errado da máquina. E corrija a causa.

### 9. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o TLS protege o dado no caminho, com sigilo, integridade e a identidade do servidor. Antes e depois do caminho, a proteção é outra.
Na próxima aula: como guardar senhas e como o sistema lembra que você já fez login.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um colega cola na configuração do serviço de pagamento a opção que desliga a verificação de certificado, "porque estava dando erro". O que continua protegido e o que deixa de estar? O que você pediria para ele investigar?
2. Um banco de dados com as informações dos clientes vazou. O sistema usava HTTPS em tudo. Por que o HTTPS não evitou o vazamento?
3. Um site mostra o cadeado na barra do navegador. Isso garante que o site é de quem você pensa? O que o cadeado garante de fato?

<details><summary>Respostas</summary>

1. A conexão continua cifrada, mas cai a garantia de identidade do servidor: qualquer um no caminho pode se passar pelo gateway e ler ou alterar tudo, porque o sigilo com o servidor errado não protege nada. Investigar a causa do erro: o nome do certificado, a cadeia da autoridade certificadora, o relógio da máquina.
2. Porque o HTTPS protege o dado só no caminho. Guardado no servidor, o dado depende de outras camadas: controle de acesso, criptografia do dado guardado, segurança do próprio servidor.
3. Não. Garante que a conexão é privada e que você fala com o dono daquele endereço. Um site falso com endereço parecido também pode ter cadeado.
</details>

---

## Exercício (≈ 10 min, fora do vídeo)

1. Abra um site que você usa (o do seu banco, por exemplo) no navegador do computador e clique no cadeado ao lado do endereço. Anote: **para qual nome** o certificado foi emitido, **quem emitiu** (a autoridade certificadora) e **até quando** ele vale.
2. No cenário do Wi-Fi do café, faça duas listas: o que o dono do Wi-Fi **consegue ver** quando você usa o app do banco, e o que ele **não consegue ver**.
3. Pense num sistema com app, servidor e banco de dados. Marque no desenho onde o TLS protege e onde o dado precisa de **outra** proteção.

Bônus, com a sua IA: peça ao Claude Code, ou à IA que você usa, para explicar o que aparece no certificado que você abriu no item 1. Depois confira a explicação com o que você vê na tela: os nomes e as datas batem?

## Frase-resumo

> **O TLS protege o dado no caminho: sigilo, integridade e a identidade do servidor. Antes e depois do caminho, a proteção é outra.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| HTTPS | o HTTP viajando dentro de uma conexão protegida pelo TLS |
| TLS (*Transport Layer Security*) | o protocolo que cifra a conexão, protege contra alteração e prova a identidade do servidor |
| Criptografia em trânsito | proteger o dado enquanto ele viaja pela rede |
| Homem no meio (*man-in-the-middle*) | ataque de quem fica no caminho e lê ou altera o que passa |
| Certificado digital | documento que liga um nome (ex.: o endereço do banco) a uma chave, assinado por uma autoridade certificadora |
| Autoridade certificadora | entidade em que o aparelho confia e que assina certificados |
| Fixação de certificado (*pinning*) | o app aceita só um certificado (ou chave) específico, definido de antemão |
| Handshake | a conversa inicial em que cliente e servidor conferem o certificado e combinam a chave da conexão |
| Onde o TLS termina | o ponto em que a conexão cifrada é aberta; dali em diante o dado precisa de outra proteção |
| HSTS | cabeçalho que manda o navegador usar só HTTPS naquele site |
| Renovação automática de certificado | o servidor pede e instala um certificado novo antes do vencimento, sem ação humana; obrigatória com validades curtas |
| Criptografia do dado guardado (*em repouso*) | cifrar o dado no disco; protege o disco levado embora, não o sistema que está rodando com a chave carregada |
