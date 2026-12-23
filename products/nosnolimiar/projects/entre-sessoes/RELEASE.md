# Entre Sessões: roteiro de publicação

Como pôr no ar o app da paciente (`entresessoes.noctusai.com`) e como voltar atrás. **Nada daqui foi executado ainda.** O código está pronto e desligado; cada passo abaixo é uma ação de alguém.

**Quem é quem.** *Dono*: o responsável pela NoctusAI. *Mônica*: a clínica. *Operador*: quem conduz a fila de publicação (o steward). Só o dono decide a exposição pública; nenhum agente a registra por conta própria.

**O que é.** Uma imagem, dois processos. `nosnolimiar` é o sistema da equipe, já no ar. `nosnolimiar-portal` é a porta da paciente: outro contêiner, na mesma imagem, com lista própria de variáveis e sem acesso ao `.env` da plataforma.

**Regras do dia**

- Seguir a ordem. O endereço público (DNS) é o último passo: até lá nenhuma paciente chega ao app.
- Não enviar convite antes do passo 9. A tela da equipe já gera o link a partir do passo 5, mas ele ainda não abre.
- O login com Google fica **desligado**. Ligar é uma mudança revisada no Dockerfile (`VITE_PORTAL_GOOGLE`), depois da correção do cadastro no core.
- Nunca colar senha, chave ou valor de `.env` em conversa, commit ou chamado.

## 0 · Antes de começar

| O que | Quem | Situação |
|---|---|---|
| Mônica revisou as telas e os textos | Mônica | pendente |
| Dono confirmou a publicação | Dono | pendente |
| **E-mail (SMTP) próprio configurado no Supabase**: sem ele a confirmação de conta e a recuperação de senha não chegam às pacientes | Dono | **pendente, bloqueia o passo 4** |
| Onde ficam as cópias da chave (passo 2): três lugares diferentes | Dono | pendente |
| Backup do banco decidido, com uma restauração ensaiada | Dono + Operador | pendente |
| RIPD (relatório de impacto, LGPD) | Dono + jurídico | pendente |
| Telefone da clínica que recebe os avisos | Mônica | pendente |

Conferir: todas as linhas resolvidas. Desfazer: nada a desfazer.

## 1 · Banco: migrações 027 a 030 (Operador)

São aditivas: o sistema da equipe que está no ar continua funcionando com elas. Precisam vir **antes** da imagem nova, que já lê essas tabelas.

1. Simular e ler a lista: `python mcp/noctusai/cli.py --migrate-product nosnolimiar`. Esperado: `027_client_portal`, `028_field_crypto`, `029_status_pagina_entre_sessoes`, `030_diary`, e nada além disso.
2. Aplicar só a primeira: o mesmo comando com `--migrate-product-upto 027_client_portal.sql --migrate-product-confirm`.
3. Aplicar o resto: o mesmo comando com `--migrate-product-confirm`.

**Atenção à 027.** Ela confere se quem aplica a migração pode limpar as tabelas de login do Supabase. Se não puder, para com `portal_reset_login: the migration role cannot clear auth.<tabela>`; um erro de coluna inexistente em `auth.*` tem a mesma causa: o Supabase mudou. **Parar e chamar o desenvolvimento.** Não retirar a conferência: sem essa limpeza, uma conta antiga continuaria aberta para quem a criou.

Conferir: a simulação mostra zero pendentes; o bucket `nosnolimiar-portal-photos` existe e é **privado**; o sistema da equipe abre normalmente.
Desfazer: não há volta por script. As tabelas novas ficam vazias e sem uso; um problema se corrige com uma migração nova.

## 2 · A chave que cifra o que a paciente escreve (Operador + Dono)

Sem essa chave **ninguém** lê os textos, nem nós. Por isso ela nasce já com três cópias parciais, em três lugares; quaisquer duas a reconstroem, uma sozinha não serve para nada. Precisa da migração 028.

Os três lugares (o dono escolhe): **A**, o servidor; **B**, fora do servidor (outra máquina ou um cofre de arquivos); **C**, o gerenciador de senhas do dono. Nenhum pode ser o Supabase. B e C não podem ser o mesmo lugar.

