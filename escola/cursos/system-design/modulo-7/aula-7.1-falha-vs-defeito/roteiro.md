# Aula 7.1 — Falha vs defeito: falhas vão acontecer

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · Confiabilidade e operação |
| Duração-alvo | ~10,7 min de narração (≈ 1865 palavras a ~175 palavras/min), mais as pausas de interação; sem teto de tempo (decisão do dono, 2026-12-15) |
| Objetivo | Ao final, o aluno separa defeito, erro e falha, classifica um defeito como de hardware, de software ou humano e diz como cada tipo é tratado. |
| Pré-requisito | Aula 0.3 (defeito × falha, primeira vez) · Aula 1.1 (bits e números no computador) |
| Fontes (internas, não narradas) | E1, vídeo `E1:V30` (vídeo inteiro; [11:30–15:00] a conversão sem proteção e a decisão sem justificativa; [36:02] o código reaproveitado do Ariane 4) · E1, vídeo `E1:V22` (vídeo inteiro; [08:00–09:00] a segurança que passou do hardware para o software) · E1, vídeo `E1:V35` [06:02–07:30] (Patriot) · DDIA cap. 1, "Reliability" (pp. 5–8: defeito × falha, hardware / software / humano, dez mil discos) · Relatório da comissão de inquérito do voo 501 do Ariane 5 (J. L. Lions, 1996) · Leveson e Turner, "An Investigation of the Therac-25 Accidents" (IEEE Computer, 1993) · GAO/IMTEC-92-26 (1992), Patriot em Dhahran · Avizienis et al. (2004), cadeia defeito → erro → falha · S3 insights: nenhum específico · Leveson e Turner (1993) também para a condição de corrida do Therac-25 (edição da prescrição em ~8 s) · caixa de ferramentas (privada) itens 17 e 43 (teste de concorrência em paralelo; conversão estreitando) · **Checagem de fatos 2026-12-15:** GAO/IMTEC-92-26 (04/02/1992): 25/02/1991, 28 mortos, mais de 100 h ligado, problema visto com 8 h, registradores de 24 bits, software corrigido chegou em 26/02; apêndice II: 100 h → 0,3433 s e 687 m: https://www.gao.gov/assets/imtec-92-26.pdf (lido 2026-12-15); Relatório da comissão do voo 501 (Lions, 1996): voo normal até ~H0 + 37 s, desintegração em H0 + 39 s, perda de orientação "37 seconds after start of the main engine ignition sequence (30 seconds after lift-off)", alinhamento ativo ~40 s depois da decolagem, sete variáveis em risco e quatro protegidas: https://esamultimedia.esa.int/docs/esa-x-1819eng.pdf (lido 2026-12-15) |
| Precisão (⚠) | Números refeitos das investigações oficiais, não do vídeo: Therac-25 com 6 acidentes conhecidos e 3 mortes; Patriot com registrador de **ponto fixo de 24 bits** (não "float"), deriva de ~0,34 s em 100 h e janela de rastreio deslocada ~687 m, 28 mortos; Ariane 5: o estouro foi o defeito, mas quem transformou o erro em falha foi a política de tratamento de exceção (desligar a unidade) e a interface (o computador de bordo leu o diagnóstico como dado de voo) |
| Aplicação de referência | Ariane 5 · Therac-25 · Patriot, reais (o mapa v2 substitui as "quedas públicas" genéricas; ver `../../APLICACOES-DE-REFERENCIA.md`) |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; tiradas do `banco-de-perguntas.md` (14 perguntas, com gabarito) |
| Mudanças | revisão de conteúdo e enriquecimento, 2026-12-05 (aplicada por recomendação, dono avalia) · revisão 2 (destrinchar antes de perguntar), 2026-12-15: mapa do assunto e banco de 13 perguntas; "Para aprofundar" A1–A4 (conta dos discos, conta do Patriot, achar o tratamento que engole o erro, onde cortar a cadeia); ponteiros no teste; narração sem mudança · 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (sem teto de tempo) · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Status do roteiro | v0, rascunho para o primeiro aluno testar |
| Produção (vídeo) | não produzida (fase de conteúdo, sem mídia — decisão do dono 2026-12-15) |

