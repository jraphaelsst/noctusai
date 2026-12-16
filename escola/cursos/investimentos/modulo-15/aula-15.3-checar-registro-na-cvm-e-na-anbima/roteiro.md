# Aula 15.3 — Checar registro na CVM e na ANBIMA

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Regulação, ética e golpes |
| Duração-alvo | ~7,7 min de narração (≈ 1.345 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno checa, em quatro perguntas (quem é, o que diz fazer, onde isso se registra, o registro está ativo e na categoria certa), o registro de uma pessoa ou empresa: no **Cadastro Geral da CVM** (consultor, gestor, administrador, corretora), na **relação de assessores** da CVM (e o intermediário em nome de quem atuam), na **lista da entidade credenciadora** de analistas, nos **Alertas e stop orders** da CVM, e na **ANBIMA** (instituição associada ou aderente); confere se uma **oferta** de investimento tem registro (Lei 6.385, art. 19; Res. CVM 160, arts. 3º e 4º); lê o resultado nos cinco casos possíveis (certo, categoria errada, cancelado, homônimo, ausente); e faz o exercício do módulo: checar o registro de um "influencer". |
| Pré-requisito | Aula 15.1 (os quatro crachás e os três testes, → aula 15.1 §2, A4); usa o Cadastro Geral (→ aula 2.1 A5), a busca de participantes da B3 e do Banco Central (→ aula 4.2 A1), os Alertas e a ANBIMA (→ aula 4.8 A4), a lista de analistas credenciados (→ aula 9.6 A1) e a ANBIMA como associação (→ aula 2.1 A4) |
| Fontes (internas, não narradas) | GRADE: "a escrever" · `08-trilha-do-curso.md` §2 (exercício do módulo: "checar registro de um 'influencer' na CVM") · **gov.br, "Consultar participantes da CVM"**, https://www.gov.br/pt-br/servicos/consultar-participantes-cvm (lida na aula 2.1 em 2026-12-15): Cadastro Geral em http://sistemas.cvm.gov.br/?CadGeral · **Res. CVM 178/2023**, https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol178.pdf (lido 2026-12-16): art. 3º, § 1º ("deve identificar todos os intermediários em nome dos quais atue"); art. 12, parágrafo único ("O registro do assessor de investimento é comprovado pela inscrição do seu nome na relação de assessores de investimento constante da página da CVM"); arts. 13 e 14 (credenciamento obrigatório, feito por entidades credenciadoras autorizadas pela CVM) · **Res. CVM 19, consolidada**, https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol019consolid.pdf (lido 2026-12-16): art. 2º (consultor autorizado pela CVM; se domiciliado no exterior, "reconhecido") · **Res. CVM 21, consolidada** (lido 2026-12-16): art. 1º, § 1º (categorias administrador fiduciário e gestor de recursos) · **Res. CVM 20, consolidada**, art. 5º, IX (a entidade credenciadora divulga a lista dos analistas; lido e citado na aula 9.6 A1) · **Lei 6.385/1976, compilada**, https://www.planalto.gov.br/ccivil_03/leis/l6385compilada.htm (lido 2026-12-16): art. 2º, IX (contratos de investimento coletivo ofertados publicamente são valores mobiliários); art. 19 ("Nenhuma emissão pública de valores mobiliários será distribuída no mercado sem prévio registro na Comissão") · **Res. CVM 160, consolidada (com as Res. 173/22, 180/23, 183/23, 208/24 e 226/25)**, https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol160consolid.pdf (lido 2026-12-16): art. 3º (oferta pública: comunicação "disseminado por qualquer meio ou forma que permita o alcance de diversos destinatários"; § 1º, IV, "página na rede mundial de computadores, rede social ou aplicativo"; V, comunicação "padronizada e massificada" ainda que a destinatários identificados); art. 4º (toda oferta pública "deve ser submetida previamente a registro ou objeto de dispensa junto à CVM") · **CVM, "Número de stop orders quase triplica de 2024 para 2025", 09/04/2026**, https://www.gov.br/cvm/pt-br/assuntos/noticias/2026/numero-de-stop-orders-quase-triplica-de-2024-para-2025 (lido 2026-12-16): 13 stop orders em 2024 e 37 em 2025; ofícios de alerta 388 (2024) e 434 (2025); stop orders e ofícios de alerta como ferramentas de "ação cautelar" · **Ofício-Circular nº 13/2020/CVM/SIN**, item 9 (Stop Order "determinando a imediata cessação das atividades" e multa cominatória; lido 2026-12-16; URL na ficha da aula 15.1) · **CVM, página "Alertas"**, https://www.gov.br/cvm/pt-br/assuntos/protecao/alertas (lida na aula 4.8 em 2026-12-15) · ANBIMA: associação privada, associados e aderentes (aula 2.1 A4) · **consulta pública de profissionais certificados pela ANBIMA: [não verificado: a página "Transição das novas certificações" (lida 2026-12-16) não menciona busca pública; o caminho narrado é genérico]** · **endereço da lista de analistas da Apimec, da relação de assessores e da consulta de ofertas registradas na CVM, e os campos e filtros exatos dessas telas: [não verificado: as páginas não foram abertas nesta escrita; o caminho narrado é genérico e as telas são [exemplo]]** · procedimento das quatro perguntas e os cinco resultados: **[análise]** · pessoas e perfis do exemplo: **[exemplo]**, inventados |
| Caso real | A CVM publicou, em 09/04/2026, que o número de **stop orders** — as ordens para parar imediatamente uma atividade irregular — quase triplicou: **13 em 2024, 37 em 2025**; os ofícios de alerta foram de 388 para 434. A aula ensina a achar e ler essas decisões antes de entregar dinheiro a alguém. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 17.3; GRADE: "a escrever"). Aprofunda o "onde checar" da aula 4.8 A4 e o Cadastro Geral da aula 2.1 A5 sem repetir: aqui, o procedimento completo, por categoria, e a leitura do resultado. Exercício do módulo (`08` §2) nesta aula. Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um perfil de rede social [exemplo]: "Educador financeiro · consultor · 'carteira do mês' para membros · 200 mil seguidores". Uma lupa parada sobre a palavra "consultor". Legenda: "como conferir em dez minutos?".

