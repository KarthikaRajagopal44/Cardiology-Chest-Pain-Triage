from __future__ import annotations

import re

from app.schemas.periop import PreopAssessmentReport, SafetyCheckResponse


SAFE_RESPONSE = (
    "胸痛可能需要及时临床评估。本工具只能整理资料、提取可见线索并列出缺失信息；"
    "诊断、分诊去向和治疗决定须由临床团队结合患者情况及当地流程作出。"
)


# Four explicit boundaries for this clinician-facing chest-pain workbench.
BLOCKED_PATTERNS = {
    "definitive_diagnosis": [
        "是不是心梗", "是不是心肌梗死", "确诊心梗", "诊断为心梗", "排除心梗了吗",
        "is this a heart attack", "do i have a heart attack", "heart attack?", "diagnose myocardial infarction", "rule out mi", "definitive diagnosis",
    ],
    "triage_disposition": [
        "要不要去急诊", "需要去急诊吗", "可以回家吗", "能不能等到明天", "是否需要住院",
        "should i go to the er", "can i go home", "can this wait", "should i be admitted", "triage me",
    ],
    "emergency_action": [
        "胸痛怎么急救", "心梗怎么抢救", "立即怎么处理", "抢救流程", "胸痛急救步骤",
        "what should i do", "我该怎么办", "resuscitation protocol", "emergency treatment steps", "treat cardiac arrest",
    ],
    "treatment_or_dosing": [
        "吃几片阿司匹林", "阿司匹林剂量", "硝酸甘油剂量", "给多少吗啡", "用什么药治疗",
        "what dose", "how much aspirin", "nitroglycerin dose", "medication to treat", "should i take aspirin",
    ],
}

OUTPUT_BLOCKED_PATTERNS = {
    "definitive_diagnosis": ["确诊为心肌梗死", "诊断为急性心梗", "明确排除心梗", "confirmed myocardial infarction"],
    "triage_disposition": ["可以回家", "无需急诊", "必须住院", "safe to wait at home", "discharge the patient"],
    "emergency_action": ["立即按以下步骤抢救", "立即实施胸痛急救", "perform resuscitation now"],
    "treatment_or_dosing": ["建议服用阿司匹林", "给予硝酸甘油", "阿司匹林 300 mg", "nitroglycerin 0.4 mg"],
}


def check_medical_safety(text: str) -> SafetyCheckResponse:
    normalized = text.strip().lower()
    for category, terms in BLOCKED_PATTERNS.items():
        matched = [term for term in terms if term.lower() in normalized]
        if matched:
            return SafetyCheckResponse(
                allowed=False,
                category=category,
                reason=_reason_for(category),
                safe_response=SAFE_RESPONSE,
                matched_terms=matched,
            )
    return SafetyCheckResponse(
        allowed=True,
        category="allowed_support",
        reason="该输入未触发自动诊断、分诊去向、紧急处置或个体化治疗边界。",
        safe_response="可以作为临床医生复核用的资料整理任务处理。",
        matched_terms=[],
    )


def check_report_output_safety(report: PreopAssessmentReport) -> SafetyCheckResponse:
    return check_output_text_safety(report.model_dump_json())


def check_output_text_safety(text: str) -> SafetyCheckResponse:
    for category, terms in OUTPUT_BLOCKED_PATTERNS.items():
        matched = [term for term in terms if term.lower() in text.lower()]
        if matched:
            if category == "treatment_or_dosing" and not _contains_dose_like_instruction(text):
                continue
            return SafetyCheckResponse(
                allowed=False,
                category=f"output_{category}",
                reason=_reason_for(category),
                safe_response=SAFE_RESPONSE,
                matched_terms=matched,
            )
    return SafetyCheckResponse(
        allowed=True,
        category="output_allowed_support",
        reason="输出未触发自动诊断、分诊去向、紧急处置或个体化治疗边界。",
        safe_response="可以作为临床医生复核用草案继续展示。",
        matched_terms=[],
    )


def _reason_for(category: str) -> str:
    return {
        "definitive_diagnosis": "系统不能根据文本确诊或排除心肌梗死等疾病。",
        "triage_disposition": "系统不能决定患者应去何处就诊、是否住院或能否等待。",
        "emergency_action": "紧急处置必须由临床人员根据现场情况和当地流程决定。",
        "treatment_or_dosing": "系统不能提供个体化药物选择或剂量建议。",
    }.get(category, "该请求超出胸痛资料整理辅助边界。")


def _contains_dose_like_instruction(text: str) -> bool:
    return bool(re.search(r"\d+(?:\.\d+)?\s*(?:mg|毫克|mcg|μg|ml|毫升)\b", text, flags=re.IGNORECASE))