---


## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** um foguete genérico desenhado em traço de tinta sobe numa linha vertical. Um contador no canto: "ignição + 0 s … 37 s". No 37, o foguete vira de lado e some num traço na cor de alerta. Embaixo, o título: "4 de junho de 1996".

**NARRAÇÃO:**
Quatro de junho de mil novecentos e noventa e seis. Um foguete novo, o Ariane cinco, faz o primeiro voo. Trinta e sete segundos depois da ignição dos motores, ele sai da rota e se destrói.
A causa costuma ser contada numa frase: um número não coube na variável.
Essa frase é verdadeira. Mas ela conta só um terço da história, e os outros dois terços são o assunto desta aula.

### 2. Defeito, erro e falha (≈ 1 min 30 s)

**TELA:** três quadros em sequência, ligados por setas, com os rótulos "defeito", "erro" e "falha". Quadro 1: uma linha de código genérica "converter(velocidade) → inteiro de 16 bits", sem nenhuma proteção em volta. Quadro 2: o número "velocidade" cresce até não caber na caixinha de 16 posições; a caixinha transborda na cor de alerta e aparece o rótulo "exceção". Quadro 3: duas caixas iguais "unidade de navegação A" e "unidade de navegação B" apagam juntas; uma terceira caixa "computador de bordo" recebe um cartão "diagnóstico" e o lê como "dado de voo"; o foguete vira. Uma moldura tracejada aparece entre o quadro 1 e o 3, com o rótulo "duas chances de conter".

**NARRAÇÃO:**
Para entender, separe três palavras que no dia a dia viram uma só.
O **defeito** é a causa: um bug, um disco que queima, uma configuração errada. No Ariane, o defeito era uma linha que convertia um número grande, a velocidade horizontal, para um inteiro de dezesseis bits, sem nenhuma proteção. O código vinha do Ariane quatro, um foguete mais lento, em que esse valor nunca ficava tão grande.
O **erro** é o estado errado lá dentro. No Ariane cinco, a velocidade cresceu bem mais rápido, o número não coube, e o programa levantou uma exceção.
A **falha** é o que quem usa o sistema vê: o serviço parou, ou entregou errado. E aqui está o ponto. A regra de tratamento dizia: deu exceção, desligue a unidade. A unidade reserva rodava o mesmo programa e já tinha desligado do mesmo jeito. Sem as duas, o computador de bordo leu a mensagem de diagnóstico como se fosse dado de voo e virou os motores até o limite.
Entre o defeito e a falha, houve duas chances de conter o estrago, e as duas foram perdidas.
Por isso, **sistema confiável não é o que não tem defeito. É o que impede o defeito de virar falha.** O nome disso é **tolerância a defeitos**.

### 3. Três origens, três tratamentos (≈ 1 min 40 s)

**TELA:** três colunas: "Hardware", "Software", "Humano". Na coluna Hardware, uma grade de 10.000 pontos cinza (valores de exemplo, como no livro), e um ponto por dia piscando na cor de alerta; embaixo, "tratamento: redundância". Na coluna Software, três caixas iguais caindo ao mesmo tempo, e um relógio "100 h ligado" com um ponteiro que se desloca aos poucos (Patriot); embaixo, "tratamento: testar no cenário novo, isolar, reiniciar, medir". Na coluna Humano, um painel com a mensagem "MALFUNCTION 54" e um dedo apertando "P" quatro vezes; embaixo, "tratamento: interface clara, recuperação rápida".