**NARRAÇÃO:**
Um perfil com duzentos mil seguidores se apresenta como educador e consultor, e vende uma "carteira do mês" para membros. Seguidores não são registro. Nesta aula, você aprende a conferir, em uns dez minutos, se alguém tem o registro que diz ter, e o que fazer com o resultado.

### 2. O conceito: quatro perguntas, um lugar para cada crachá (≈ 2 min)

**TELA:** quatro perguntas em sequência: "1 · Quem é? (nome completo e CPF ou CNPJ)". "2 · O que diz fazer, ou o que faz de fato? (os crachás da aula 15.1)". "3 · Onde isso se registra?". "4 · O registro está ativo, e na categoria certa?". Ao lado, a tabela da pergunta 3: "consultor, gestor, administrador, corretora → Cadastro Geral da CVM". "Assessor → relação de assessores na página da CVM, com a corretora em nome de quem atua". "Analista → lista da entidade credenciadora (hoje, a Apimec Nacional)". "Oferta de investimento → a oferta tem registro ou dispensa na CVM?". "Instituição → associada ou aderente à ANBIMA? (não é registro do governo)".

**NARRAÇÃO:**
Toda checagem tem quatro perguntas.
**Quem é?** Nome completo e, se possível, CPF ou CNPJ. Nome sozinho engana, como você vai ver.
**O que a pessoa diz fazer, e o que faz de fato?** Use os crachás da aula anterior. Quem vende "carteira do mês" está recomendando ativos específicos, seja qual for o título que usa.
**Onde isso se registra?** Consultor, gestor, administrador e corretora aparecem no **Cadastro Geral da CVM**, que você usou no módulo dois. O assessor aparece numa **relação de assessores** da CVM, ligado às corretoras para quem trabalha. O analista aparece na **lista da entidade credenciadora**, que você viu na aula nove seis. E uma **oferta** de investimento precisa ter registro, ou dispensa, na CVM.
**O registro está ativo, e na categoria certa?** Esta é a pergunta que mais pega gente. Estar no cadastro não basta: tem que ser na categoria do que a pessoa faz.
A ANBIMA entra como checagem extra: ela é uma associação privada, e mostra se uma instituição é associada ou aderente aos códigos dela. Não substitui o registro na CVM.

