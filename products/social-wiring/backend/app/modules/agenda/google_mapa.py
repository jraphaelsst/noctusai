"""Pure mapping between an agenda_compromissos row and a Google Calendar v3 event resource."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Optional

from app.modules.agenda import recorrencia as rec

_RSVP_PARA_GOOGLE = {"pendente": "needsAction", "aceito": "accepted", "recusado": "declined", "talvez": "tentative"}
_RSVP_DE_GOOGLE = {v: k for k, v in _RSVP_PARA_GOOGLE.items()}
_VIS = {"padrao": "default", "publico": "public", "privado": "private"}
_VIS_INV = {"default": "padrao", "public": "publico", "private": "privado", "confidential": "privado"}
_STATUS = {"confirmado": "confirmed", "provisorio": "tentative", "cancelado": "cancelled"}
_STATUS_INV = {v: k for k, v in _STATUS.items()}


def _tempo(d: datetime, dia_inteiro: bool, fuso: str) -> dict:
    if dia_inteiro:
        return {"date": d.astimezone(rec.fuso(fuso)).date().isoformat()}
    return {"dateTime": d.astimezone(rec.fuso(fuso)).isoformat(), "timeZone": fuso}


def _exdate(c: dict) -> Optional[str]:
    ex = [rec.parse_dt(x) for x in (c.get("excecoes") or [])]
    if not ex:
        return None
    if c.get("dia_inteiro"):
        tz = rec.fuso(c.get("fuso") or "UTC")
        return "EXDATE;VALUE=DATE:" + ",".join(sorted(x.astimezone(tz).strftime("%Y%m%d") for x in ex))
    return "EXDATE:" + ",".join(sorted(x.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ") for x in ex))


def para_google(c: dict, convidados: list[dict]) -> dict:
    fuso = c.get("fuso") or "America/Sao_Paulo"
    corpo: dict[str, Any] = {
        "summary": c.get("titulo") or "",
        "description": c.get("descricao") or "",
        "location": c.get("local") or "",
        "start": _tempo(rec.parse_dt(c["inicio"]), bool(c.get("dia_inteiro")), fuso),
        "end": _tempo(rec.parse_dt(c["fim"]), bool(c.get("dia_inteiro")), fuso),
        "visibility": _VIS.get(c.get("visibilidade") or "padrao", "default"),
        "transparency": "transparent" if c.get("disponibilidade") == "livre" else "opaque",
        "status": _STATUS.get(c.get("status") or "confirmado", "confirmed"),
        "attendees": [
            {k: v for k, v in {
                "email": g["email"], "displayName": g.get("nome"), "optional": bool(g.get("opcional")),
                "responseStatus": _RSVP_PARA_GOOGLE.get(g.get("resposta") or "pendente", "needsAction"),
            }.items() if v is not None}
            for g in convidados if not g.get("organizador")
        ],
        "reminders": {
            "useDefault": False,
            "overrides": [
                {"method": "email" if r["metodo"] == "email" else "popup", "minutes": int(r["minutos"])}
                for r in (c.get("lembretes") or []) if r.get("metodo") in ("popup", "email")
            ][:5],
        },
        "extendedProperties": {"private": {
            "noctus_id": str(c["id"]), "noctus_org": str(c["org_id"]),
            **({"noctus_cor": c["cor"]} if c.get("cor") else {}),
            "noctus_concluido": "1" if c.get("concluido_em") else "0",
        }},
    }
    if c.get("rrule"):
        corpo["recurrence"] = [c["rrule"], *([e] if (e := _exdate(c)) else [])]
    if c.get("conferencia_meet") and not c.get("conferencia_url"):
        corpo["conferenceData"] = {"createRequest": {"requestId": f"noctus-{c['id']}", "conferenceSolutionKey": {"type": "hangoutsMeet"}}}
    return corpo


def id_instancia(google_event_id: str, original: datetime, dia_inteiro: bool, fuso: str) -> str:
    """Google's instance id of a recurring event: ``<id>_<YYYYMMDDTHHMMSSZ>`` (``_<YYYYMMDD>`` all-day)."""
    if dia_inteiro:
        return f"{google_event_id}_{original.astimezone(rec.fuso(fuso)).strftime('%Y%m%d')}"
    return f"{google_event_id}_{original.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"