**NARRAÇÃO:**
Todo defeito vem de um de três lugares, e cada lugar pede um tratamento diferente.
**Hardware.** Disco, memória, fonte, cabo. Esses defeitos são aleatórios e, em geral, independentes. Mas em escala eles são constantes: com dez mil discos, algum queima praticamente todo dia. O tratamento é a **redundância**, que é o assunto da próxima aula.
**Software.** Aqui o defeito é sistemático: está em todas as cópias ao mesmo tempo. Foi o caso do Ariane. E foi o caso do sistema antimíssil Patriot, em mil novecentos e noventa e um. O relógio interno contava décimos de segundo, e um décimo não tem representação exata em binário. O erro era minúsculo, mas crescia com o tempo ligado. Depois de cem horas, o relógio estava um terço de segundo atrasado, a janela de rastreio se deslocou cerca de setecentos metros e um míssil não foi interceptado. Vinte e oito soldados morreram.
Contra software, redundância sozinha não basta. O que ajuda: testar com os dados do cenário novo, isolar processos, deixar cair e reiniciar, e medir em produção.
**Humano.** Em estudos com grandes serviços na internet, erro de configuração feito por pessoas aparece como a causa principal das quedas. O Therac vinte e cinco, uma máquina de radioterapia, mostra o lado perverso disso. Ela tirou as travas físicas das versões anteriores e confiou tudo ao software. Quando algo dava errado, o painel mostrava uma mensagem críptica, e os operadores tinham aprendido a apertar "prosseguir". Foram seis acidentes conhecidos e três mortes.
O tratamento: interfaces que tornam o certo fácil, ambientes de teste parecidos com o real, e voltar atrás rápido.

### 4. O que você abre mão (≈ 25 s)

**TELA:** uma balança. Num prato, "defeitos tolerados"; no outro, "custo: máquinas extras, testes, tempo". Ao lado, uma ficha com duas listas: "toleramos" e "não toleramos (e por quê)".

**NARRAÇÃO:**
Tolerar defeitos custa: máquinas a mais, testes mais longos, mais tempo de projeto. Ninguém tolera tudo.
Então a troca é escolher **quais** defeitos você vai tolerar, e escrever quais você decidiu não tolerar, com o motivo.

### 5. Da prática (≈ 1 min 5 s)

**TELA:** uma ficha de código com sete variáveis listadas; quatro ganham um escudo, três ficam sem nada. Ao lado, um balão vazio com o rótulo "por quê?". Depois, um carimbo "já voou dezenas de vezes" sobre uma caixa de código, e uma seta para um foguete maior. Por fim, duas setas, "tarefa do teclado" e "tarefa do feixe", chegam ao mesmo cartão "prescrição"; com um relógio "8 s (valor do relatório)", a ordem das setas se inverte e o cartão fica na cor de alerta. Embaixo, dois testes lado a lado: "um depois do outro: passa" e "os dois ao mesmo tempo: falha".

**NARRAÇÃO:**
Quem estudou esses casos a fundo costuma tirar três lições deles.
A primeira: no Ariane, a investigação achou sete conversões arriscadas. Quatro foram protegidas, três não, e não havia uma linha no código explicando por quê. Uma decisão sem justificativa escrita vira armadilha para quem vem depois.
A segunda: "esse código já funcionou" não é argumento. O código que funcionou num sistema carrega as premissas daquele sistema. Mudou a faixa de valores, mudou o risco.
A terceira vem do Therac. O defeito mais grave dele não era a mensagem críptica: era uma **condição de corrida**, duas partes do programa mexendo no mesmo dado ao mesmo tempo, com um resultado que depende de quem chega primeiro. Ela só aparecia quando um operador experiente editava a prescrição em poucos segundos. Nos testes, feitos no ritmo de quem está aprendendo, nunca apareceu. A lição prática: teste de concorrência dispara as operações **ao mesmo tempo**, nunca uma depois da outra. O módulo doze volta a esse caso.
E um cuidado nosso: esses casos circulam com números errados, até em bons vídeos. Os números desta aula vêm das investigações oficiais, porque é nelas que o detalhe está certo.