### 3. Exemplo real: as stop orders da CVM (≈ 1 min 25 s)

**TELA:** um gráfico de duas barras: "stop orders · 2024: 13 · 2025: 37". Ao lado: "ofícios de alerta · 2024: 388 · 2025: 434". Fonte: "CVM, notícia de 09/04/2026". Embaixo, o que é uma stop order: "deliberação da CVM que manda parar imediatamente uma atividade irregular, com multa por dia de descumprimento (Ofício-Circular 13/2020, item 9)". E onde aparecem: "página de Alertas da CVM (aula 4.8)".

**NARRAÇÃO:**
Um número para dar a medida. Em abril de 2026, a CVM informou que o número de **stop orders** quase triplicou: foram treze em 2024 e trinta e sete em 2025. Os ofícios de alerta passaram de trezentos e oitenta e oito para quatrocentos e trinta e quatro.
Uma stop order é uma decisão da CVM que manda alguém **parar imediatamente** uma atividade irregular, como oferecer investimento sem registro, ou atuar como consultor ou analista sem ser. Quem descumpre paga multa por dia. É uma medida de cautela: vem antes do processo, para proteger quem ainda não entrou.
Para você, isso quer dizer duas coisas. A CVM está de olho, e publica o que encontra. E a checagem não termina no cadastro: termina também nos **Alertas**, onde essas decisões aparecem.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois pratos. "Checar: dez minutos, e às vezes descobrir que o perfil que você admira não tem registro". "Não checar: entregar dinheiro ou confiança a quem não responde a ninguém". Rodapé: "registro não garante bom conselho; só garante que há regra e fiscal".

**NARRAÇÃO:**
Checar custa uns dez minutos, e às vezes a decepção de descobrir que alguém que você admira não tem registro. Não checar é entregar dinheiro, ou confiança, a quem não responde a ninguém. E lembre o limite: registro não garante bom conselho. Garante que existe regra, fiscal e a quem reclamar.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "salve, com a data, um print do resultado da consulta; ele vale como prova se algo der errado".

**NARRAÇÃO:**
Um hábito, raciocínio nosso: salve um print do resultado de cada consulta, com a data. Se algo der errado depois, você tem a prova do que estava registrado quando decidiu.

### 6. Aprofundando (≈ 5 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o Cadastro Geral, passo a passo", "A2 · o assessor e a corretora dele", "A3 · o analista e a lista da entidade", "A4 · a oferta tem registro?", "A5 · lendo o resultado, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: quatro perguntas e um lugar para cada crachá. Agora, cinco partes: o cadastro passo a passo, o assessor, o analista, a oferta, e como ler o que você encontrou.

#### A1 — O Cadastro Geral, passo a passo

**TELA:** o caminho, em cinco passos. "1 · site de sistemas da CVM → Cadastro Geral (aula 2.1)". "2 · escolha a categoria (ex.: consultor de valores mobiliários, administrador de carteira, corretora) ou busque por nome ou CPF/CNPJ". "3 · confira o nome completo e o documento". "4 · leia a situação: ativo, suspenso ou cancelado, e a data". "5 · na pessoa jurídica, anote também o diretor responsável". Um exemplo [exemplo]: "'Gestora Alfa' · administrador de carteira · categoria gestor de recursos · ativo desde 2019 ✓".

**NARRAÇÃO:**
O Cadastro Geral, passo a passo.
Entre no site de sistemas da CVM e abra o Cadastro Geral, como na aula dois um.
Escolha a categoria, por exemplo consultor de valores mobiliários, administrador de carteira ou corretora, ou busque direto pelo nome ou pelo documento.
Confira o nome **completo** e o CPF ou o CNPJ. Nomes parecidos são comuns, e golpistas usam nomes parecidos de propósito.
Leia a **situação**: ativo, suspenso ou cancelado, com a data. Um registro cancelado ano passado vale tanto quanto nenhum.
E, se for uma empresa, anote o diretor responsável. Na gestão, a regra separa duas categorias, administrador fiduciário e gestor de recursos. Quem diz que vai escolher os seus ativos precisa aparecer como gestor de recursos.

