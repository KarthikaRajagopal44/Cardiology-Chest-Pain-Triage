from __future__ import annotations

import os
from datetime import datetime, timezone

from app.schemas.periop import DocumentModality, DocumentRecord, PreopAssessmentReport, RiskFlag
from app.tools.ecg import analyze_ecg_text
from app.tools.lab_checks import build_lab_risk_flags, extract_lab_findings
from app.tools.risk_scores import (
    asa_suggestion,
    build_patient_context,
    build_risk_flags,
    extract_source_findings,
    ponv_summary,
    rcri_summary,
    stop_bang_summary,
)


SAFETY_NOTICE = (
    "本报告是供临床医生复核的胸痛资料整理草案，不是心脏病诊断、分诊去向、治疗或用药决定。"
    "胸痛可能需要紧急评估；请由临床团队结合患者情况、原始资料及当地流程判断。"
)


async def run_preop_assessment(case_id: str, documents: list[DocumentRecord]) -> PreopAssessmentReport:
    base_report = _build_deterministic_report(case_id, documents)
    if os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
        return await _try_agents_sdk_refinement(base_report)
    return base_report


def _build_deterministic_report(case_id: str, documents: list[DocumentRecord]) -> PreopAssessmentReport:
    doc_pairs = [(doc.filename, doc.extracted_text) for doc in documents]
    all_text = "\n\n".join(text for _, text in doc_pairs)
    context = build_patient_context(all_text)
    findings = extract_source_findings(doc_pairs)
    lab_findings = extract_lab_findings(doc_pairs)

    ecg_findings = []
    for doc in documents:
        if doc.modality == DocumentModality.ecg or "心电图" in doc.extracted_text or "ECG" in doc.extracted_text.upper():
            finding = analyze_ecg_text(doc.filename, doc.extracted_text)
            if finding:
                ecg_findings.append(finding)

    risk_flags = build_risk_flags(context, all_text)
    risk_flags.extend(build_lab_risk_flags(lab_findings))
    for finding in ecg_findings:
        for note in finding.anesthesia_risk_notes:
            if note.startswith("未从文本中识别"):
                continue
            severity = "high" if any(term in note for term in ["QTc", "ST-T", "缺血", "传导阻滞", "ST段抬高", "ST段压低"]) else "medium"
            risk_flags.append(
                RiskFlag(
                    name="心电图/缺血相关线索",
                    severity=severity,
                    rationale=note,
                    evidence=[finding.source],
                )
            )

    missing = _missing_information(context, all_text, bool(ecg_findings))
    return PreopAssessmentReport(
        case_id=case_id,
        generated_at=datetime.now(timezone.utc),
        patient_context=context,
        source_findings=findings,
        ecg_findings=ecg_findings,
        lab_findings=lab_findings,
        risk_flags=risk_flags,
        asa_suggestion=asa_suggestion(context),
        rcri_summary=rcri_summary(context),
        stop_bang_summary=stop_bang_summary(all_text),
        ponv_summary=ponv_summary(all_text),
        missing_information=missing,
        suggested_follow_up_questions=[
            "请确认胸痛开始时间、持续时长、诱因、部位、性质及是否放射。",
            "请补充伴随气促、出汗、恶心、晕厥及既往类似发作等症状线索。",
            "请确认生命体征、既往心血管病史及相关药物记录。",
            "请确认心电图采集时间、既往心电图对照和肌钙蛋白采样时间。",
        ],
        suggested_additional_checks=[
            "核对心电图原始记录及采集时间，并由临床医生结合病情判读。",
            "医生可按临床流程评估肌钙蛋白动态变化、生命体征及相关实验室结果。",
            "补齐胸痛特征、既往史、危险因素和当前用药信息。",
        ],
        perioperative_monitoring_focus=[
            "在临床评估中核对胸痛发作时间、生命体征、心电图和肌钙蛋白时间线。",
            "标记心肌缺血、心律失常、晕厥及血流动力学异常相关线索供医生复核。",
            "记录信息缺口和后续检查状态；由临床团队决定监测与分诊安排。",
        ],
        safety_notice=SAFETY_NOTICE,
        postop_surveillance_plan=[
            "将胸痛特征、心电图和肌钙蛋白资料按时间顺序整理，供接诊临床团队复核。",
            "由临床医生决定是否需要复查心电图、肌钙蛋白或其他检查。",
            "持续或加重胸痛、呼吸困难、晕厥或意识改变应由临床团队及时评估。",
        ],
    )


async def _try_agents_sdk_refinement(report: PreopAssessmentReport) -> PreopAssessmentReport:
    try:
        from app.agents.sdk_workflow import refine_report_with_agents_sdk

        return await refine_report_with_agents_sdk(report)
    except Exception:
        return report


def _missing_information(context, all_text: str, has_ecg: bool) -> list[str]:
    missing = []
    if not context.age:
        missing.append("年龄未结构化抽取，需医生确认。")
    lower = all_text.lower()
    if not any(term in lower for term in ["胸痛", "chest pain", "chest tightness"]):
        missing.append("未见明确胸痛主诉或症状描述。")
    if not any(term in lower for term in ["肌钙蛋白", "troponin", "tni", "tnt"]):
        missing.append("未见肌钙蛋白结果或采样时间。")
    if not any(term in lower for term in ["血压", "blood pressure", "bp:"]):
        missing.append("未见生命体征/血压记录。")
    if not has_ecg:
        missing.append("未见可结构化识别的心电图资料。")
    return missing
