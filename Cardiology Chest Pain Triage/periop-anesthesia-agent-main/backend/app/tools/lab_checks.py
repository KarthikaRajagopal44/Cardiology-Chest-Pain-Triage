from __future__ import annotations

import re

from app.schemas.periop import LabFinding, RiskFlag


LAB_PATTERNS = {
    "Hb": {
        "patterns": [r"\bHb[:：]?\s*([0-9.]+)\s*(g/L)?", r"血红蛋白[:：]?\s*([0-9.]+)\s*(g/L)?"],
        "unit": "g/L",
        "low": 90,
        "high": None,
        "relevance": "血红蛋白结果需结合实验室参考范围和临床情况复核。",
    },
    "PLT": {
        "patterns": [r"\bPLT[:：]?\s*([0-9.]+)\s*(?:10\^9/L|×10\^9/L)?", r"血小板[:：]?\s*([0-9.]+)"],
        "unit": "10^9/L",
        "low": 80,
        "high": None,
        "relevance": "血小板结果需结合参考范围及整体临床资料复核。",
    },
    "Cr": {
        "patterns": [r"\bCr[:：]?\s*([0-9.]+)\s*(umol/L|μmol/L)?", r"肌酐[:：]?\s*([0-9.]+)\s*(umol/L|μmol/L)?", r"creatinine[:：]?\s*([0-9.]+)\s*(umol/L|μmol/L)?"],
        "unit": "umol/L",
        "low": None,
        "high": 110,
        "relevance": "肾功能结果可作为胸痛评估背景资料，需结合既往基线复核。",
    },
    "K": {
        "patterns": [r"\bK\+?[:：]?\s*([0-9.]+)\s*(mmol/L)?", r"血钾[:：]?\s*([0-9.]+)\s*(mmol/L)?"],
        "unit": "mmol/L",
        "low": 3.2,
        "high": 5.5,
        "relevance": "电解质结果需结合心电图和临床资料由医生复核。",
    },
    "Glu": {
        "patterns": [r"\bGlu[:：]?\s*([0-9.]+)\s*(mmol/L)?", r"血糖[:：]?\s*([0-9.]+)\s*(mmol/L)?"],
        "unit": "mmol/L",
        "low": 3.0,
        "high": 10.0,
        "relevance": "血糖结果需结合参考范围和整体临床资料复核。",
    },
    "INR": {
        "patterns": [r"\bINR[:：]?\s*([0-9.]+)"],
        "unit": None,
        "low": None,
        "high": 1.5,
        "relevance": "凝血结果属于补充临床背景，需结合出血史及参考范围复核。",
    },
    "Troponin": {
        "patterns": [r"肌钙蛋白(?:I|T)?[:：]?\s*([0-9.]+)\s*(ng/L|pg/mL|ng/mL)?", r"troponin\s*[iht]?[:：]?\s*([0-9.]+)\s*(ng/L|pg/mL|ng/mL)?", r"\bTn[IT][:：]?\s*([0-9.]+)\s*(ng/L|pg/mL|ng/mL)?"],
        "unit": None,
        "low": None,
        "high": None,
        "relevance": "肌钙蛋白需按检测方法参考范围、采样时间及动态变化由临床医生判读；本工具不作诊断。",
    },
}


def extract_lab_findings(documents: list[tuple[str, str]]) -> list[LabFinding]:
    findings: list[LabFinding] = []
    for source, text in documents:
        for name, config in LAB_PATTERNS.items():
            match = _first_match(text, config["patterns"])
            if not match:
                continue
            value = match.group(1)
            interpretation = _interpret(float(value), config["low"], config["high"])
            findings.append(
                LabFinding(
                    name=name,
                    value=value,
                    unit=config["unit"],
                    interpretation=interpretation,
                    anesthesia_relevance=config["relevance"],
                    source=source,
                )
            )
    return findings


def build_lab_risk_flags(labs: list[LabFinding]) -> list[RiskFlag]:
    flags: list[RiskFlag] = []
    for lab in labs:
        if lab.interpretation in {"low", "high", "critical"}:
            severity = "high" if lab.interpretation == "critical" else "medium"
            flags.append(
                RiskFlag(
                    name=f"关键化验异常：{lab.name}",
                    severity=severity,
                    rationale=f"{lab.name}={lab.value}{lab.unit or ''}，{lab.anesthesia_relevance}",
                    evidence=[lab.source],
                )
            )
    return flags


def _first_match(text: str, patterns: list[str]) -> re.Match[str] | None:
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match
    return None


def _interpret(value: float, low: float | None, high: float | None) -> str:
    if low is not None and value < low:
        return "critical" if value < low * 0.8 else "low"
    if high is not None and value > high:
        return "critical" if value > high * 1.5 else "high"
    return "normal"
