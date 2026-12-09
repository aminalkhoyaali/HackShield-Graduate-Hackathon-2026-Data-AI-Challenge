def decide_claim(
    claim_id: str,
    evidence_store: dict,
    contract_analysis: dict,
):
    """
    Produit une décision explicable uniquement à partir
    de l'EvidenceStore et de l'analyse contractuelle.
    """

    # 1. Vérifier la cohérence des entrées
    if evidence_store.get("claim_id") != claim_id:
        raise ValueError("L'EvidenceStore ne correspond pas au sinistre.")

    if contract_analysis.get("claim_id") != claim_id:
        raise ValueError("L'analyse contractuelle ne correspond pas au sinistre.")

    evidences = evidence_store.get("evidences", [])
    if not evidences:
        raise ValueError("Aucune preuve disponible pour ce sinistre.")

    available_evidence_ids = {
        evidence["evidence_id"] for evidence in evidences
    }

    clause_ids = contract_analysis.get("clause_ids", [])

    # 2. Récupérer le montant déclaré depuis l'EvidenceStore
    declaration = next(
        (
            evidence
            for evidence in evidences
            if "estimated_amount_eur" in evidence.get("attributes", {})
        ),
        None,
    )

    declared_amount = None
    if declaration is not None:
        declared_amount = float(
            declaration["attributes"]["estimated_amount_eur"]
        )

    # 3. Déterminer la décision
    if "C-02" in clause_ids:
        # Exclusion contractuelle : panne mécanique
        coverage = "not_covered"
        route = "automatic"
        fraud_risk = "low"
        cited_clauses = ["C-02"]
        payable_amount = 0.0

    elif (
        "C-04" in clause_ids
        and evidence_store.get("fraud", {}).get("score", 0) >= 0.70
    ):
        # Contradictions importantes
        coverage = "undetermined"
        route = "fraud_review"
        fraud_risk = "high"
        cited_clauses = ["C-01", "C-04"]
        payable_amount = None

    elif "C-03" in clause_ids:
        # Pièces justificatives manquantes
        coverage = "undetermined"
        route = "human_review"
        fraud_risk = "unknown"
        cited_clauses = ["C-03"]
        payable_amount = None

    elif (
        "C-01" in clause_ids
        and "C-05" in clause_ids
        and evidence_store.get("consistency", {}).get("status") == "consistent"
    ):
        # Sinistre couvert et dossier cohérent
        if declared_amount is None:
            raise ValueError(
                "Le montant déclaré est absent de l'EvidenceStore."
            )

        coverage = "covered"
        route = "automatic"
        fraud_risk = "low"
        cited_clauses = ["C-01", "C-05"]

        deductible = float(contract_analysis["deductible_eur"])
        payable_amount = max(0.0, declared_amount - deductible)

    else:
        coverage = "undetermined"
        route = "human_review"
        fraud_risk = "unknown"
        cited_clauses = clause_ids
        payable_amount = None

    # 4. Vérifier les clauses citées
    if not set(cited_clauses).issubset(set(clause_ids)):
        raise ValueError("Une clause citée n'est pas applicable.")

    # 5. Vérifier les preuves citées

    declaration_id = next(
        (
            evidence["evidence_id"]
            for evidence in evidences
            if "estimated_amount_eur" in evidence.get("attributes", {})
        ),
        None,
    )

    estimate_ids = [
        evidence["evidence_id"]
        for evidence in evidences
        if evidence.get("attributes", {}).get("document_kind")
        == "repair_estimate"
    ]

    image_ids = [
        evidence["evidence_id"]
        for evidence in evidences
        if evidence.get("source_type") == "image"
    ]

    if "C-02" in cited_clauses:
        # Exclusion contractuelle : déclaration du sinistre
        cited_evidence_ids = [declaration_id]

    elif "C-04" in cited_clauses:
        # Anomalies : déclaration et devis
        cited_evidence_ids = [declaration_id] + estimate_ids

    elif "C-03" in cited_clauses:
        # Dossier incomplet : déclaration et images disponibles
        cited_evidence_ids = [declaration_id] + image_ids

    elif "C-01" in cited_clauses and "C-05" in cited_clauses:
        # Dossier couvert et cohérent
        cited_evidence_ids = [
            evidence["evidence_id"] for evidence in evidences
        ]

    else:
        cited_evidence_ids = [
            evidence["evidence_id"] for evidence in evidences
        ]

    # Supprimer les éventuelles valeurs absentes et les doublons
    cited_evidence_ids = list(
        dict.fromkeys(
            evidence_id
            for evidence_id in cited_evidence_ids
            if evidence_id is not None
        )
    )

    if not cited_evidence_ids:
        raise ValueError("Aucune preuve pertinente pour justifier la décision.")

    # Vérifier que chaque preuve citée existe réellement
    unknown_ids = set(cited_evidence_ids) - available_evidence_ids

    if unknown_ids:
        raise ValueError(
            f"Preuves citées introuvables : {unknown_ids}"
        )

    return {
        "claim_id": claim_id,
        "coverage_decision": coverage,
        "route": route,
        "fraud_risk": fraud_risk,
        "payable_amount_eur": payable_amount,
        "citations": {
            "evidence_ids": cited_evidence_ids,
            "clause_ids": cited_clauses,
        },
    }
