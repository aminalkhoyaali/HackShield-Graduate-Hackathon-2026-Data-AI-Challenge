"""Membre 2 - Génération d'un rapport Markdown lisible (preuves, clauses, score, décision)."""
from typing import Optional

ICON = {"high": "🔴", "medium": "🟠", "low": "🟡"}


def merge_route(decision: Optional[dict], fraud: dict, audit: dict) -> str:
    """Route finale : si le decision_engine (membre 1) a décidé, c'est lui qui a le dernier mot."""
    if decision and decision.get("route"):
        return decision["route"]
    if fraud["level"] == "high":
        return "fraud_review"
    if fraud["level"] == "medium" or audit["contradictions"] or audit["missing_documents"]:
        return "human_review"
    return (decision or {}).get("route", "automatic")


def generate_report(claim: dict, evidence: list, fraud: dict, audit: dict,
                    clauses: Optional[list] = None, decision: Optional[dict] = None) -> str:
    cid = fraud.get("claim_id") or claim.get("claim_id", "?")
    route = merge_route(decision, fraud, audit)
    L = [f"# Rapport d'analyse - sinistre {cid}", ""]

    L += ["## 1. Décision", ""]
    if decision:
        L.append(f"- Couverture (membre 1) : **{decision.get('coverage_decision', decision.get('decision', 'n/a'))}**")
    L += [f"- Route finale : **{route}**",
          f"- Score de fraude : **{fraud['score_100']}/100** ({fraud['level']})", ""]

    L += ["## 2. Clauses applicables", ""]
    if clauses:
        for c in clauses:
            L.append(f"- **{c.get('clause_id', c.get('id', '?'))}** - {c.get('title', c.get('text', ''))}"
                     + (f" ({c['reason']})" if c.get("reason") else ""))
    else:
        L.append("_Aucune clause fournie._")
    L.append("")

    L += ["## 3. Signaux de fraude", "", "| Code | Signal | Poids | Explication |", "|---|---|---|---|"]
    fired = [s for s in fraud["signal_details"] if s["triggered"]]
    for s in fired:
        L.append(f"| {s['code']} | {s['label']} | +{s['weight']} | {s['explanation']} |")
    if not fired:
        L.append("| - | Aucun signal | 0 | - |")
    L.append("")

    L += ["## 4. Incohérences", ""]
    for c in audit["contradictions"]:
        refs = f" (preuves : {', '.join(c['evidence_refs'])})" if c["evidence_refs"] else ""
        L.append(f"- {ICON.get(c['severity'], '')} **{c['code']}** [{c['severity']}] {c['message']}{refs}")
    if not audit["contradictions"]:
        L.append("_Aucune contradiction détectée._")
    L.append("")

    L += ["## 5. Pièces manquantes", ""]
    L += [f"- {m}" for m in audit["missing_documents"]] or ["_Dossier complet._"]
    L.append("")

    L += ["## 6. Preuves utilisées", ""]
    for e in evidence or []:
        eid = e.get("evidence_id", e.get("id", "?"))
        typ = e.get("source_type", e.get("type", "?"))
        L.append(f"- `{eid}` ({typ}) {e.get('source_ref', e.get('source_file', ''))} - {e.get('claim', '')}")
    L += ["", "---", "_Rapport généré automatiquement ; une revue humaine reste possible à tout moment._"]
    return "\n".join(L)
