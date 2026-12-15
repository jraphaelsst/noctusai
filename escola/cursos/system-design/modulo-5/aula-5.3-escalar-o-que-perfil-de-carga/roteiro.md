# Aula 5.3 — "Escalar o quê?": o perfil de carga

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Requisitos e estimativas: decidir com números |
| Duração-alvo | ~4,3 min de narração (≈ 747 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno nomeia o parâmetro de carga que importa num sistema (requisições por segundo, conexões abertas, volume guardado, banda) e lembra que o custo de cada requisição conta tanto quanto a quantidade. |
| Pré-requisito | Aulas 5.1 e 5.2 |
| Fontes (internas, não narradas) | DDIA cap. 1, "Describing load" (parâmetros de carga; números do Twitter de nov. 2012: ~4,6 mil tweets/s em média, mais de 12 mil no pico, ~300 mil leituras de timeline/s) · S2 K3 (escalabilidade é propriedade sob uma carga, não ferramenta; "escalar o quê?") · E1, vídeo `E1:V04` [03:00–07:31] (assimetria de volume e de custo na página de produto de um marketplace) · blog de engenharia do WhatsApp, jan. 2012 (mais de 2 milhões de conexões TCP num único servidor) |
| Aplicação de referência | Twitter/X (leituras por segundo) · WhatsApp (conexões abertas) · YouTube (banda) — reais, um app por parâmetro (ver `../../APLICACOES-DE-REFERENCIA.md`); página de produto de um marketplace no "Da prática" |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; conferidas com o banco (`banco-de-perguntas.md`, 14 perguntas, com ponteiro) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia): "usuários" não é parâmetro de carga (pessoa ativa × ações por dia → requisições por segundo); bloco novo "Com a IA"; teste reescrito com cenários · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 14 perguntas; "Para aprofundar" A1 (do cadastro à requisição por segundo, com a fração de ativos), A2 (as contas de conexões, volume e banda, com bits × bytes), A3 (onde medir cada mostrador em produção); exercício passa a apontar A2 e A3; ponteiros no teste; narração sem mudança |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um balão de reunião: "O sistema precisa escalar!". Um ponto de interrogação grande cresce embaixo dele, com a pergunta: "escalar o quê?".

**NARRAÇÃO:**
Em toda reunião, alguém diz: o sistema precisa escalar.
É uma frase que parece clara e não diz quase nada. Escalar o quê? Mais pessoas clicando? Mais gente conectada ao mesmo tempo? Mais dado guardado? Cada resposta pede uma solução diferente.

### 2. O conceito: os parâmetros de carga (≈ 1 min 50 s)

**TELA:** quatro mostradores lado a lado, cada um com um ponteiro:
1. "requisições por segundo" (com dois ponteiros: leitura e escrita);
2. "conexões abertas ao mesmo tempo";
3. "volume guardado";
4. "banda (bytes por segundo)".
Embaixo, uma faixa: "a média e os extremos". Depois, a frase: "escalável = aguenta **esta** carga, medida". Por fim, um cartão "1.000.000 de usuários" com ✗ (não é parâmetro) e uma seta para "× 20 ações por dia ÷ 86.400 ≈ 230 req/s em média" (valores de exemplo).

**NARRAÇÃO:**
Escalabilidade não é uma ferramenta que se instala. É a capacidade de um sistema de lidar com **uma carga específica**. Por isso, antes de falar em escalar, você descreve a carga com poucos números. Esses números se chamam **parâmetros de carga**.
Quatro aparecem quase sempre.
Requisições por segundo, separando leitura de escrita.
Conexões abertas ao mesmo tempo, que pesam quando cada usuário fica conectado.
Volume guardado, que cresce todo dia e quase nunca diminui.
E banda: quantos bytes por segundo entram e saem.
Além do número, importa a forma. A média diz pouco se alguns casos extremos carregam a maior parte do trabalho. Isso volta com força na aula cinco ponto seis.
Em quase todo sistema, um desses mostradores manda. Achar qual é o primeiro passo para escalar a coisa certa.
Um cuidado: "temos um milhão de usuários" ainda não é parâmetro de carga. Usuário cadastrado não faz requisição; quem faz é a pessoa ativa, um certo número de vezes por dia. Um milhão de pessoas ativas, com vinte ações por dia cada, dão umas duzentas e trinta requisições por segundo em média. É esse número que entra no mostrador.