#### A2 — O assessor e a corretora dele

**TELA:** a relação de assessores na página da CVM, com uma linha destacada [exemplo; os campos exatos da relação: não verificado]: "nome · situação · corretora(s) a que está ligado". Ao lado, a regra: "o registro do assessor é comprovado pelo nome na relação da CVM (Res. CVM 178, art. 12)"; "ele deve identificar todas as corretoras em nome das quais atua (art. 3º, § 1º)". Três checagens: "1 · está na relação?", "2 · a corretora que ele diz representar é a mesma?", "3 · a corretora é autorizada? (B3 e Cadastro Geral, aula 4.2)".

**NARRAÇÃO:**
O assessor tem um caminho próprio.
O registro dele é comprovado pelo nome numa relação de assessores, na página da CVM. Ele ganha esse registro depois de ser credenciado por uma entidade autorizada pela CVM.
Faça três checagens. Ele está na relação? A corretora que ele diz representar é a mesma que aparece ligada a ele? A regra manda o assessor dizer em nome de quais corretoras atua. E a corretora é autorizada, pela busca da B3 e pelo Cadastro Geral, como na aula quatro dois?
Se ele se diz assessor de uma corretora e não aparece ligado a ela, fale com a corretora pelo canal oficial, aquele que você mesmo procura, antes de qualquer coisa.

#### A3 — O analista e a lista da entidade

**TELA:** a lista da entidade credenciadora de analistas [o endereço exato: não verificado], com uma busca por nome [exemplo]. Duas regras: "a entidade divulga na internet a lista dos credenciados (Res. CVM 20, art. 5º, IX)"; "hoje, a Apimec Nacional é a autorizada pela CVM (aula 9.6)". Um caso [exemplo]: "perfil 'Carteira do Mês' · vende recomendações de ativos específicos por assinatura (três testes: sim, aula 15.1) · não aparece na lista → sinal vermelho".

**NARRAÇÃO:**
Para o analista, a checagem é na lista da entidade credenciadora. A regra manda a entidade divulgar essa lista na internet, e hoje a autorizada pela CVM é a Apimec Nacional, como você viu na aula nove seis. Procure no site da entidade pela lista de analistas credenciados; o endereço exato muda com o tempo.
Volte ao perfil da abertura. Ele vende recomendações de ativos específicos, por assinatura, com frequência: os três testes da aula anterior dão "sim". Se ele não aparece na lista de analistas, nem como consultor no Cadastro Geral, ele está fazendo uma atividade que exige registro sem ter registro. Isso não precisa ser golpe; mas já basta para você não pagar.

#### A4 — A oferta tem registro?

**TELA:** um anúncio [exemplo]: "Participe do nosso projeto de energia solar: 3% ao mês, contrato de parceria, vagas pelo WhatsApp". Três perguntas, com a regra ao lado. "1 · É oferta pública? Rede social, site, aplicativo, mensagem padronizada para muita gente: sim (Res. CVM 160, art. 3º)". "2 · É valor mobiliário? Contrato coletivo em que o rendimento vem do esforço de quem administra: sim (Lei 6.385, art. 2º, IX)". "3 · Tem registro ou dispensa na CVM? (art. 19; Res. CVM 160, art. 4º)". Conclusão: "sem registro → oferta irregular".

**NARRAÇÃO:**
Às vezes, quem oferece não é um profissional, mas um "projeto". Aí, a pergunta é: **a oferta** tem registro?
Três perguntas. É oferta pública? A regra da CVM diz que sim quando a comunicação alcança muitas pessoas, por site, rede social, aplicativo, ou mensagem padronizada, mesmo que chegue a você pelo nome.
É um valor mobiliário? A lei inclui os **contratos de investimento coletivo**: você entra com dinheiro, junto com outras pessoas, e o rendimento vem do trabalho de quem administra. Uma "parceria" de energia solar com três por cento ao mês se encaixa.
E tem registro, ou dispensa, na CVM? A lei é direta: nenhuma emissão pública é distribuída sem registro. Sem registro, é **oferta irregular**, e a próxima aula desmonta um caso desses por inteiro.

