"""``noctus.sw.*`` — social-wiring product tools (HTTP clients of the product API).

``noctus.sw.ad_lead_intake`` — status / backfill of the ad-lead intake (Meta form lead -> property + corretor).
``noctus.sw.vista_clientes_sync`` — status / bounded sync of Vista clientes into our lead people (fill-empty-only; owner-triggered).
``noctus.sw.vista_saida_comparar`` — read-only comparison of our leads with what Vista holds (owner token; never writes in Vista).
``noctus.sw.imoveis_sync`` — status / run of the Vista imóveis refresh (the scheduled 2-hourly job's manual twin).
``noctus.sw.imovel_videos_vista_import`` — dry_run / run / status of the import of Vista's videos into the imóvel YouTube field (platform admin).
``noctus.sw.imovel_video_youtube_reenviar`` — dry_run / send of a field video that never reached Vista (platform admin; idempotent).
``noctus.sw.documentos_para_caixa`` — dry_run / staged move (piloto -> teste -> all) of documents stored outside their owner box (platform admin; idempotent).
``noctus.sw.meta_ads_report`` — read-only per-property Meta Ads report (source=live: seed MetaAdapter on the System-User token; source=app: the social-wiring endpoint); one engine, ``ads_kpis``.
``noctus.sw.meta_ads_account_report`` — read-only account-level Meta Ads weekly brief (source=app: stored data, optional ``save_run``; source=live: account-wide Graph reads, stops on the first error); engine ``ads_kpis.build_account_report``.
``noctus.sw.estruturas_import`` — plan / apply / status of the Estruturas library load (platform admin; counts + reason codes only, never row text).
Config (env, loaded from the repo-root ``.env`` by the server/CLI bootstrap; ONE reader, ``_config.sw_config``):
``NOCTUS_SW_URL`` (the product base URL, e.g. https://social-wiring.noctusai.com) and the credential — the two platform-tier
tools prefer ``NOCTUS_SW_SERVICE_KEY`` (a platform service key, issued with ``noctus.dev.platform_service_key``); every tool
falls back to ``NOCTUS_SW_TOKEN`` (a person's session token; org-admin for the org tools). Never logged or returned.
"""

from __future__ import annotations


def register_all(server) -> None:
    from . import (
        ad_lead_intake,
        documentos_para_caixa,
        estruturas_import,
        imoveis_sync,
        imovel_video_youtube_reenviar,
        imovel_videos_vista_import,
        meta_ads_account_report,
        meta_ads_report,
        vista_clientes_sync,
        vista_saida_comparar,
    )

    ad_lead_intake.register(server)
    documentos_para_caixa.register(server)
    estruturas_import.register(server)
    imoveis_sync.register(server)
    imovel_video_youtube_reenviar.register(server)
    imovel_videos_vista_import.register(server)
    meta_ads_account_report.register(server)
    meta_ads_report.register(server)
    vista_clientes_sync.register(server)
    vista_saida_comparar.register(server)


__all__ = ["register_all"]
