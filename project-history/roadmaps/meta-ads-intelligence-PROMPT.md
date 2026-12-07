# Prompt — Meta Ads Intelligence (a análise completa, do todo ao detalhe)

> **O que é este arquivo.** O pedido do dono (2026-12-03), refinado pelo tech-lead e aprovado como o
> prompt de trabalho da evolução do roadmap [`meta-ads-analytics-2026-11.md`](meta-ads-analytics-2026-11.md).
> **Como usar:** cole o bloco abaixo numa sessão (ou peça "execute o prompt meta-ads-intelligence") —
> o agente lê o roadmap, vê o que já existe e continua de onde parou. Quando o escopo mudar, edite
> AQUI (é a fonte), e registre a mudança no changelog no fim.
>
> **Pedido original do dono (verbatim, 2026-12-03):** "esse mecanismo que estamos criando de analise de
> campanhas deve poder analisar a conta como um todo, campanha a campanha, bem como ela pode analisar
> as menores partes, como também conjuntos de anúncios e criativos. Não só as campanhas pelas
> campanhas, mas sim uma ferramenta que seja capaz de analisar o todo, bem como o individual. uma
> ferramenta completa. para podermos analisar e avaliar estratégias e otimizações desde a estratégia
> até o roteiro do video e sua estrutura por trás. devo contar com resumos, insights, referências e
> mais, raciocine sobre o que pode ser útil e valioso aqui e vamos construir uma ferramenta bem bacana"

---

## Objetivo
Transforme o mecanismo de análise de Meta Ads (roadmap `meta-ads-analytics-2026-11`) numa
**ferramenta completa de inteligência de campanhas**. Ela deve analisar a conta inteira e cada uma
das suas partes, e avaliar estratégia e otimização desde a decisão de verba até o roteiro do vídeo e
a estrutura por trás dele. Ela não serve só para olhar números: serve para entender por que algo
funcionou ou não, o que fazer a seguir e se o que foi feito deu certo.

Evolua o que já existe; não recomece. A base atual: um único motor de KPIs (`ads_kpis`), dados
diários por anúncio no social-wiring, relatórios salvos com histórico, a ferramenta MCP
`noctus.sw.meta_ads_report`, a skill `noc-meta-ads-report` e os trabalhos em andamento (relatório da
conta, histórico completo, mockup da tela). Confira o estado atual no roadmap antes de começar.

## 1. Analisar em qualquer nível, e cruzando níveis
A mesma análise precisa funcionar em todos estes recortes, com navegação do todo para a parte e de
volta:

- **Conta:** visão geral, tendência, verba, saúde da conta (status, limites, aprendizado).
- **Campanha:** objetivo, estratégia de lance, orçamento (CBO ou por conjunto), resultado por objetivo.
- **Conjunto de anúncios:** público, posicionamentos, evento de otimização, fase de aprendizado,
  orçamento, sobreposição com outros conjuntos.
- **Anúncio:** desempenho, ranking de qualidade, cansaço, entrega.
- **Criativo:** formato (vídeo, carrossel, imagem), gancho, retenção, mensagem, chamada para ação. O
  mesmo criativo pode rodar em vários anúncios, e a análise junta isso.