### 3. Exemplo real: três apps, três mostradores (≈ 1 min 20 s)

**TELA:** três cenas em sequência, cada uma acendendo um mostrador:
- Rede social de textos curtos: "postagens: ~4.600/s em média, mais de 12.000/s no pico" ao lado de "leituras da linha do tempo: ~300.000/s" (números publicados pelo Twitter em 2012). O mostrador 1, ponteiro de leitura, acende.
- Mensageiro: celulares parados no bolso, cada um com uma linha fina e contínua até a peça **Servidor (API)**. O mostrador 2 acende. Rótulo: "mais de 2.000.000 de conexões num servidor" (blog do WhatsApp, 2012).
- Vídeo: um único pedido "play" vira uma faixa larga de dados correndo por minutos. Os mostradores 3 e 4 acendem.

**NARRAÇÃO:**
Três apps conhecidos, um mostrador cada.
No Twitter, em dois mil e doze, as pessoas postavam umas quatro mil e seiscentas mensagens por segundo em média, passando de doze mil nos picos. Mas a linha do tempo era lida perto de **trezentas mil vezes por segundo**. O mostrador que manda é o de leituras.
No WhatsApp, a maior parte do tempo ninguém está mandando nada. Mas cada celular mantém uma **conexão aberta** com o servidor, para a mensagem chegar na hora. O parâmetro é quantas conexões ficam abertas ao mesmo tempo. Em dois mil e doze, a própria equipe contou que passava de dois milhões de conexões num único servidor. A técnica para isso é diferente da técnica para atender muitas leituras.
No YouTube, apertar o play é uma requisição só. Mas ela puxa megabytes por segundo durante minutos. Ali mandam a banda e o volume guardado.
Mesmo nome, "escalar", e três problemas que não se parecem.

### 4. O perfil de carga numa ficha (≈ 40 s)

**TELA:** uma ficha com o título **Perfil de carga** e quatro linhas, preenchidas para a rede social de textos curtos: "parâmetro que manda: leituras da linha do tempo" · "hoje: ~300.000/s" · "no pico: ? (medir)" · "daqui a um ano: ? (suposição)". Embaixo, as outras três linhas dos mostradores, menores e em cinza.

**NARRAÇÃO:**
Na prática, tudo isso cabe numa ficha curta, o **perfil de carga**.
Primeiro, o parâmetro que manda. Depois, três números para ele: quanto é hoje, quanto é no pico e quanto deve ser daqui a um ano. Os outros parâmetros entram embaixo, menores, só para ninguém ser pego de surpresa.
Onde não houver medição, entra uma suposição escrita, como você aprendeu na aula cinco ponto um.
Com essa ficha, a frase da reunião muda. Em vez de "precisa escalar", vira: "as leituras vão de trezentas mil para seiscentas mil por segundo no ano que vem". Essa frase dá para discutir, e dá para planejar.

### 5. O que você abre mão (≈ 30 s)

**TELA:** uma peça **Cache** entra no cenário da rede social; o mostrador de leituras desce. No cenário do mensageiro, o mesmo cache entra e o mostrador de conexões não se mexe.

**NARRAÇÃO:**
Escolher o parâmetro que manda é também escolher onde **não** otimizar.
Uma solução ótima para um mostrador pode não mexer em outro. Um cache alivia leituras, mas não reduz conexões abertas. E descrever a carga dá trabalho: alguém precisa medir, em produção, o que de fato acontece.

### 6. Da prática: quantidade e custo (≈ 55 s)

**TELA:** dois cartões. O cartão "escrita" é baixo: "pergunta sobre o produto → 1 ou 2 tabelas". O cartão "leitura" é alto e vai crescendo conforme entram rótulos: preço, vendedor, estoque, frete, avaliações, perguntas, produtos relacionados (padrão altura do cartão = custo). Embaixo, as leituras e as escritas disputam a mesma peça **Banco de dados**, que ganha o halo de alerta, com três etiquetas: "memória", "processador", "conexões".

