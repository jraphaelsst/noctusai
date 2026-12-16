# Banco de perguntas — Aula 9.2 — Formatos de dados e compatibilidade

> Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha 9.2 da `GRADE.md` ("mudar um schema sem derrubar quem ainda usa a versão antiga") e com a ficha do módulo (decisão #15: evolução de esquema **e** faixas de valor e premissas). Documento interno. Ponteiros: `§n` = seção do roteiro; `An` = parte rotulada da seção narrada "Aprofundando" do roteiro; `aula X.Y` = aula anterior.

## Mapa do assunto

### 1. Conceitos
- versões que convivem: app não atualizado, publicação gradual, mensagens na fila, linhas antigas no banco → §2
- o dado vive mais que o código → §2
- compatibilidade para trás × para frente → §2
- formato do dado × contrato da API → §2, aula 2.4
- número de campo, esquema de escrita e de leitura, formato sem esquema → §3, A1
- lista fechada (*enum*) e valor desconhecido → §3, A1, A4
- expandir e contrair → §3, aula 7.7 §5
- bloqueio e preenchimento em lotes → A2
- faixa de valor e premissa como contrato; estouro → §4, A3

### 2. Números e contas
- inteiro de 16 bits com sinal: até 32.767 → §4, aula 1.1 §5
- inteiro de 32 bits com sinal: até 2.147.483.647 → §4, A3
- tempo até o teto = (teto − valor atual) ÷ crescimento por dia → A3
- Ariane 5: valor crescendo ~5× mais rápido no começo do voo; destruição em menos de 40 s → §1, §4

### 3. Como fazer
- regras de mudança de formato (opcional com padrão; ignorar desconhecido; não reusar; tipo novo = campo novo) → §3
- conferir se a biblioteca rejeita campo desconhecido → §3, A1
- reservar número e nome de campo removido (`reserved`) → A1
- escrever as três etapas de expandir e contrair → §3
- saber quais comandos travam a tabela; índice sem bloquear escritas; preencher em lotes; `lock_timeout` → A2
- achar o tipo de uma coluna e o valor atual (`\d`, `SELECT max(id)`) → A3
- ordem de publicação: quem lê antes de quem escreve → A4

### 4. Julgamento
- compatibilidade custa (código com dois formatos, migração em etapas, números que não voltam) × atualizar tudo junto, que não existe → §5
- obrigatoriedade só depois do preenchimento → A2
- alerta antes do teto, validação na entrada → A3
- reaproveitar componente: testar com a faixa do lugar novo → §6

### 5. Crenças erradas (com o que as refuta)
- "o código não mudou, então nada quebra" → Ariane 5: o dado mudou (§1, §4)
- "JSON não tem esquema, então qualquer mudança é compatível" → bibliotecas que rejeitam campo desconhecido; renomear quebra (§3, A1)
- "o estouro derrubou o foguete" → a cadeia: exceção desliga a unidade, reserva já caída, diagnóstico lido como dado (§4)
- "redundância salvaria" → a reserva rodava o mesmo software (§4; o modo comum é da aula 7.2)
- "acrescentar valor numa lista não muda nenhum campo, então é seguro" → leitor antigo que só conhece dois valores (§3)
- "migração certa não derruba o site" → bloqueio numa tabela grande (A2)
- "dá para renomear a coluna junto com o código novo" → publicação gradual: metade procura o nome antigo (§3, §8)

### 6. Casos reais
- voo 501 do Ariane 5, 4/6/1996 (relatório Lions, 1996) → §1, §4, §6
- app antigo no celular falando com a API nova → §2

### 7. Ligações
- vem de: número que não cabe (16 e 32 bits) → aula 1.1 §5 · mudança compatível, lista fechada, expandir e contrair na API → aula 2.4 §2 · as duas versões convivem no deploy → aula 7.7 §5 · redundância de modo comum → aula 7.2
- vai para: decisão sem registro no Ariane (9.3)
- confunde-se com: versionamento de API (contrato da conversa) × formato do dado (o que se grava e fica) → §2

### Lacunas que ficaram
- Compatibilidade transitiva de esquema e registro de esquemas (*schema registry*) com modos de compatibilidade: fora do escopo desta aula; ficam para o módulo 13 (dados derivados e eventos), se a grade pedir.
- Regras de bloqueio de outros bancos (MySQL etc.) não são detalhadas; A2 usa o PostgreSQL e manda conferir a documentação.

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que versões diferentes convivem e o dado vive mais que o código;
- **O2** diferenciar compatibilidade para trás de compatibilidade para frente num cenário;
- **O3** decidir se uma mudança de formato é segura, aplicando as regras e evitando as duas armadilhas (regravação e lista fechada);
- **O4** planejar uma mudança de banco em expandir e contrair, sem travar a tabela e na ordem certa de publicação;
- **O5** encontrar uma premissa de faixa e calcular quanto falta até o teto;
- **O6** explicar o Ariane 5 na versão precisa e criticar o reaproveitamento sem teste da faixa nova.

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique o que quer dizer "o dado vive mais que o código" e cite três lugares onde versões diferentes convivem num sistema real.
- *Gabarito:* o código troca a cada publicação; o dado gravado fica por anos. Convivem: o app de quem não atualiza, os servidores durante a publicação gradual (metade antiga, metade nova), as mensagens antigas esperando na fila e as linhas gravadas por todas as versões no banco.
- *Erro típico:* "quando publico a versão nova, a antiga some". Nunca some de uma vez: há celulares, filas e linhas antigas.

**P2 · O2 · diferenciar · → §2**
Classifique cada caso como compatibilidade para trás ou para frente: (a) o código novo lê uma linha gravada em 2019; (b) o app de seis meses atrás lê a resposta da API nova; (c) o consumidor antigo da fila recebe uma mensagem no formato novo; (d) o worker recém-publicado processa uma mensagem antiga que esperava na fila.
- *Gabarito:* (a) para trás; (b) para frente; (c) para frente; (d) para trás. Regra: código novo lendo dado antigo = para trás; código antigo lendo dado novo = para frente.
- *Erro típico:* classificar pelo calendário ("2019 é passado, então é para trás" e tudo que é novo "para frente") sem olhar quem é o código e quem é o dado.

**P3 · O3 · decidir · → §3**
Você quer acrescentar o campo `cupom` às mensagens de pedido da fila e marcá-lo como obrigatório, sem valor padrão. O que quebra, e como fazer certo?
- *Gabarito:* o código novo não consegue ler as mensagens antigas que ainda estão na fila, sem `cupom` (quebra a compatibilidade para trás). Certo: campo opcional com valor padrão (ex.: vazio = sem cupom).
- *Erro típico:* achar que o problema é só do código antigo. Aqui quem quebra é o novo, lendo dado antigo.

**P4 · O3 · diferenciar · → §3, A1**
Como Protocol Buffers, Avro e JSON identificam um campo, e o que isso muda na hora de remover um campo?
- *Gabarito:* Protocol Buffers pelo número (o removido vai para `reserved`, número e nome); Avro pelo nome, comparando esquema de escrita e de leitura (só remove campo que tinha padrão); JSON pelo nome no texto, sem esquema (vale o combinado do time, e quem exige o campo quebra).
- *Erro típico:* "os três seguem as mesmas regras". Seguem os mesmos princípios, com mecanismos diferentes.

**P5 · O3 · refutar · → §3, A1**
Um colega diz: "a gente usa JSON, que não tem esquema, então pode acrescentar ou renomear campo à vontade". Responda.
- *Gabarito:* acrescentar só é seguro se quem lê ignora campo desconhecido, e algumas bibliotecas rejeitam por padrão (o Jackson, de Java, falha se ninguém mudar a configuração). Renomear é remover um campo e criar outro: quebra quem lê o nome antigo. Sem esquema, as regras não somem; viram combinado do time.
- *Erro típico:* confundir "sem esquema no formato" com "sem contrato". O contrato existe no código de quem lê.

**P6 · O3 · decidir · → §3, A1**
O campo `telefone` (número 3 num esquema Protocol Buffers) foi removido. No mês seguinte, alguém propõe usar o número 3 para o novo campo `cpf`. O que você responde?
- *Gabarito:* não: dados antigos, guardados em algum lugar, têm telefones no campo 3 e seriam lidos como CPF. O número 3 vai para `reserved`, e o CPF ganha número novo.
- *Erro típico:* "o 3 está livre, ninguém usa mais". O código não usa; o dado antigo ainda usa.

**P7 · O3 · interpretar · → §3, A4**
Depois de uma publicação, o log de um consumidor da fila mostra centenas de linhas `ERRO valor inesperado 'devolvido' para StatusPedido`. O que aconteceu, e o que faltou?
- *Gabarito:* um valor novo entrou numa lista fechada, e o consumidor antigo não tinha caminho para valor desconhecido. Faltou: (1) o caminho para valor desconhecido (§3); (2) a ordem de publicação: primeiro quem lê, preparado para "devolvido", depois quem escreve (A4).
- *Erro típico:* "o banco corrompeu o dado". O dado está certo; o leitor é que é antigo.

**P8 · O4 · decidir · → §3, A4, aula 7.7 §5**
Você quer renomear a coluna `nome` para `nome_completo`, com publicação gradual. Escreva o plano, com o que o código faz em cada etapa.
- *Gabarito:* expandir: criar `nome_completo`; publicar o código que escreve nas duas e lê a nova quando existir (senão a antiga). Migrar: preencher `nome_completo` nas linhas antigas, em lotes. Passar a ler só a nova. Contrair: remover `nome` quando nenhuma versão do código ler mais dela.
- *Erro típico:* `RENAME COLUMN` na mesma publicação: metade dos servidores ainda procura `nome` e falha.

**P9 · O4 · achar · → A2**
Antes de rodar uma migração numa tabela de 80 milhões de linhas, que perguntas você faz para cada comando, e como cria um índice novo sem bloquear as escritas (no PostgreSQL)?
- *Gabarito:* para cada comando: que bloqueio ele pede e se lê ou reescreve a tabela inteira (mudar tipo reescreve; `NOT NULL` confere todas as linhas; coluna que aceita vazio é rápida). Índice: `CREATE INDEX CONCURRENTLY`. Preenchimento em lotes e `lock_timeout` como proteção.
- *Erro típico:* "se a migração está certa, não tem problema". Certa e lenta, com a tabela travada, para o site do mesmo jeito.

**P10 · O5 · calcular · → A3, aula 1.1 §5**
O `id` da tabela de eventos é um inteiro de 32 bits com sinal. Hoje o maior `id` é 1.950.000.000, e a tabela recebe 1,5 milhão de linhas por dia. Quantos dias faltam até o teto? O que você faz?
- *Gabarito:* (2.147.483.647 − 1.950.000.000) ÷ 1.500.000 ≈ 197,5 milhões ÷ 1,5 milhão ≈ **131 dias**. Planejar já a troca para 64 bits (`bigint`), em etapas, e pôr um alerta bem antes do teto.
- *Erro típico:* usar 4,29 bilhões como teto. Esse é o teto sem sinal; com sinal, um bit vai para o sinal e o teto é ~2,1 bilhões.

**P11 · O5 · achar · → A3**
Como você descobre, no PostgreSQL, se a coluna `pedidos.id` corre risco de estourar?
- *Gabarito:* ver o tipo com `\d pedidos` no `psql` (`integer` = 32 bits, `bigint` = 64 bits); ver o valor atual com `SELECT max(id) FROM pedidos;` e repetir depois de uns dias para ter o crescimento; fazer a conta do tempo até o teto.
- *Erro típico:* olhar só o tipo. Sem o valor atual e a velocidade, não dá para saber se o risco é para daqui a dez dias ou dez anos.

**P12 · O6 · explicar · → §4**
Explique, na versão precisa, a cadeia que levou o Ariane 5 a se destruir.
- *Gabarito:* uma rotina convertia um valor ligado à velocidade horizontal (64 bits, ponto flutuante) para inteiro de 16 bits com sinal (até 32.767); no Ariane 5 o valor crescia ~5× mais rápido e estourou; a exceção desligou a unidade de navegação; a reserva, com o mesmo software, já tinha caído igual; o computador de bordo leu o diagnóstico como dado de voo e mandou os bocais ao desvio máximo.
- *Erro típico:* "o estouro derrubou o foguete". O estouro foi o começo; a falha veio do tratamento da exceção e da leitura do diagnóstico como dado.

**P13 · O6 · refutar · → §1, §6**
"O Ariane 5 caiu por causa de um bug introduzido no código novo." Responda.
- *Gabarito:* o código do sistema de navegação não mudou: veio do Ariane 4, onde funcionou em dezenas de voos. O que mudou foi o dado que entrava nele. E os testes com a trajetória do Ariane 5 ficaram de fora, porque o software "já funcionava".
- *Erro típico:* procurar o erro numa linha nova. A lição é a faixa de entrada do lugar novo.

**P14 · O4 · interpretar · → §3, §8, A2**
A IA entregou, para ir junto com o código novo: `ALTER TABLE clientes RENAME COLUMN telefone TO telefone_e164;` seguido de `ALTER TABLE clientes ALTER COLUMN telefone_e164 SET NOT NULL;`. Aponte os dois problemas.
- *Gabarito:* (1) renomear na mesma publicação: durante a publicação gradual, os servidores antigos procuram `telefone` e falham; (2) tornar obrigatória numa tabela grande trava a tabela enquanto confere todas as linhas, e falha se houver linha antiga vazia. Certo: expandir, preencher em lotes, contrair, e a obrigatoriedade no fim.
- *Erro típico:* ver só o primeiro problema. O segundo é o que para o site mesmo com o código todo atualizado.

**P15 · O4 · interpretar · → §8**
A IA propôs, numa publicação só: "(1) `ALTER TABLE clientes RENAME COLUMN cliente_nome TO nome;` (2) `ALTER TABLE clientes ADD COLUMN canal text NOT NULL;` (3) publicar o código novo, que lê `nome` e grava `canal`." A API roda em vários servidores, com publicação gradual. O que dá errado?
- *Gabarito:* (1) durante a publicação gradual, metade dos servidores ainda procura `cliente_nome` e falha: o certo é expandir (coluna nova, escrever nas duas), migrar o dado antigo em lotes e contrair depois (§3); (2) coluna obrigatória sem valor padrão: o código antigo, que não conhece `canal`, falha ao gravar; numa tabela grande, ainda trava a tabela para conferir (A2). A obrigatoriedade vem no fim.
- *Erro típico:* "a publicação dura poucos minutos, então tudo bem". Durante esses minutos, metade dos pedidos falha.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2 · O3: P3, P4, P5, P6, P7 · O4: P8, P9, P14, P15 · O5: P10, P11 · O6: P12, P13.
- **Contagem por tipo:** explicar 2 (P1, P12) · diferenciar 2 (P2, P4) · calcular 1 (P10) · achar 2 (P9, P11) · decidir 3 (P3, P6, P8) · refutar 2 (P5, P13) · interpretar 3 (P7, P14, P15). **Total: 15.**
- **Ponteiros:** §1–§8 e A1–A4 desta aula; aulas anteriores 1.1 §5, 2.4 §2, 7.7 §5 (todas existem e ensinam o ponto). Nenhum aponta aula posterior.
- **Como fazer ensinado:** a pergunta do exercício "a migração trava a tabela?" não tinha onde ser aprendida → agora A2. "Duas premissas de faixa escondidas" → A3 ensina onde procurar.
- **Todo item do mapa tem seção:** sim, exceto as "Lacunas que ficaram", que não são cobradas.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O6; "Para aprofundar" A1–A4 criado (como cada formato aplica as regras, com o padrão do Jackson e do Pydantic; mudar o banco sem travar a tabela, no PostgreSQL; achar premissas de faixa e calcular o tempo até o teto; ordem de publicação, quem lê antes de quem escreve). Teste da aula: ponteiros; pergunta 2 ganhou a tabela grande e a obrigatoriedade; pergunta 3 (memória do Ariane) trocada por uma de interpretar (migração da IA). Glossário: esquema de escrita/leitura, bloqueio, preenchimento em lotes. Narração sem mudança (842 palavras). Conteúdo existente conferido contra o relatório Lions (estouro de 64 bits ponto flutuante para 16 bits com sinal; ~5× mais rápido; exceção, reserva já caída, diagnóstico lido como dado): sem erro. Lacuna corrigida: o exercício pedia para avaliar se a migração trava a tabela, sem nenhuma aula ensinar bloqueio.
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- 2026-12-15 — checagem de fatos: 4 confirmados (64 → 16 bits; ~5× mais rápido; menos de 40 s; trajetória do Ariane 5 fora dos testes), 0 corrigidos, 0 sem fonte
- **2026-12-15 (ordem nova da aula):** o Com a IA (§8) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §8 continuam válidos. Pergunta nova P15 (interpretar a saída da IA no IA2, → §8). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
