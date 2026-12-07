# GUIDE — Production deploy of the noc fleet to a VPS

> **What this is.** The fleet-grade, evidence-tested runbook for putting noc products **live on a real domain on a single VPS**. Distilled from the 2026-05-21 `noctusai.com` migration (Replit/Coolify → Cloudflare/Hostinger). Self-contained: the durable procedure + lessons live here, not in the (archivable) project folder.
>
> **NOT** the local "put X online" drill (`KB § GUIDES/deploy-workspace-online.md` = `./start.sh` + quick-tunnel on your machine). This is the *external server* deploy.

---

## 0 · Topology (the end state)

```
Cloudflare (DNS + edge TLS + named tunnel) ──┐
                                              ├─→ ONE VPS (Hostinger/any)
your registrar (NS → Cloudflare)             │      docker, external `noctus-net`
                                              │      ├─ product containers (one each, runtime image)
                                              │      ├─ infra: redis (+ optional waha)
                                              │      └─ cloudflared (named tunnel)  ← edge option B
```

- **Compute = ONE box.** The fleet is a docker-compose Python stack — it cannot run on Workers/Pages. CF owns the *edge* (DNS/TLS/tunnel/WAF); the VPS owns the *compute*. (`KB § PATTERNS/devops/containerization.md`.)
- **`noctus-net`** is the external shared bridge every layer joins (products + infra + edge), so containers reach each other by service name with **no published host ports**.
- **Two edge options** (pick by what the registrar lets you do — see §4):
  - **A · Caddy on real subdomains** — works with only DNS-*record* editing (no nameserver control). Auto-TLS via Let's Encrypt. Interim/standalone.
  - **B · Cloudflare named tunnel** — needs the **zone on Cloudflare** (nameservers delegated). No open ports, CF edge in front. The target end state.

---

## 0.1 · 🔴 SUPERSEDED 2026-08-11 — the dev fleet is DORMANT; the gate moved

> **This section described a dev-fleet validation gate that no longer exists.**
> The owner suspended the local Docker dev fleet indefinitely on 2026-08-11:
> the containers cost storage that only prod earns back. **Prod-only.**
> Canonical record + revival criteria: `KB § PATTERNS/devops/dev-fleet-dormant.md`.
>
> Dormant = the `dev-noctus-*` **containers**. The `dev` **git branch**,
> self-branching, and `dev`→`main`→`prod` are **untouched** — branches cost no
> storage. Do not conflate them.

**What the old gate bought, and what replaces it.** The 2026-06-01 rule was:
code reaches prod only as a promotion of a build already *running* on the dev
fleet. It closed a real drift (a session shipped to prod while the dev fleet
served stale source, so prod got code that had never run anywhere). That
rule's honest weakness was always that `predeploy_check` is *static* — it
never runs the change against a live fleet.

We are now accepting that exact exposure deliberately: **prod is first-contact
for the running image.** Say it plainly rather than pretending the gate is
still there. The compensating net, all MANDATORY:

1. **`predeploy_check <slug>` for every active product** — host-side, but it
   runs a REAL `vite build` + the backend suite + prod-config value parity.
   Now the primary functional evidence, not a supplement. Build and suite come
   from GitHub when it passed them on the exact commit, else they run here
   (`KB § PATTERNS/devops/predeploy-leg-verify-or-block.md`).
2. **CI green on the exact sha** — no longer advisory. A dev smoke can no
   longer stand in for it. Sole exception: a diff that is entirely
   `project-history/`/docs, proven with `git diff --name-only`.
3. **`deploy_image`'s health probe + AUTO-ROLLBACK (§2a C2)** — the load-
   bearing control. A broken image never stays serving; the container reverts
   to the `:previous` snapshot on a failed probe. This is what makes
   prod-first defensible at all.
4. **`prod-backup`** — code rollback pointer, snapshotted by `promote`.
5. **Post-deploy prod smoke (§0.1a below)** — the only runtime evidence left.

Still FF the primary checkout to `origin/dev` after integrating — not for a
bind-mount any more, but so the active git hooks and local tooling read the
shipped tree.

## 0.1a · Post-deploy prod smoke — MANDATORY 🔴

A deploy is not done until BOTH of these pass:

