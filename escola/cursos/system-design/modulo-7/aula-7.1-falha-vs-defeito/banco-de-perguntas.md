# Banco de perguntas — Aula 7.1 — Falha vs defeito: falhas vão acontecer

> Documentação interna. Método: skill `escola-conteudo-e-perguntas`. Ponteiros: `→ §n` = seção n do roteiro; `→ An` = parte An da seção "Aprofundando" (narrada); `→ aula X.Y §n` = aula anterior.

## Mapa do assunto

### Conceitos
- Defeito (*fault*): a causa (bug, disco queimado, configuração errada) → §2
- Erro (*error*): o estado errado dentro do sistema → §2
- Falha (*failure*): o que quem usa vê; o serviço parou ou entregou errado → §2
- Tolerância a defeitos: impedir que o defeito vire falha → §2
- Três origens: hardware (aleatório, em geral independente), software (sistemático, em todas as cópias), humano (configuração, operação) → §3
- Exceção e estouro (*overflow*) → §2, glossário
- Condição de corrida → §5
- Falha honesta (que se anuncia) × falha silenciosa (dado falso que segue adiante) → §7, A4

### Números e contas
- Escala de hardware: com 10.000 discos, algum queima praticamente todo dia; a conta `defeitos por dia ≈ N ÷ MTTF em dias` → §3, A1
- Patriot: erro de truncamento de 0,1 s em ponto fixo de 24 bits, ~0,34 s em 100 h, janela deslocada ~687 m, 28 mortos → §3, A2
- Ariane 5: ~37 s depois da ignição (≈ 30 s depois da decolagem), inteiro de 16 bits, 7 conversões arriscadas, 4 protegidas → §1, §2, §5
- Therac-25: 6 acidentes conhecidos, 3 mortes; edição rápida da prescrição (~8 s) → §3, §5

### Como fazer
- Escrever a cadeia defeito → erro → falha de um caso em uma linha → §2 (exercício)
- Achar no código o tratamento que engole o erro (busca por `except`/`catch`, três perguntas por trecho) → §7, A3
- Escolher onde cortar a cadeia (prevenir, conter, falhar honesto, recuperar) → A4
- Testar concorrência disparando as operações ao mesmo tempo → §5

### Julgamento
- Cada origem pede um tratamento: redundância (hardware), testar no cenário novo, isolar, reiniciar e medir (software), interface clara e voltar atrás rápido (humano) → §3
- Ninguém tolera tudo: escolher quais defeitos tolerar e escrever os que não se tolera, com motivo → §4
- Decisão sem justificativa escrita vira armadilha → §5
- Falha honesta é melhor que dado inventado → §7, A4

### Crenças erradas (com o caso que refuta)
- "Sistema confiável é o que não tem defeito" → refuta: Ariane 5 tinha duas chances de conter e perdeu as duas → §2
- "O Ariane caiu porque um número não coube" (a história inteira) → refuta: a política de desligar a unidade e a leitura do diagnóstico como dado de voo → §1, §2
- "Esse código já funcionou, pode reaproveitar" → refuta: código do Ariane 4 com premissas de um foguete mais lento → §5
- "Mais servidores resolvem bug" → refuta: defeito de software está em todas as cópias (Ariane, Patriot) → §3
- "Se passou no teste, não tem corrida" → refuta: Therac-25, testes no ritmo de iniciante → §5
- "Capturar a exceção e devolver zero é tratar o erro" → refuta: o diagnóstico lido como dado de voo; o saldo "R$ 0,00" → §7, A3
- "O Patriot usava float" → refuta: GAO, registrador de ponto fixo de 24 bits → A2

### Casos reais
- Ariane 5, voo 501, 4/6/1996 (relatório Lions, 1996) → §1, §2, §5, A4
- Patriot em Dhahran, 25/2/1991 (GAO/IMTEC-92-26) → §3, A2
- Therac-25, 1985–1987 (Leveson e Turner, 1993) → §3, §5
- Estudo de grandes serviços de internet: erro de configuração como causa principal de quedas (citado no DDIA cap. 1) → §3

