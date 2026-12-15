# Banco de perguntas — Aula 4.2 — HTTPS e TLS

> Documentação interna (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 4.2 da `GRADE.md` ("explicar o que a criptografia em trânsito protege e o que ela não protege") e com a ficha do módulo.

**1. Conceitos**
- HTTP puro como cartão-postal; homem no meio (ler e alterar) → §2
- HTTPS = HTTP dentro do TLS → §3
- as três garantias: sigilo, integridade, identidade do servidor → §3
- certificado digital e autoridade certificadora → §3
- cadeia de confiança (raiz, intermediária, folha) → A2
- handshake; chave nova por conexão → §3
- fixação de certificado (*pinning*) → §3
- onde o TLS termina; TLS por dentro e nas chamadas de saída → §6
- HSTS (e o limite da primeira visita; pré-carga) → §6, A4
- criptografia do dado guardado e o limite da máquina ligada → §8

**2. Números e contas**
- idas e voltas: HTTPS 3 × RTT na conexão nova (TCP + TLS 1.3 + HTTP), HTTP 2 × RTT, TLS 1.2 +2 → A3 (usa aula 1.7 §3)
- custo por conexão, não por requisição → A3
- validade máxima: 398 → 200 dias (15/03/2026) → 100 (2027) → 47 (2029) → §5
- `max-age=31536000` = 365 dias → A4

**3. Como fazer**
- abrir e ler o certificado no navegador (nome, emissor, validade) → A1
- ler a saída de `curl -v` (versão do TLS, subject/SAN, datas, issuer, "verify ok") → A1
- investigar erro de certificado pela causa (nome, cadeia, relógio), nunca desligando a conferência → §9, A2
- renovar com ACME e monitorar o vencimento → §5, A6
- configurar HSTS → A4

**4. Julgamento**
- pinning: ganho × quebra na troca; sites abandonaram → §3
- cifrar também dentro da rede (opinião marcada) → §6
- custo pequeno × ganho grande → §5, A3
- renovação na mão deixou de ser opção → §5, A6

**5. Crenças erradas (e o que as refuta)**
- "cadeado = site honesto" → site falso com endereço parecido também tem cadeado (§4)
- "HTTPS protege o banco de dados" → o envelope é aberto no servidor; o vazamento do banco não passa pelo caminho (§4)
- "com HTTPS ninguém sabe que site eu visito" → IP, DNS e SNI (§4, A5)
- "desligar a verificação só para testar não faz mal" → cai a identidade do servidor e a opção costuma ir para produção (A1, §9)
- "a conexão continua cifrada, então está seguro" → sigilo com o servidor errado não protege nada (§9, teste 1)
- "HTTPS deixa o site lento" → 1 ida e volta a mais por conexão (§5, A3)
- "com HSTS, nem a primeira visita pode ser rebaixada" → só com pré-carga (A4)
- "disco cifrado protege o servidor ligado" → a chave está na memória (§8)

**6. Casos reais**
- CA/Browser Forum, ballot SC-081 (validade máxima: 200 dias a partir de 15/03/2026, 100 a partir de 15/03/2027, 47 a partir de 15/03/2029) → §5
- protocolo ACME (RFC 8555) e autoridades gratuitas desde 2015 → §6, A6
- TLS 1.3 (RFC 8446): uma ida e volta no aperto de mão → §3, A3
- incidentes de certificado vencido com marca: não usados (decisão do dono de 2026-12-04: exemplos genéricos; a §5 diz só "já tirou do ar serviços grandes")

**7. Ligações**
- vem de: aula 1.5 (IP, DNS, TCP), aula 1.6 (HTTP), aula 1.7 §3 (idas e voltas na conexão nova), aula 4.1 (credencial que viaja a cada pedido)
- vai para: 4.3 (cookie `Secure` só viaja por HTTPS), 4.4 (origem inclui o esquema https); dado guardado volta no módulo 14
- confunde-se com: criptografia em trânsito × em repouso; cifrar × assinar; cadeado × confiança no dono do site

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar as três garantias do TLS e como o certificado prova a identidade do servidor;
- **O2** diferenciar o que o TLS protege do que ele não protege (dado guardado, aparelho, metadados, honestidade do site);
- **O3** encontrar e ler o certificado de um site (navegador e `curl -v`) e interpretar um erro de certificado pela causa;
- **O4** calcular o custo em tempo do HTTPS a partir da ida e volta;
- **O5** decidir sobre operação de certificados: renovação automática, pinning, HSTS e TLS nas chamadas internas e de saída;
- **O6** criticar a "correção" de desligar a verificação de certificado.

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar.

**B1 · O1 · explicar · → §3**
Explique com suas palavras para que serve o certificado na conexão. O que aconteceria se ele não existisse e só houvesse cifra?
- *Gabarito:* o certificado prova que o servidor responde por aquele nome, porque foi assinado por uma autoridade em que o aparelho confia. Sem ele, a conexão seria cifrada, mas com quem? Um homem no meio poderia se apresentar como o banco, combinar a chave com você e ler tudo.
- *Erro típico:* "o certificado é o que cifra". Quem cifra é a chave combinada no handshake; o certificado prova a identidade.

**B2 · O1 · explicar · → §3**
No meio do caminho, alguém troca um byte do pedido cifrado. O que acontece, e qual das três garantias agiu?
- *Gabarito:* o destino percebe a alteração e encerra a conexão. É a **integridade**. O atacante não consegue mudar "R$ 50" para "R$ 500" sem ser notado.
- *Erro típico:* "o sigilo impede". O sigilo impede de ler; quem impede a alteração silenciosa é a integridade.

**B3 · O2 · diferenciar · → §4, §8**
Qual a diferença entre criptografia em trânsito e criptografia do dado guardado? Dê um ataque que cada uma barra e um que nenhuma das duas barra.
- *Gabarito:* em trânsito protege o dado viajando (barra o dono do Wi-Fi lendo a senha); guardado protege o disco (barra quem rouba o disco desligado). Nenhuma barra quem entra no servidor ligado e lê pelo próprio sistema, nem um celular com programa malicioso.
- *Erro típico:* achar que o HTTPS também protege o que está no banco.

**B4 · O2 · refutar · → §4, A5**
Uma colega diz: "No Wi-Fi do aeroporto, com HTTPS, ninguém fica sabendo nem que site eu abri". Responda.
- *Gabarito:* o conteúdo fica cifrado, mas quem está no caminho vê o IP do servidor, a hora e o tamanho do tráfego e, em geral, o nome do site (na consulta ao DNS e no SNI, no começo do TLS). Há extensões que escondem o nome, mas não estão em todo lugar.
- *Erro típico:* tratar HTTPS como "modo anônimo".

**B5 · O2 · refutar · → §4**
Um amigo recebeu um link "banco-seguro-atualizacao.exemplo" e diz: "Pode confiar, tem cadeado". O que o cadeado prova e o que não prova?
- *Gabarito:* prova que a conexão é privada e que você fala com o dono **daquele** endereço. Não prova que o dono é o banco nem que é honesto: um site falso também consegue certificado para o próprio domínio.
- *Erro típico:* "cadeado = site verificado e seguro".

**B6 · O3 · achar · → A1**
Você quer saber até quando vale o certificado da loja da sua empresa e quem o emitiu. Onde você olha, no navegador e no terminal, e em que campos?
- *Gabarito:* no navegador, no ícone ao lado do endereço → certificado: "emitido por" e "validade (até)". No terminal, `curl -v https://<endereço>`: as linhas `issuer` e `expire date`.
- *Erro típico:* procurar a validade no cabeçalho HTTP da resposta. Ela está no certificado, que vem no TLS.

**B7 · O3 · interpretar · → A1, A2**
Um script de integração falha e o log mostra:
```
* Server certificate:
*  subject: CN=pagamentos.parceiro.exemplo
*  expire date: Mar  2 23:59:59 2027 GMT
*  subjectAltName does not match host name "api.parceiro.exemplo"
* SSL: no alternative certificate subject name matches target host name
```
Qual é a causa e o que você faz?
- *Gabarito:* o nome não bate: o certificado cobre `pagamentos.parceiro.exemplo`, e o script chama `api.parceiro.exemplo`. A validade está boa. Conferir o endereço correto com o parceiro (ou pedir a ele um certificado que cubra esse nome). Nunca desligar a verificação.
- *Erro típico:* "o certificado venceu, peça renovação". A data está no futuro; o erro é de nome.

**B8 · O3 · decidir · → A2**
O app funciona no navegador do computador, mas o cliente de API do seu servidor diz "unable to get local issuer certificate" ao chamar o mesmo endereço. O que você suspeita primeiro, e o que confere?
- *Gabarito:* cadeia incompleta: o servidor não está enviando a intermediária; o navegador se virou, o cliente do servidor não. Conferir se o servidor manda folha + intermediárias, e se a máquina tem as raízes instaladas e o relógio certo.
- *Erro típico:* "o navegador aceita, então o certificado está certo e o problema é do cliente; desliga a verificação nele".

**B9 · O4 · calcular · → A3, aula 1.7 §3**
O servidor da API fica a uma ida e volta de 45 ms do usuário. Quanto leva a primeira requisição numa conexão nova com HTTPS (TLS 1.3)? E com HTTP puro? E a segunda requisição, na mesma conexão?
- *Gabarito:* HTTPS: 3 × 45 = 135 ms (TCP + TLS + HTTP). HTTP puro: 2 × 45 = 90 ms. Segunda requisição na conexão aberta: 1 × 45 = 45 ms nos dois casos. O HTTPS custa 45 ms a mais **por conexão**.
- *Erro típico:* somar a ida e volta do TLS em toda requisição (concluir que o HTTPS dobra o tempo de tudo).

**B10 · O5 · decidir · → §5, A6**
Sua empresa tem 30 domínios e renova os certificados numa planilha, a cada ano. Com as regras de validade que mudam em 2026, 2027 e 2029, o que você propõe e por quê?
- *Gabarito:* renovação automática (ACME) em todos, renovando com folga, mais monitoramento da data de vencimento de cada certificado com alerta. A validade máxima cai para 200 dias (2026), 100 (2027) e 47 (2029): na planilha, cada domínio pediria renovação várias vezes por ano, e um esquecimento derruba o acesso de todo mundo.
- *Erro típico:* "comprar certificados de validade maior". Não existe: a regra vale para todas as autoridades confiáveis.

**B11 · O5 · decidir · → §3, §6, A4**
Você vai lançar o site de um banco digital e o app dele. Decida, para cada um: usa HSTS? usa pinning? Justifique.
- *Gabarito:* site: HSTS sim (com `includeSubDomains` e, idealmente, inscrição na pré-carga, para proteger até a primeira visita); pinning não, os sites abandonaram por causa da quebra na troca. App: pinning é opção para banco, desde que a troca de certificado seja planejada com antecedência (a versão antiga do app quebra quando o certificado muda); HSTS é coisa de navegador.
- *Erro típico:* pôr pinning no site "por ser mais seguro", sem prever a troca.

**B12 · O5 · diferenciar · → §6**
Qual a diferença entre "o TLS termina na entrada da rede" e "TLS por dentro também"? Que caminho fica exposto no primeiro caso?
- *Gabarito:* no primeiro, o envelope é aberto no balanceador ou na entrada da rede, e o trecho até o servidor da API e o banco segue aberto. No segundo, esse trecho também é cifrado. Exposto: tudo que viaja dentro da rede interna, inclusive as chamadas do servidor para o banco e para outros serviços.
- *Erro típico:* "rede interna é confiável, não precisa". A aula marca como opinião, mas mostra o motivo: a rede interna não é tão confiável quanto parece.

**B13 · O6 · interpretar · → §9, §3**
Num pull request, aparece `requests.post(url_gateway, json=dados, verify=False)` com o comentário "resolvido o erro de SSL". Avalie: o que continua protegido, o que deixou de estar e que pergunta você faz ao autor.
- *Gabarito:* continua cifrado, mas sem conferir o certificado o cliente aceita **qualquer** servidor, inclusive um homem no meio, que lê e altera tudo; cai a garantia de identidade, e o sigilo com o servidor errado não vale nada. Pergunta: "qual era o erro?": nome que não bate, cadeia faltando ou relógio. Corrigir a causa e tirar o `verify=False`.
- *Erro típico:* aceitar "porque é só o ambiente de testes". A aula avisa: costuma ir para produção.

**B14 · O3 · interpretar · → §9, A1, A2**
Você colou à IA o erro de uma chamada ao gateway e ela respondeu: "o certificado do servidor é válido no navegador, então o problema é do seu cliente; adicione `verify=False` para seguir". Na saída de `curl -v` que você tem, aparece `unable to get local issuer certificate`. O que a saída diz, e o que você responde à IA?
- *Gabarito:* "unable to get local issuer certificate" quer dizer que o cliente não conseguiu montar a cadeia até uma raiz confiável: em geral, o servidor não envia a intermediária. O navegador às vezes se vira sozinho e o cliente do servidor não, por isso funciona "só no navegador". A correção é a causa: o servidor enviar a folha e as intermediárias (ou o cliente ter a autoridade certa instalada). `verify=False` não é correção: tira a identidade e aceita qualquer servidor.
- *Erro típico:* concordar que "o problema é do cliente" porque no navegador funciona. A diferença entre os dois é justamente a cadeia incompleta.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O6; banco com 13 perguntas, todos os 7 tipos (explicar B1, B2 · diferenciar B3, B12 · refutar B4, B5 · achar B6 · interpretar B7, B13 · decidir B8, B10, B11 · calcular B9). **Precisão corrigida:** a narração dizia que o HSTS impede qualquer rebaixamento; agora diz "depois da primeira visita" (906 → 909 palavras nas linhas NARRAÇÃO; glossário ajustado). Conteúdo novo na leitura: A1 (ler o certificado no navegador e com `curl -v`), A2 (cadeia de confiança, intermediária faltando, relógio), A3 (a conta das idas e voltas, TLS 1.2 × 1.3, custo por conexão), A4 (HSTS: `max-age`, primeira visita, pré-carga), A5 (IP, DNS, SNI, tamanho), A6 (ACME e monitoramento). O exercício aponta para A1 (como abrir o certificado) e A5. Teste da aula mantido, com ponteiros.
- **Conferência nos dois sentidos:** O1: B1, B2 · O2: B3, B4, B5 · O3: B6, B7, B8, B14 · O4: B9 · O5: B10, B11, B12 · O6: B13. Ponteiros de outras aulas: só aula 1.7 (anterior). Todo item do mapa tem seção ou A-item.
- **Lacunas que ficaram:** a saída do `curl -v` em A1 e B7 é "típica, resumida"; o texto exato das mensagens muda entre versões do `curl` e da biblioteca de TLS [conferir na produção com uma versão atual]. Incidentes reais de certificado vencido com marca não entraram (decisão do dono: exemplos genéricos). Detalhes do ECH e do DNS cifrado ficam fora do Nível 1.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 3 confirmados, 0 corrigidos, 0 sem fonte (mantidos marcados). Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§9) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A1 e A2). Dependências corrigidas: A1 dizia que o `-k` era "a correção perigosa que você vai ver no Com a IA" e agora explica ali mesmo o que ele desliga (identidade, homem no meio, "nem só para testar"); A2 citava o Com a IA para conferir a cadeia e agora diz a regra direto; A4 dizia que o HSTS viria no "Da prática", "logo a seguir", e agora diz que ele já apareceu (§6 vem antes). O mapa do assunto aponta "desligar só para testar" também para A1. Nova B14 (interpretar a saída da IA, → §9, A1, A2).
