# Banco de perguntas — Aula 9.1 — Manutenibilidade: operar, simplificar, evoluir

> Feito pela skill `escola-conteudo-e-perguntas` em 2026-12-15, comparado com a linha 9.1 da `GRADE.md` ("explicar por que simplicidade e capacidade de evoluir também são requisitos, e escrever um requisito de manutenibilidade que dá para medir, incluindo tempo de entrega da mudança e taxa de falha de mudança"). Documento interno: o aluno vê só o teste da aula; o resto serve para quiz, revisão espaçada e prova. Ponteiros: `§n` = seção do roteiro; `An` = parte rotulada da seção narrada "Aprofundando" do roteiro; `aula X.Y` = aula anterior.

## Mapa do assunto

### 1. Conceitos
- manutenibilidade; a maior parte do custo está em manter → §1
- os três pilares: operar, simplificar, evoluir → §2
- complexidade acidental × essencial → §2, A3
- os quatro sintomas: rigidez, fragilidade, imobilidade, viscosidade (do desenho e do ambiente) → §3
- tempo de entrega da mudança, taxa de falha de mudança, tempo para restaurar → §4, A1
- frequência de publicação (o quarto número DORA) → A1
- código flexível como oposto do rígido → §6

### 2. Números e contas
- tempo de entrega = hora em produção − hora do merge/commit; mediana do mês → A1
- taxa de falha = publicações com correção, volta atrás ou recurso desligado ÷ total → A1
- tempo para restaurar = do início do problema até o normal → A1
- rigidez com número: arquivos por regra e por mudança → A2
- requisito com número e janela (ex.: 2 dias úteis, mediana mensal) → §4, A4

### 3. Como fazer
- tirar os números de entrega do histórico de versões e do registro de publicações → A1
- procurar os sinais de cada sintoma (busca pelo nome da regra, `git show --stat`, teste isolado, cronômetro) → A2
- escrever o requisito em quatro partes → A4
- usar o nome do sintoma como crítica na revisão de código → §6
- pedir à IA a lista de lugares onde a regra vive antes de mudar → §8

### 4. Julgamento
- quando abstrair: IO que você não controla + duas implementações hoje (o substituto de teste conta) → §5, aula 0.5
- manter fácil custa tempo agora e disputa com funcionalidade → §5
- curar viscosidade barateando o caminho certo, não pedindo disciplina (opinião do curso) → §6
- mediana, não média, para tempos de entrega → A1

### 5. Crenças erradas (com o que as refuta)
- "o custo está em construir" → a linha do tempo de lançamento × manutenção (§1)
- "ninguém reclamou, então está bem" → o tempo de cada mudança subindo mês a mês (§4)
- "manutenibilidade é opinião, não dá para medir" → os números de entrega (§4, A1)
- "abstrair tudo agora protege o futuro" → abstração com uma implementação só é complexidade acidental (§5)
- "toda complexidade é ruim" → a essencial vem do problema (§2, A3)
- "o apodrecimento tem um culpado" → vem de muitas entregas com atalho inofensivo (§6)
- "entregar rápido faz quebrar mais" → nos dados da pesquisa DORA, velocidade e estabilidade andaram juntas (A1)

### 6. Casos reais
- sistema de comissões que ninguém quer tocar (simulado) → §1–§4
- pesquisa DORA / *Accelerate* (2018): os números de entrega → §4, A1
- texto de Robert Martin (2000): os quatro sintomas → §3

### 7. Ligações
- vem de: KISS e YAGNI, regra de abstração → aula 0.5 · requisito não funcional com número e janela → aula 5.2 · esteira de publicação e voltar atrás → aula 7.7 · alertas → aula 7.6
- vai para: compatibilidade de formatos (9.2), dívida e legado com os mesmos sintomas (9.3), fronteiras de módulo (9.4)
- confunde-se com: operar × disponibilidade (operar é a facilidade de manter rodando, não o percentual no ar) → §2; rigidez × fragilidade → §3

### Lacunas que ficaram
- Faixas de referência dos relatórios DORA (elite, alto, médio, baixo) não entram com valores: mudam por ano; A1 manda consultar o relatório mais recente.
- Os sinais da A2 são heurísticas do curso, não métricas padronizadas.

## Objetivos