### Ligações
- Vem de: aula 0.3 (defeito × falha, primeira vez) → aula 0.3; aula 1.1 (bits, inteiros e a dízima binária) → aula 1.1; aula 1.3 (condição de corrida) → aula 1.3
- Vai para: 7.2 (redundância e o modo comum), 7.4 (conter a falha de uma dependência), 7.6 (registrar o erro), 7.8 (provocar defeitos de propósito), módulo 12 (concorrência) — não cobrados aqui
- Confunde-se com: "erro" no sentido do dia a dia (qualquer problema) × erro como estado interno → §2

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar e aplicar a cadeia defeito → erro → falha a um caso novo, dizendo onde ela poderia ter sido cortada (§2, A4)
- **O2** diferenciar defeitos de hardware, software e humanos e escolher o tratamento de cada (§3)
- **O3** calcular a ordem de grandeza de defeitos de hardware em escala e de um erro que cresce com o tempo ligado (A1, A2)
- **O4** encontrar no código o tratamento que engole o erro e dizer o que o usuário veria (§7, A3)
- **O5** decidir como conter um defeito para que vire uma falha honesta e pequena (§4, A4)
- **O6** criticar os argumentos "já funcionou", "mais servidores resolvem" e "devolver zero é tratar" com um caso real (§3, §5, §7)
- **O7** desenhar um teste que pegue uma condição de corrida (§5)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, com suas palavras, por que "um número não coube na variável" não basta para explicar a perda do Ariane 5. Quais foram as duas chances de conter o estrago?
- *Gabarito:* o estouro foi o defeito que virou erro (a exceção). A falha veio de duas decisões depois dele: a regra "deu exceção, desligue a unidade", que derrubou as duas unidades (a reserva rodava o mesmo programa), e a interface, em que o computador de bordo leu a mensagem de diagnóstico como dado de voo. Cada uma era uma chance de conter.
- *Erro típico:* parar no estouro ("faltou proteger a conversão"). Proteger a conversão era uma correção, mas a lição da aula é que o sistema precisava conter o defeito mesmo sem saber qual seria.

**P2 · O1 · diferenciar · → §2**
O certificado TLS de uma API venceu numa sexta à noite, e os aplicativos passaram a recusar a conexão. Separe o defeito, o erro e a falha.
- *Gabarito:* defeito: ninguém renovou o certificado (não havia renovação automática nem lembrete), defeito humano/de processo. Erro: o servidor apresenta um certificado vencido. Falha: os usuários não conseguem usar o app.
- *Erro típico:* chamar o certificado vencido de defeito. Ele é o estado errado (erro); a causa é a renovação que não aconteceu.

**P3 · O2 · diferenciar · → §3**
Por que três servidores iguais protegem contra um disco que queima, mas não contra um bug? Dê um exemplo real do segundo caso.
- *Gabarito:* defeito de hardware é aleatório e em geral independente: um disco queima, os outros seguem. Defeito de software é sistemático: está em todas as cópias e dispara nas mesmas condições. Ariane 5 (as duas unidades com o mesmo programa) ou Patriot (todo sistema ligado por muito tempo deriva igual).
- *Erro típico:* "protege, porque os outros dois assumem". Os outros dois têm o mesmo bug e recebem os mesmos dados.

**P4 · O3 · calcular · → A1**
Um provedor tem 4.000 discos, com MTTF de 20 anos. Quantos defeitos de disco ele deve esperar por dia e por ano? O que isso muda no desenho?
- *Gabarito:* 20 anos ≈ 7.300 dias. 4.000 ÷ 7.300 ≈ 0,55 por dia, cerca de **um a cada dois dias**, uns **200 por ano**. Defeito de disco deixa de ser exceção e vira rotina: a troca tem de ser automática (redundância), não um incidente.
- *Erro típico:* "MTTF de 20 anos, então um disco só deve falhar daqui a 20 anos". O MTTF é a média de **um** disco; com milhares, a soma dá defeitos constantes.

**P5 · O3 · calcular · → A2**
Um equipamento soma 0,01 s a cada tique do relógio, e cada soma carrega um erro de 0,0000002 s. Quanto o relógio estará errado depois de 50 horas ligado? E se ele for reiniciado a cada 8 horas?
- *Gabarito:* 50 h = 180.000 s = 18.000.000 tiques × 0,0000002 ≈ **3,6 s**. Reiniciado a cada 8 h: 8 h = 2.880.000 tiques × 0,0000002 ≈ **0,58 s** no pior momento. O erro cresce com o tempo ligado; reiniciar zera.
- *Erro típico:* contar em segundos em vez de tiques (180.000 × 0,0000002 = 0,036 s). O erro é por soma, e há uma soma por tique.

**P6 · O4 · achar · → A3**
Você recebeu um repositório em Python. Como encontra os trechos que engolem erro, e quais três perguntas faz para cada trecho encontrado?
- *Gabarito:* buscar os tratamentos de exceção (por exemplo `grep -rnE "except( [A-Za-z]+)?:" .`, e no JavaScript `catch`) e ler o que vem depois de cada um. As três perguntas: (1) o erro é registrado com contexto? (2) quem chamou fica sabendo que deu errado? (3) o trecho inventa um valor (0, lista vazia, `None`) que segue adiante como se fosse dado de verdade?
- *Erro típico:* procurar só `except: pass`. Engolir também é `return 0` ou `return []` dentro do `except`: parece tratado e é pior, porque o valor falso circula.

