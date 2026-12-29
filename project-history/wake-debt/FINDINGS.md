# wake-debt -- living findings ledger

> GENERATED next to `findings.ndjson` by `noctus.dev.findings_ledger` (`cli.py --findings-ledger-reconcile wake-debt`). Never edit by hand. Read your scope's open rows before you touch it. KB § PATTERNS/common/living-findings-ledgers.md.

**63 open / in-progress**, 0 fixed, 0 accepted (63 total).

| scope | open | critical | high | medium | in-progress | fixed |
|---|---:|---:|---:|---:|---:|---:|
| adconnect | 51 | 0 | 17 | 34 | 0 | 0 |
| commerce | 4 | 0 | 0 | 4 | 0 | 0 |
| dev-team | 8 | 0 | 1 | 7 | 0 | 0 |

## Open / in-progress (bulk rows are summarised below; every row is in the NDJSON)

| id | scope | target | class | keeper | sev | status | found |
|---|---|---|---|---|---|---|---|
| WD-03af579a | adconnect | `products/adconnect/backend/app/dependencies.py` | security | check_no_metadata_authz | high | open | wake_debt 2026-12-29 |
| WD-e312cbc1 | adconnect | `products/adconnect/backend/app/routers/admin.py` | security | check_no_metadata_authz | high | open | wake_debt 2026-12-29 |
| WD-2d604442 | adconnect | `products/adconnect/backend/app/routers/cart.py` | security | check_no_metadata_authz | high | open | wake_debt 2026-12-29 |
| WD-5d20d0a7 | adconnect | `products/adconnect/backend/app/routers/distributors.py` | security | check_admin_gate_hand_rolled | high | open | wake_debt 2026-12-29 |
| WD-84f1694c | adconnect | `products/adconnect/backend/app/routers/distributors.py` | security | check_no_metadata_authz | high | open | wake_debt 2026-12-29 |
| WD-4cbea06e | adconnect | `products/adconnect/backend/app/routers/financial.py` | security | check_no_metadata_authz | high | open | wake_debt 2026-12-29 |
| WD-f60eaa0e | adconnect | `products/adconnect/backend/app/routers/financial.py` | security | check_admin_gate_hand_rolled | high | open | wake_debt 2026-12-29 |
| WD-64589985 | adconnect | `products/adconnect/backend/app/routers/orders.py` | security | check_no_metadata_authz | high | open | wake_debt 2026-12-29 |
| WD-18c0c20e | adconnect | `products/adconnect/backend/app/routers/products.py` | security | check_admin_gate_hand_rolled | high | open | wake_debt 2026-12-29 |
| WD-aa4f7599 | adconnect | `products/adconnect/backend/app/routers/products.py` | security | check_no_metadata_authz | high | open | wake_debt 2026-12-29 |
| WD-aea367c8 | adconnect | `products/adconnect/backend/app/routers/rewards.py` | security | check_admin_gate_hand_rolled | high | open | wake_debt 2026-12-29 |
| WD-bdaad6ef | adconnect | `products/adconnect/backend/app/routers/rewards.py` | security | check_no_metadata_authz | high | open | wake_debt 2026-12-29 |
| WD-072c6e9b | adconnect | `products/adconnect/backend/app/routers/sellout.py` | security | check_no_metadata_authz | high | open | wake_debt 2026-12-29 |
| WD-3562c223 | adconnect | `products/adconnect/backend/app/routers/sellout.py` | security | check_admin_gate_hand_rolled | high | open | wake_debt 2026-12-29 |
| WD-36b93c77 | adconnect | `products/adconnect/backend/app/services/orders_service.py` | security | check_admin_gate_hand_rolled | high | open | wake_debt 2026-12-29 |
| WD-9ecdf99c | adconnect | `products/adconnect/backend/migrations/001_adconnect.sql` | security | check_schema_wide_anon_grant | high | open | wake_debt 2026-12-29 |
| WD-e717a2b7 | adconnect | `products/adconnect/frontend/src/pages/Equipe.tsx` | security | check_hand_copied_org_admin | high | open | wake_debt 2026-12-29 |
| WD-b4c06c27 | dev-team | `products/dev-team/backend/migrations/0001_init_telemetry_events.sql` | security | check_schema_wide_anon_grant | high | open | wake_debt 2026-12-29 |
| WD-a7770cd1 | adconnect | `products/adconnect/MASTER-PROMPT.md` | quality | check_doc_staleness | medium | open | wake_debt 2026-12-29 |
| WD-158658ba | adconnect | `products/adconnect/backend/app/routers/admin.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-a560b9a0 | adconnect | `products/adconnect/backend/app/routers/admin.py` | quality | check_model_dump_json_mode | medium | open | wake_debt 2026-12-29 |
| WD-6ca95b04 | adconnect | `products/adconnect/backend/app/routers/cart.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-10ac7409 | adconnect | `products/adconnect/backend/app/routers/financial.py` | quality | check_no_direct_vendor_sdk_import | medium | open | wake_debt 2026-12-29 |
| WD-6b45a9e7 | adconnect | `products/adconnect/backend/app/routers/financial.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-37ca9273 | adconnect | `products/adconnect/backend/app/routers/orders.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-fe73f196 | adconnect | `products/adconnect/backend/app/routers/rewards.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-fef3dd00 | adconnect | `products/adconnect/backend/app/routers/rewards.py` | quality | check_postgrest_unbounded_query | medium | open | wake_debt 2026-12-29 |
| WD-c994ac79 | adconnect | `products/adconnect/backend/app/routers/sellout.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-8623aaac | adconnect | `products/adconnect/backend/app/services/admin_service.py` | quality | check_postgrest_unbounded_query | medium | open | wake_debt 2026-12-29 |
| WD-96c9ae34 | adconnect | `products/adconnect/backend/app/services/admin_service.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-8f602d61 | adconnect | `products/adconnect/backend/app/services/cart_service.py` | quality | check_postgrest_unbounded_query | medium | open | wake_debt 2026-12-29 |
| WD-462d7e0b | adconnect | `products/adconnect/backend/app/services/distributors_service.py` | quality | check_postgrest_unbounded_query | medium | open | wake_debt 2026-12-29 |
| WD-54b5219e | adconnect | `products/adconnect/backend/app/services/financial_service.py` | quality | check_no_direct_vendor_sdk_import | medium | open | wake_debt 2026-12-29 |
| WD-6576154c | adconnect | `products/adconnect/backend/app/services/financial_service.py` | quality | check_postgrest_unbounded_query | medium | open | wake_debt 2026-12-29 |
| WD-cf8aec78 | adconnect | `products/adconnect/backend/app/services/nfe_service.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-914cfc14 | adconnect | `products/adconnect/backend/app/services/nfe_xml_parser.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-141998f2 | adconnect | `products/adconnect/backend/app/services/orders_service.py` | quality | check_postgrest_unbounded_query | medium | open | wake_debt 2026-12-29 |
| WD-351de20f | adconnect | `products/adconnect/backend/app/services/products_service.py` | quality | check_postgrest_unbounded_query | medium | open | wake_debt 2026-12-29 |
| WD-4fe0fef1 | adconnect | `products/adconnect/backend/app/services/rewards_service.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-8efe7ac8 | adconnect | `products/adconnect/backend/tests/conftest.py` | quality | check_migration_number_refs_in_tests | medium | open | wake_debt 2026-12-29 |
| WD-01889282 | adconnect | `products/adconnect/backend/tests/realdb/test_catalog_realdb.py` | quality | check_migration_number_refs_in_tests | medium | open | wake_debt 2026-12-29 |
| WD-b08c781f | adconnect | `products/adconnect/backend/tests/realdb/test_catalog_realdb.py` | quality | check_postgrest_unbounded_query | medium | open | wake_debt 2026-12-29 |
| WD-4b63dacb | adconnect | `products/adconnect/backend/tests/realdb/test_financial_realdb.py` | quality | check_postgrest_unbounded_query | medium | open | wake_debt 2026-12-29 |
| WD-9cdb8bf4 | adconnect | `products/adconnect/backend/tests/realdb/test_identity_realdb.py` | quality | check_migration_number_refs_in_tests | medium | open | wake_debt 2026-12-29 |
| WD-876448f5 | adconnect | `products/adconnect/backend/tests/realdb/test_orders_realdb.py` | quality | check_postgrest_unbounded_query | medium | open | wake_debt 2026-12-29 |
| WD-37083dd6 | adconnect | `products/adconnect/backend/tests/services/test_orders_service.py` | quality | check_migration_number_refs_in_tests | medium | open | wake_debt 2026-12-29 |
| WD-fe551a6c | adconnect | `products/adconnect/frontend/src/App.tsx` | quality | check_canonical_organ_consumption | medium | open | wake_debt 2026-12-29 |
| WD-6c75d50f | adconnect | `products/adconnect/frontend/src/pages/Cart.tsx` | quality | check_canonical_organ_consumption | medium | open | wake_debt 2026-12-29 |
| WD-5dc39a66 | adconnect | `products/adconnect/frontend/src/pages/Checkout.tsx` | quality | check_silent_refusal | medium | open | wake_debt 2026-12-29 |
| WD-02f26276 | adconnect | `products/adconnect/frontend/src/pages/OrderDetail.tsx` | quality | check_canonical_organ_consumption | medium | open | wake_debt 2026-12-29 |
| WD-075de238 | adconnect | `products/adconnect/frontend/src/pages/RewardsLedger.tsx` | quality | check_silent_refusal | medium | open | wake_debt 2026-12-29 |
| WD-5e5f9ec1 | adconnect | `products/adconnect/frontend/src/pages/SelloutReportSubmit.tsx` | quality | check_silent_refusal | medium | open | wake_debt 2026-12-29 |
| WD-ff06fbb6 | commerce | `products/commerce/backend/app/dependencies.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-02d7e73a | commerce | `products/commerce/backend/app/scheduler.py` | quality | check_polling_request_budget | medium | open | wake_debt 2026-12-29 |
| WD-5d6018f9 | commerce | `products/commerce/backend/app/scheduler.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-c5439955 | commerce | `products/commerce/backend/tests/routers/test_webhook_router.py` | quality | check_no_self_monkeypatch | medium | open | wake_debt 2026-12-29 |
| WD-4db9b7c2 | dev-team | `products/dev-team/MASTER-PROMPT.md` | quality | check_doc_staleness | medium | open | wake_debt 2026-12-29 |
| WD-0bc89d0a | dev-team | `products/dev-team/README.md` | quality | check_doc_staleness | medium | open | wake_debt 2026-12-29 |
| WD-3cbbabe0 | dev-team | `products/dev-team/backend/app/services/agno_health.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-6acf10eb | dev-team | `products/dev-team/backend/app/services/dev_team_proxy.py` | quality | check_silent_errors | medium | open | wake_debt 2026-12-29 |
| WD-be3aa706 | dev-team | `products/dev-team/backend/app/services/dev_team_proxy.py` | quality | check_product_declared_imports | medium | open | wake_debt 2026-12-29 |
| WD-1e1edaa7 | dev-team | `products/dev-team/backend/tests/test_api_smoke.py` | quality | check_no_self_monkeypatch | medium | open | wake_debt 2026-12-29 |
| WD-1e8607df | dev-team | `products/dev-team/backend/tests/test_api_smoke.py` | quality | check_migration_number_refs_in_tests | medium | open | wake_debt 2026-12-29 |
