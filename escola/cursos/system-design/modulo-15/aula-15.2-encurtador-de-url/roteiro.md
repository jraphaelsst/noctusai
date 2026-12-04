# Aula 15.2 — Projeto: encurtador de URL

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 15 · Projetando sistemas de ponta a ponta |
| Duração-alvo | ~4,1 min de narração (≈ 716 palavras a ~175 palavras/min), mais as pausas de interação |
| Objetivo | Ao final, o aluno aplica o roteiro da 15.1 num caso simples: estima pelo que machuca (armazenamento), calcula o tamanho do código pela tabela 62ⁿ, escolhe entre contador em base 62 e código aleatório com insert condicional pela regra "link privado → aleatório", e decide entre 301 e 302. |
| Pré-requisito | Aula 15.1 · 1.6 (301 × 302) · 5.5 (estimativas) · 6.6 (cache) · 11.5 (particionamento) |
| Fontes (internas, não narradas) | Renato Augusto, YouTube `m_anIoKW7Jg` (inteiro; em especial [11:01–14:32] perguntas e estimativas, [17:31–19:30] tabela 62ⁿ, [21:00–27:00] hash e colisão, [27:32–31:30] conversão de base, [32:31–37:00] enumeração e ofuscação, [40:31–43:00] contador central, [43:00–47:00] cache e 301 × 302) · RFC 9110 §15.4 (301, 302, 307, 308) · RFC 4648 §5 (base64 segura para URL) · docs do Postgres (`INSERT … ON CONFLICT DO NOTHING`, sequências) · documentação do Sqids (sucessor do Hashids, que avisa que a codificação não é segurança) · mapa v2, decisão #31 e flags da 15.2 |
| Aplicação de referência | Bitly (real); na tela, um domínio de exemplo `exe.mp/` (ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.
> O trilho de etapas (P15) fica no topo, com a etapa atual acesa.

### 1. Abertura (≈ 20 s)

**TELA:** um link longo, cheio de parâmetros, encolhe até virar `exe.mp/2tx`. Um dedo toca no link curto e o navegador pula para a página original.

**NARRAÇÃO:**
Um link enorme vira um link curto. Quem clica no curto vai parar no original.
Parece o sistema mais simples do mundo, e é por isso que ele aparece tanto em entrevista. **A simplicidade esconde três decisões**: o tamanho do código, como gerar o código sem repetir, e como redirecionar.

### 2. O que machuca: as contas (≈ 1 min)

**TELA:** estação "estimar o que machuca" acesa. Um guardanapo com a cadeia, linha por linha (valores de exemplo): "100 milhões de links/dia ÷ 86.400 s ≈ 1.160 escritas/s" · "× 10 leituras por escrita ≈ 11.600 leituras/s" · "× pico (2 a 10)" · "10 anos: 365 bilhões de linhas" · "× 100 bytes ≈ 36,5 TB". As duas últimas linhas ganham o halo de alerta; as de cima ficam neutras.

**NARRAÇÃO:**
O caso clássico vem com números assim: cem milhões de links novos por dia, dez leituras para cada escrita, guardar por dez anos, cerca de cem bytes por link.
Por segundo, isso dá perto de **mil cento e sessenta escritas** e **onze mil e seiscentas leituras**. E toda estimativa leva fator de pico: no horário cheio, multiplique por duas, por cinco, às vezes por dez.
Parece muito, mas não é o que machuca. Onze mil leituras por segundo, a maioria repetida, cabem numa camada de API com cache na frente.
O que machuca está na última linha: em dez anos, **trezentos e sessenta e cinco bilhões de linhas**, uns **trinta e seis terabytes**. É isso que justifica dividir os dados entre máquinas. O motivo de particionar é o armazenamento, não a vazão.

### 3. Quantos caracteres? A tabela 62ⁿ (≈ 45 s)

**TELA:** a tabela 62ⁿ (padrão P5), uma linha por quadro: "1 → 62" · "2 → 3.844" · "3 → 238 mil" · "4 → 14,8 milhões" · "5 → 916 milhões" · "6 → 56,8 bilhões" · "7 → 3,52 trilhões". Uma linha horizontal marca "365 bilhões". A linha 6 fica abaixo dela, em cinza; a linha 7 passa e acende. Ao lado, o alfabeto: "0–9 · A–Z · a–z = 62 símbolos".

**NARRAÇÃO:**
O código usa dígitos, letras maiúsculas e minúsculas: sessenta e dois símbolos. Com um caractere, sessenta e duas combinações. Com dois, três mil oitocentas e quarenta e quatro. Cada caractere a mais multiplica por sessenta e dois.
Com seis, cinquenta e seis bilhões: não chega aos trezentos e sessenta e cinco. Com **sete**, três trilhões e meio. Sete caracteres atendem.
Um detalhe: existe uma base sessenta e quatro própria para URLs, com hífen e sublinhado. A base sessenta e dois não vem de uma proibição da URL. Vem do requisito: só letras e números.

### 4. Gerar o código: dois caminhos e uma regra (≈ 1 min 35 s)

**TELA:** dois trilhos paralelos (padrão P3). Trilho de cima, "contador": um número `11157` passa por uma divisão por 62, com os restos `2`, `55`, `59` caindo um a um e virando `2`, `t`, `x`; resultado `2tx`. Logo atrás, os vizinhos `2tw`, `2ty` acendem em sequência, com a etiqueta "dá para adivinhar". Uma peça **Cache** rotulada "contador" pisca e reemite o mesmo número depois de uma troca de primário (✗ "repetiu", padrão P14). Trilho de baixo, "aleatório": um código sorteado vai ao **Banco de dados** com "insert se não existir"; a maioria entra direto; uma vez em dez, volta e sorteia de novo. Etiqueta: "após 10 anos, ~10% do espaço ocupado → ~1,1 tentativa". No fim, a regra em tinta: "link privado → aleatório".

**NARRAÇÃO:**
Primeiro caminho: **um contador**. Cada link novo ganha o próximo número, e o número é convertido para base sessenta e dois com divisões sucessivas. Onze mil cento e cinquenta e sete vira dois, t, x. Nunca repete, e o código começa curto.
O preço: é **enumerável**. Quem vê dois t x tenta dois t y e acha o link de outra pessoa. Embaralhar o alfabeto com uma chave secreta, como faz a biblioteca Hashids, **esconde, mas não protege**: com amostras suficientes, dá para reverter, e a própria biblioteca sucessora avisa isso.
E o contador precisa ser durável. Um contador em memória com réplica assíncrona pode, numa troca de primário, entregar de novo um número já usado. Use uma sequência do banco, ou reserve blocos de números para cada servidor.
Segundo caminho: **código aleatório** de sete caracteres. Colisão existe, sim, e cedo. Mas resolve barato: você tenta inserir **só se o código não existir**, numa operação só, sem ler antes. Se colidiu, sorteia outro. Depois de dez anos, o espaço está uns dez por cento ocupado: em média, **uma vírgula uma tentativa** por link.
A regra que decide: **link privado, use aleatório**. Link público e curtíssimo, o contador serve.

### 5. Redirecionar: 301 ou 302 (≈ 45 s)

**TELA:** linhas de vida (padrão P13), duas sequências lado a lado. À esquerda, "301": o navegador pergunta uma vez ao **Servidor (API)**, guarda a resposta e, nas próximas vezes, pula direto para o destino; o servidor fica em cinza. À direita, "302": cada clique passa pelo servidor, que consulta o **Cache**, registra um evento "link clicado" e redireciona. Embaixo: "Cache-Control ajusta os dois" · "307 e 308 também existem".

**NARRAÇÃO:**
O código **trezentos e um** diz ao navegador: mudou de vez, guarde. Nos próximos cliques, ele nem passa pelo seu servidor. Menos carga para você.
O **trezentos e dois** diz: por enquanto está lá. Cada clique passa pelo seu servidor. Mais carga, mas você **vê cada clique**: conta, mede, pode expirar o link ou derrubar um link de golpe.
Por isso, encurtadores comerciais preferem o trezentos e dois. E o cache dá conta dessa carga: ele descobre sozinho, por popularidade, quais links estão quentes.

### 6. O que você abre mão (≈ 20 s)

**TELA:** três pares de pratos de balança: "contador: curto × adivinhável" · "aleatório: seguro × sempre 7 caracteres" · "302: medir × mais carga".

**NARRAÇÃO:**
O contador entrega códigos curtos e paga em previsibilidade. O aleatório entrega segurança e paga com sete caracteres desde o primeiro link. O trezentos e dois entrega controle e paga em carga.

### 7. Da prática (≈ 40 s)

**TELA:** o quadro "arquitetura atual" completo: **Cliente** → **Balanceador** → **Servidor (API)** ×3 → **Cache** → **Banco de dados** com partições P0, P1, P2. Ao lado, uma peça "contador" com o rótulo "sequência durável".

**NARRAÇÃO:**
Quem treina esse caso para entrevista repete um alerta: a maioria tropeça na geração do código, não no desenho. E a tabela de potências de sessenta e dois é o que mostra raciocínio.
O caminho que se vê com mais frequência é contador em memória com ofuscação. Aqui você aprendeu os dois caminhos, com o defeito de cada um e a regra para escolher.
Antes de responder, pergunte ao entrevistador: os links podem ser privados? A resposta muda a sua escolha.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o armazenamento é o que machuca; sete caracteres atendem; contador é curto e adivinhável, aleatório com insert condicional é seguro; e o trezentos e dois te deixa ver cada clique.
Na próxima aula: o feed de uma rede social e o problema do fan-out.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. Por que 6 caracteres em base 62 não bastam para 365 bilhões de links, e 7 bastam?
2. Um colega diz: "embaralhei o alfabeto com uma chave secreta, então os links privados estão protegidos". O que está errado?
3. Um cliente quer saber quantas pessoas clicaram em cada link. Você responde com 301 ou 302? Por quê?

<details><summary>Respostas</summary>

1. 62⁶ ≈ 56,8 bilhões, menos que 365 bilhões; 62⁷ ≈ 3,52 trilhões, mais do que o necessário.
2. Embaralhar é ofuscação, não segurança: com amostras, dá para reverter a sequência. Link privado pede código aleatório de alta entropia (ou login).
3. 302: cada clique passa pelo servidor, que pode registrar e contar. Com 301, o navegador guarda o destino e os próximos cliques não chegam até você.
</details>

---

## Exercício (≈ 25 min, fora do vídeo)

1. Refaça as contas com os seus números: 10 milhões de links por dia, 20 leituras por escrita, guardar por 5 anos. Quantos caracteres você precisa? O que machuca agora?
2. Converta à mão o número 1.000.000 para base 62 (alfabeto `0–9`, `A–Z`, `a–z`). Depois peça à IA que você usa (no piloto, o Claude Code) para escrever a conversão e confira com o seu resultado.
3. Escreva a instrução de "inserir só se o código não existir" no banco que você conhece (no Postgres: `INSERT … ON CONFLICT DO NOTHING`) e explique por que ela dispensa a leitura antes.
4. Decida: o seu encurtador terá links privados? Escolha contador ou aleatório e justifique em duas frases.

## Frase-resumo

> **No encurtador, o que machuca é o armazenamento; link privado pede código aleatório com insert condicional, e o 302 te deixa ver cada clique.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Base 62 | escrever números com 62 símbolos (0–9, A–Z, a–z) |
| Tabela 62ⁿ | quantos códigos diferentes cabem em n caracteres de base 62 |
| Contador | gerador que entrega números em sequência, sem repetir |
| Enumerável | quando, vendo um código, dá para adivinhar os vizinhos |
| Ofuscação | esconder um padrão sem protegê-lo de verdade (Hashids) |
| Insert condicional | gravar só se a chave ainda não existir, numa operação atômica |
| Paradoxo do aniversário | colisões aleatórias aparecem bem antes do que a intuição diz |
| 301 × 302 | redirecionamento permanente (o navegador guarda) × temporário (cada clique passa pelo servidor) |
