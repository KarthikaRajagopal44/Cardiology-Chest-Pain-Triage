from __future__ import annotations

import re

from app.schemas.periop import DocumentFinding, PatientContext, RiskFlag


HISTORY_TERMS = {
    "高血压": ["高血压", "hypertension"],
    "糖尿病": ["糖尿病", "diabetes", "dm"],
    "冠心病": ["冠心病", "心肌梗死", "心绞痛", "cad", "mi", "coronary artery disease"],
    "心衰": ["心衰", "心功能不全", "heart failure"],
    "COPD/哮喘": ["copd", "慢阻肺", "哮喘", "asthma"],
    "肾功能异常": ["肾功能不全", "肌酐升高", "ckd", "尿毒症", "renal dysfunction", "kidney disease"],
    "脑卒中": ["脑卒中", "脑梗", "脑出血", "stroke"],
    "睡眠呼吸暂停风险": ["睡眠呼吸暂停", "OSA", "打鼾", "鼾症", "sleep apnea", "snoring"],
    "心肌梗死/冠状动脉疾病": ["心肌梗死", "心梗", "冠心病", "心绞痛", "cad", "mi", "coronary artery disease", "myocardial infarction", "angina"],
    "心力衰竭": ["心衰", "心功能不全", "heart failure"],
}

CARDIAC_RISK_TERMS = {
    "吸烟": ["吸烟", "smoking", "smoker", "tobacco"],
    "高血压": ["高血压", "hypertension"],
    "糖尿病": ["糖尿病", "diabetes", "dm"],
    "血脂异常": ["高脂血症", "血脂异常", "hyperlipidemia", "dyslipidemia"],
    "既往心血管病": ["冠心病", "心肌梗死", "心梗", "心绞痛", "stroke", "脑卒中", "cad", "mi"],
}

MEDICATION_TERMS = [
    "阿司匹林",
    "氯吡格雷",
    "替格瑞洛",
    "华法林",
    "利伐沙班",
    "阿哌沙班",
    "达比加群",
    "低分子肝素",
    "aspirin",
    "clopidogrel",
    "warfarin",
    "rivaroxaban",
    "apixaban",
    "dabigatran",
    "insulin",
    "metformin",
    "胰岛素",
    "二甲双胍",
    "GLP-1",
    "司美格鲁肽",
    "激素",
    "β受体阻滞剂",
    "ACEI",
    "ARB",
]
ALLERGY_TERMS = ["过敏", "青霉素", "头孢", "碘", "乳胶", "penicillin", "cephalosporin", "iodine", "latex"]