def _de_tempo(t: dict, fuso_padrao: str) -> tuple[datetime, bool, str]:
    if "date" in t and t["date"]:
        fz = t.get("timeZone") or fuso_padrao
        d = date.fromisoformat(t["date"])
        return datetime.combine(d, datetime.min.time(), tzinfo=rec.fuso(fz)), True, fz
    return rec.parse_dt(t["dateTime"]), False, t.get("timeZone") or fuso_padrao


def _exdates(linhas: list[str], fuso: str) -> list[str]:
    out = []
    for ln in linhas:
        if not ln.upper().startswith("EXDATE"):
            continue
        cab, _, valores = ln.partition(":")
        for v in valores.split(","):
            v = v.strip()
            if not v:
                continue
            if len(v) == 8:
                d = datetime.strptime(v, "%Y%m%d").replace(tzinfo=rec.fuso(fuso))
            elif v.endswith("Z"):
                d = datetime.strptime(v, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            else:
                tzid = next((p.split("=", 1)[1] for p in cab.split(";") if p.upper().startswith("TZID=")), fuso)
                d = datetime.strptime(v, "%Y%m%dT%H%M%S").replace(tzinfo=rec.fuso(tzid))
            out.append(rec.iso(d))
    return out


def de_google(ev: dict, fuso_padrao: str) -> dict:
    """Google event → agenda_compromissos field subset (+ ``convidados``)."""
    ini, dia, fz = _de_tempo(ev["start"], fuso_padrao)
    fim, _, _ = _de_tempo(ev["end"], fz)
    rec_linhas = ev.get("recurrence") or []
    rrule = next((ln for ln in rec_linhas if ln.upper().startswith("RRULE:")), None)
    ext = (ev.get("extendedProperties") or {}).get("private") or {}
    conf = next((e.get("uri") for e in ((ev.get("conferenceData") or {}).get("entryPoints") or []) if e.get("entryPointType") == "video"), None)
    out = {
        "titulo": ev.get("summary") or "(sem título)",
        "descricao": ev.get("description") or None,
        "local": ev.get("location") or None,
        "inicio": rec.iso(ini),
        "fim": rec.iso(max(fim, ini)),
        "dia_inteiro": dia,
        "fuso": fz,
        "rrule": rrule,
        "excecoes": _exdates(rec_linhas, fz),
        "visibilidade": _VIS_INV.get(ev.get("visibility") or "default", "padrao"),
        "disponibilidade": "livre" if ev.get("transparency") == "transparent" else "ocupado",
        "status": _STATUS_INV.get(ev.get("status") or "confirmed", "confirmado"),
        "conferencia_url": conf or ev.get("hangoutLink"),
        "lembretes": [
            {"metodo": o["method"] if o.get("method") in ("email", "popup") else "popup", "minutos": int(o.get("minutes", 10))}
            for o in ((ev.get("reminders") or {}).get("overrides") or [])
        ],
        "convidados": [
            {"email": a["email"], "nome": a.get("displayName"), "opcional": bool(a.get("optional")),
             "organizador": bool(a.get("organizer")),
             "resposta": _RSVP_DE_GOOGLE.get(a.get("responseStatus") or "needsAction", "pendente")}
            for a in (ev.get("attendees") or []) if a.get("email") and not a.get("resource")
        ],
    }
    if ext.get("noctus_cor"):
        out["cor"] = ext["noctus_cor"]
    return out


def original_da_instancia(ev: dict, fuso_padrao: str) -> Optional[datetime]:
    o = ev.get("originalStartTime")
    if not o:
        return None
    d, _, _ = _de_tempo(o, fuso_padrao)
    return d.astimezone(timezone.utc)


def atualizado_em(ev: dict) -> Optional[datetime]:
    return rec.parse_dt(ev["updated"]) if ev.get("updated") else None


__all__ = ["atualizado_em", "de_google", "id_instancia", "original_da_instancia", "para_google"]