- **(a) REVISION-DRIFT — `noctus.dev.deploy_verify`.** The INDEPENDENT witness
  (2026-08-13, real: a `deploy_image` call timed out and the MCP server
  disconnected before reporting anything; the container was still on the
  *previous* deploy's revision, "Up 2 days", and only a manual `docker
  inspect` caught it — every git-level signal, `prod`'s tip and
  `deploy_pull`'s own success, stayed green throughout). `deploy_verify` has
  **zero dependency on `deploy_image` having run, succeeded, or even existed
  in this process** — it re-derives the expected sha FRESH from
  `origin/prod` (never a caller-supplied parameter) and reads each ACTIVE
  product's RUNNING container's `org.opencontainers.image.revision` label
  directly. ACTIVE means CATALOG-active (`ativo=true AND deploy_scope=
  'live'` + `core`; `KB § PATTERNS/architect/product-working-scope.md`), not
  "whatever's in the compose file" — an `ativo=false` product can never
  reach the prod tip, so a compose-driven roster would flag it drifted on
  every single run, forever, training people to ignore the gate. And the
  drift test itself is NOT raw sha inequality — running an older revision is
  the expected steady state (images rebuild only when their build scope
  changes, `KB § PATTERNS/devops/product-lockfile-and-slug-drift.md`);
  `deploy_verify` diffs the running revision against the prod tip through
  `deploy_pull`'s build-scope oracle and only flags `drift` when that diff
  actually touches the product's own build inputs (or a fleet-wide `seed/`/
  Dockerfile/compose change). The per-product
  `build_relevant_files` list is capped (20); the cut is explicit, never silent —
  `build_relevant_file_count` is the full length, `build_relevant_files_truncated`
  the flag, and the prose note ends `… +N more` when it drops items. A catalog-active product with NO container at
  all is its own finding (`missing`) — real (a p-studio-shaped absence,
  2026-08-17), not silently invisible because a compose-driven loop never
  iterates a slug it has no service block for. `status='verified'` (exit 0)
  is the only pass. **If
  `deploy_image` times out or the session drops mid-call, that silence is
  NOT success** — treat it as `status=unverified` and run `deploy_verify`
  immediately for ground truth; never infer "it probably worked" from a tool
  going quiet. `deploy_image` itself now closes half of this loop too: after
  a healthy probe it re-inspects the running container's own image id +
  revision label and refuses `status='deployed'` (reports
  `swap_unverified` instead) unless the swap verifiably landed — but that
  self-check dies with the process if the tool times out, which is exactly
  why the independent, standalone `deploy_verify` is the one that closes it
  for real.
- **(b) HEALTH/CONTENT** — `noctus.vps.health` → all healthy, 0 unhealthy.
  each ACTIVE product's `/api/health` → 200, probed **internally**
  (`noctus.vps.exec --container`) *and* through the **public edge**
  (programmatic callers need a browser User-Agent or CF WAF 1010 rejects).
  read `startup_hook_error` in that payload: a product whose lifespan hook
  failed still returns 200 and reports the failure there, so `status: "ok"`
  alone is not the answer (`KB § PATTERNS/backend/startup-hook-must-not-be-fatal.md`).

On failure (either leg): **roll back, do not debug forward in prod.**

Order: `predeploy_check` (all active) → CI green → bless (§0.2/§2b) → promote
(§2b) → `deploy_pull` → `deploy_image` (§2a) → `deploy_verify` → prod smoke.

## 1 · Code delivery = git (never rsync)

The VPS gets code by **cloning from GitHub via a read-only deploy key** — not file-copy. Redeploy = `git pull` + rebuild.

```bash
# ON THE VPS — generate a deploy key
ssh-keygen -t ed25519 -f /root/.ssh/github_deploy -N "" -C "vps-deploy-readonly"
cat /root/.ssh/github_deploy.pub        # → add as a READ-ONLY Deploy Key on the repo
ssh-keyscan -t ed25519 github.com >> /root/.ssh/known_hosts
# clone
GIT_SSH_COMMAND="ssh -i /root/.ssh/github_deploy" git clone git@github.com:<org>/<repo>.git /opt/noctus/<repo>
```

- **Push local `main` first** — `origin/main` must be current (a clone gets `origin`, not your local unpushed commits). Verify `git log origin/main..HEAD` is empty before relying on the clone.
- **Secrets do NOT travel via git.** The root `.env` is gitignored → deliver out-of-band (one-time `scp` of the file). `.env.services`/connector `.env`s likewise.

## 2 · Image delivery — build-on-VPS ∨ GHCR-pull (both live)

Product images are the slim `--target runtime` shape (baked dist, node-absent). Two models can deliver them, and **as of 2026-05-22 BOTH are live**: the repo was made **public** (→ free unlimited Actions) and the CI workflow built+pushed **all 8 products to GHCR** (public, `:sha`+`:latest`). So `--source pull` works (images exist; anonymous pull, no token) AND `--source local` works (build-on-VPS). *(History: earlier on 2026-05-22 GHCR was empty and only build-on-VPS worked — the `image: ghcr.io/...` refs were local-only names. The public-repo CI push populated it.)* The running fleet may mix the two (a product runs whatever image was last deployed to it, via either source).

**① Build-on-VPS.** Product Dockerfiles `FROM noctus-seed-*-base:dev` (built by `scripts/infra/build-base-images.sh`); each image is built on the box and tagged `ghcr.io/jraphaelsst/noctus-<slug>:latest` (the ref is just a name — nothing is pushed). `docker compose -f deploy/fleet/docker-compose.prod.yml up -d --force-recreate <slug>` then runs the freshly-built local image. **C2 (`noctus.dev.deploy_image --source local`) wraps this** with a `docker commit` snapshot → active health-probe → rollback-on-failure (commit-snapshot because tagging the container's image id is unreliable on the containerd manifest-list store — it bit us 2026-05-22). `build-and-push.sh --no-push` builds the whole set; for one product by hand:

```bash
cd /opt/noctus/<repo>
bash scripts/infra/build-base-images.sh dev          # seed bases — product Dockerfiles FROM :dev (hardcoded)
set -a; source .env; set +a                           # VITE_SUPABASE_* from .env
docker build --target runtime -f products/<slug>/backend/Dockerfile \
  -t ghcr.io/<org>/noctus-<slug>:latest \
  --build-arg VITE_SUPABASE_URL="$VITE_SUPABASE_URL" \
  --build-arg VITE_SUPABASE_PUBLISHABLE_KEY="$VITE_SUPABASE_PUBLISHABLE_KEY" \
  --build-arg VITE_CORE_URL="https://core.<domain>" \
  --build-arg VITE_CORE_API_URL="https://core.<domain>" .
```

> ⚠️ **`VITE_*` are BAKED at build time** (Vite inlines `import.meta.env.VITE_*`). `VITE_CORE_URL`/`VITE_CORE_API_URL` MUST be the **public** URL where `core` is served — `core`'s own FE reads `VITE_CORE_API_URL` for its API (`products/core/frontend/src/lib/api.ts`); other products' own API is same-origin (`VITE_BACKEND_API_URL` define-injected to `window.location.origin`). Bake `localhost` → broken public app; rebuild to fix. (`KB § PATTERNS/backend/boundary-contract-tests.md` B1.)

> 🧭 **Cross-product NAV is a SEPARATE, RUNTIME layer (not baked) — easy to miss at deploy time.** The Core dashboard's product-launcher tiles resolve each product's URL **per-request** via `noctusai_lib.api.product_urls.resolve_product_url` (order: `PRODUCT_URL_<UPPER_SLUG>` → `PRODUCT_URL_PATTERN` → DB `public.products.url_base`). The DB column **stays at its `localhost` dev default by design**; production sets the URLs in the **VPS root `.env`** — no rebuild, just `--force-recreate core`. Miss this and every dashboard tile links to `localhost` (the 2026-05-22 nav-remap bug). The noctusai.com scheme is **hybrid**: `PRODUCT_URL_PATTERN=https://{slug}.noctusai.com` + per-product overrides for the live short names (`PRODUCT_URL_ERP_IMOBILIARIO=https://erp.noctusai.com`, `PRODUCT_URL_SOCIAL_WIRING=https://social.noctusai.com`). Also **seed each product's `public.products` row** — the launcher only renders rows it finds, so a missing row = no tile even when the product is live (social-wiring's `032` seed was never mirrored to prod → it had no tile until 2026-05-22). Full var docs: `.env.example` → "Cross-product navigation URLs". The FE back-link/SSO-callback (`VITE_CORE_URL`/`VITE_CORE_API_URL`) are the *baked* sibling above — change those = rebuild.

**② GHCR-pull — the CI delivery layer (`.github/workflows/build-and-push.yml`; LIVE).** The workflow runs on push to `main` **or `prod`** (path-filtered to `products/**`/`seed/**`/the build script) + `workflow_dispatch` (with a `products` input for a fast targeted/test build); it runs `build-and-push.sh` and always pushes the immutable `ghcr.io/jraphaelsst/noctus-<slug>:<sha>`. GHCR auth = the built-in `GITHUB_TOKEN` (no PAT). **Repo secrets:** `VITE_SUPABASE_URL` + `VITE_SUPABASE_PUBLISHABLE_KEY` (baked into the FE bundle — the step is **fail-closed** if absent, so it never pushes a broken-FE image; set 2026-05-22). Packages are **private** (hardening 2026-11-15; originally public) → the VPS must be logged in to `ghcr.io` with a `read:packages` token (predeploy leg `ghcr_login`; steps → `KB § GUIDES/security-infra-hardening-runbook.md` § 1). Deploy with `noctus.dev.deploy_image <product> --source pull`. **This is the DELIVER layer; C2 (`deploy_image`) is the deploy/rollback-safety layer — they compose, neither supersedes the other.**
> 🔒 **PROD-PIN fix (2026-07-20) — `:latest` no longer moves on a bare `main` push.** `docker-compose.prod.yml` pins every product to `${NOCTUS_IMAGE_TAG:-latest}`, so whichever build last moved `:latest` is what the fleet actually runs. The workflow now moves `:latest` **ONLY on a `prod`-ref build** (the push that `noctus.dev.release stage='promote'` FF's, or an explicit `workflow_dispatch move_latest=true` override) — a routine `main` push tags the non-fleet-facing **`:edge`** instead (pullable for manual testing, never what a routine `docker compose pull` picks up). Backstop: `noctus.dev.deploy_image` REFUSES a `tag=latest source=pull` deploy whose baked `org.opencontainers.image.revision` isn't a verified ancestor of `origin/prod` (fail-closed on a missing/unresolvable label too) — see §2a C2 below. Building on `main` still does NOT auto-*roll out* to prod (`deploy_image`/`docker compose pull` is still a deliberate, separate action) — and now the `prod` promote-gate governs the VPS **code checkout** ∧ (once the promoted build lands) **which image `:latest` resolves to**, closing the earlier §2b gap where the two had drifted apart. The immutable `:<sha>` tags also give durable rollback/DR (pull an old sha) regardless of which build moved `:latest`. Pros/cons (minutes/storage; for one VPS build-on-VPS is cheaper): `[[reference_production_deploy_runbook]]`. Full runbook: `deploy/fleet/README.md`.

## 2a · Safe ongoing code-sync — the "pull" drill (the VPS checkout is PRODUCTION)

The VPS clone is a **production artifact, not a workspace.** Code reaches it ONLY by `git pull` of *pushed* commits; secrets + runtime-config live in **deploy-local files** that are gitignored or filled in-place on the box (`deploy/tunnel/config.yml`, the tunnel creds `<id>.json`, the root `.env`, `.env.services`) — a sync MUST always preserve them. **The VPS tracks `origin/prod`, NOT `origin/main`** (the prod promote-branch cutover landed 2026-05-22 — see §2b): you push work to `main`, *promote* a blessed `main` sha to `prod`, and only then does the VPS pull it. SSH is `ssh noctus-vps` (`~/.ssh/config`, `root@72.61.28.36`). Two invariants make it safe: **ff-only** (the merge refuses anything that isn't a clean fast-forward — that refusal IS the safety net) ∧ **inspect → decide → act → verify** (never move HEAD blind). 🔴 NEVER `git reset --hard origin/main` ∨ `git checkout -- <deploy-local-file>` on the VPS — those silently nuke deploy-local state. NEVER edit code on the VPS (it's not a dev box; deploy-local files are the *only* sanctioned divergence).

**The drill** (run in `/opt/noctus/<repo>`; deploy key pinned per §6 `core.sshCommand`):

```bash
# 0) PUSH+PROMOTE FIRST (on your machine): push to main, then promote the blessed
#    sha to prod (§2b): git checkout prod && git merge --ff-only <sha> && git push origin prod
ssh noctus-vps    # the VPS checkout is /opt/noctus/noctusai, on branch `prod`
# 1) INSPECT — before moving HEAD
git log  --oneline -1                       # current deployed HEAD
git fetch origin                            # refs only — does NOT move HEAD
git status --short                          # ⭐ RECORD the deploy-local state to preserve (M / ??)
git log  --oneline HEAD..origin/prod        # incoming commits
git diff --name-only HEAD..origin/prod      # incoming files (any product runtime / compose / Caddyfile?)
# 2) DECIDE — cross-check incoming files vs the M/?? set from `status`:
#    no overlap → clean FF (safe).   overlap → STOP, resolve deliberately (never reset / checkout-over).
git tag -f backup/predeploy-$(date +%Y%m%d-%H%M%S) HEAD   # C1 backup ref before the move
# 3) ACT — ff-only (refuses a non-fast-forward; never plain `git pull`, which can merge-commit)
git merge --ff-only origin/prod
# 4) VERIFY
git log  --oneline -1                       # == the promoted sha
git status --short                          # SAME deploy-local files still M / ?? (preserved)
grep -c "<marker-from-new-commit>" <a-changed-file>   # the change actually landed on disk
```

**Then rebuild ONLY if the running container serves what changed** (validation-freshness, §6 + `KB § PATTERNS/devops/containerization.md § 12b`):
- **docs / project files only** → nothing to do; the running fleet is untouched (the 2026-05-21 doc syncs were exactly this — pull, no rebuild).
- **product code / Dockerfile / compose changed** → rebuild the slim `runtime` image on the VPS (§2) + restart that product, then live-probe the endpoint. Single-file bind-mounts (`config.yml`, `Caddyfile`) need `docker restart` (stale-inode, §6), not `reload`.

> **⚠ Two-step deploy contract — `deploy_pull` does NOT roll out the new code.** `noctus.dev.deploy_pull confirm=True` advances the VPS **code checkout only** (ff-only) + takes the C1 backup — it **never builds, recreates, or restarts a container**, so the running fleet keeps serving the OLD images until you act. The container rollout is the **separate** `noctus.dev.deploy_image <product>` step (C2 below: snapshot→acquire image→`up -d`→health-probe→auto-rollback), run **once per product** in the returned `rebuild_products` — DERIVED: the directly changed live products, plus the **whole** build set (`deploy/fleet/build-scope.txt`) whenever `seed/`, a Dockerfile or a build script changed (2026-10-09: a seed+products diff once listed only the direct products and `store` was never rebuilt). Directly changed products with no maintained image come back separately in `rebuild_not_built`. `deploy_image --source pull` consumes the GHCR `:<sha>`/`:latest` images (§2 ②) — so it requires the `build-and-push.yml` run for that sha to have **succeeded** (a red GHCR build ⇒ no fresh image ⇒ a pull-deploy would silently roll out stale code; gate the rollout on the build going green). **Full prod deploy = bless (§0.2/§2b) → promote (§2b) → `deploy_pull confirm=True` → [GHCR build green] → `deploy_image <slug>` per rebuilt product → live-probe.** Future agents: do not conflate "the pull succeeded" with "the deploy is live."

Why `--ff-only` over `git pull`: a plain pull can create a merge commit (diverging the VPS from `origin/main`) or fail confusingly against deploy-local edits; `--ff-only` either advances cleanly or **refuses and leaves you to decide** — never a surprise mutation of production.

**Codified as `noctus.dev.deploy_pull`** (CLI `--deploy-pull` *(2026-05-22)*) — the drill as a tool that runs it over SSH: INSPECT → DECIDE (the overlap-check and the rebuild decision become **deterministic predicates**, not a human eyeball) → BACKUP (`git tag` + `tar` the deploy-local files to `/opt/noctus/backups`, outside the repo) → `merge --ff-only` → VERIFY. **DRY-RUN by default** (returns the plan: incoming commits/files, FF-ability, deploy-local overlap, derived rebuild decision); pass `confirm=True` (CLI `--deploy-confirm`) to actually fast-forward — the 412-style production write gate. It **refuses** a non-FF or a deploy-local overlap, and **by construction can only run a safe git allowlist + a tar backup** — it can *never* emit `reset`/`checkout`/`clean`/`push` (a colocated test asserts this). Prefer the tool over hand-typing the drill: the dangerous commands are unreachable, not merely avoided.

### Safety-net stack — defense in depth (the production code is a diamond)

The drill is the *procedure*; these are the *structural* nets that make it hard to get wrong. Layered **preventive → detective → corrective** so no single human/agent mistake can damage, reverse, or half-deploy production. Status: ✅ live · ⏳ to-implement (tracked in `projects/deploy-hardening-and-dev-isolation/PROJECT.md`).

**Preventive — a bad state can't even be created**
- **P1 · `--ff-only` only** ✅ — the VPS HEAD can only ADVANCE along pushed history; never diverges, rewinds, or merge-commits. A non-FF is *refused*, not forced.
- **P2 · read-only deploy key** ✅ — the VPS key pulls, never pushes ⇒ the VPS can never mutate the remote (no broken local state escaping upward). Verify write-access is OFF on the GitHub deploy key.
- **P3 · protected `prod` promote-branch** ✅ *(cutover 2026-05-22 — see §2b)* — the VPS tracks `origin/prod` (advanced only via the promote ritual; the live remote is the source of truth for its current sha — don't hardcode it here, it drifts), never `main`; code reaches prod only by a *deliberate* FF of `prod` from a blessed `main` sha. Branch-protection is **client-side** (`scripts/hooks/pre-push` refuses force-push+deletion of `main`/`prod`) because server-side GitHub protection needs Pro on a private repo; combined with P2 (read-only deploy key — the VPS can't push at all) the prod history is guarded. Promote ritual + cutover steps in §2b.
- **P4 · deploy-local files GITIGNORED, never tracked** ✅ *(repo-side + VPS migration DONE 2026-05-22)* — the rendered `deploy/tunnel/config.yml` AND the tunnel creds `*.json` are gitignored (`**/tunnel/config.yml`, `**/tunnel/*.json`); the only tracked artifact is `config.yml.template` (placeholders, no secrets). A pull cannot touch deploy-local state *by construction*. The one-time VPS migration ran 2026-05-22 (back-up → move-aside → ff-only → restore → verify-ignored — `deploy/tunnel/README.md`): post-migration the live box's working tree is **clean** (`git status` shows neither file), so no future pull dances around a tracked deploy-local file. Verified: `git check-ignore` HIT for config.yml + .env + the creds JSON (the `deploy_state.py` D3 set).
- **P5 · pre-deploy verification gate** ✅ *(2026-05-22)* — `noctus.dev.predeploy_check <product>` (CLI `--predeploy-check <product> [--fix]`): runs framework-dep parity + frontend `vite build` + backend `pytest` + the **D3 deploy-local-gitignored assertion** (`deploy_local_gitignored` — fails on any tracked/un-ignored deploy-local file in `deploy_state.DEPLOY_LOCAL_FILES`); `status='ready'` (all pass) only then is code fit to promote/restart ("always-only functional code online"). It also **classifies** failures against the boundary-contract classes, **auto-fixes** the framework-dep class (`--fix`), and **reports+learns** unknowns (`predeploy-reports/` + `phase_learnings` s1). Run it before the promote ritual (§2b). C1/C2 (below) are the VPS-runtime corrective companions.
- **P6 · catalog-scope guard** ✅ *(2026-09-17 — `noctus.dev.deploy_image` + `noctus.dev.migrate_product`)* — the incident: a real prod deploy ran `deploy_image product='erp-imobiliario' confirm=True` and then `migrate_product` wrote to `erp` — `erp-imobiliario` was `ativo=false, deploy_scope='dev'` in the catalog, and `deploy_image` reported `status='deployed'`, healthy, swap-verified anyway, because none of its OTHER gates ask "should this be touched at all?", only "did the touch land cleanly?". The mistake surfaced only afterwards, via `deploy_verify`'s `skipped_inactive` classification — a rule `deploy_verify`/`predeploy_check` already honoured that the deploy/migrate ACTIONS did not. Both tools now REFUSE — `status='refused_catalog_scope'`, `exit_code=1`, nothing touched — before doing anything else, unless the product is `ativo=true AND deploy_scope='live'` (or `core`), reusing `deploy_verify`'s own catalog resolution (`mcp/noctusai/tools/noctus/dev/_catalog_scope_guard.py`) rather than a second hand-rolled read. Fail-closed on an unreadable catalog (`in_scope=False`, never a guess). Escape hatch: `allow_inactive=True` (a deliberate, supervised reactivation only) — the `catalog_scope` verdict rides on the result either way, never silently. See `KB § PATTERNS/architect/product-working-scope.md` § 4b. Non-product infra containers (e.g. `transcriber`) are admitted by the declarative allowlist `deploy/fleet/services.txt` (deploy_image + deploy_verify only; no flag).

**Detective — a bad state is caught immediately**
- **D1 · inspect-before-HEAD-move** ✅ (drill §1–2).
- **D2 · verify-after** ✅ (drill §4): HEAD == expected sha, deploy-local files still present, marker landed on disk.
- **D3 · deploy-state manifest** ✅ *(asserted by `predeploy_check` 2026-05-22; graduated to a durable code constant 2026-05-22)* — `deploy_state.DEPLOY_LOCAL_FILES` (a code constant in `mcp/noctusai/deploy_state.py` — replaced the transient `projects/.../deploy/STATE.json` so it can't be lost to an archive) enumerates the deploy-local gitignore-style patterns + the destructive-command-ban invariants; `noctus.dev.predeploy_check`'s `deploy_local_gitignored` check **enforces** it (every pattern must be NOT tracked ∧ covered by a gitignore rule — a violation classifies as `deploy_local_tracked` and blocks; the gate always runs since the manifest is code, never a missing file), and `noctus.dev.deploy_pull` reads it to know which files C1 backs up. The human-facing rule lives here (prose); the data lives in the constant. (Image-digest / per-file sha256 capture is a v2 add.)
- **D4 · health-probe after restart** ✅ (validation-freshness, §6): the container must serve the new code or it's not a successful deploy.

**Corrective — any mistake is reversible**
- **C1 · backup ref before any HEAD move** ✅ *(exercised 2026-05-22)* — `git tag -f backup/predeploy-<utc> HEAD` + `tar` the deploy-local files. Refinement: backups land **outside** the repo at `/opt/noctus/backups/<utc>.tgz` (NOT `deploy/backups/` — a backup inside the tracked tree is a footgun that a stray `git add` could commit). One ref + one tarball restore last-known-good (code via reflog/tag, deploy-local via the tarball).
- **C2 · atomic image rollback** ✅ *(2026-05-22 — `noctus.dev.deploy_image`; live-validated on social-wiring incl. a real rollback)* — a product-image redeploy is atomic + **fail-safe**: `docker commit` the running container → `:previous` (a reliable rollback target — tagging the container's image id is NOT reliable on the containerd manifest-list store) → **VERIFY the snapshot resolves, else REFUSE to deploy** (no confirmed rollback target ⇒ container untouched) → acquire the new image (`--source local` for the live build-on-VPS model §2 ①, or `--source pull` once GHCR is active §2 ②) → **PROD-PIN ancestry guard** (2026-07-20, `tag=latest source=pull` only) → `up -d --force-recreate` → **active** `/api/health` probe (port from the container healthcheck; fast detection + startup grace) → on failure, retag `:previous` → `:<tag>` + `up -d --force-recreate` + re-probe + **VERIFY restored** (loud `rollback_failed` + a manual-recovery command if not — never a false `rolled_back`). **The ancestry guard** reads the pulled image's `org.opencontainers.image.revision` OCI label (baked by `build-and-push.sh`) and REFUSES to recreate the container — fail-closed, container untouched — unless that commit is a verified ancestor of `origin/prod` on the VPS checkout; a missing label or an unresolvable `origin/prod` also refuses (unverifiable ≠ safe). This is the deploy-time backstop for the PROD-PIN HOLE (§2 ② above): even if `:latest` somehow moved outside a prod-ref build, a pull-deploy of it is refused unless promoted. Pass `skip_ancestry_check=True` to override deliberately (a pinned `tag=<sha>` deploy and `source='local'` never need it — see the tool docstring). Run `noctus.dev.deploy_image <product>` (CLI `--deploy-image [--deploy-image-source local] [--deploy-image-confirm]`); DRY-RUN by default. By construction it only uses a safe docker allowlist (inspect/image/tag/ps/exec/commit + compose pull/up) + a safe read-only git allowlist (fetch/rev-parse/merge-base, for the ancestry guard only) — never rmi/prune/down/reset/checkout/push (a colocated test asserts it). `deploy_pull`'s rebuild-decision points here when a pull touches product runtime. **Hardened by a live failure 2026-05-22** (an earlier version falsely reported `rolled_back` while prod stayed broken → a real social-wiring outage; the snapshot-verify + rollback-verify + commit-snapshot fixes were proven by re-validation).
- **C3 · reflog is the time machine** ✅ — commits are never lost; recovery = `git reflog` → `git reset --hard <sha>` is the **ONE** sanctioned hard-reset (recovery onto a backup, *never* as a sync step).

**🔴 The destructive-command ban (and the single exception).** As a *sync* step, NEVER run any of these on the VPS — each destroys exactly what it should preserve:
- `git reset --hard origin/*` → discards the in-place deploy-local edits (`config.yml`) ∧ can rewind HEAD below the deployed sha.
- `git checkout -- <deploy-local-file>` / `git restore <…>` → overwrites the filled deploy file with the tracked placeholder.
- `git clean -fdx` → deletes the untracked creds `.json` ∧ `.env`.
- `git push --force` → impossible with the read-only key (P2), and never from anywhere.

The ONLY sanctioned `reset --hard` is **C3 recovery** onto a `backup/` ref after a *verified* mistake — never to "make the pull work". If a pull won't fast-forward, that is the safety net doing its job: STOP and diagnose, do not force.

## 2b · Branch model — the `prod` promote gate (P3; the extra layer beyond "git = the wall")

`dev` is the everyday **integration** branch (where work lands + accumulates — `KB § PATTERNS/architect/branching-and-merging.md § 0`). `main` is the **blessed-release** ref (a deliberate `dev → main` FF promotes a reviewed, green line). `prod` is the **promotion** branch — the *only* ref the VPS pulls. Code becomes production *exclusively* by a deliberate human FF of `prod` from a blessed `main` sha. Two walls: a push to `dev` does NOT reach `main`, and a push to `main` does NOT reach prod — someone must **bless** (`dev → main`) then **promote** (`main → prod`). Both hops are pre-push-hook-gated (`NOCTUS_ALLOW_MAIN_PUSH=1`). (The user's requirement: *"when any branch is 100% to go for main it goes to prod branch and the vps only accepts pulls from prod branch."*)

```
feat/* ──▶ dev ──(bless: dev→main FF)──▶ main ──(promote: prod FF)──▶ prod ──(VPS §2a pull)──▶ production
           ▲ integration                ▲ release                   ▲ promotion gate          ▲ live
```

> **⚠️ CORRECTION (2026-07-20) — the `prod` gate governs the VPS *code checkout*, NOT the images the fleet actually executes.** An earlier version of this doc claimed "code becomes production *exclusively* by a deliberate human FF of `prod`" — that is true for the *checked-out files* (`docker-compose.prod.yml`, `deploy/tunnel/ingress.yml`, scripts, `.env` structure) but **NOT** for the product **images**. Every `main` push builds + pushes `ghcr.io/.../noctus-<slug>:latest` (§2 ②) — independent of `prod`. `docker-compose.prod.yml` pins every service to `${NOCTUS_IMAGE_TAG:-latest}`, so **any** `docker compose pull` + recreate on the VPS (a routine restart, `deploy_image --source pull`, a manual `up -d`) picks up whatever is currently tagged `:latest` — the CONTENTS of `main`, not necessarily anything that was ever promoted to `prod`. The `prod` promote-gate is real and still worth having (it FF-gates the deploy-config surfaces + gives a deliberate go/no-go moment), but it is **NOT** "the only ref that governs what code runs in production," and it is **NOT** a review point for whether a *product should be publicly exposed at all* — that decision is governed by an entirely separate mechanism: `check_prod_exposure_consent` / `KB § PATTERNS/devops/prod-exposure-consent.md`, gated on a product's first arrival on `deploy/fleet/docker-compose.prod.yml` / `deploy/tunnel/ingress.yml` / `ALL_SLUGS` in `scripts/infra/build-and-push.sh` — because THAT edit, not the prod-branch FF, is what makes a product reachable at `<slug>.noctusai.com` running live code with no later gate reviewing the decision again.

> ✅ **FIX (2026-07-20, same day) — the PROD-PIN HOLE this correction describes is now closed by construction.** `.github/workflows/build-and-push.yml` no longer moves `:latest` on a bare `main` push — it moves `:latest` ONLY on a `prod`-ref build (a routine `main` push now tags the non-fleet-facing `:edge`, §2 ②), and `noctus.dev.deploy_image` additionally REFUSES a `tag=latest source=pull` deploy whose baked commit isn't a verified ancestor of `origin/prod` (§2a C2). So the `prod` promote-gate is **once again load-bearing for the images**, not just the checkout — a `docker compose pull` on the VPS can no longer silently promote un-promoted `main` content, and even a manual `--move-latest` override on a non-prod build would still be refused at deploy time by the ancestry guard. **What is still true, unchanged, and NOT what this fix addresses:** the `prod`-branch FF is still NOT a per-product exposure review — `check_prod_exposure_consent` / `KB § PATTERNS/devops/prod-exposure-consent.md` remains the separate, only mechanism that gates "should this product be public at all."

**The promote ritual** — codified as `noctus.dev.release stage='promote'` (dry-run → `confirm=True`): it snapshots the current prod onto `prod-backup`, FFs `prod` to the blessed sha, and is the only sanctioned setter of `NOCTUS_ALLOW_MAIN_PUSH`. The hand-run equivalent (run on your machine when a `main` sha is 100% ready):
```bash
# 0) pick the blessed sha — green checks, predeploy_check passed (Phase 4)
git fetch origin
git push origin origin/prod:refs/heads/prod-backup            # snapshot current prod (rollback pointer)
NOCTUS_ALLOW_MAIN_PUSH=1 git push origin <blessed-main-sha>:refs/heads/prod   # FF only — prod never diverges
# 1) deploy: noctus.dev.deploy_pull confirm=True  (FFs the VPS to origin/prod; §2a)
```
`prod` only ever fast-forwards from `main` ⇒ it can never carry code that didn't pass through integration; the VPS only ever fast-forwards from `prod` (P1) ⇒ production can only advance along promoted history.

**One-time cutover — ✅ DONE 2026-05-22** (the VPS now runs on branch `prod` tracking `origin/prod`; the repoint was a clean docs/connector-only FF, deploy-local `config.yml`+creds preserved, `backup/predeploy-*` ref tagged, fleet verified healthy). The steps, for reference / re-runs on another box:
1. **Create + push `prod`** off the current deployed sha: `git branch prod <deployed-sha> && git push -u origin prod`. *(Agent stages a local `prod` branch; the push is presented for go/no-go — phased-push policy.)*
2. **Branch protection.** ⚠️ Server-side GitHub branch protection *and* rulesets need **Pro on a private repo** (free-private ⇒ HTTP 403 "Upgrade to GitHub Pro or make this repository public"). On the free-private plan the equivalent is **client-side**: the `scripts/hooks/pre-push` hook (installed by `scripts/install-hooks.sh`) refuses force-push + deletion of `main`/`prod` (the two destructive ops) — `git push --no-verify` is the deliberate-bypass. Server-side rulesets become the upgrade path *if* the repo ever goes Pro/public; until then P2 (read-only deploy key — the VPS can't push at all) + this hook + the §2a discipline carry the protection.
3. **Point the VPS at `origin/prod`**: on the box, `git fetch origin && git checkout -B prod origin/prod` then use `origin/prod` in the §2a drill from then on. *(VPS shell — a deploy action; current-state-dependent: a true no-op only if the VPS HEAD already == `origin/prod`, otherwise it's a real deploy → run the full §2a drill + rebuild decision.)* SSH is set up as a one-liner: `~/.ssh/config` `Host noctus-vps` (`root@72.61.28.36`, the `noctusai-deploy` key) ⇒ `ssh noctus-vps '<cmd>'`.
4. **Flip the §2a drill default** to `origin/prod` once 1–3 are done (until then it stays `origin/main`, to avoid asserting a state that isn't live — codebase-is-source-of-truth).

Until the cutover lands the VPS continues to track `origin/main` (the doc deliberately does not lie about which ref is live). Tracked in `projects/deploy-hardening-and-dev-isolation/PROJECT.md` Phase 3.

## 3 · Bring up (infra + products on `noctus-net`)

```bash
docker network create noctus-net 2>/dev/null || true     # one-time
docker compose -f deploy/fleet/compose.infra.prod.yml up -d        # redis (+ --profile waha if WhatsApp)
docker compose -f deploy/fleet/docker-compose.prod.yml up -d core <slug>...   # subset = a wave
# Redis lockdown cutover: once deploy/fleet/compose.redis-auth.prod.yml exists, add `-f deploy/fleet/compose.redis-auth.prod.yml` to this and every other compose call (KB § PATTERNS/devops/redis-acl-lockdown.md)
# verify (ports are internal — exec curl, no host publish)
docker exec noctus-<slug> curl -fsS http://localhost:<port>/api/health
```

Products use **remote Supabase** (not local postgres) + `redis://noctus-redis:6379` over `noctus-net`. `restart: unless-stopped` survives reboots.

## 4 · Edge — pick A or B by what your registrar allows

**First check what you can do at the registrar.** Many platform-resold domains (Replit/Wix/…) only expose **DNS-record editing**, not nameserver delegation — see `KB § INTEGRATIONS/` and the domain-reseller note in memory. `whois <domain>` finds the real registrar; the platform UI ≠ the registrar.

### Option A — Caddy on real subdomains (DNS-records-only path)

Add `A <slug> → <VPS-IP>` records at the registrar. Caddy reverse-proxies + auto-issues per-host LE certs (HTTP-01). Needs ports 80/443 free (displace any prior proxy first — see §5).

```caddyfile
{ email you@domain }
core.<domain>   { reverse_proxy core:8000 }
<slug>.<domain> { reverse_proxy <service>:<port> }
```
```bash
docker compose -f deploy/caddy/compose.caddy.yml up -d   # joins noctus-net, publishes :80/:443
```

### Option B — Cloudflare named tunnel (zone-on-CF path; the target)

Needs the zone active on Cloudflare (nameservers → CF). Then:
```bash
# create the tunnel (CF API or `cloudflared tunnel create`); config_src=local for config.yml ingress
# creds JSON on the VPS, chown 65532:65532 chmod 600 (cloudflared runs nonroot)
docker compose -f deploy/tunnel/compose.tunnel.yml up -d   # cloudflared --protocol http2
# DNS routes: cloudflared tunnel route dns <name> <hostname>  (or proxied CNAME → <id>.cfargotunnel.com)
```
Ingress is a single source of truth (`deploy/tunnel/ingress.yml`) → remap a slug = 1 edit + re-apply. `--protocol http2` is pinned (QUIC dropped by NATs).

### Migrating A → B later (zero URL change)

Real subdomains chosen in A are the **final URLs**. When the domain reaches Cloudflare: bring up the tunnel (B), create the CNAMEs, verify, then stop Caddy. The `<slug>.<domain>` URLs never change — only the plumbing.

#### A → B per-host cutover — the CANARY-FIRST runbook (proven 2026-05-25 on `seed`)

> ✅ **COMPLETE for `noctusai.com` 2026-05-25.** All 8 live hosts (apex, core, erp, social, seed, n8n, waha, legacy) are proxied CNAME → tunnel and verified 200 end-to-end; `noctus-caddy` (container + `caddy_data`/`caddy_config` volumes + deploy-local `caddy/` dir) was retired and VPS ports 80/443 freed. The runbook below stays as the repeatable A→B procedure for future domains.

The live edge was Caddy (Option A, all subdomains **grey-cloud A → VPS:443**); the zone is on CF, so we cut each host over to the tunnel one at a time, **lowest-stakes first** (`seed`, the reference/canary), money hosts (apex/core/erp/social) last — `[[feedback_canary_first_infra_migration]]`. **Keep Caddy running until every host is verified on the tunnel** — that IS the rollback (flip the record back to grey). Per host:

1. **Ingress rule** — the tunnel `config.yml` must serve the *exact live hostname* (the Caddy host set uses SHORT names — `erp.noctusai.com`, `social.noctusai.com` — NOT the full-slug names the old ingress snapshot had; reconcile to the live names). Add `- hostname: <host>` / `service: http://<container>:<houseport>` (container == compose service name on `noctus-net`; houseport == the product's uvicorn port). Then `docker restart noctus-tunnel` (single-file bind-mount → restart, not reload — stale-inode §6).
2. **DNS flip** — change the host's record from grey `A → <vps-ip>` to **proxied `CNAME → <tunnel-id>.cfargotunnel.com`** (orange). Via the CF API (token in `mcp/cloudflare/.env`): `GET zones?name=<zone>` → zone_id; `GET zones/<zid>/dns_records?name=<host>` → record_id; `PUT …/dns_records/<rid>` `{"type":"CNAME","name":"<host>","content":"<tunnel-id>.cfargotunnel.com","proxied":true,"ttl":1}`. (Or the CF panel; or `cloudflared tunnel route dns` if a `cert.pem` exists — it did NOT on this VPS.)
3. **Verify** — `dig +short <host>` shows CF IPs (`104.x`/`172.67.x`), not the VPS IP; `curl https://<host>/api/health` → 200 (CF edge → tunnel → container, **zero VPS ports**). Retry a few times for propagation (CF-proxied is seconds).
4. **Cross-product caveat** — a product's SSO + dashboard tile additionally need `core` to know its origin: `PRODUCT_URL_<SLUG>` in the VPS `.env` (CORS `@registry:all` + nav) + `--force-recreate core`. The *tunnel serving the app* is independent of this; SSO/tile are the follow-on.

**After ALL hosts are on the tunnel + verified** (✅ done 2026-05-25): `noctus-caddy` was stopped + removed along with its `caddy_data`/`caddy_config` volumes (LE certs no longer needed — CF terminates TLS) and the deploy-local `caddy/` dir; VPS ports 80/443 are now unbound. Caddy is fully retired — the dead `caddy/Caddyfile` + `caddy/compose.caddy.yml` artifacts were removed from the archived migration tree too (do NOT relocate `caddy/`; it's gone). **Still pending: relocate the *live* deploy configs** (`tunnel/config.yml`, `docker-compose.prod.yml`) out of `projects/<deploy-project>/` to a durable home — the config went MISSING under `projects/` (container ran a stale inode), the exact `[[durable-config-not-anchored-to-projects]]` fragility (tracked: `projects/prod-deploy-compose-durable-relocate`). The tunnel is a single egress dependency (watch `cloudflared` logs for `:7844` flap).

## 5 · Decommissioning a prior PaaS (e.g. Coolify) — preserve stateful data

If the box ran a PaaS managing stateful services (n8n/waha/postgres/redis), migrate them to **raw compose reusing the EXISTING named volumes** before removing the PaaS:

```yaml
# deploy/services/compose.services.yml — external volumes = the PaaS's data, untouched
volumes:
  n8n-data:      { external: true, name: <paas-prefix>_n8n-data }
  waha-sessions: { external: true, name: <paas-prefix>_waha-sessions }
  # ...
```
```bash
docker stop <paas>-n8n <paas>-waha <paas>-postgres        # brief downtime starts
docker compose --env-file .env.services -f deploy/services/compose.services.yml up -d postgres n8n waha
# VERIFY data survived (volume mounts + sizes) BEFORE touching the proxy → rollback = restart the PaaS containers
docker stop <paas>-proxy && docker compose -f deploy/caddy/compose.caddy.yml up -d   # proxy swap
# only after all green: docker rm the PaaS containers + control-plane; rm its host data dir; keep DATA volumes
```
- **WAHA resumes without QR:** auth persists in the sessions volume but WAHA doesn't auto-start saved sessions → `POST /api/sessions/<name>/start`.
- Keep PaaS containers **stopped, not deleted**, until verified green (rollback net).

## 5a · First go-live of a product — the runbook (store 2026-10-02, commerce 2026-10-14)

A product's FIRST prod exposure is a different shape from a routine release: nothing of it exists on the VPS yet, and the catalog row is still `deploy_scope='dev'`, so every catalog-scope guard refuses it. **Order matters: the container serves FIRST, the catalog flips to live LAST.** The owner confirmed this order (2026-10-14).

1. **DB.** Owner OK → core's `NNN_seed_<slug>_product.sql` (row, `house_port`, `db_schema`, `pgrst.db_schemas` append) + the product's own chain. The product chain is refused by the catalog-scope guard while the row is `dev`: `migrate_product <slug> sha=<blessed> allow_inactive=True` is the documented override for exactly this supervised case.
2. **Consent.** `prod_consent action=challenge` → the OWNER types the sentence → `action=author session_id=<id> worktree_path=<wt>`. Commit `deploy/consent/<slug>.prod.yml` **alone**. The `consent_ref` roadmap line must carry both `prod-exposure` and ✅ (`- ✅ prod-exposure · <date> · …`) or `check_prod_exposure_consent` refuses the next commit.
3. **Exposure surfaces, one commit:** the service block in `deploy/fleet/docker-compose.prod.yml` (non-secret config only; secrets come from the fleet `.env`), `deploy/tunnel/ingress.yml` + `config.yml.template`. **No migration that sets `deploy_scope='live'`** — core 075's trigger refuses it (`23514 … cannot be promoted to live without a passing SSO callback probe`) and the PGlite replay catches it at commit. A worktree needs `npm ci` in `mcp/noctusai/node` for that replay, or it reads INCONCLUSIVE.
4. **Release** — bless → promote → `deploy_pull` as usual.
5. **Image.** The new slug is not in `build-scope.txt` yet (that file derives from the LIVE catalog), so the prod push build skips it: `gh workflow run build-and-push.yml --ref prod -f products=<slug>`. 🔴 **Dispatch only after the prod PUSH build has STARTED** — builds share the per-sha concurrency group and GitHub keeps ONE pending run per group, so a dispatch while the push run is still pending CANCELS it (the fleet then never gets its prod `:latest`; recover by dispatching the fleet's slugs too).
6. **Edge.** `tunnel_config action=check` → `apply confirm=True` (restarts the tunnel: every hostname blips a few seconds). DNS: the VPS has no `cloudflared` binary; run the image as the cert owner (nonroot can't read the 0600 cert): `docker run --rm --user "$(stat -c %u cert.pem):$(stat -c %g cert.pem)" -v "$PWD/cert.pem:/etc/cloudflared/cert.pem:ro" cloudflare/cloudflared:latest tunnel --origincert /etc/cloudflared/cert.pem route dns <TUNNEL_ID> <host>` from `deploy/tunnel/` (route only the new host). Then `ensure_product_url_roster confirm=True` (core's CORS/SSO origin list; `recreate_core=False` when core is redeployed in the same release).
7. **Secrets** the product's settings need (e.g. `COMMERCE_LINK_SECRET`): generate ON the VPS straight into `.env` (`openssl rand -hex 32`, back up `.env` first) — the value never crosses the wire or the transcript.
8. **First container.** `deploy_image` only SWAPS an existing container (`not found/running … is the product deployed?`). Create it once: `cd deploy/fleet && docker compose -p noctusai-products-prod -f docker-compose.prod.yml pull <slug> && … up -d --no-deps <slug>`; verify health, the image revision label, and the public edge (browser UA).
9. **Flip to live — core admin, never SQL.** `/admin/products` → the product's DEV badge ("Clique para promover a LIVE") → `POST /api/products/{id}/deploy-scope` probes the served bundle's SSO callback and stamps `sso_callback_verified_at` in the same update. This is why step 8 comes first.
10. **After the flip:** `--refresh-build-scope` (commit `build-scope.txt` so future pushes build it), `deploy_verify` + `spa_smoke` now count it, and walk core dashboard → product card → SSO in the browser. A NEW row defaults `org_picker_requires_mfa=true`; set it to match the fleet's current owner decision.

## 6 · Lessons (evidence-tested 2026-05-21 — heed these)

| Gotcha | Rule |
|---|---|
| **LE DNS negative-cache** | NEVER add a host to Caddy/LE before its A-record exists — a failed ACME poisons LE's NXDOMAIN cache (SOA neg-TTL, ~1h). Sequence: A-record → then Caddy. Recover: poll `dig @1.1.1.1/@8.8.8.8/@9.9.9.9` until it resolves → `docker restart` the proxy (clears ACME backoff). |
| **compose `${VAR:?}`** | `docker compose` interpolates required vars on EVERY subcommand (`ps`/`exec`, not just `up`) → pass `--env-file` everywhere. |
| **`depends_on` over-starts** | `up -d a b c` also starts their `depends_on` services → can collide on a shared network alias. Name only what you need + drop needless deps. |
| **cloudflared nonroot (uid 65532)** | root-owned `0600` creds = unreadable → `chown 65532:65532`, keep `0600` (not world-readable). |
| **local resolver lies** | your machine's negative-cache outlives the world's → verify externally with `curl --resolve <host>:443:<ip>`, not the bare hostname. |
| **single-file bind-mount goes stale on `git pull`** | A container bind-mounting a SINGLE config file (`./Caddyfile:/etc/caddy/Caddyfile`, `./config.yml:…`) keeps the **original inode**. `git pull`/editors replace files via rename → a NEW inode → the container still sees the OLD content, so `caddy reload` (or `cloudflared` re-read) applies a **stale config silently** (e.g. a just-added vhost is missing, no cert issued). **Verify** `docker exec <c> grep <new-thing> /etc/.../file` (it'll be absent) → **`docker restart <container>`** (re-establishes the mount against the current inode), not just `reload`. Proper fix: bind-mount the **directory**, not the file. Bit the `legacy.noctusai.com` Caddy route. |
| **Django `ALLOWED_HOSTS` + healthcheck** | a strict `ALLOWED_HOSTS` (e.g. `legacy.noctusai.com`) makes a bare `curl localhost` 400 (`DisallowedHost`) → the compose healthcheck must send the real Host: `curl -fsS -H "Host: <domain>" http://localhost:<port>/`. |
| **product LLM = OpenAI/Gemini** | `noctusai_lib.integrations.llm` ships openai/gemini/fake — **no Anthropic provider**; default `openai`/`gpt-4o-mini`; key via `resolve_credential` Tier-3 env fallback (`OPENAI_API_KEY`). ANTHROPIC only for `dev-team` (agno). |
| **platform-auto-installed deps missing from the manifest (external/absorbed app)** | A Replit/PaaS packager auto-installs deps **without writing them to the committed manifest** → a clean reproducible `docker build` misses them. Hit **twice** in the legacy `one-permutas` build: ① **npm root-hoist** — `@supabase/supabase-js` lived in the MONOREPO ROOT `package.json` (resolved via hoisted parent `node_modules`), invisible to an isolated `frontend/` `npm ci` → `TS2307: Cannot find module`; ② **pip framework-implicit** — `Pillow` (Django `ImageField` requires it) wasn't in `requirements.txt` at all → `fields.E210` at the `manage.py` system check. **Fix:** diff actual imports (+ framework-implicit deps like Pillow) against the manifest the Dockerfile installs; add the missing ones to the Dockerfile (`npm install --no-save <pkg>` / `pip install … <pkg>`), pinned. **Surface them at BUILD time** — run the frontend `build` + `manage.py collectstatic`/`check` in the Dockerfile so a missing dep fails the build, not prod. (Bonus Django gotcha: a prod-settings *shim* must sit in the **config package** `backend/backend/` next to `settings.py` for `DJANGO_SETTINGS_MODULE=backend.settings_prod` to import.) |
| **VPS git deploy key must be pinned** | A read-only GitHub deploy key that *authenticates* (`ssh -i <key> -T git@github.com` → "successfully authenticated") still fails `git fetch`/`git pull` with `git@github.com: Permission denied (publickey)` from a fresh SSH session — git uses the **default** identity, not the deploy key, unless told to. The clone often worked via an inline `GIT_SSH_COMMAND=` or a loaded `ssh-agent` that **doesn't persist**. **Durable fix:** pin it on the repo — `git config core.sshCommand 'ssh -i ~/.ssh/<deploy_key> -o IdentitiesOnly=yes'` (or a `~/.ssh/config` `Host github.com` block). Without it the "redeploy = `git pull`" pipeline silently breaks on the next session. To push a single file without a full pull: `git fetch && git checkout origin/main -- <path>`. |
| **lost SSH → recover via the host console (box stays up)** | If your VPS login key stops being accepted (`Permission denied (publickey)`) — e.g. a PaaS teardown rewrote `/root/.ssh/authorized_keys` — the box is usually fine (sites still serve); you only lost the shell. Re-add your pubkey from the provider's **browser/VNC console** (Hostinger hPanel → VPS → Browser terminal): `echo '<pubkey>' >> /root/.ssh/authorized_keys`. (Gotcha: a deploy key distributed as a *folder* `~/.ssh/<name>/id_ed25519` — point `ssh -i` at the inner file; the dir needs `700`, not `600`.) |
| **apex = same-origin, no rebuild** | Serving a noc product at the bare apex (`noctusai.com` → `core:8000`) needs **no rebuild and no CORS change** — the seed FE calls its backend at `window.location.origin` (`VITE_BACKEND_API_URL` define-injection), so it just works at whatever host Caddy routes. `VITE_CORE_API_URL` is only for *other* products calling core. Add the Caddy vhost, `docker restart` the proxy, done. |
| **CF auto-import is partial + orange-by-default → rebuild + verify the zone BEFORE the NS flip** | When you add a domain to Cloudflare, CF's auto-import of the existing records is **not trustworthy**: it can **miss records** and it defaults A/CNAME to **proxied (orange)**. With a Caddy-on-the-VPS edge (each host doing its own LE HTTP-01), orange is fatal — CF grabs port 80 → cert renewal breaks; and any missed host goes dark the instant the NS delegates. "We only have to wait for the nameservers" is therefore a **per-record** check, not yes/no: before asking the registrar to flip, **rebuild the CF zone to a complete grey-cloud mirror of exactly what the edge serves** (the Caddyfile / tunnel ingress is the source-of-truth host list; drop stale PaaS-era hosts like `api`/`coolify`), then **prove it against the assigned CF nameservers directly** — `dig @<clyde>.ns.cloudflare.com / @<lina>.ns.cloudflare.com A <host>` answers authoritatively *even while the zone is `pending`*, so you validate with **zero live risk** (the registrar's NS stay authoritative until the flip). Also: a registrar reply of "here's your EPP/auth code" is a **transfer** authorization, NOT an NS change — CF Registrar won't accept the transfer until the zone is Active, so the NS repoint is the prerequisite either way. |
| **core CORS is localhost-only in prod** *(planned P0-P3, not live: when `core.noctusai.com` is retired the `core.` origin and `core.<domain>` preflight URL below become the apex; see `project-history/roadmaps/core-host-retirement-2026-11.md`)* | core's `cors_origins="@registry:all"` resolves via `noctusai_lib.config.cors_registry.derive_cors_origins`, which emits **only** `http://localhost:<port>` → in prod **no real origin is allowed**: the apex login (`noctusai.com`→`core.noctusai.com`) and every product's SSO-token validation are browser-blocked, surfacing as the FE's "Servidor indisponível (/api/auth/login)". Fix: set `CORS_ORIGINS=<prod origins, comma-sep>` in the **VPS `.env`** + `--force-recreate core` (no rebuild). NEVER `*` — core wires `allow_credentials=True` and `*`+creds is the auth-replay anti-pattern (the seed forbids it). Verify with an OPTIONS preflight: `curl -i -X OPTIONS https://core.<domain>/api/auth/login -H 'Origin: https://<domain>' -H 'Access-Control-Request-Method: POST'` must echo `access-control-allow-origin`. **Seed-first cure** (follow-up): make `derive_cors_origins` deploy-aware so `@registry:all` auto-includes the prod origins from the `PRODUCT_URL_*` scheme + apex — then no hand-maintained `CORS_ORIGINS`. Bit 2026-05-22 (login down at apex). |
| **🔴 `DROP SCHEMA` on an API-exposed Supabase schema = fleet REST outage** | PostgREST caches a schema built by introspecting **every schema in its exposed-schemas config** (dashboard → Settings → API → Exposed schemas). Drop one that's still in that list and the next schema-cache rebuild (any DDL fires `NOTIFY pgrst,'reload schema'`) errors `schema "<x>" does not exist` → the cache can't build → **ALL** REST endpoints serve `PGRST002 / 503`, fleet-wide, stuck retrying ~every 32s. **Heuristic: if the `rls_disabled_in_public` advisor ever flagged a schema's tables, that schema is EXPOSED** ⇒ unexpose it FIRST, reload, THEN drop. **The exposed list lives in the `authenticator` role's `pgrst.db_schemas` setting** (= what the dashboard Settings→API→Exposed-schemas reads/writes, so a SQL change ≡ the dashboard change). Read it: `SELECT setconfig FROM pg_db_role_setting s JOIN pg_roles r ON r.oid=s.setrole WHERE r.rolname='authenticator'`. **Safe drop order (verified clean 2026-05-31):** `ALTER ROLE authenticator SET pgrst.db_schemas='…(minus the schema)'` → `NOTIFY pgrst,'reload config'` → verify REST 200 + the schema now returns 406 (unexposed) → `DROP SCHEMA … CASCADE` → `NOTIFY pgrst,'reload schema'` → verify REST stays 200. **Blast radius hides at the container level** — only a product that queries Supabase REST *at boot* (e.g. erp-imobiliario's `recover_stuck_processando` lifespan startup, no retry → crash-loops) surfaces it; others stay healthcheck-green while their user traffic 503s. **Diagnose:** `get_logs service=postgres` shows `ERROR: schema "<x>" does not exist` from `application_name=postgrest`; curl `/rest/v1/<public-table>` with the anon key reproduces 503 fleet-wide. **Recover (instant):** `CREATE SCHEMA IF NOT EXISTS <x>; NOTIFY pgrst,'reload schema';` → cache builds → REST + boot-querying products recover in seconds. **C2 image-rollback CANNOT save this** — new + old images fail identically on the external PostgREST dep. Bit 2026-05-31 (dropped the orphan `automation_workflow` schema during a deploy). |
| **🔴 a NEW product's schema was never ADDED to `pgrst.db_schemas` = PGRST106 with `/api/health` staying 200** | The reciprocal of the row above: a brand-new product's schema simply never made it into the `authenticator` role's exposed list in the first place (nobody ran the `ALTER ROLE` step during scaffolding). Its own startup-hook PostgREST probe fails `PGRST106 "schema … does not exist" ` while the plain `/api/health` liveness check — which never touches PostgREST — stays 200, so every gate that shells `curl /api/health` reports green. A product with no boot-time REST probe 5xx's silently on its first real request instead. **Mechanism:** `noctus.dev.ensure_schema_exposure` (`action='check'`, read-only — reports every catalog-live product whose declared schema is unexposed; `action='apply' confirm=True` runs the SAME `ALTER ROLE` + `NOTIFY` sequence as the row above, but APPEND-ONLY — union with the current list, never a removal). **Gate:** the `schema_exposure` leg in `noctus.dev.predeploy_check` — UNLIKE every other leg in that tool, a `not_configured`/`unavailable` result here is a FAILURE, not a skip, because "couldn't verify" must never read as "it's fine" for the one check that exists to catch this class before a product's first deploy. Bit 2026-09-16 (agents/academia-de-reciclagem cutover). **Removal (the reverse leg, 2026-11-06):** `action='prune'` takes an ASLEEP product's schema out of the exposed list (access-tier finding AT-847e83bb, erp). DRY-RUN by default (plan = current list, schemas to drop + owning products, exact SQL); asleep is derived (products on disk in neither `deploy/fleet/active-scope.txt` nor the live catalog roster); only schemas declared via `create_product_app(schema=…)` solely by asleep products are dropped, infra/`core`/`seed` schemas are protected, unattributable ones are REFUSED and listed; `confirm=True` ALTERs, NOTIFYs, re-reads to verify. It never runs `DROP SCHEMA` — that stays the row-above runbook. |
| **🔴 a secret `${VAR}` compose-INTERPOLATES from `deploy/fleet/.env.fleet`, not the root `.env` — an empty default resolves silently** | `docker-compose.prod.yml` mapping `ANTHROPIC_API_KEY: ${JULIA_ANTHROPIC_API_KEY:-}` for `agents` looks like ordinary runtime config, but `${VAR}` is compose-PARSE-time interpolation from a file literally named `.env` in the compose project directory (`deploy/fleet/` — the `.env.fleet` symlink, § "🔴 `deploy/fleet/.env`" above), a DIFFERENT mechanism from `env_file: ../../.env` (which feeds the already-started container from the ROOT `.env`) — and `environment:` wins over `env_file:` regardless. `JULIA_ANTHROPIC_API_KEY` was documented only as a root-`.env` key, so it silently interpolated to `''`; every Julia turn failed at the CLI-spawn step while the container stayed healthy. **Mechanism:** `deploy/fleet/env.fleet.keys` — a tracked, names-only manifest of every `${VAR}` either prod compose file interpolates. **Gate:** `check_prod_compose_env_manifest_sync` (pre-commit, staged-file-triggered) cross-checks the manifest against both compose files AND flags any secret-shaped name (`*_KEY`/`*_TOKEN`/`*_SECRET`/`*_PASSWORD`) with no enforced non-empty default (escape hatch: an `env-fleet-empty-ok` comment for a REVIEWED, intentional degrade — e.g. `dev-team`'s `ANTHROPIC_API_KEY`, which runs healthy-but-switch-not-flipped when unset). The one thing no repo-only check can see — whether the VPS's actual `.env.fleet` carries a VALUE — is the optional `env_fleet_manifest` leg in `noctus.dev.predeploy_check`, fed a snapshot via `env_fleet_path` / `NOCTUS_ENV_FLEET_FILE`. Bit 2026-09-16 (same cutover as the row above). |

## 7 · Artifacts — the durable home (graduated 2026-05-25)

The prod deploy composes **live at the repo-root `deploy/` tree** — the durable home, NOT under a `projects/` slug (a project path vanishes on archive and breaks every tool/CI that points at it — the `[[durable-config-not-anchored-to-projects]]` class; it bit live prod once, see `projects/prod-deploy-compose-durable-relocate`). Layout:
- `deploy/fleet/docker-compose.prod.yml` — the 8-product prod fleet (image-pull, slim runtime; `env_file: ../../.env`). **This is `DEFAULT_COMPOSE`** for `noctus.dev.deploy_image` + `noctus.vps.*`.
- `deploy/fleet/compose.infra.prod.yml` — redis (+ waha profile).
- `deploy/services/compose.services.yml` — n8n/waha/postgres (volume-preserving PaaS decommission, §5).
- `deploy/tunnel/` — the cloudflared named-tunnel `compose.tunnel.yml` + `config.yml.template` + `ingress.yml` (the live rendered `config.yml` is deploy-local/gitignored on the VPS).
- Build/push orchestration is `scripts/infra/build-and-push.sh` (NOT under `deploy/` — it's a `[carve:docker]` script).

> The standalone `legacy/` (one-permutas) deploy stays in the archived migration tree for now — its build context couples to an archived `reference/one-permutas` source, so relocating it cleanly is a separate effort (tracked in `projects/prod-deploy-compose-durable-relocate`). It's not referenced by any tool.

> **MCP tools that operate the deploy:** `mcp/hostinger` (VPS power/metrics), `mcp/cloudflare` (zones/DNS/tunnel — used to create the named tunnel here), `mcp/waha` (session ops), `mcp/n8n` (workflow ops). See `KB § MCP-SERVERS/`.