**NARRAÇÃO:**
Um conselho de quem já viu isso em produção: conte a quantidade, mas conte também o **custo** de cada requisição.
Abra a página de um produto num marketplace como o Mercado Livre. Cada clique faz o sistema juntar dados de muitas tabelas: preço, vendedor, estoque, frete, avaliações, perguntas. Já escrever uma pergunta toca uma ou duas tabelas.
O problema aparece quando as duas assimetrias se somam: **muito mais leitura, e cada leitura muito mais cara**. Essas leituras pesadas disputam memória, processador e conexões do banco com as escritas, e o banco vira o gargalo.
Então o parâmetro de carga não é só "quantas por segundo". É quantas por segundo, vezes quanto custa cada uma.

### 7. Com a IA (≈ 30 s)

**TELA:** um cartão "peça à IA": "qual parâmetro de carga manda neste sistema, e o que cada solução proposta move?". Ao lado, um cartão "confira" com dois itens que se acendem um de cada vez: "'use cache, Kubernetes e microsserviços' sem dizer qual mostrador desce? ✗" e "usuários cadastrados tratados como requisições por segundo? ✗".

**NARRAÇÃO:**
Com a IA, peça que ela diga qual mostrador manda e, para cada solução que propuser, qual mostrador ela faz descer.
E confira dois erros comuns. A receita genérica, cache, mais máquinas, microsserviços, sem dizer qual carga ela alivia. E usuário cadastrado tratado como requisição por segundo, sem passar pela pessoa ativa e pelas ações por dia.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: antes de escalar, nomeie o parâmetro de carga que manda, com número, e lembre que custo por requisição também é carga.
Na próxima aula: com o parâmetro em mãos, como calcular quantas máquinas o pico pede.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Um app de videochamada em grupo "precisa escalar". Quais mostradores provavelmente mandam, e por que um cache de leitura quase não ajuda? *(→ §2, §5)*
2. Por que um cache resolveria o problema de leituras do Twitter, mas não o problema de conexões do WhatsApp? *(→ §3, §5)*
3. Dois sistemas recebem mil requisições por segundo. Por que um pode sofrer muito mais que o outro? *(→ §6)*

<details><summary>Respostas</summary>

1. Banda (áudio e vídeo correndo o tempo todo) e conexões abertas (cada participante fica ligado durante a chamada). Um cache de leitura alivia leituras repetidas do mesmo dado; numa chamada, os bytes são novos a cada instante, e a conexão continua aberta. Os quatro parâmetros comuns: requisições por segundo (leitura e escrita), conexões abertas, volume guardado e banda (§2, §5; a conta da banda está em A2).
2. Porque o cache diminui o trabalho de cada leitura, mas cada celular continua com a sua conexão aberta; o número de conexões não muda (§3, §5).
3. Porque o custo de cada requisição pode ser diferente: mil leituras que juntam dados de dez tabelas pesam muito mais que mil leituras de uma linha (§6).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

Continue com o app que você escolheu na aula 5.1.

1. Desenhe os quatro mostradores e dê um número (ou uma faixa) para cada um, com as contas de A1 e A2. Onde não souber, use uma suposição explícita.
2. Diga qual mostrador **manda** nesse sistema e por quê, em duas linhas.
3. Escolha a requisição mais comum do app e a mais cara. Para cada uma, liste o que ela precisa ler ou escrever.
4. Peça à IA que você usa para propor um perfil de carga para esse app e compare com o seu. Onde vocês discordam, qual número você conseguiria medir de verdade, e onde (A3)?

## Frase-resumo

> **"Escalar" sem dizer o quê não é requisito. Nomeie o parâmetro de carga que manda, com número, e conte o custo de cada requisição.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Escalabilidade | a capacidade de um sistema de lidar com uma carga específica, e com o crescimento dela |
| Parâmetro de carga | um número que descreve a carga: requisições por segundo, conexões abertas, volume, banda |
| Usuário ativo | pessoa que usou o sistema no período (por dia, por mês); é ela, não o cadastro, que gera carga |
| Perfil de carga | o conjunto dos parâmetros de carga de um sistema, com a média e os extremos |
| Conexão aberta | uma ligação que fica ativa entre o aparelho e o servidor, mesmo sem mensagem passando |
| Banda | quantos bytes por segundo passam por uma ligação |
| Gargalo | a peça que satura primeiro e limita o sistema inteiro |
| Bit e byte | 8 bits formam 1 byte; velocidade de rede costuma vir em bits por segundo (Mb/s), tamanho de arquivo em bytes (MB) (A2) |
| Log de acesso | o arquivo em que o servidor anota cada requisição recebida, com hora, método e caminho (A3) |

