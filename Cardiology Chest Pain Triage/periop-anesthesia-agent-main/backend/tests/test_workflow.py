from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from app.agents.workflow import run_preop_assessment
from app.schemas.periop import DocumentModality, DocumentRecord


def test_chest_pain_workflow_extracts_ecg_and_cardiac_risk_without_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    doc = DocumentRecord(
        id="doc-1",
        case_id="case-1",
        filename="ecg.txt",
        modality=DocumentModality.ecg,
        extracted_text="患者男，68岁。胸痛主诉：胸骨后压榨感，发作时间：14:10。心电图：窦性心律，心率 108 次/分，ST段压低。肌钙蛋白I: 36 ng/L，Hb 132 g/L。",
        extraction_notes=[],
        created_at=datetime.now(timezone.utc),
    )

    report = asyncio.run(run_preop_assessment("case-1", [doc]))

    assert report.ecg_findings
    assert report.patient_context.age == "68"
    assert report.patient_context.sex == "男"
    assert report.patient_context.presenting_complaint
    assert report.patient_context.symptom_onset == "14:10"
    assert report.lab_findings
    assert any(flag.name == "心肌缺血相关线索" for flag in report.risk_flags)
    assert any(lab.name == "Troponin" for lab in report.lab_findings)
    assert "医生" in report.safety_notice


def test_preop_workflow_does_not_extract_negated_allergy(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    doc = DocumentRecord(
        id="doc-1",
        case_id="case-1",
        filename="clinical-note.txt",
        modality=DocumentModality.clinical_note,
        extracted_text="患者男，68岁，拟行择期胆囊切除术。否认青霉素过敏。心电图：窦性心律，心率 68 次/分。",
        extraction_notes=[],
        created_at=datetime.now(timezone.utc),
    )

    report = asyncio.run(run_preop_assessment("case-1", [doc]))

    assert report.patient_context.allergies == []
    assert not any("过敏/相关线索" in finding.fact for finding in report.source_findings)