**P7 · O4 · interpretar · → §7, A3**
Leia o trecho, usado no painel de vendas da diretoria:
```js
async function totalDoDia() {
  try { return await api.totalVendas(hoje) }
  catch { return 0 }
}
```
A API caiu às 9h. O que a diretoria vê, e por que isso é pior do que uma mensagem de erro?
- *Gabarito:* vê "R$ 0,00 vendidos hoje", um dado falso com cara de verdadeiro. Pode levar a uma decisão errada (cortar campanha, acionar o time) e ninguém sabe que a API caiu. Uma falha honesta ("não foi possível carregar") mostra o problema e não engana. É o desenho do Ariane: o diagnóstico lido como dado.
- *Erro típico:* "não aparece nada de errado, então o tratamento funcionou". Esconder a falha não é tratar; é transformá-la em dado falso.

**P8 · O5 · decidir · → §4, A4**
Um job noturno importa pedidos de parceiros e grava o valor em centavos num inteiro de 32 bits (máximo 2.147.483.647). Um parceiro novo manda um pedido de R$ 25 milhões. Qual destas reações você escolhe, e por quê? (a) cortar o valor no máximo e seguir; (b) pular o pedido sem avisar; (c) parar o lote inteiro; (d) recusar só esse pedido, registrar o motivo, alertar e seguir com os outros.
- *Gabarito:* R$ 25 milhões = 2,5 bilhões de centavos, maior que o máximo. **(d)**: contém o defeito naquele registro, gera uma falha honesta e pequena e mantém o resto funcionando. Depois, corrigir o tipo (inteiro de 64 bits ou decimal). (a) inventa um valor falso; (b) some com um pedido em silêncio; (c) transforma um registro ruim em falha de todos.
- *Erro típico:* (a) "pelo menos não quebra". É exatamente a conversão sem proteção do Ariane, agora com um dado errado gravado.

**P9 · O6 · refutar · → §5**
Um colega diz: "esse módulo de cálculo roda há cinco anos sem bug no sistema antigo; vamos reaproveitar no app novo sem mexer". Responda com um caso real.
- *Gabarito:* o código do Ariane 4 "já tinha voado" muitas vezes. No Ariane 5, mais rápido, a velocidade horizontal ficou maior do que a premissa do código antigo, e a conversão estourou. Código carrega as premissas do sistema onde nasceu: antes de reaproveitar, listar essas premissas (faixa de valores, volume, ritmo) e testar com os dados do cenário novo.
- *Erro típico:* "cinco anos sem bug provam que está certo". Provam que está certo **para aquelas entradas**.

**P10 · O6 · refutar · → §3, A2**
Alguém afirma: "bug de software se resolve com mais servidores, igual disco". Refute com o Patriot.
- *Gabarito:* o erro do Patriot estava no cálculo do relógio, em toda bateria. Mais baterias iguais, ligadas o mesmo tempo, derivariam igual. O que ajudava era tratar o software: corrigir o cálculo, ou reiniciar periodicamente (o tempo ligado era o que fazia o erro crescer), e medir em operação.
- *Erro típico:* "uma das baterias pegaria o míssil". Todas carregam o mesmo defeito sistemático.

**P11 · O7 · explicar · → §5**
Explique por que o defeito mais grave do Therac-25 nunca apareceu nos testes, e como um teste deveria ter sido montado para pegá-lo.
- *Gabarito:* era uma condição de corrida: duas partes do programa mexiam na prescrição, e o resultado dependia de quem chegava primeiro. Ela só aparecia quando um operador experiente editava a prescrição em poucos segundos; os testes eram feitos devagar, uma ação depois da outra. O teste certo dispara as operações ao mesmo tempo (em paralelo) e confere o resultado.
- *Erro típico:* "faltou testar mais vezes". Repetir o mesmo teste sequencial mil vezes nunca cruza as operações no tempo.

**P12 · O2 · decidir · → §3**
No painel interno, o comando "apagar dados de teste" fica a um clique de "apagar dados de produção", com o mesmo visual. Um estagiário apagou a produção. O time quer "demitir e treinar melhor". O que a aula sugere no lugar?
- *Gabarito:* é um defeito humano, e o tratamento é de desenho: interface que torna o certo fácil e o errado difícil (ambientes com cor e nome bem diferentes, confirmação digitando o nome do ambiente, permissão separada para produção) e voltar atrás rápido (backup testado). Treinar ajuda, mas não substitui o desenho.
- *Erro típico:* tratar como culpa individual. O Therac-25 mostra o padrão: a interface ensinou os operadores a apertar "prosseguir".