## Para aprofundar (leitura, fora do vídeo)

### A1 — Do cadastro à requisição por segundo, passo a passo

O vídeo fez a conta a partir de pessoas **ativas**. Na vida real, o número que chega costuma ser o de **cadastrados**. A conta completa tem quatro passos:

1. **Cadastrados → ativos por dia.** Nem todo cadastrado entra todo dia. A fração depende do app; sem medição, é suposição. Ex.: 400.000 cadastrados, 25% ativos por dia (suposição) = **100.000 ativos por dia**.
2. **Ativos × ações por dia.** Cada ação que fala com o servidor é uma requisição. Ex.: 30 ações por pessoa = **3.000.000 de requisições por dia**.
3. **÷ 86.400** (segundos num dia). 3.000.000 ÷ 86.400 ≈ **35 requisições por segundo em média**.
4. **Separe leitura de escrita.** Se 27 das 30 ações só olham (abrir lista, ver detalhe) e 3 gravam (enviar, curtir), são ~31 leituras/s e ~3,5 escritas/s.

*(valores de exemplo)*

Isso dá a **média**. O pico (a hora em que todo mundo entra) costuma ser várias vezes maior; a aula 5.5 ensina a pôr o fator de pico na conta. Na ficha do perfil de carga, a linha "no pico" fica como "medir" ou "suposição" até lá.

### A2 — As contas dos outros três mostradores

**Conexões abertas ao mesmo tempo** = pessoas conectadas no mesmo instante × conexões por pessoa. Num mensageiro, quase todo celular ligado mantém uma conexão. Ex.: 100.000 ativos por dia, dos quais 40% ficam com o app conectado no horário de pico (suposição) = **40.000 conexões abertas**, mesmo que quase ninguém esteja mandando mensagem.

**Volume guardado** = itens novos por dia × tamanho de cada item × dias que ficam guardados. Ex.: 50.000 fotos por dia × 2 MB = 100 GB por dia; em um ano, 100 GB × 365 ≈ **36,5 TB**. O volume só cresce, a não ser que alguém decida apagar.

**Banda** = pessoas recebendo ao mesmo tempo × taxa de cada uma. Ex.: 2.000 pessoas vendo vídeo a 4 Mb/s = 8.000 Mb/s = **8 Gb/s**.

**Cuidado com bit × byte.** 8 bits = 1 byte. A taxa de rede e de vídeo costuma vir em **bits** por segundo (Mb/s, com "b" minúsculo); tamanho de arquivo vem em **bytes** (MB, "B" maiúsculo). 8 Gb/s = 1 GB/s. Trocar um pelo outro erra a conta em 8 vezes.

*(valores de exemplo)*

### A3 — Onde medir cada mostrador em produção

O §5 disse que alguém precisa medir. Onde olhar:

| Mostrador | Onde está o número | O que ler |
|---|---|---|
| Requisições por segundo | no **log de acesso** do servidor ou do balanceador (cada linha = uma requisição, com hora, método e caminho), ou no painel de métricas | conte as linhas por segundo; separe pelo **método** (aula 1.6): GET em geral lê, POST, PUT, PATCH e DELETE em geral escrevem |
| Conexões abertas | no painel do servidor ou do balanceador ("conexões ativas") | o número no horário de pico, não a média do dia |
| Volume guardado | no próprio banco; no PostgreSQL, `SELECT pg_size_pretty(pg_database_size(current_database()));` mostra o tamanho do banco atual; no armazenamento de arquivos, o painel do provedor | o tamanho hoje e quanto cresceu no último mês |
| Banda | no painel do provedor de nuvem ou do balanceador ("tráfego de entrada / saída") | bytes ou bits por segundo no pico; confira a unidade (A2) |

Duas regras ao ler:
- **Olhe o gráfico por minuto, não o total do dia.** O total do dia dividido por 86.400 é a média; o pico só aparece no gráfico.
- **Mediu ≠ supôs.** Na ficha, marque cada número como "medido em <data>" ou "suposição", como na aula 5.1.