A imagem precisa conter `app/portal/key_ops.py`. Por isso, primeiro baixar a imagem nova **sem trocar** o contêiner (`docker compose -f deploy/fleet/docker-compose.prod.yml pull nosnolimiar`), depois da publicação da imagem no passo 5.1. No servidor, em `/opt/noctus/noctusai`:

```bash
sudo install -d -m 700 -o 1000 -g 1000 /opt/noctus/secrets/nosnolimiar-field-crypto /opt/noctus/escrow/a /opt/noctus/escrow/b /opt/noctus/escrow/dono

chave() {  # uso: chave criar | conferir | recuperar
  docker compose -f deploy/fleet/docker-compose.prod.yml run --rm --no-deps \
    -w /app/products/nosnolimiar/backend \
    -v /opt/noctus/secrets/nosnolimiar-field-crypto:/chave -v /opt/noctus/escrow:/copias \
    -e NOCTUS_FIELD_CRYPTO_SHARE_DIR_A=/copias/a -e NOCTUS_FIELD_CRYPTO_SHARE_DIR_B=/copias/b \
    -e NOCTUS_FIELD_CRYPTO_OWNER_EXPORT_DIR=/copias/dono \
    nosnolimiar python -m app.portal.key_ops "$1" --arquivo /chave/keys.json
}
chave criar
```

O comando não mostra a chave e se recusa a criar uma segunda. Esperado: `"ok": true` e `"igual_a_chave_em_uso": true`.

Depois, **com o dono**: levar os 2 arquivos de `escrow/b` para o lugar B e os 2 de `escrow/dono` para o gerenciador de senhas (guardar também o nome de cada arquivo). Só então apagar `escrow/b/*` e `escrow/dono/*` do servidor. Enquanto as três partes estiverem na mesma máquina, a proteção não existe.

**Ensaio de recuperação, obrigatório antes da primeira paciente.** Fingir que o servidor se perdeu, sem tocar na chave em uso: trazer as cópias de B para `escrow/b` e as do dono para `escrow/a-ensaio`, e rodar `recuperar` para um arquivo de teste:

```bash
sudo install -d -m 700 -o 1000 -g 1000 /opt/noctus/escrow/a-ensaio /opt/noctus/escrow/ensaio
docker compose -f deploy/fleet/docker-compose.prod.yml run --rm --no-deps -w /app/products/nosnolimiar/backend \
  -v /opt/noctus/escrow:/copias \
  -e NOCTUS_FIELD_CRYPTO_SHARE_DIR_A=/copias/a-ensaio -e NOCTUS_FIELD_CRYPTO_SHARE_DIR_B=/copias/b \
  -e NOCTUS_FIELD_CRYPTO_OWNER_EXPORT_DIR=/copias/ensaio \
  nosnolimiar python -m app.portal.key_ops recuperar --arquivo /copias/ensaio/keys.json
```

Conferir: o ensaio responde `"ok": true`; com as cópias de B ainda no lugar, `chave conferir` também. Apagar em seguida `a-ensaio`, `ensaio` e `b/*`. Anotar a data. Repetir o ensaio a cada três meses.
Desfazer: antes da primeira paciente escrever, apagar a chave e as cópias não perde nada (os registros em `cripto_custodia` precisam ser aposentados pelo desenvolvimento). **Depois da primeira anotação, nunca apagar nem trocar o arquivo**: usar `recuperar`.

Se um backup do **banco** for restaurado, avisar o desenvolvimento **antes** de reabrir o app: a restauração traz de volta chaves de pacientes que pediram para apagar tudo, e elas precisam ser destruídas de novo (`reaplicar_fragmentacoes`).

## 3 · Valores no servidor (Operador)

Em `deploy/fleet/.env.fleet`, **só estes nomes**, sem repetir os que já existem:

| Nome | O que é | Quem recebe |
|---|---|---|
| `NOSNOLIMIAR_NOTICE_PHONE` | telefone da clínica, `+55…` | só a equipe |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | os mesmos valores do `.env` da plataforma | portal |
| `RESEND_API_KEY`, `NOCTUS_BREAKER_ALERT_EMAIL` | idem; alerta técnico para a NoctusAI | portal |
| `NOSNOLIMIAR_PORTAL_REDIS_URL` | o Redis da plataforma (depois do fechamento do Redis, com usuário e senha próprios no endereço) | portal |
| `NOSNOLIMIAR_PORTAL_JWT_SECRET` | valor **novo**, só do portal: `openssl rand -hex 32` | portal |
| `NOSNOLIMIAR_PORTAL_SESSION_KEY` | valor **novo**, só do portal: `openssl rand -base64 32 \| tr '+/' '-_'` | portal |
| `NOSNOLIMIAR_PORTAL_BREAKER_REDIS_URL` | vazio até o fechamento do Redis; depois, endereço com usuário e senha | portal |