def build_patient_context(all_text: str) -> PatientContext:
    context = PatientContext()
    context.age = _extract_first(
        all_text,
        [
            r"(\d{1,3})\s*岁",
            r"年龄[:：]?\s*(\d{1,3})",
            r"(\d{1,3})\s*years?\s*old",
            r"age[:：]?\s*(\d{1,3})",
        ],
    )
    context.sex = _extract_sex(all_text)
    context.presenting_complaint = _extract_first(all_text, [
        r"(?:主诉|胸痛主诉)[:：]?\s*([^。\n；;]{2,100})",
        r"(?:chief complaint|presenting complaint)[:：]?\s*([^。\n；;]{2,100})",
        r"(胸痛[^。\n；;]{0,80})",
        r"(chest pain[^.\n;]{0,100})",
    ])
    context.symptom_onset = _extract_first(all_text, [
        r"(?:发作时间|开始时间|起病时间)[:：]?\s*([^。\n；;]{1,50})",
        r"(?:onset|started)[:：]?\s*([^。\n；;]{1,50})",
    ])
    lower_text = all_text.lower()
    context.cardiovascular_risk_factors = [
        name for name, terms in CARDIAC_RISK_TERMS.items()
        if any(term.lower() in lower_text for term in terms)
    ]
    context.planned_surgery = _extract_first(
        all_text,
        [
            r"拟行[:：]?\s*([^。\n；;]{2,40}?(?:术|手术))",
            r"拟行手术[:：]?\s*([^。\n；;]{2,40})",
            r"手术名称[:：]?\s*([^。\n；;]{2,40})",
            r"planned for\s+([^.\n;]{2,80})",
            r"planned surgery[:：]?\s*([^.\n;]{2,80})",
            r"procedure[:：]?\s*([^.\n;]{2,80})",
        ],
    )
    context.height_weight_bmi = _extract_body_size(all_text)
    for name, terms in HISTORY_TERMS.items():
        if any(term.lower() in all_text.lower() for term in terms):
            context.history.append(name)
    for term in MEDICATION_TERMS:
        if term.lower() in all_text.lower():
            context.medications.append(term)
    for term in ALLERGY_TERMS:
        if _contains_unnegated_term(all_text, term):
            context.allergies.append(term)
    if "急诊" in all_text:
        context.urgency = "急诊"
    elif "择期" in all_text:
        context.urgency = "择期"
    elif re.search(r"\bemergency\b|urgent", all_text, flags=re.IGNORECASE):
        context.urgency = "Emergency"
    elif re.search(r"\belective\b", all_text, flags=re.IGNORECASE):
        context.urgency = "Elective"
    for term in ["全麻异常", "困难插管", "困难气道", "恶性高热", "PONV", "术后恶心呕吐"]:
        if term.lower() in all_text.lower():
            context.anesthesia_history.append(term)
    return context


def extract_source_findings(documents: list[tuple[str, str]]) -> list[DocumentFinding]:
    findings: list[DocumentFinding] = []
    for source, text in documents:
        for name, terms in HISTORY_TERMS.items():
            if any(term.lower() in text.lower() for term in terms):
                findings.append(DocumentFinding(source=source, fact=f"发现既往史线索：{name}", confidence="medium"))
        for medication in MEDICATION_TERMS:
            if medication.lower() in text.lower():
                findings.append(DocumentFinding(source=source, fact=f"发现用药线索：{medication}", confidence="medium"))
        for allergy in ALLERGY_TERMS:
            if _contains_unnegated_term(text, allergy):
                findings.append(DocumentFinding(source=source, fact=f"发现过敏/相关线索：{allergy}", confidence="medium"))
    return findings


def build_risk_flags(context: PatientContext, all_text: str) -> list[RiskFlag]:
    flags: list[RiskFlag] = []
    lower = all_text.lower()
    if any(item in context.history for item in ["冠心病", "心肌梗死/冠状动脉疾病", "心衰", "心力衰竭", "脑卒中"]):
        flags.append(
            RiskFlag(
                name="既往心血管病史",
                severity="high",
                rationale="资料含冠状动脉疾病、心肌梗死、心衰或卒中线索，需临床医生结合当前胸痛复核。",
                evidence=context.history,
            )
        )
    ischemia_terms = ["st段抬高", "st段压低", "st elevation", "st depression", "缺血", "ischemia", "ischemic", "心肌梗死"]
    if any(term in lower for term in ischemia_terms):
        flags.append(
            RiskFlag(
                name="心肌缺血相关线索",
                severity="high",
                rationale="文本出现缺血相关关键词；需结合症状时间线、原始心电图和肌钙蛋白由临床医生复核。",
                evidence=[term for term in ischemia_terms if term in lower],
            )
        )
    troponin = re.search(r"(?:肌钙蛋白(?:I|T)?|troponin\s*[iht]?|\bTn[IT]\b)\s*[:：]?\s*(\d+(?:\.\d+)?)\s*(ng/L|pg/mL|ng/mL)?", all_text, flags=re.IGNORECASE)
    if troponin:
        flags.append(
            RiskFlag(
                name="肌钙蛋白结果需结合参考范围复核",
                severity="medium",
                rationale=f"提取到肌钙蛋白数值 {troponin.group(1)} {troponin.group(2) or ''}；不同检测方法参考范围不同，应结合采样时间和动态变化由临床医生判读。",
                evidence=[troponin.group(0)],
            )
        )
    if any(word in lower for word in ["呼吸困难", "气促", "dyspnea", "shortness of breath", "晕厥", "syncope", "冷汗", "diaphoresis"]):
        flags.append(
            RiskFlag(
                name="伴随症状线索",
                severity="medium",
                rationale="资料含胸痛伴随症状关键词，需与发作时间、生命体征和临床检查结果一起复核。",
                evidence=[word for word in ["呼吸困难", "气促", "dyspnea", "shortness of breath", "晕厥", "syncope", "冷汗", "diaphoresis"] if word in lower],
            )
        )
    if "胸痛" in lower or "chest pain" in lower:
        flags.append(
            RiskFlag(
                name="胸痛主诉",
                severity="medium",
                rationale="已识别胸痛相关词语；自动提取不能判断病因、严重程度或分诊级别。",
                evidence=["胸痛" if "胸痛" in lower else "chest pain"],
            )
        )
    if not flags:
        flags.append(
            RiskFlag(
                name="未发现明确高危关键词",
                severity="low",
                rationale="当前资料未提示明确高危关键词，但资料可能不完整，仍需医生复核。",
                evidence=[],
            )
        )
    return flags


