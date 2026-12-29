"""``noctus.dev.*`` tool umbrella — developer-experience MCP tools.

All modules in this package expose a top-level ``register(server)``
function. ``register_all`` calls them in alphabetical order with lazy
imports so the server's import-time stays light (``ai_brain`` pulls in
OpenAI, ``testing`` shells out to pytest, etc. — only when the registrar
runs do those costs land).
"""

from __future__ import annotations


def register_all(server) -> None:
    """Register every dev-umbrella tool on the given FastMCP server."""
    from . import absorption_tracking
    from . import agent_context
    from . import ai_brain
    from . import branch_pointer
    from . import auto_author_scaffolds
    from . import auto_improvement
    from . import analyzers
    from . import async_handlers_to_def
    from . import archive
    from . import audit_product
    from . import batch_speed_gains
    from . import brief_ledger
    from . import brief_similarity_radar
    from . import build
    from . import canonical_test_audit
    from . import catalog
    from . import component_bundle
    from . import check_framework_deps
    from . import component_list
    from . import cache_deploy_mirror
    from . import cache_telemetry
    from . import cleanup_worktrees
    from . import code_baseline
    from . import code_embeddings
    from . import code_recurrence_promote
    from . import codification_radar
    from . import codify
    from . import compliance
    from . import dispatch_budget
    from . import dispatch_token_log
    from . import slice_score_gate
    from . import dispatch_warmup
    from . import doc_staleness
    from . import doc_to_code_drift
    from . import engineer_output_linter
    from . import finance_params_staleness
    from . import context
    from . import cost_evaluation
    from . import diff
    from . import ci_matrix_sync
    from . import d4sign_contract_verify
    from . import drive_pull
    from . import google_account_auth
    from . import drive_census
    from . import dependabot_sync
    from . import deploy_image
    from . import deploy_pull
    from . import deploy_verify
    from . import disk_usage
    from . import dispatch_preflight
    from . import engineer_brief_compose
    from . import find_reusable_component
    from . import findings
    from . import gate_sweep
    from . import merge_queue
    from . import organ_knowledge
    from . import orphan_branch_sweeper
    from . import product_centroid_drift
    from . import remote_branch_hygiene
    from . import salvage_before_delete
    from . import scan_repetition_semantic
    from . import session_end_sweep
    from . import unified_query
    from . import history
    from . import improvements
    from . import kb_baseline
    from . import kb_embeddings
    from . import kb_recurrence_radar
    from . import keeper_pattern
    from . import knowledge_bundle_export
    from . import build_scope
    from . import product_scope
    from . import access_tiers
    from . import findings_ledger
    from . import spa_smoke
    from . import latency_report
    from . import perf_probe
    from . import prod_watchdog
    from . import mq_watchdog
    from . import ensure_product_url_roster
    from . import ghcr_access
    from . import image_pin
    from . import ensure_schema_exposure
    from . import projection_rebuild
    from . import check_storage_no_public_buckets
    from . import projection_reconcile
    from . import lgpd
    from . import master_prompts
    from . import merge_debt
    from . import council_ledger
    from . import decision_log
    from . import method_trial
    from . import migrate_product
    from . import migration_replay
    from . import mole
    from . import outline
    from . import outline_python
    from . import outline_typescript
    from . import phase_learnings
    from . import predeploy_check
    from . import prod_consent
    from . import certidoes_emissao_aprendizado
    from . import schema_drift
    from . import finance_import_igig
    from . import cloudflare_dns
    from . import tunnel_config
    from . import redis_acl
    from . import waha_instance
    from . import products
    from . import promotion
    from . import propagate
    from . import proposals
    from . import recurrence
    from . import refresh_all_caches
    from . import refs
    from . import release
    from . import review
    from . import salvage_worktree
    from . import scaffold
    from . import ship_consent
    from . import ledger_store
    from . import scaffold_keeper
    from . import gate_alignment
    from . import wake_debt
    from . import notify
    from . import hw_admission
    from . import release_steward
    from . import usage_eval
    from . import scaffold_mcp_tool
    from . import scaffold_memory
    from . import scaffold_migration
    from . import record_applied_migrations
    from . import render_organ_migration
    from . import scaffold_seed_adapter
    from . import scan_remediation_markers
    from . import scan_live_state_claims
    from . import scan_unified
    from . import scan_wiring
    from . import session_review
    from . import smoke_fleet
    from . import sso_smoke
    from . import stamp_seed_version
    from . import status
    from . import corpus_embeddings
    from . import memory_embeddings
    from . import noc_graph_cache
    from . import version_guard
    from . import supabase_advisors
    from . import divergencia_calibrar
    from . import contract_score
    from . import contract_e2e_pack
    from . import sync_seed_template
    from . import surface_to_tech_lead
    from . import list_pending_surfaces
    from . import respond_and_resume
    from . import dispatch_resume
    from . import agent_package_build
    from . import agent_pull
    from . import agent_export
    from . import agent_package_publish
    from . import agent_context_sync
    from . import agent_learnings_push
    from . import agent_learnings_promote
    from . import safety_pack_sync
    from . import harness_status
    from . import merge_loss
    from . import task_branch
    from . import testing
    from . import three_way_sync
    from . import tmp_cleanup
    from . import toolkit_freshness
    from . import ts_ast_edit
    from . import vector_calibration
    from . import vector_costs
    from . import vectorize
    from . import verify_db_guards
    from . import vps
    from . import vps_exec
    from . import vps_exec_sql
    from . import source_register
    from . import supabase_breaker
    from . import supabase_request_budget
    from . import photo_label_dataset
    from . import bg_process
    from . import platform_service_key
    from . import agent_watch
    from . import skill_vet_scan
    from . import ac_matrix
    from . import absorb_check
    from . import deploy_dora
    from . import owner_digest
    from . import release_risk, auto_cut, release_escalations
    from . import process_cost
    from . import fold_eval

    absorption_tracking.register(server)
    agent_context.register(server)
    ai_brain.register(server)
    analyzers.register(server)
    async_handlers_to_def.register(server)
    branch_pointer.register(server)
    archive.register(server)
    audit_product.register(server)
    auto_author_scaffolds.register(server)
    auto_improvement.register(server)
    batch_speed_gains.register(server)
    brief_ledger.register(server)
    brief_similarity_radar.register(server)
    build.register(server)
    cache_deploy_mirror.register(server)
    cache_telemetry.register(server)
    canonical_test_audit.register(server)
    catalog.register(server)
    component_bundle.register(server)
    check_framework_deps.register(server)
    component_list.register(server)
    cleanup_worktrees.register(server)
    code_baseline.register(server)
    code_embeddings.register(server)
    code_recurrence_promote.register(server)
    codification_radar.register(server)
    codify.register(server)
    compliance.register(server)
    context.register(server)
    cost_evaluation.register(server)
    diff.register(server)
    ci_matrix_sync.register(server)
    d4sign_contract_verify.register(server)
    drive_pull.register(server)
    google_account_auth.register(server)
    drive_census.register(server)
    dependabot_sync.register(server)
    deploy_image.register(server)
    deploy_pull.register(server)
    deploy_verify.register(server)
    disk_usage.register(server)
    dispatch_budget.register(server)
    dispatch_preflight.register(server)
    dispatch_token_log.register(server)
    slice_score_gate.register(server)
    dispatch_warmup.register(server)
    doc_staleness.register(server)
    doc_to_code_drift.register(server)
    engineer_brief_compose.register(server)
    engineer_output_linter.register(server)
    finance_params_staleness.register(server)
    find_reusable_component.register(server)
    findings.register(server)
    gate_sweep.register(server)
    merge_queue.register(server)
    organ_knowledge.register(server)
    orphan_branch_sweeper.register(server)
    product_centroid_drift.register(server)
    remote_branch_hygiene.register(server)
    salvage_before_delete.register(server)
    scan_repetition_semantic.register(server)
    session_end_sweep.register(server)
    unified_query.register(server)
    history.register(server)
    improvements.register(server)
    kb_baseline.register(server)
    kb_embeddings.register(server)
    kb_recurrence_radar.register(server)
    keeper_pattern.register(server)
    knowledge_bundle_export.register(server)
    build_scope.register(server)
    product_scope.register(server)
    access_tiers.register(server)
    findings_ledger.register(server)
    spa_smoke.register(server)
    latency_report.register(server)
    perf_probe.register(server)
    prod_watchdog.register(server)
    mq_watchdog.register(server)
    ensure_product_url_roster.register(server)
    ghcr_access.register(server)
    image_pin.register(server)
    ensure_schema_exposure.register(server)
    projection_rebuild.register(server)
    check_storage_no_public_buckets.register(server)
    projection_reconcile.register(server)
    lgpd.register(server)
    master_prompts.register(server)
    merge_debt.register(server)
    council_ledger.register(server)
    decision_log.register(server)
    method_trial.register(server)
    migrate_product.register(server)
    migration_replay.register(server)
    mole.register(server)
    outline.register(server)
    outline_python.register(server)
    outline_typescript.register(server)
    phase_learnings.register(server)
    predeploy_check.register(server)
    prod_consent.register(server)
    certidoes_emissao_aprendizado.register(server)
    schema_drift.register(server)
    finance_import_igig.register(server)
    cloudflare_dns.register(server)
    tunnel_config.register(server)
    redis_acl.register(server)
    waha_instance.register(server)
    products.register(server)
    promotion.register(server)
    propagate.register(server)
    proposals.register(server)
    recurrence.register(server)
    refresh_all_caches.register(server)
    refs.register(server)
    release.register(server)
    review.register(server)
    salvage_worktree.register(server)
    scaffold.register(server)
    ship_consent.register(server)
    ledger_store.register(server)
    scaffold_keeper.register(server)
    gate_alignment.register(server)
    wake_debt.register(server)
    notify.register(server)
    hw_admission.register(server)
    release_steward.register(server)
    usage_eval.register(server)
    scaffold_mcp_tool.register(server)
    scaffold_memory.register(server)
    scaffold_migration.register(server)
    record_applied_migrations.register(server)
    render_organ_migration.register(server)
    scaffold_seed_adapter.register(server)
    scan_remediation_markers.register(server)
    scan_live_state_claims.register(server)
    scan_unified.register(server)
    scan_wiring.register(server)
    session_review.register(server)
    smoke_fleet.register(server)
    sso_smoke.register(server)
    stamp_seed_version.register(server)
    status.register(server)
    corpus_embeddings.register(server)
    memory_embeddings.register(server)
    noc_graph_cache.register(server)
    version_guard.register(server)
    supabase_advisors.register(server)
    divergencia_calibrar.register(server)
    contract_score.register(server)
    contract_e2e_pack.register(server)
    sync_seed_template.register(server)
    surface_to_tech_lead.register(server)
    list_pending_surfaces.register(server)
    respond_and_resume.register(server)
    dispatch_resume.register(server)
    agent_package_build.register(server)
    agent_pull.register(server)
    agent_export.register(server)
    agent_package_publish.register(server)
    agent_context_sync.register(server)
    agent_learnings_push.register(server)
    agent_learnings_promote.register(server)
    safety_pack_sync.register(server)
    harness_status.register(server)
    merge_loss.register(server)
    task_branch.register(server)
    testing.register(server)
    three_way_sync.register(server)
    tmp_cleanup.register(server)
    toolkit_freshness.register(server)
    ts_ast_edit.register(server)
    vector_calibration.register(server)
    vector_costs.register(server)
    vectorize.register(server)
    verify_db_guards.register(server)
    vps.register(server)
    vps_exec.register(server)
    vps_exec_sql.register(server)
    source_register.register(server)
    supabase_breaker.register(server)
    supabase_request_budget.register(server)
    photo_label_dataset.register(server)
    bg_process.register(server)
    platform_service_key.register(server)
    agent_watch.register(server)
    skill_vet_scan.register(server)
    ac_matrix.register(server)
    absorb_check.register(server)
    deploy_dora.register(server)
    owner_digest.register(server)
    release_risk.register(server)
    auto_cut.register(server)
    release_escalations.register(server)
    process_cost.register(server)
    fold_eval.register(server)


__all__ = ["register_all"]