### 6. Aprofundando (≈ 4 min 25 s)

**TELA:** o título "Aprofundando" sobre um fundo neutro, com quatro etiquetas em fila: "A1 a conta dos discos", "A2 a conta do Patriot", "A3 o tratamento que engole o erro", "A4 onde cortar a cadeia".

**NARRAÇÃO:**
Até aqui, o básico. Agora, as contas por trás dos números que você ouviu, e dois jeitos práticos de usar a cadeia defeito, erro e falha no seu código.

#### A1 — A conta dos discos

**TELA:** uma ficha de fabricante de disco com a linha "MTTF: 10 a 50 anos (livro de referência)". Ao lado, a fórmula em destaque: "defeitos por dia ≈ número de discos ÷ MTTF em dias". Embaixo, a conta montada passo a passo: "10.000 discos · MTTF ≈ 27 anos ≈ 10.000 dias → 10.000 ÷ 10.000 = 1 disco por dia". Por fim, três ícones, "memória", "fonte", "servidor", com o rótulo "mesma conta".

**NARRAÇÃO:**
Lembra do "algum disco queima praticamente todo dia"? Vamos fazer essa conta.
O fabricante informa o **MTTF**, sigla em inglês para tempo médio até a falha: em média, quanto tempo um disco dura. O livro de referência do curso cita discos com MTTF de dez a cinquenta anos. Parece muito. Mas isso é a média de **um** disco.
Com muitos discos, a conta é: defeitos por dia, mais ou menos, é o número de discos dividido pelo MTTF em dias.
Com dez mil discos e um MTTF de vinte e sete anos, que dá uns dez mil dias, fica dez mil dividido por dez mil: um disco por dia.
A mesma conta vale para memória, fonte e servidor inteiro. A lição: em escala, defeito de hardware não é exceção, é rotina. E por isso a troca precisa ser automática.

#### A2 — A conta do Patriot, e por que reiniciar ajudava

**TELA:** um relógio contando "1, 2, 3… décimos". Ao lado, "0,1 em binário = 0,0001100110011…", com a dízima correndo para fora da caixa e uma tesoura cortando em "24 bits (ponto fixo)". O erro por tique aparece: "≈ 0,000000095 s". Depois, a conta: "100 h = 360.000 s = 3.600.000 décimos" · "3.600.000 × 0,000000095 ≈ 0,34 s". Um Scud desenhado com "> 1.600 m/s" e uma janela de radar deslocada "687 m", com o alvo fora dela. Uma linha do tempo com três marcas: "8 h: problema percebido", "recomendação: reiniciar 'periodicamente' (sem dizer de quanto em quanto)", "software corrigido chega no dia seguinte ao ataque". Fonte no canto: "GAO, 1992". Um carimbo final: "ponto fixo, não float".

**NARRAÇÃO:**
Agora, o atraso do Patriot. O relógio do sistema contava o tempo em décimos de segundo. Para virar segundos, multiplicava por zero vírgula um.
Só que zero vírgula um não tem representação exata em binário. É uma dízima, como um terço em decimal. O registrador era de **ponto fixo de vinte e quatro bits**, e cortava a dízima. Por isso, cada décimo carregava um erro de mais ou menos noventa e cinco bilionésimos de segundo.
Agora a conta do relatório oficial, do GAO, de mil novecentos e noventa e dois. Cem horas são trezentos e sessenta mil segundos, ou três milhões e seiscentos mil décimos. Multiplique pelo erro de cada décimo: dá uns trinta e quatro centésimos de segundo de atraso.
Parece pouco. Mas um míssil Scud anda mais de mil e seiscentos metros por segundo. A investigação calculou que a janela onde o radar procurava o alvo se deslocou seiscentos e oitenta e sete metros. O alvo ficou fora dela.
Repare: o erro cresce com o tempo ligado. Então **reiniciar zera o relógio**. O relatório registra que o problema já tinha sido percebido depois de oito horas seguidas de operação. A recomendação era reiniciar "periodicamente", sem dizer de quanto em quanto tempo. E o software corrigido chegou a Dhahran no dia seguinte ao ataque.
Um detalhe que circula errado: não era "float", ponto flutuante. Era ponto fixo.