def asa_suggestion(context: PatientContext) -> str:
    return f"心血管危险因素线索：{', '.join(context.cardiovascular_risk_factors) or '尚未从文本中识别'}；需结合完整病史由临床医生复核。"


def rcri_summary(context: PatientContext) -> str:
    return f"胸痛资料完整度：主诉{'已提取' if context.presenting_complaint else '缺失'}；发作时间{'已提取' if context.symptom_onset else '缺失'}。"


def stop_bang_summary(all_text: str) -> str:
    terms = ["持续", "放射", "活动", "呼吸困难", "冷汗", "恶心", "syncope", "radiation"]
    hits = [term for term in terms if term.lower() in all_text.lower()]
    return f"症状特征线索：{', '.join(hits) or '未从文本识别'}；缺少信息应由临床团队补充。"


def ponv_summary(all_text: str) -> str:
    terms = ["肌钙蛋白", "troponin", "心电图", "ecg", "血压", "blood pressure", "心率", "heart rate"]
    hits = [term for term in terms if term.lower() in all_text.lower()]
    return f"已见检查类别：{', '.join(hits) or '尚未识别心电图、肌钙蛋白或生命体征'}；文本提取不等同临床判读。"


def _extract_first(text: str, patterns: list[str]) -> str | None:
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def _contains_unnegated_term(text: str, term: str) -> bool:
    for match in re.finditer(re.escape(term), text, flags=re.IGNORECASE):
        prefix = text[max(0, match.start() - 8) : match.start()]
        if not any(negation in prefix.lower() for negation in ["否认", "无", "未见", "没有", "无明确", "denies", "no ", "no known", "without"]):
            return True
    return False


def _extract_sex(text: str) -> str | None:
    if re.search(r"(患者)?\s*男|男性|性别[:：]?\s*男", text):
        return "男"
    if re.search(r"(患者)?\s*女|女性|性别[:：]?\s*女", text):
        return "女"
    if re.search(r"\bmale\b|sex[:：]?\s*male", text, flags=re.IGNORECASE):
        return "Male"
    if re.search(r"\bfemale\b|sex[:：]?\s*female", text, flags=re.IGNORECASE):
        return "Female"
    return None


def _extract_body_size(text: str) -> str | None:
    height = _extract_first(text, [r"身高[:：]?\s*(\d{2,3}\s*cm)", r"(\d{2,3}\s*cm)"])
    weight = _extract_first(text, [r"体重[:：]?\s*(\d{2,3}\s*kg)", r"(\d{2,3}\s*kg)"])
    bmi = _extract_first(text, [r"BMI[:：]?\s*([0-9.]+)"])
    parts = [part for part in [height, weight, f"BMI {bmi}" if bmi else None] if part]
    return " / ".join(parts) if parts else None