**P13 · O1 · interpretar · → §2**
Leia a linha do tempo de um incidente:
`10:02 disco do servidor 3 chega a 100%` · `10:03 gravação no arquivo de pedidos falha; exceção capturada, processo segue` · `10:03–10:40 servidor 3 responde "pedido criado" sem gravar` · `10:41 clientes reclamam de pedidos sumidos`.
Aponte o defeito, o erro e a falha, e o primeiro ponto em que a cadeia poderia ter sido cortada.
- *Gabarito:* defeito: disco cheio (e a falta de alerta de espaço). Erro: a gravação falhou e o processo seguiu num estado errado, confirmando sem gravar. Falha: pedidos confirmados que não existem. Primeiro corte: o tratamento das 10:03, que deveria recusar o pedido (falha honesta) ou tirar o servidor de serviço, em vez de responder "criado".
- *Erro típico:* chamar de falha o disco cheio. O usuário não vê o disco; ele vê o pedido sumido.

**P14 · O4 · interpretar · → §7, A3**
Você pediu à IA que revisasse os tratamentos de exceção de um serviço. Um trecho da resposta:
`buscar_frete(): except TimeoutError: return 0.0 — ok, trata o timeout do fornecedor` · `conserto sugerido para os demais: except Exception: return []`.
O veredito e o conserto estão certos? O que o usuário veria, e o que você pede no lugar?
- *Gabarito:* não. Devolver frete 0,00 no timeout inventa um valor que segue adiante como dado de verdade: o cliente vê "frete grátis" e o pedido fecha com frete errado. O conserto sugerido repete o erro com outro valor (lista vazia). No lugar: deixar o erro subir até quem sabe o que fazer, ou devolver um estado "frete indisponível" que a tela mostra como tal, registrando o erro com contexto.
- *Erro típico:* aceitar o "ok, trata o timeout" porque o bloco existe. Capturar não é tratar; a terceira pergunta da A3 (inventa um valor?) reprova o trecho.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P2, P13 · O2: P3, P12 · O3: P4, P5 · O4: P6, P7, P14 · O5: P8 · O6: P9, P10 · O7: P11.
- **Toda pergunta aponta seção que existe e ensina aquilo:** P4 usa a fórmula de A1; P5 a conta por tique de A2; P6 a busca e as três perguntas de A3; P8 os quatro pontos de corte de A4 (o limite de 32 bits vem dado na pergunta).
- **Todo item do mapa tem seção:** sim; as ligações para aulas posteriores não são cobradas.
- **Contagem por tipo:** explicar 2 (P1, P11) · calcular 2 (P4, P5) · achar 1 (P6) · diferenciar 2 (P2, P3) · decidir 2 (P8, P12) · refutar 2 (P9, P10) · interpretar 3 (P7, P13, P14). **Total: 14.**

## Revisão
- 2026-12-15 (revisão 2): mapa em 7 camadas; objetivos O1–O7; "Para aprofundar" novo com A1 (a conta dos discos com MTTF), A2 (a conta do Patriot e o reinício periódico), A3 (como achar o tratamento que engole o erro: o passo 5 do exercício pedia isso sem ensinar o como) e A4 (onde cortar a cadeia, com o caso da função do Ariane que nem era necessária depois da decolagem). Narração sem mudança (900 palavras). Teste da aula mantido, com ponteiros. Lacunas que ficaram: a taxa de defeito de disco medida em campo (diferente do MTTF de fábrica) não é tratada; o "log com contexto" fica para a 7.6.
- 2026-12-15: "Para aprofundar" virou a seção narrada "Aprofundando" (§6), com A1–A4 narrados em TELA/NARRAÇÃO (775 palavras, ≈ 4 min 25 s); sem teto de tempo; narração total 1675 palavras (~9,6 min). Ponteiros `→ An` mantidos.
- 2026-12-15 — checagem de fatos: 9 confirmados (Patriot: data, 28 mortos, 100 h, 24 bits, 0,34 s, 687 m, 8 h, correção no dia seguinte; Ariane: 7 conversões/4 protegidas, ~40 s de alinhamento), 1 corrigido ("37 segundos depois [de subir]" → "37 segundos depois da ignição": a decolagem foi ~7 s depois de H0), 0 sem fonte; Therac-25 não reaberto nesta rodada
- 2026-12-15: ordem Da prática → Aprofundando → Com a IA; o "Com a IA" virou demonstração (IA1 o básico com a IA, IA2 aprofundando com a IA), com os erros típicos antigos mantidos na IA2. Ponteiros `→ §n` do Com a IA continuam válidos. Pergunta nova: P14 (interpretar a saída da IA na IA2, → §7, A3). Total 14.