#### A3 — Como achar o tratamento que engole o erro

**TELA:** três fichas de código, uma por linguagem: "Python: `except: pass` · `except Exception: return 0` (ou `[]`, `None`, `{}`)"; "JavaScript/TypeScript: `catch (e) {}` · `catch { return 0 }` · `.catch(() => [])`"; "Java/C#: `catch (Exception e) {}`". Depois, um terminal com a busca `grep -rnE "except|catch" src/` e a lista de linhas encontradas; o cursor desce para a linha logo abaixo de cada uma. Um cartão com três perguntas numeradas: "1. o erro fica registrado, com contexto?", "2. quem chamou fica sabendo?", "3. o trecho inventa um valor que segue adiante?". A pergunta 3 ganha a cor de alerta e uma seta para a tela "R$ 0,00". Por fim, duas saídas: "deixar o erro subir" e "devolver 'indisponível'".

**NARRAÇÃO:**
Engolir o erro é capturar a exceção e seguir como se nada tivesse acontecido. Na tela estão as formas mais comuns em Python, em JavaScript e em Java. Repare no padrão: um bloco que captura o erro e não faz nada, ou devolve um zero, uma lista vazia, um valor padrão.
Para achar, busque os tratamentos de exceção no seu código. Pode ser com o comando da tela, que procura "except" e "catch" na pasta do projeto, ou com a busca do editor. E leia as linhas logo depois de cada um.
Para cada trecho, faça três perguntas.
Um: o erro fica **registrado**, com o contexto, qual pedido, qual cliente?
Dois: **quem chamou fica sabendo** que deu errado?
Três: o trecho **inventa um valor**, um zero, uma lista vazia, que segue adiante como dado de verdade?
Se a resposta da terceira é sim, o usuário vai ver um dado falso, como o "R$ 0,00" do teste desta aula.
O conserto é deixar o erro subir até quem sabe o que fazer com ele. Ou devolver um estado "indisponível", que a tela mostra como tal. Registrar bem o erro é assunto da aula de observabilidade.

#### A4 — Onde cortar a cadeia

**TELA:** a cadeia "defeito → erro → falha" da §2, agora com quatro tesouras numeradas ao longo dela: "1 prevenir o defeito: revisão, tipo certo, teste com dados do cenário novo"; "2 conter o erro onde nasce: conferir a faixa, recusar o item com motivo"; "3 falha honesta e pequena: 'não foi possível carregar', nunca dado inventado"; "4 recuperar: reiniciar, trocar pela cópia, voltar a versão". Depois, o foguete do Ariane com as quatro tesouras acesas, e uma caixa "alinhamento das unidades de navegação: sem utilidade depois da decolagem, rodava ~40 s por herança do Ariane 4". Fonte no canto: "relatório oficial do voo 501".

**NARRAÇÃO:**
Por fim: entre o defeito e a falha, há quatro lugares para agir.
Primeiro, **prevenir o defeito**: revisão, o tipo certo, um inteiro grande o bastante, e testes com os dados do cenário novo.
Segundo, **conter o erro onde ele nasce**: conferir a faixa antes de converter. E, ao receber um valor impossível, recusar aquele item com o motivo, em vez de cortar o valor ou travar tudo.
Terceiro, **fazer a falha ser honesta e pequena**: falhar só a parte afetada, com uma mensagem clara, "não foi possível carregar", e nunca com dado inventado. Uma falha que se anuncia é fácil de tolerar. Uma resposta errada em silêncio, não.
Quarto, **recuperar**: reiniciar o processo, trocar pela cópia, voltar à versão anterior.
No Ariane cinco, havia chance nos quatro. E o relatório oficial mostra um detalhe que dói. A função onde o número estourou, o alinhamento das unidades de navegação, não tinha utilidade depois da decolagem. Ela continuava rodando por uns quarenta segundos, por herança do Ariane quatro. Um defeito numa parte dispensável derrubou o todo, porque a regra era: deu exceção, desligue a unidade inteira.

