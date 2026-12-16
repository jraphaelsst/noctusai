# Banco de perguntas — Aula 2.4 — Versionamento de API

> Documentação interna do curso (procedimento: skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção n do roteiro desta aula; `→ An` = parte da seção "Aprofundando" do roteiro; `→ aula X.Y §n` = aula anterior. Nenhuma pergunta aponta para aula posterior.

## Mapa do assunto

### Conceitos
- Mudança incompatível (*breaking change*) × compatível → §2, A1
- A mais traiçoeira: mudar o significado sem mudar o nome (unidade) → §2
- Valor novo numa lista fechada (enum): compatível só com caminho para o desconhecido → §2, A1
- Cliente tolerante: ignora campos desconhecidos → §2, A1
- Aditiva primeiro; expandir e contrair → §2, A2
- Compatibilidade para trás e para frente; o servidor muda antes dos clientes → §2
- Versão nova ao lado da antiga; versão no endereço × no cabeçalho → §3
- Descontinuação: anunciar → medir → avisar → data → desligar; `Deprecation` e `Sunset` → §3, A3
- Versões por data do Stripe; código na versão mais nova + transformações para trás → §4
- Cada versão viva custa → §5
- Versão desde o primeiro dia; disciplina dentro da versão (promessa do Go 1) → §6
- Versão mínima do app (último recurso) → §6

### Números e contas
- Versões vivas acumuladas: uma por mês = 12 por ano, cada uma com testes, documentação, correções → §5
- Medir uso: pedidos por dia na versão antiga, agrupados por cliente → A3
- Ler os cabeçalhos: `Deprecation: @<segundos desde 1970>` × `Sunset: <data legível>` → A3

### Como fazer
- Classificar cada mudança pela direção (pedido × resposta) → A1
- Executar expandir e contrair: expandir, migrar, medir quem chama, contrair → A2
- Registrar versão e cliente em cada pedido para medir; avisar por cabeçalho e por canais humanos; desligar com erro explicado → A3
- Comparar contrato antigo × novo com a IA e conferir os três erros típicos → §8

### Julgamento
- Evitar a quebra é melhor que versionar → §5
- Versão no endereço (visível) × no cabeçalho (endereço limpo, aparece menos) → §3
- Quando a quebra é inevitável → versão nova; senão, aditiva → §2, §3, §5
- Desligar com cliente que não responde: insistir em outros canais, prazo novo firme uma vez → §3, A3
- Versão mínima do app só como último recurso → §6

### Crenças erradas
- "Renomear para ficar mais claro é melhoria inofensiva" — refutada por: o campo "nome" → "nome_completo" e o nome sumindo nos apps antigos → §1, §8
- "Se o nome do campo não mudou, nada quebrou" — refutada por: reais → centavos → §2
- "Acrescentar um valor ao status é sempre compatível" — refutada por: o app que só conhecia "aprovado" e "recusado" → §2
- "Ter /v1 no endereço já protege" — refutada por: o número sozinho não protege, a disciplina sim → §6
- "Uma versão nova por mês e nunca quebramos ninguém" — refutada por: o custo de cada versão viva → §5
- "O servidor sabe quais campos da resposta os clientes leem" — refutada por: ele só vê quem chama → A2
- "Tornar um campo opcional é sempre seguro" — refutada por: na resposta, o campo que pode faltar quebra quem contava com ele → A1

### Casos reais
- Stripe: versões por data, conta fixada na primeira chamada, cabeçalho `Stripe-Version`, transformações para trás (artigo de engenharia de 2017) → §4, A3
- Promessa de compatibilidade do Go 1 (linha 1.x; não existe Go 2) → §6
- RFC 9745 (`Deprecation`) e RFC 8594 (`Sunset`) → A3

### Ligações
- Vem de: aula 2.1 (o contrato; lei de Hyrum), aula 2.3 (paginar depois é quebra), aula 1.6 (cabeçalhos)
- Vai para: 2.5 (estilos), módulo 9 (evolução: mudar sem quebrar), módulo 3 (migração de esquema com expandir e contrair)
- Confunde-se com: compatibilidade para trás × para frente; versão da API × versão do app → §2, §6

## Objetivos

Ao final, o aluno consegue:
- **O1** diferenciar mudança compatível de incompatível, inclusive pela direção (pedido × resposta) e no caso do valor novo numa lista fechada (§2, A1);
- **O2** explicar compatibilidade para trás e para frente e por que o servidor precisa das duas (§2);
- **O3** aplicar "aditiva primeiro" com expandir e contrair, dizendo o que dá para medir antes de remover (§2, A2);
- **O4** decidir quando publicar uma versão nova e conduzir a descontinuação (medir, avisar, desligar) (§3, §5, A3);
- **O5** interpretar registros de uso e cabeçalhos de descontinuação (A3);
- **O6** criticar propostas de versionamento e mudanças feitas por IA (§5, §6, §8).

## Banco de perguntas

Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os casos das perguntas são diferentes dos exemplos da aula.

**P1 · O1 · diferenciar · → §2, A1**
Classifique cada mudança como compatível ou incompatível: (a) novo endpoint `GET /lojas`; (b) o campo `telefone` da resposta passa de número para texto; (c) o pedido de cadastro passa a exigir `data_nascimento`; (d) o pedido de cadastro passa a aceitar `apelido`, opcional; (e) o campo `peso` continua com o mesmo nome, mas passa de quilos para gramas.
- *Gabarito:* (a) compatível; (b) incompatível (mudou o tipo); (c) incompatível (pedido antigo não tem o campo e passa a ser recusado); (d) compatível; (e) incompatível, a mais traiçoeira: mesmo nome, outro significado.
- *Erro típico:* marcar (e) como compatível porque "nenhum campo mudou". O cliente antigo lê 2000 como 2.000 kg.

**P2 · O1 · diferenciar · → A1**
O campo `complemento` era obrigatório e passa a ser opcional. É compatível no pedido? E na resposta? Por quê a diferença?
- *Gabarito:* no pedido, compatível: o servidor passa a aceitar mais, e os pedidos antigos (que sempre mandavam o campo) continuam válidos. Na resposta, incompatível: o campo pode faltar, e o cliente que contava com ele pode quebrar. No pedido, aceitar mais é seguro; na resposta, mandar a menos quebra.
- *Erro típico:* "opcional é sempre mais flexível, então é sempre compatível". Depende de quem manda e quem lê.

**P3 · O1 · decidir · → §2, A1**
Um app de entregas tem o campo `situacao` com "a_caminho" e "entregue". O time quer acrescentar "extraviado". Os apps antigos mostram um ícone para cada valor conhecido e travam com valor desconhecido. O que você faz?
- *Gabarito:* hoje a mudança é incompatível para esses apps, porque o contrato não previa valor desconhecido. Caminho: (1) lançar a versão do app com um caminho para o desconhecido (mostrar "em verificação", por exemplo) e escrever no contrato que valores novos podem aparecer; (2) medir quantos apps antigos ainda estão em uso; (3) só então acrescentar "extraviado". Se não der para esperar, manter os apps antigos vendo um valor que conhecem (ou usar versão nova).
- *Erro típico:* acrescentar o valor "porque nenhum campo mudou". O nome do campo é o mesmo, mas a lista de valores também é contrato.

**P4 · O2 · explicar · → §2**
Explique, com o app de celular em mente, por que a API precisa de compatibilidade **para trás** e **para frente** ao mesmo tempo.
- *Gabarito:* o servidor é atualizado primeiro e os apps depois, cada pessoa no seu tempo. Para trás: o servidor novo precisa entender os pedidos que os apps antigos ainda mandam. Para frente: os apps antigos precisam continuar lendo as respostas do servidor novo, ignorando o que não conhecem. Os dois convivem por meses ou anos.
- *Erro típico:* "basta para trás, porque o servidor é novo". Esquece que o app antigo também lê a resposta nova.

**P5 · O3 · decidir · → §2, A2**
A resposta de produto tem `preco` em reais com casas decimais (`49.90`). O time quer passar para centavos inteiros. Desenhe o caminho sem quebrar ninguém.
- *Gabarito:* expandir: acrescentar `preco_centavos` (4990) e manter `preco` igual; migrar os clientes para o campo novo; medir quem chama (versões do app em uso e parceiros) até nenhum depender de `preco`; contrair: remover `preco`. Nunca trocar a unidade de `preco` mantendo o nome.
- *Erro típico:* mudar `preco` para 4990 "e avisar". Para os clientes antigos, o produto passa a custar R$ 4.990,00.

**P6 · O3 · refutar · → A2**
"É só olhar nos registros do servidor quais clientes ainda leem o campo antigo da resposta e remover quando der zero." O que está impreciso, e como se mede de verdade?
- *Gabarito:* o servidor não vê o que o cliente faz com a resposta: ele manda o campo para todos, lido ou não. Mede-se **quem chama**: a versão do app enviada em cada pedido e a chave de cada parceiro. Quando nenhuma versão em uso nem parceiro depende do campo antigo, ele pode sair. Para campos do **pedido**, dá para contar diretamente quantos ainda mandam o antigo.
- *Erro típico:* aceitar a frase. Pode levar a remover um campo que um app antigo ainda lê, sem ninguém ter visto.

**P7 · O4 · decidir · → §3, §5**
A resposta de pedidos precisa trocar a estrutura inteira de `itens` (de lista de nomes para lista de objetos com quantidade, preço e desconto), e manter as duas formas na mesma resposta dobraria o tamanho dela. Você cria uma v2? O que acompanha a decisão?
- *Gabarito:* é um caso razoável de quebra inevitável (aditiva sairia cara demais), então versão nova ao lado da antiga, `/v2/pedidos`. Acompanha: medir quem usa a v1, avisar (cabeçalhos e canais humanos), marcar a data e desligar só depois de medir. E dentro da v2, voltar à regra aditiva.
- *Erro típico:* trocar a v1 "e avisar no changelog". Quebra quem não leu, e muitas vezes quem não leu é quem você nem conhecia.

**P8 · O4 · calcular · → §5**
Um time publica uma versão nova da API a cada 2 meses e desliga cada versão 18 meses depois de lançada. Depois de alguns anos, quantas versões estão vivas ao mesmo tempo? O que isso significa em trabalho?
- *Gabarito:* 18 ÷ 2 = **9 versões vivas** ao mesmo tempo. Cada uma com testes, documentação, correções aplicadas em vários lugares e suporte; um defeito de segurança pode precisar de 9 correções.
- *Erro típico:* responder 1 ou 2 ("as antigas são só legado"). Enquanto não são desligadas, cada uma é produto.

**P9 · O5 · interpretar · → A3**
O registro de chamadas da v1 dos últimos 30 dias mostra (valores de exemplo): parceiro A, 120 mil pedidos; parceiro B, 3 mil; parceiro C, 15 pedidos, o último há 25 dias; app Android 3.x, 40 mil. O desligamento está marcado para daqui a 60 dias. O que esses números dizem e o que você faz com cada um?
- *Gabarito:* A e o Android 3.x dependem muito da v1: contato direto e plano de migração (para o app, uma versão nova e, se preciso, versão mínima só no fim); prazo pode ser curto demais para eles. B usa pouco, mas usa: contato e prazo. C parece integração abandonada, mas não se sabe: avisar mesmo assim. Ninguém está em zero, então desligar daqui a 60 dias sem ação quebra quatro clientes.
- *Erro típico:* olhar o total e decidir só por ele ("C quase não usa, pode ignorar"). O critério é quem quebra, não quanto tráfego.

**P10 · O5 · interpretar · → A3**
Uma resposta da API de um parceiro chega com `Deprecation: @1767225600` e `Sunset: Thu, 31 Dec 2026 23:59:59 GMT`. O que cada cabeçalho diz, e o que o seu time deve fazer?
- *Gabarito:* `Deprecation` diz que o recurso está descontinuado desde a data indicada (o número é a data em segundos desde 1970; aqui, 1º de janeiro de 2026). `Sunset` diz que ele deve parar de responder em 31/12/2026. O time precisa procurar a versão nova na documentação e migrar antes dessa data.
- *Erro típico:* tratar como informativo, já que a resposta ainda é 200. É o aviso formal do desligamento.

**P11 · O4 · achar · → A3**
Seu chefe pergunta: "quem ainda chama a v1, e quanto?". Onde você procura a resposta, e o que precisa estar registrado para ela existir?
- *Gabarito:* nos registros de pedidos do servidor (ou do balanceador/gateway), filtrando pela versão (`/v1/` no endereço ou o cabeçalho de versão) e agrupando por quem chamou. Para isso, cada pedido precisa registrar a versão e a identidade do chamador (chave do parceiro ou versão do app enviada num cabeçalho).
- *Erro típico:* "desligar por uma hora e ver quem reclama". Isso é medir quebrando alguém.

**P12 · O6 · refutar · → §6**
"Nossa API tem `/v1` no endereço, então estamos protegidos contra quebrar clientes." Responda.
- *Gabarito:* o número sozinho não protege; o que protege é a disciplina de não mudar nada incompatível dentro da versão. Uma `/v1` que renomeia um campo quebra tanto quanto uma API sem número. É o que a promessa do Go 1 mostra: a garantia vem da regra cumprida, não do rótulo.
- *Erro típico:* concordar e achar que "a versão resolve". Ela só dá o caminho para quando a quebra for inevitável.

**P13 · O6 · explicar · → §4**
Explique como o Stripe consegue manter anos de versões sem manter anos de cópias do código.
- *Gabarito:* o código é escrito só para a versão mais nova. Para cada mudança incompatível, existe uma transformação pequena que converte a resposta para o formato anterior. Uma conta fixada numa data antiga recebe a resposta depois de passar pelos degraus até a data dela.
- *Erro típico:* "eles mantêm um servidor por versão". Seria o custo que a aula diz para evitar.

**P14 · O6 · decidir · → §8**
A IA refatorou o serviço e, entre as mudanças, renomeou `qtd` para `quantidade` na resposta "para ficar mais claro" e passou `desconto` de porcentagem para valor em centavos. O que você faz antes de publicar?
- *Gabarito:* comparar o contrato antigo com o novo e classificar cada mudança: as duas são incompatíveis (renomear, e mudar o significado mantendo o nome). Desfazer no contrato e, se o novo formato for desejado, fazê-lo de forma aditiva: acrescentar `quantidade` e `desconto_centavos`, manter os antigos, migrar e medir.
- *Erro típico:* aceitar porque "os testes passaram". Os testes do próprio serviço foram atualizados junto; quem quebra são os clientes.

**P15 · O4 · decidir · → §6**
Um app de banco tem 8% dos usuários numa versão de 3 anos atrás, que não suporta o formato de resposta novo. Você exige uma versão mínima?
- *Gabarito:* é o último recurso, porque obriga a pessoa a atualizar antes de continuar. Antes, tentar manter a compatibilidade para essa versão (aditiva) e medir. Se a quebra for inevitável (ou houver motivo de segurança), exigir a versão mínima com aviso antecipado e mensagem clara.
- *Erro típico:* exigir de imediato "porque é só atualizar". Para 8% dos usuários, é o app parar de funcionar de um dia para o outro.

**P16 · O6 · interpretar · → §8, A1, A2**
A IA comparou dois contratos e devolveu: "1. `telefone` passou a ser opcional na resposta: compatível, aceitar mais é seguro. 2. `descricao` no pedido passou a aceitar até 100 caracteres, antes 500: compatível, só ficou mais rigoroso. 3. `endereco_detalhado` acrescentado na resposta, `endereco` mantido: compatível." Em qual item ela acerta e em quais erra, e por quê?
- *Gabarito:* acerta no 3: é o passo "expandir", aditivo, e o campo antigo continua. Erra no 1: "aceitar mais é seguro" vale no pedido; na resposta, um campo que pode faltar quebra o cliente que contava com ele. Erra no 2: validar mais forte no pedido é incompatível, porque um pedido que passava passa a ser recusado.
- *Erro típico:* aceitar a regra "aceitar mais é seguro" para os dois lados. A direção importa: o servidor recebe o pedido e manda a resposta.

### Cobertura

| Objetivo | Perguntas |
|---|---|
| O1 | P1, P2, P3 |
| O2 | P4 |
| O3 | P5, P6 |
| O4 | P7, P8, P11, P15 |
| O5 | P9, P10 |
| O6 | P12, P13, P14, P16 |

| Tipo | Perguntas |
|---|---|
| explicar | P4, P13 |
| calcular | P8 |
| achar | P11 |
| diferenciar | P1, P2 |
| decidir | P3, P5, P7, P14, P15 |
| refutar | P6, P12 |
| interpretar | P9, P10, P16 |

Teste da aula (no roteiro): T1 ≈ P1/P3 (§2, A1); T2 ≈ P9 (§3, A3); T3 ≈ P8 (§5, A2).

## Conferência nos dois sentidos

- Toda pergunta aponta uma seção que existe e ensina aquilo: P2 depende de A1 (direção pedido × resposta); P6 e P11 de A2/A3 (o que dá para medir); P10 de A3 (formato dos cabeçalhos).
- Todo objetivo tem pergunta; O2 tem uma só porque o conceito é curto (aparece também no gabarito de P3 e P5).
- Todo item do mapa tem seção.
- Exercício: a dica "acrescentar em vez de mudar" agora tem passo a passo em A2, com um exemplo diferente do exercício para não entregar a resposta.

## Revisão

- **2026-12-15 (revisão 2, destrinchar antes de perguntar):** mapa em 7 camadas; 6 objetivos; 15 perguntas. Lacunas: a classificação ignorava a direção (pedido × resposta), o "como medir" e o "como avisar" eram citados sem ser ensinados. Fechadas com A1, A2, A3; glossário ganhou "cliente tolerante". **Precisão corrigida:** a narração dizia que os registros mostram que "ninguém mais lê o antigo", mas o servidor não vê quais campos da resposta o cliente lê; agora diz "nenhuma versão de cliente ainda em uso lê o antigo" (A2 explica o que se mede), e a TELA foi ajustada. Narração 914 → 919 palavras.
- ~~Marcado [não verificado] em A3: o formato atual do nome das versões do Stripe (data + apelido, visto em 2024).~~ Conferido em 2026-12-15: o formato continua (versão atual `2026-11-18.endive`); fonte na ficha.
- Lacunas que ficaram: migração de esquema do banco com expandir e contrair é do módulo 3/9; versionamento de eventos e mensagens, do módulo 13.
- **2026-12-15 (decisão do dono: sem leitura fora do vídeo, sem teto de tempo):** o "Para aprofundar" do roteiro virou a seção narrada "Aprofundando" (NARRAÇÃO + TELA), com as mesmas partes A1, A2…; os ponteiros `→ An` continuam valendo e agora apontam para conteúdo narrado na aula. Nenhuma pergunta mudou.
- 2026-12-15 — checagem de fatos: 4 confirmados, 2 corrigidos, 0 sem fonte (mantidos marcados). Corrigidos: o Stripe só trata valor novo como compatível em lista marcada como aberta (a narração dizia "listas fechadas"); sem o cabeçalho, vale primeiro a versão da biblioteca oficial. Fontes com URL na ficha do roteiro.
- 2026-12-15 — ordem nova (Da prática → Aprofundando → Com a IA): o Com a IA (§8) vira demonstração em IA1 (básico) e IA2 (aprofundando, com A1, A2 e A3); os ponteiros §8 continuam valendo; nova P16 (interpretar a saída da IA, → §8, A1, A2).