Ao final, o aluno consegue:
- **O1** explicar por que manutenibilidade é requisito e o que cada um dos três pilares cobre;
- **O2** diferenciar complexidade essencial de acidental e os quatro sintomas entre si;
- **O3** encontrar, no próprio sistema, os dados dos números de entrega e os sinais dos sintomas;
- **O4** calcular tempo de entrega, taxa de falha de mudança e tempo para restaurar a partir de registros;
- **O5** escrever um requisito de manutenibilidade que dá para medir;
- **O6** decidir quando abstrair e criticar a cura da viscosidade (caminho barato × disciplina).

## Banco de perguntas

**P1 · O1 · explicar · → §1, §2**
Explique com suas palavras por que "ser fácil de manter" é requisito, e não capricho de programador.
- *Gabarito:* a maior parte do custo de um software vem depois do lançamento: corrigir, adaptar, operar e mudar, por anos. Se cada mudança fica cara, o negócio paga em semanas por regra nova e em defeitos. Por isso operar, simplificar e evoluir entram na lista de requisitos, como desempenho.
- *Erro típico:* "é sobre o código ficar bonito". Confunde estética com custo: o requisito é sobre quanto custa mudar e operar.

**P2 · O1 · diferenciar · → §2**
Qual a diferença entre o pilar **operar** e o pilar **evoluir**? Dê um exemplo de cada no sistema de comissões.
- *Gabarito:* operar é manter rodando: ver o que acontece, publicar sem medo, voltar atrás (ex.: dá para voltar à versão anterior em minutos). Evoluir é o custo de mudar o que ele faz (ex.: a regra por equipe entra como peça nova, sem editar seis arquivos).
- *Erro típico:* tratar operar como "estar no ar 99,9%". Disponibilidade é resultado; operabilidade é a facilidade de manter rodando.

**P3 · O2 · diferenciar · → §2, A3**
Classifique como complexidade essencial ou acidental: (a) o imposto muda conforme o estado do cliente; (b) a mesma regra de imposto está copiada em quatro arquivos; (c) o mesmo valor se chama `aliq`, `taxa` e `percentual` em lugares diferentes. Justifique com o teste da A3.
- *Gabarito:* (a) essencial: se sumisse, o cliente perceberia, a regra deixaria de existir. (b) e (c) acidentais: o usuário não perceberia a diferença; só o código ficaria mais claro.
- *Erro típico:* chamar (a) de acidental "porque é complicado". Complicado não é o critério; o critério é de onde vem a complexidade.

**P4 · O2 · diferenciar · → §3**
Dê o nome do sintoma de cada relato: (a) "para mudar o formato do CPF, mexi em nove arquivos"; (b) "ajustei o arredondamento do relatório e o boleto saiu com valor errado"; (c) "queria usar a validação de endereço no app novo, mas ela exige o banco de pedidos inteiro"; (d) "a publicação leva duas horas, então juntamos trinta mudanças em cada uma".
- *Gabarito:* (a) rigidez; (b) fragilidade; (c) imobilidade; (d) viscosidade do ambiente.
- *Erro típico:* chamar (a) de fragilidade. Na rigidez você sabe que precisa mexer em muitos lugares; na fragilidade algo quebra onde você não esperava.

**P5 · O4 · calcular · → A1**
Num mês, o time fez 50 publicações: 4 voltaram à versão anterior e 2 precisaram de correção urgente. Os tempos de entrega de cinco mudanças sorteadas foram 1, 3, 2, 9 e 2 dias. Calcule a taxa de falha de mudança e a mediana do tempo de entrega. Por que não usar a média?
- *Gabarito:* taxa = (4 + 2) ÷ 50 = **12%**. Ordenando 1, 2, 2, 3, 9, a mediana é **2 dias**. A média (3,4 dias) é puxada pela mudança de 9 dias e não descreve a mudança típica.
- *Erro típico:* contar só as voltas atrás (8%). Correção urgente também é falha de mudança.

**P6 · O4 · calcular · → A1**
Três incidentes no mês: (a) alerta às 14h05, alguém começou a investigar às 14h40, normal às 14h50; (b) problema começou às 9h10, normal às 9h25; (c) começou às 22h00, normal à 1h00. Qual a mediana do tempo para restaurar?
- *Gabarito:* (a) 45 min (desde o alerta, não desde 14h40); (b) 15 min; (c) 3 h. Ordenando 15 min, 45 min, 3 h → mediana **45 min**.
- *Erro típico:* contar (a) a partir das 14h40 (10 min). O usuário sofreu desde o início do problema.