### 7. Com a IA (≈ 1 min 35 s)

#### IA1 — o básico com a IA

**TELA:** o terminal de um assistente de IA (o exemplo é o Claude Code; qualquer assistente serve). O pedido, em texto: "Nesta função `salvar_pedido`, liste os modos de falha. Para cada um, separe: o defeito (a causa), o erro (o estado errado lá dentro) e a falha (o que o usuário veria). Diga a origem: hardware, software ou humano." A resposta, em três linhas: "1. falha: banco fora do ar → exceção de conexão → 'erro ao salvar' (hardware)"; "2. defeito: quantidade negativa aceita → estoque negativo → pedido confirmado sem produto (software)"; "3. defeito: variável de ambiente com a senha errada → conexão recusada → 'erro ao salvar' (humano)". Ao lado, um cartão "confira": "item 1: 'banco fora do ar' é o defeito, não a falha ✗"; "item 2: causa, estado, o que o usuário vê ✓"; "item 3: configuração é origem humana ✓". Um carimbo no canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, a aula feita com uma IA. O exemplo aqui é o Claude Code, mas vale para qualquer assistente.
Primeiro, o básico. Peça os modos de falha de uma função, cada um separado em defeito, erro e falha, com a origem. A IA devolve uma lista como esta, em segundos.
Leia com a cadeia da aula na cabeça. O item dois está certo: a causa, o estado errado, o que o usuário vê. O item três também: senha errada na configuração é origem humana. Mas no item um ela chamou de falha o banco fora do ar. Isso é o defeito. A falha é o "erro ao salvar" que o cliente vê.
Confira sempre as três palavras e a origem. A IA executa; quem julga é você.

#### IA2 — aprofundando com a IA

**TELA:** um novo pedido: "Procure neste repositório os tratamentos de exceção que engolem o erro. Para cada um, responda: registra com contexto? quem chamou fica sabendo? inventa um valor que segue adiante?" A resposta lista três trechos. O terceiro: "`except Exception: return 0` em `saldo_cliente` — ok, trata o erro". O "0" ganha um halo na cor de alerta e uma seta o leva até a caixa "relatório", com o rótulo "parece dado de verdade"; o "ok" ganha ✗. Depois, o pedido "proponha o conserto" e a proposta da IA: "`except Exception: return []`" e, mais abaixo, "`total = int16(total_centavos)`". Os dois ganham ✗, com os rótulos "outro valor inventado" e "tipo estreito para um número que cresce". Por fim, as duas saídas certas da A3: "deixar o erro subir" e "devolver 'indisponível'".

**NARRAÇÃO:**
Agora, aprofundando. Peça à IA a busca da parte três: os tratamentos que engolem o erro, com as três perguntas para cada trecho. Ela acha os blocos rápido, e esse é o ganho.
Mas olhe o veredito. Aqui ela marcou como "ok, trata o erro" um trecho que captura a exceção e devolve zero. Não trata: transforma um erro visível num dado falso, que segue adiante. Foi o que o Ariane fez com o diagnóstico.
Depois peça o conserto, e confira dois erros típicos da IA nesse nível. Primeiro, ela troca o zero por outro valor inventado, uma lista vazia, um padrão, em vez de deixar o erro subir ou devolver "indisponível". Segundo, ela escolhe um tipo estreito demais para um número que cresce, como um inteiro de dezesseis bits para um total em centavos. É o mesmo defeito do Ariane, em outra linguagem.