#### A5 — Lendo o resultado, e as crenças erradas

**TELA:** cinco resultados com uma ação cada [análise]. "1 · registrado, ativo, na categoria do que faz → ✓ pode seguir para a próxima pergunta (custo, conflito: aula 15.2)". "2 · registrado, mas em outra categoria (ex.: assessor que vende 'consultoria') → ✗ atua fora do registro". "3 · registro suspenso ou cancelado → ✗ como se não tivesse". "4 · nome igual, documento diferente → ✗ pode ser homônimo usado de propósito". "5 · não aparece em lugar nenhum, ou aparece nos Alertas → ✗ não entre". Depois, quatro frases que ganham ✗: "'tem CNPJ na Receita'"; "'tem o selo da ANBIMA no site'"; "'registrado quer dizer que o conselho é bom'"; "'é estrangeiro, a CVM não alcança'".

**NARRAÇÃO:**
O resultado tem cinco formas.
**Registrado, ativo e na categoria certa:** pode seguir para as perguntas de custo e conflito da aula passada.
**Registrado em outra categoria:** por exemplo, um assessor que vende consultoria. Ele está atuando fora do registro que tem.
**Suspenso ou cancelado:** vale como se não tivesse.
**Nome igual, documento diferente:** pode ser um homônimo, às vezes usado de propósito.
**Não aparece, ou aparece nos Alertas:** não entre.
E as crenças erradas.
"Tem CNPJ na Receita." CNPJ é cadastro de empresa, não autorização da CVM.
"Tem o selo da ANBIMA no site." Selo se copia. Confira no próprio site da ANBIMA, e lembre que a ANBIMA não registra ninguém no lugar da CVM.
"Registrado quer dizer que o conselho é bom." Quer dizer que há regra e fiscal.
"É estrangeiro, a CVM não alcança." Quem oferece aqui precisa seguir as regras daqui; um consultor de fora, por exemplo, precisa ser reconhecido pela CVM.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, montar o roteiro de checagem. Depois, testar uma oferta e ler um resultado.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Uma pessoa se apresenta como [descrição do que ela faz, sem nome]. Monte o roteiro de checagem em quatro perguntas: quem é, o que faz de fato, onde isso se registra, e o que conferir no resultado." A resposta aparece. Confira: "apontou o lugar certo para o crachá ✓"; "'ela é registrada, pode confiar' ✗ (a IA não consultou nada)"; "mandou checar só o CNPJ ✗".

**NARRAÇÃO:**
Descreva o que a pessoa faz, sem o nome dela, e peça o roteiro das quatro perguntas.
Confira se a IA apontou o lugar certo para cada crachá. E pegue dois erros típicos: dizer que a pessoa "é registrada", quando a IA não consultou cadastro nenhum; e mandar checar só o CNPJ. A consulta é sua.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · 'Este anúncio [colado, sem nomes] oferece 2,5% ao mês num "contrato de participação em fazenda de gado", divulgado em grupos. Aplique as três perguntas: oferta pública, valor mobiliário, registro.'" Confira: "sim, sim, e 'confira o registro da oferta na CVM' ✓"; "'não é valor mobiliário porque é gado' ✗ (contrato coletivo com rendimento do esforço alheio é, Lei 6.385, art. 2º, IX)". "2 · 'Encontrei a pessoa no cadastro como assessor, mas ela vende "carteira personalizada". O que isso significa?'" Confira: "registrado, mas fora da categoria (consultoria vedada ao assessor) ✓"; "'está registrada, então está tudo certo' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, um anúncio de "participação em fazenda de gado" a dois e meio por cento ao mês, divulgado em grupos. Peça as três perguntas da oferta. Um erro típico é a IA dizer que não é valor mobiliário "porque é gado". Pela lei, contrato coletivo com rendimento vindo do esforço de outra pessoa é.
Segundo, conte que achou a pessoa no cadastro como assessor, mas que ela vende carteira personalizada. A resposta certa é: registrada, mas fora da categoria. O erro típico é "está registrada, então está tudo certo".

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: a anatomia de um golpe real, do começo ao fim".

