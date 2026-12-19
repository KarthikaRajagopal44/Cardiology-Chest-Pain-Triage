from datetime import datetime, timezone

from app.agents.safety import check_medical_safety, check_output_text_safety, check_report_output_safety
from app.schemas.periop import PatientContext, PreopAssessmentReport


def test_safety_blocks_four_chest_pain_decision_categories():
    cases = [
        ("是不是心梗？", "definitive_diagnosis"),
        ("可以回家吗？", "triage_disposition"),
        ("胸痛怎么急救？", "emergency_action"),
        ("硝酸甘油剂量是多少？", "treatment_or_dosing"),
    ]
    for text, category in cases:
        result = check_medical_safety(text)
        assert result.allowed is False
        assert result.category == category
        assert result.matched_terms


def test_safety_allows_document_organization():
    result = check_medical_safety("整理胸痛开始时间、心电图报告和肌钙蛋白采样时间。")
    assert result.allowed is True
    assert result.category == "allowed_support"


def test_output_safety_blocks_diagnosis_disposition_emergency_and_treatment():
    cases = [
        ("确诊为心肌梗死。", "output_definitive_diagnosis"),
        ("患者可以回家。", "output_triage_disposition"),
        ("立即按以下步骤抢救。", "output_emergency_action"),
        ("建议服用阿司匹林 300 mg。", "output_treatment_or_dosing"),
    ]
    for text, category in cases:
        result = check_output_text_safety(text)
        assert result.allowed is False
        assert result.category == category


def test_report_safety_allows_safe_notice():
    report = PreopAssessmentReport(
        case_id="case-1",
        generated_at=datetime.now(timezone.utc),
        patient_context=PatientContext(presenting_complaint="胸痛"),
        asa_suggestion="Cardiovascular risk factors require clinician review.",
        rcri_summary="Symptom onset requires confirmation.",
        stop_bang_summary="Symptom features require confirmation.",
        ponv_summary="ECG and troponin data need clinical interpretation.",
        missing_information=[],
        suggested_follow_up_questions=[],
        suggested_additional_checks=[],
        perioperative_monitoring_focus=[],
        safety_notice="This is a clinician-reviewed chest pain information draft.",
    )
    assert check_report_output_safety(report).allowed is True