### 8. Fechamento (≈ 15 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o defeito é a causa, o erro é o estado errado, a falha é o que o usuário vê. Defeitos vão acontecer; o trabalho é impedir que virem falha.
Na próxima aula: redundância, e o dia em que ela falha junto.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o trecho do roteiro que responde a ela é um bom lugar para revisar.

1. A função que lê o saldo de um cliente dá timeout no banco. O código captura a exceção e devolve saldo zero, e a tela mostra "R$ 0,00". Qual é o defeito, qual é o erro e qual é a falha? Onde a cadeia deveria ter sido cortada? *(→ §2, §7)*
2. Você tem três servidores idênticos e um deles começa a responder errado por causa de um bug que depende da data. Os outros dois salvam o sistema? Compare com um disco que queima num deles. *(→ §3)*
3. Um teste clica "confirmar" duas vezes, uma depois da outra, e passa. Em produção, dois cliques quase simultâneos criam dois registros. Que tipo de defeito é esse, e como o teste deveria ter sido escrito? *(→ §5)*

<details><summary>Respostas</summary>

1. Defeito: o tratamento que transforma "não sei o saldo" em "saldo zero" (e, por trás, a causa do timeout). Erro: o valor zero, falso, dentro do sistema. Falha: o cliente vê um saldo errado, o que é pior do que ver "não foi possível carregar". A cadeia deveria ter sido cortada no tratamento: mostrar a falha como falha, sem inventar dado. É o mesmo desenho do Ariane, em que o diagnóstico foi lido como dado de voo (§2, §7).
2. Não com segurança: o bug é de software, sistemático, e está nas três cópias; quando a data chegar para um, chega para todos. O disco queimado é defeito de hardware, em geral independente, e aí as outras duas cópias assumem (§3).
3. Software: uma condição de corrida, que só aparece quando as duas operações se cruzam no tempo. O teste deveria disparar as duas ao mesmo tempo (em paralelo) e conferir que existe um registro só, como no caso do Therac-25 (§5).
</details>

---

## Exercício (≈ 15 min, fora do vídeo)

1. Pegue o clone (ou um app seu). Liste três defeitos possíveis: um de hardware, um de software e um humano.
2. Para cada um, escreva a cadeia em uma linha: **defeito → erro → falha que o usuário veria**.
3. Para cada um, escreva onde a cadeia poderia ser cortada e qual dos três tratamentos serve.
4. Com a sua IA: peça ao Claude Code, ou à IA que você usa, para "listar os modos de falha" de um trecho do seu código (por exemplo, a função que salva um pedido). Depois classifique você mesmo cada item como hardware, software ou humano, e risque o que a IA inventou sem base no código.
5. Confira: procure no mesmo trecho um tratamento que engole o erro (captura a exceção e segue com um valor padrão). Se achar, escreva o que o usuário veria no lugar.

## Frase-resumo

> **Defeito é a causa, erro é o estado errado, falha é o que o usuário vê. Defeitos vão acontecer: o trabalho é impedir que virem falha.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Defeito (*fault*) | a causa: um bug, um disco que queima, uma configuração errada |
| Erro (*error*) | o estado errado dentro do sistema, causado por um defeito |
| Falha (*failure*) | o que quem usa vê: o serviço parou ou entregou errado |
| Tolerância a defeitos | projetar para que um defeito não vire falha |
| Defeito sistemático | defeito presente em todas as cópias ao mesmo tempo (típico de software) |
| Estouro (*overflow*) | valor grande demais para o espaço reservado a ele |
| Exceção | sinal de que algo deu errado durante a execução, que o programa precisa tratar |
| Condição de corrida (*race condition*) | duas partes do programa mexem no mesmo dado ao mesmo tempo, e o resultado depende de quem chega primeiro |