O portal não recebe `ENCRYPTION_KEY`, nada do WhatsApp nem `NOCTUS_SCHEDULERS_ENABLED`. Se receber, ele não inicia e diz o nome da variável.

Conferir: `docker compose -f deploy/fleet/docker-compose.prod.yml config --quiet` sem aviso de variável vazia. Não usar `config` sem `--quiet`: ele mostra os valores.
Desfazer: apagar as linhas.

## 4 · Supabase: endereços de volta e e-mail (Dono)

Em *Authentication › URL Configuration › Redirect URLs*, acrescentar os três, exatos, **sem asterisco**, sem mexer nos que existem:

- `https://entresessoes.noctusai.com/convite`
- `https://entresessoes.noctusai.com/entrar`
- `https://entresessoes.noctusai.com/recuperar-senha`

Em *Authentication › SMTP*, o remetente próprio (pré-condição do passo 0). A confirmação de e-mail precisa estar ligada. O projeto é compartilhado por toda a plataforma: remetente e modelos valem para todos os produtos.

Conferir: um e-mail de teste de recuperação de senha chega à caixa de entrada, não ao spam.
Desfazer: retirar os três endereços; voltar ao remetente anterior.

## 5 · Sistema da equipe (Operador)

1. Fila de publicação normal até a imagem estar pronta (`dev` → `main` → `prod`; a imagem só é publicada se os dois apps iniciarem dentro dela). Fazer agora o passo 2.
2. `noctus.dev.predeploy_check` do produto; atualizar o servidor (`--deploy-pull`), depois `--deploy-image nosnolimiar` (simular, ler, confirmar).

Conferir: `--deploy-verify` sem diferença; a equipe entra, a agenda e as conversas do WhatsApp continuam; em *Configurações › Leitura* a Mônica recebe a autorização de leitura; o sino funciona.
Desfazer: automático se o contêiner não ficar saudável. À mão: `--deploy-image nosnolimiar` com a versão anterior. As migrações ficam.

Sem a chave no lugar, o sistema **inicia** e tudo funciona, menos o que envolve texto da paciente, que responde "Não foi possível abrir os textos agora" (503). Nada é gravado sem cifra, e volta a funcionar quando o arquivo aparece, sem reiniciar.

## 6 · Autorização de exposição pública (Dono)

O dono decide, na própria conversa em que o operador trabalha. O operador registra com `noctus.dev.prod_consent` (`slug=nosnolimiar-portal`), que confere a frase do dono e grava `deploy/consent/nosnolimiar-portal.prod.yml` num commit só dele.

Conferir: `python mcp/noctusai/cli.py --check-prod-exposure-consent` limpo. Desfazer: reverter o commit.

## 7 · Ligar o contêiner da paciente (Operador)

1. Num commit, depois do anterior: **mover** o bloco de `deploy/fleet/pending/nosnolimiar-portal.yml` para `deploy/fleet/docker-compose.prod.yml`, logo depois de `nosnolimiar:`; apagar o arquivo pendente; acrescentar `NOSNOLIMIAR_NOTICE_PHONE: ${NOSNOLIMIAR_NOTICE_PHONE:-}` ao `environment:` de `nosnolimiar:`; acrescentar a `deploy/fleet/env.fleet.keys` os nomes do passo 3 que faltarem. **Só depois do passo 3:** um nome nessa lista sem valor no servidor trava a publicação de todos os produtos.
2. Fila normal; `--deploy-pull`; `--deploy-image nosnolimiar`. O mesmo comando cuida dos dois contêineres: sobem juntos, na mesma imagem, e se um falhar os dois voltam.

Conferir, no servidor, ainda sem endereço público:

```bash
p() { docker exec noctus-nosnolimiar-portal curl -s -o /dev/null -w "%{http_code} $1\n" "http://localhost:8022$1"; }
p /api/health; p /; p /entrar          # 200 200 200
p /api/portal/me                       # 401
p /api/clients; p /api/leads; p /api/portal-admin/clinicians; p /openapi.json   # 404 em todos
docker exec noctus-nosnolimiar-portal sh -c 'env | cut -d= -f1 | sort'          # só nomes, nunca valores
docker exec noctus-nosnolimiar-portal sh -c 'test -r "$NOCTUS_FIELD_CRYPTO_KEYS_FILE" && echo chave ok'
```

Na lista de nomes não pode haver `ENCRYPTION_KEY`, nada com `WAHA`, nem `NOCTUS_SCHEDULERS_ENABLED`. `--deploy-verify` mostra os dois na mesma versão.
Desfazer: `docker compose -f deploy/fleet/docker-compose.prod.yml stop nosnolimiar-portal`. A equipe não é afetada.

## 8 · Rota no túnel (Operador)

1. Em `deploy/tunnel/ingress.yml`: `hostname: entresessoes.noctusai.com`, `service: http://nosnolimiar-portal:8022`. Atualizar o `config.yml.template` com `--tunnel-config render`. Commit, fila, `--deploy-pull`.
2. `--tunnel-config check`; depois `--tunnel-config apply --tunnel-config-confirm`.

Conferir: `check` responde `in_sync`; os outros endereços da plataforma continuam abrindo (o túnel reinicia).
Desfazer: retirar a rota dos dois arquivos; a ferramenta não apaga sozinha uma rota viva, então confirmar a retirada no servidor.

## 9 · DNS: o último passo, é aqui que fica público (Operador, com o ok do Dono na hora)

`python mcp/noctusai/cli.py --cloudflare-dns route --cloudflare-dns-hosts entresessoes.noctusai.com` (simular), depois com `--cloudflare-dns-confirm`.

**Teste de ponta a ponta, com uma paciente fictícia criada para isso**

1. `https://entresessoes.noctusai.com/entrar` abre com o nome Entre Sessões e **sem** botão do Google; `/api/clients` responde 404.
2. A Mônica gera um convite; o link abre num celular; criar conta com e-mail e senha; o e-mail de confirmação chega e volta para o convite.
3. Antes de a clínica confirmar, a conta não mostra nada. A Mônica confirma; o termo aparece; depois, a agenda.
4. Escrever uma anotação e concluir. A Mônica lê. Alguém da equipe sem autorização **não** lê.
5. Pedir uma remarcação: o aviso chega ao telefone da clínica, sem nome nem conteúdo.
6. Recuperar a senha. Ficar 15 minutos parado: o app sai sozinho.
7. Num iPhone de verdade: salvar na tela de início, fechar, abrir pelo ícone, entrar.
8. Equipe: "Apagar anotações e acesso" da paciente fictícia; conferir que ela não entra mais.

Só então o primeiro convite real. O piloto aceita **3** contas; a quarta é recusada até o termo aprovado pelo jurídico.
Desfazer: ver abaixo.

## Voltar atrás

**Fechar a porta da paciente, já (menos de um minuto):** `docker compose -f deploy/fleet/docker-compose.prod.yml stop nosnolimiar-portal`. O endereço passa a dar erro; a equipe segue trabalhando; nada se perde. O próximo `--deploy-image nosnolimiar` a liga de novo: para manter fechada, retirar também o bloco do compose.

**Versão ruim:** `--deploy-image nosnolimiar` com a versão anterior. Os dois contêineres voltam juntos. Nunca voltar um só. Se a versão anterior não tiver o portal, fechar a porta primeiro.

**Retirar do ar:** parar o contêiner, tirar a rota do túnel, apagar o registro de DNS, retirar os três endereços do Supabase. Manter a chave, as cópias e as tabelas: são o que as pacientes escreveram.

**Suspeita de vazamento da chave:** fechar a porta, não apagar nada, chamar o desenvolvimento (existe troca de chave com nova cifra: `rotacionar_mk`).

## Ainda não coberto

- O vigia externo de saúde (`prod_watchdog`) olha os produtos do catálogo; o portal não é um deles. Até entrar, conferir à mão ou pelo `HEALTHCHECK` do contêiner.
- No fechamento do Redis, o portal precisa de usuário próprio: `redis_acl` só cria usuários para quem lê o `.env` da plataforma. Sem isso, os limites de tentativas passam a valer só dentro do contêiner.