- **Vídeo por dentro:** roteiro, transcrição com tempo de cada palavra, cenas, texto na tela, e a curva
  de retenção alinhada com o que foi dito e mostrado em cada segundo ("a queda no segundo 4 coincide
  com a troca para a planta do imóvel").

Além dos níveis, dimensões transversais: **imóvel** (`ONExxxxx`), faixa de preço, região, público
(idade, gênero), posicionamento, dispositivo, horário, e o período (semana, mês, desde o início,
comparação entre períodos).

## 2. O que a ferramenta deve entregar
- **Resumos** por nível: o que aconteceu, o que mudou e o que importa, em linguagem de reunião.
- **Diagnóstico do funil** em cada nível (verba, impressões, cliques, leads, leads qualificados,
  visitas, propostas, vendas), mostrando em que etapa está o vazamento e quanto ele custa.
- **Insights explicados:** cada insight traz os números que o sustentam, o tamanho da amostra e um
  grau de confiança. Abaixo de ~5 leads, é hipótese e é dito assim.
- **Recomendações acionáveis** (pausar, escalar, trocar o gancho, separar o conjunto, mudar o evento
  de otimização). Cada recomendação tem dono e prazo, e na rodada seguinte recebe uma nota: feita ou
  não feita, e qual efeito teve.
- **Comparações:** contra o período anterior, contra a média da conta, entre criativos do mesmo
  imóvel, entre imóveis parecidos, e contra referências externas sempre que elas forem confiáveis.
- **Biblioteca de referências:** os criativos vencedores e perdedores da própria conta, com o porquê,
  e referências externas (estudos de reels, padrões de gancho, boas práticas oficiais da Meta), com a
  fonte indicada.
- **Análise de roteiro:** estrutura do vídeo (gancho, desenvolvimento, prova, chamada para ação),
  duração de cada bloco, ritmo, presença de pessoa, legenda, e o que se correlaciona com retenção e
  lead **nesta conta**. É uma regra por conta e por imóvel, nunca uma regra universal.
- **Testes e experimentos:** registrar uma hipótese ("o gancho com o preço retém mais"), as variantes,
  o período, a leitura do resultado com tamanho de amostra e um veredito. Assim a conta aprende de
  verdade, e não só reage.
- **Briefing da reunião com a Senseys:** pauta automática, perguntas, decisões da reunião anterior
  com sua nota, e o registro das decisões novas.
- **Alertas:** cansaço de criativo, CPL disparando, conjunto sem entrega, campanha pausada, conta
  perto do limite da API, fase de aprendizado reiniciada por uma edição.

## 3. Fechar o ciclo além da Meta
O lead da Meta é o meio do funil, não o fim. Ligue a análise ao que acontece depois, usando os dados
que já temos no social-wiring e na Julia: o lead foi qualificado, agendou visita, visitou, fez
proposta, comprou. Com isso, o custo por visita e o custo por venda por campanha, conjunto e criativo
passam a ser os indicadores principais. Diga explicitamente onde esse elo ainda não existe e o que
falta para existir. Nunca preencha a lacuna com suposição.

## 4. Regras que não se negociam
- **Um só motor de cálculo**, consumido pela skill, pela ferramenta MCP, pelo app e pelo futuro agente.
  Todo número vem dele.
- **Sem misturar objetivos:** nada de CPL que soma lead de formulário com visita ao perfil.
- **Sem regra copiada entre imóveis.** O Stories funcionou para um imóvel e falhou para outro.
- **Toda lacuna aparece:** cobertura parcial, atribuição diferente, amostra pequena e dado faltando
  ficam visíveis na tela e no relatório.
- **Só leitura na Meta.** A ferramenta recomenda; quem muda campanha é a pessoa.
- **Dentro do limite da API:** visões amplas leem os dados salvos; a consulta ao vivo serve para
  conferir.
- **LGPD:** nenhum dado pessoal de lead ou nome de operador em relatório. Somente contagens.
- **Mensurável por construção:** cada relatório, recomendação, decisão e experimento é uma linha com
  data e histórico, para medir se a própria ferramenta melhora as campanhas.

## 5. Como conduzir
1. **Antes de construir:** pesquise (fontes oficiais da Meta e boas práticas de análise de criativos,
   com fontes de confiança) e me entreviste nos pontos que só eu sei. Exemplos: quais etapas do CRM
   existem, metas de CPL e de custo por visita, quais decisões a reunião costuma tomar, que
   referências externas eu valorizo.
2. **Proponha a arquitetura** (o que vai para o motor da seed, o que fica no social-wiring, o que vira
   ferramenta MCP e o que vira agente). Os advisors (product-manager, product-architect, architect)
   revisam a proposta antes de qualquer código.
3. **Escreva um roadmap em fases,** cada fase com critério de saída mensurável. Ordem sugerida:
   - níveis campanha, conjunto e anúncio no motor;
   - criativo e retenção alinhada à transcrição;
   - ciclo completo até a visita e a venda;
   - experimentos e notas das recomendações;
   - tela completa;
   - agente semanal que gera o briefing e me manda o resumo.
4. **Valide cada fase com dados reais da One** (ONE10449 como piloto, depois todos os imóveis) e
   aprenda durante a construção: registre o que surpreendeu, corrija na hora e crie travas para o que
   falhou.
5. **Me mostre os mockups antes de construir telas.** Me mostre os relatórios como páginas, não só em
   texto.

## 6. Entregável desta rodada
O plano revisado (arquitetura, fases, critérios de saída e perguntas para mim), atualizado no
roadmap. Depois disso, a execução da primeira fase, em paralelo com os trabalhos que já estão
rodando.

---

## Changelog
- 2026-12-03 — v1: pedido do dono refinado pelo tech-lead (níveis + dimensões transversais, ciclo até
  a venda, experimentos com veredito, nota das recomendações, retenção × transcrição, biblioteca de
  referências, regras de rigor). Aprovado pelo dono para salvar e executar.