**P7 · O3 · achar · → A1**
Você quer medir o tempo de entrega da mudança do seu time. Em que dois registros você encontra as horas de que precisa, e qual conta faz?
- *Gabarito:* no histórico de versões (hora do merge ou do commit) e no registro de publicações da esteira de CI/CD (hora em que a versão entrou em produção). Tempo = produção − merge, por mudança; depois a mediana do mês.
- *Erro típico:* usar a data em que a tarefa foi criada no quadro. Isso mede quanto a ideia esperou na fila, não o tempo de entrega da mudança.

**P8 · O3 · achar · → A2, §8**
Antes de mexer na regra de desconto, você quer saber se ela sofre de rigidez. Como você mede, com o que tem no repositório?
- *Gabarito:* buscar onde a regra vive (busca pelo nome no código, ou pedir a lista à IA e conferir) e olhar, com `git show --stat`, quantos arquivos as últimas mudanças daquela regra tocaram. Muitos lugares e mudanças que tocam muitos arquivos = rigidez com número.
- *Erro típico:* "perguntar ao time se parece rígido". Vira opinião; a A2 dá sinais que dá para contar.

**P9 · O5 · decidir · → §4, A4**
O gerente escreveu: "o deploy deve ser rápido e seguro". Reescreva como requisito que dá para medir, com as quatro partes.
- *Gabarito:* por exemplo: "a mediana do tempo entre o merge e a produção, medida por mês no registro de publicações, fica abaixo de 1 dia útil; e menos de 10% das publicações do mês precisam de correção urgente ou de voltar atrás". Tem o que muda, o número, a condição e como se mede.
- *Erro típico:* "deploy em até 1 dia". Falta dizer quais mudanças e como se mede: um caso rápido num mês ruim já "cumpre".

**P10 · O6 · decidir · → §5, aula 0.5**
A IA propõe uma interface e uma fábrica para o cálculo de comissão, "para facilitar trocas no futuro". Hoje existe uma implementação só, e a comissão é regra interna. Você aceita? E se fosse o cliente do gateway de pagamento, que já tem um substituto de teste?
- *Gabarito:* para a comissão, não: é regra interna, sem IO de fora, e com uma implementação só a camada é complexidade acidental. Para o gateway, sim: é IO que você não controla e já há duas implementações hoje (a real e a de teste).
- *Erro típico:* "abstrair agora economiza depois". É o YAGNI da aula 0.5: o futuro talvez não venha, e a camada custa desde hoje.

**P11 · O6 · decidir · → §6**
O time pula os testes porque eles levam quarenta minutos. A gestora quer exigir, em reunião, que todos rodem os testes. O que você propõe, e por quê?
- *Gabarito:* baratear o caminho certo: deixar os testes mais rápidos (rodar só os afetados, paralelizar) e pôr uma verificação automática na esteira que já vem configurada. Na opinião do curso, quando o time vive pegando atalho, o problema está no custo do caminho, não nas pessoas. É viscosidade do ambiente.
- *Erro típico:* cobrar disciplina e punir quem pula. Funciona pouco enquanto o atalho continuar mais barato.

**P12 · O1 · refutar · → §4**
Um colega diz: "ninguém reclamou do sistema de comissões em um ano, então a manutenção vai bem". Responda.
- *Gabarito:* o usuário não vê a manutenibilidade. O sinal é o tempo de cada mudança: se ele vem subindo mês a mês, o sistema está piorando antes de qualquer reclamação. Meça o tempo de entrega e a taxa de falha.
- *Erro típico:* aceitar a satisfação do usuário como medida de manutenção. Ela mede outra coisa.

**P13 · O2 · refutar · → §6**
"Esse código apodreceu por causa daquela mudança que o fulano fez em março." Responda.
- *Gabarito:* a doença quase nunca vem de uma decisão só; vem de muitas entregas em que o atalho parecia inofensivo. Achar um culpado não cura: é preciso ver os sintomas e baratear o caminho certo.
- *Erro típico:* tratar o apodrecimento como acidente pontual, que se resolve desfazendo uma mudança.

**P14 · O4 · interpretar · → §4, A1**
Tabela de cinco meses: mediana do tempo de entrega 1 · 1,5 · 2 · 3 · 4 dias; taxa de falha 5% · 5% · 6% · 9% · 12%. O requisito é "regra nova em até 2 dias úteis". O que os números dizem?
- *Gabarito:* as duas linhas pioram juntas: o sistema ficou mais difícil de mudar e as mudanças quebram mais. O requisito foi descumprido a partir do 4º mês. A taxa de falha mais que dobrou. O passo seguinte é procurar onde rigidez ou viscosidade cresceram (A2).
- *Erro típico:* "a taxa só subiu sete pontos, é pouco". Subiu de 5% para 12%, mais que o dobro, e veio junto com o tempo subindo.