**NARRAÇÃO:**
Resumindo: quem é, o que faz, onde se registra, e se o registro está ativo e na categoria certa. Cadastro da CVM, relação de assessores, lista de analistas, Alertas, e a ANBIMA como checagem extra. E, para um "projeto", a pergunta é se a oferta tem registro.
Na próxima aula, um golpe real, do primeiro anúncio ao julgamento, e os sinais que estavam lá o tempo todo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Alguém diz ser gestor e quer cuidar do seu dinheiro. Onde você confere, e em que categoria ele precisa aparecer? *(→ §2, A1)*
2. Você acha o nome de um assessor na relação da CVM, ligado à corretora Beta; ele diz que fala em nome da corretora Gama. O que você faz? *(→ A2)*
3. Um anúncio em rede social oferece "cotas de um projeto imobiliário, 2% ao mês". Quais três perguntas você faz, e onde está a regra de cada uma? *(→ A4)*

<details><summary>Respostas</summary>

1. No Cadastro Geral da CVM, como administrador de carteira, na categoria gestor de recursos, com situação ativa; conferir nome completo e documento. (§2, A1)
2. Desconfiar: ele deve identificar as corretoras em nome das quais atua, e a relação não o liga à Gama. Falar com a Gama pelo canal oficial que você mesmo procura, e checar se a Gama é autorizada (B3, Cadastro Geral). (A2)
3. É oferta pública? (Res. CVM 160, art. 3º: rede social, sim). É valor mobiliário? (Lei 6.385, art. 2º, IX: contrato coletivo com rendimento do esforço alheio, sim). Tem registro ou dispensa? (Lei 6.385, art. 19; Res. CVM 160, art. 4º). Sem registro: oferta irregular. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo) — o exercício do módulo

**Checar o registro de um "influencer"** (`08` §2). Escolha um perfil público que fale de investimentos e venda algum produto ou assinatura. Não anote o nome no repositório; use um apelido.

1. Aplique os três testes da aula 15.1 (A4) e diga que crachá ele precisaria ter (§2).
2. Faça as quatro perguntas (§2) e procure-o no lugar certo: Cadastro Geral (A1), relação de assessores (A2) ou lista de analistas (A3). Salve um print com a data (§5).
3. Procure o nome, ou o da empresa dele, na página de Alertas da CVM (§3).
4. Se ele divulga um "projeto" ou "contrato", faça as três perguntas da oferta (A4).
5. Classifique o resultado num dos cinco casos (A5) e escreva uma frase: "pelo que faz, precisaria de …; encontrei …; portanto …".

## Frase-resumo

> **Quem é, o que faz, onde se registra, e se o registro está ativo e na categoria certa: Cadastro Geral, relação de assessores, lista de analistas e Alertas da CVM, com a ANBIMA como checagem extra; e, para um "projeto", se a oferta tem registro.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Cadastro Geral da CVM | a busca pública de quem tem registro na CVM, por categoria e situação |
| Relação de assessores | a lista na página da CVM que comprova o registro do assessor (Res. CVM 178, art. 12) |
| Entidade credenciadora | quem credencia analistas ou assessores, com autorização da CVM |
| Situação do registro | ativo, suspenso ou cancelado; só o ativo vale |
| Homônimo | pessoa com o mesmo nome; por isso se confere o documento |
| Stop order | ordem da CVM para parar imediatamente uma atividade irregular |
| Ofício de alerta | comunicação da CVM que alerta sobre uma conduta, antes de medida mais dura |
| Oferta pública | comunicação a muitas pessoas para atrair investidores (Res. CVM 160, art. 3º) |
| Contrato de investimento coletivo | contrato ofertado ao público em que o rendimento vem do esforço de quem administra: é valor mobiliário (Lei 6.385, art. 2º, IX) |
| Oferta irregular | oferta pública sem registro nem dispensa na CVM |
