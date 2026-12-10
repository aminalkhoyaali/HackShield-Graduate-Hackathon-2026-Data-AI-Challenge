"""Fonctions utilitaires partagées. Adaptées au format réel du projet HackShield
(claim.json : incident{}, policy{}, attachments[] ; evidence store : evidences[] avec source_type/attributes)."""
import re
from datetime import date, datetime
from typing import Any, Optional


def pick(d: Any, *keys: str, default=None):
    """Première clé présente et non vide dans d."""
    if not isinstance(d, dict):
        return default
    for k in keys:
        if d.get(k) not in (None, ""):
            return d[k]
    return default


def _sub(d: dict, key: str) -> dict:
    v = d.get(key) if isinstance(d, dict) else None
    return v if isinstance(v, dict) else {}


def parse_date(v: Any) -> Optional[date]:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def to_float(v: Any) -> Optional[float]:
    if v is None or v == "":
        return None
    try:
        return float(str(v).replace(" ", "").replace(",", "."))
    except ValueError:
        return None


def norm_zones(zones: Any) -> set:
    """Ramène des zones libres à {front, rear, left, right}.
    Ex : 'portiere avant gauche' -> {left} ; 'pare-chocs avant' -> {front} ; 'arriere' -> {rear}.
    Si un côté (gauche/droite) est cité, il l'emporte sur avant/arrière."""
    if not zones:
        return set()
    if isinstance(zones, str):
        zones = [zones]
    out = set()
    for z in zones:
        z = str(z).lower()
        sides = set()
        if any(w in z for w in ("left", "gauche")):
            sides.add("left")
        if any(w in z for w in ("right", "droite", "droit ")):
            sides.add("right")
        if sides:
            out |= sides
            continue
        if any(w in z for w in ("front", "avant")):
            out.add("front")
        if any(w in z for w in ("rear", "back", "arriere", "arrière")):
            out.add("rear")
    return out


def fields(e: dict) -> dict:
    """Données d'une preuve : 'fields' ou 'attributes' (format du projet) ou racine."""
    for k in ("fields", "attributes"):
        if isinstance(e.get(k), dict):
            return e[k]
    return e


def evidence_id(e: dict) -> str:
    return str(pick(e, "evidence_id", "id", default="EV-?"))


def kind(e: dict) -> str:
    """Type logique d'une preuve : image, estimate, form, contract, document..."""
    explicit = str(pick(e, "type", "kind", "evidence_type", default="")).lower()
    if explicit in ("photo",):
        return "image"
    if explicit in ("repair_estimate", "quote"):
        return "estimate"
    if explicit:
        return explicit
    st = str(e.get("source_type", "")).lower()
    f = fields(e)
    if str(f.get("document_kind", "")).lower() in ("repair_estimate", "estimate", "quote"):
        return "estimate"
    if st == "image":
        return "image"
    if st in ("pdf", "document", "text", "txt", "estimate"):
        ref = str(e.get("source_ref", "")).lower()
        if any(h in ref for h in ("estimate", "devis")) or "amount_eur" in f or "total_amount" in f:
            return "estimate"
        return "document"
    return st


def evidence_of(evidence: list, *types: str) -> list:
    wanted = {t.lower() for t in types}
    return [e for e in evidence or [] if kind(e) in wanted]


CLEAR_WORDS = ("intact", "undamaged", "aucun dommage", "sans dommage")


def image_zones(images: list):
    """(zones endommagées, zones photographiées sans dommage).
    Utilise attributes.zone/severity si présents, sinon analyse le texte title/description de l'image."""
    damaged, clear = set(), set()
    for e in images:
        f = fields(e)
        explicit = pick(f, "damage_zones", "zones", "detected_zones", "damage_zone", "zone")
        if explicit:
            zs = norm_zones(explicit)
            is_clear = str(pick(f, "severity", default="")).lower() in ("none", "no_damage", "aucun")
        else:
            text = " ".join(str(x) for x in (f.get("title"), f.get("description"), e.get("claim")) if x).lower()
            zs = norm_zones(text)
            is_clear = any(w in text for w in CLEAR_WORDS)
        (clear if is_clear else damaged).update(zs)
    return damaged, clear


def claim_dates(claim: dict):
    inc, pol = _sub(claim, "incident"), _sub(claim, "policy")
    incident = parse_date(pick(claim, "incident_date", "date_of_loss", "loss_date") or inc.get("date"))
    report = parse_date(pick(claim, "report_date", "declaration_date", "reported_at", "claim_date", "declared_at"))
    start = parse_date(pick(claim, "policy_start_date", "policy_start", "effective_date")
                       or pick(pol, "start_date", "effective_from", "effective_date", "policy_start_date", "valid_from"))
    end = parse_date(pick(claim, "policy_end_date", "policy_end", "expiry_date")
                     or pick(pol, "end_date", "effective_to", "expiry_date", "policy_end_date", "valid_to", "valid_until"))
    return incident, report, start, end


def declared_amount(claim: dict, evidence: Optional[list] = None) -> Optional[float]:
    v = to_float(pick(claim, "declared_amount", "claimed_amount", "amount_claimed"))
    if v is None:
        v = to_float(_sub(claim, "incident").get("estimated_amount_eur"))
    if v is None:
        v = to_float(claim.get("estimated_amount_eur"))
    if v is None:  # montant déclaré tel qu'extrait dans le store (attribut estimated_amount_eur)
        for e in evidence or []:
            v = to_float(fields(e).get("estimated_amount_eur"))
            if v is not None:
                break
    return v


def claim_plate(claim: dict):
    return pick(claim, "vehicle_plate", "plate", "license_plate") or pick(_sub(claim, "vehicle"), "plate", "license_plate")


def declared_zones(claim: dict) -> set:
    explicit = pick(claim, "declared_damage_zones", "damage_zones", "damaged_areas")
    if explicit:
        return norm_zones(explicit)
    return norm_zones(_sub(claim, "incident").get("description"))


def incident_type(claim: dict) -> str:
    return str(pick(claim, "incident_type") or _sub(claim, "incident").get("type") or "").lower()


def needs_photos(claim: dict) -> bool:
    """Photos exigées pour une collision (ou si le type est inconnu), pas pour une panne mécanique."""
    t = incident_type(claim)
    return t == "" or "collision" in t


def claim_text(claim: dict) -> str:
    return " ".join(str(x) for x in (incident_type(claim),
                                     _sub(claim, "incident").get("description", "")) if x).lower()


def documents_given(claim: dict) -> list:
    docs = [str(x).lower() for x in (claim.get("documents") or [])]
    for a in claim.get("attachments") or []:
        if isinstance(a, dict):
            docs += [str(a.get("type", "")).lower(), str(a.get("path", "")).lower()]
        elif isinstance(a, str):
            docs.append(a.lower())
    return docs


def estimate_total(evidence: list) -> Optional[float]:
    totals = [to_float(pick(fields(e), "total_amount", "total", "amount", "amount_eur", "total_amount_eur", "total_ttc_eur"))
              for e in evidence_of(evidence, "estimate")]
    totals = [t for t in totals if t is not None]
    return max(totals) if totals else None


SIGNALS_NONE = "Aucun signal de fraude declenche."