**P15 · O6 · interpretar · → §6, §3**
Numa revisão de código, você vê que a regra de frete foi copiada para `checkout.ts` e para `relatorio.ts`, além do lugar original. Escreva o comentário de revisão que nomeia o sintoma e propõe a saída.
- *Gabarito:* "Isto aumenta a rigidez: a regra de frete passa a viver em três lugares, e a próxima mudança vai precisar mexer nos três. Proposta: chamar a função que já existe em vez de copiar." Nomear o sintoma torna a crítica discutível.
- *Erro típico:* "não gostei dessa mudança". Não diz o problema nem a saída, e vira questão de gosto.

**P16 · O6 · interpretar · → §8**
Você pediu à IA a regra "comissão em dobro no último dia do mês" e recebeu: "Criei `comissao_dobro.py` com `calcular_comissao_ultimo_dia()` e chamei a função em `api/vendas.py` e `relatorios/mensal.py`. Também criei a interface `IRegraDeComissao`, com a implementação `RegraDeComissaoPadrao`, para regras futuras." O que você aponta?
- *Gabarito:* (1) a regra foi escrita num lugar novo, com mais pontos de chamada: a rigidez cresceu, em vez de a mudança entrar onde a regra de comissão já vive; (2) uma interface com uma implementação só, "para o futuro", é complexidade acidental: pela regra do curso, a abstração entra quando já há duas implementações hoje (o substituto de teste conta) (§5). O que pedir de volta: a lista de onde a regra vive hoje, e a mudança lá.
- *Erro típico:* aprovar porque "ficou organizado num arquivo próprio". Arquivo novo não é organização se a regra agora vive em mais lugares.

### Conferência nos dois sentidos
- **Todo objetivo tem pergunta:** O1: P1, P2, P12 · O2: P3, P4, P13 · O3: P7, P8 · O4: P5, P6, P14 · O5: P9 · O6: P10, P11, P15, P16.
- **Contagem por tipo:** explicar 1 (P1) · diferenciar 3 (P2, P3, P4) · calcular 2 (P5, P6) · achar 2 (P7, P8) · decidir 3 (P9, P10, P11) · refutar 2 (P12, P13) · interpretar 3 (P14, P15, P16). **Total: 16.**
- **Ponteiros:** todos para §1–§8 e A1–A4 desta aula, e para a aula 0.5 (anterior). Nenhum aponta aula posterior.
- **Como fazer ensinado:** medir números de entrega → A1; achar sintomas → A2; escrever requisito → A4. O exercício (sintomas, requisito, conferir a IA) usa A2, A4 e §7.
- **Todo item do mapa tem seção:** sim, exceto o listado em "Lacunas que ficaram", que não é cobrado.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; objetivos O1–O6; "Para aprofundar" A1–A4 criado (números de entrega com git e registro de publicações, incluindo a frequência de publicação, o quarto número DORA, e o achado de que velocidade e estabilidade andaram juntas; sinais para achar os sintomas; essencial × acidental, Brooks 1986; requisito em quatro partes). Teste da aula: ponteiros e a pergunta 2 trocada por uma de interpretar (P14). Glossário: complexidade essencial, frequência de publicação, mediana. Narração sem mudança (834 palavras). Nenhum erro de precisão encontrado no conteúdo existente; precisão acrescentada: a pesquisa DORA usa quatro números, não três (a aula diz "três bem conhecidos", o que continua certo). Lacunas: faixas DORA sem valores, de propósito.
- **2026-12-15 (decisão do dono):** o "Para aprofundar" (leitura fora do vídeo) virou a seção narrada "Aprofundando" do roteiro, com as mesmas partes A1, A2…; os ponteiros `→ An` continuam válidos. Sem teto de tempo para a aula.
- **2026-12-15 (ordem nova da aula):** o Com a IA (§8) vem depois do Aprofundando e vira demonstração em duas partes, IA1 (o básico com a IA) e IA2 (aprofundando com a IA); os ponteiros → §8 continuam válidos. Pergunta nova P16 (interpretar a saída da IA no IA2, → §8). Nenhuma parte A usava algo que só o Com a IA antigo apresentava.
