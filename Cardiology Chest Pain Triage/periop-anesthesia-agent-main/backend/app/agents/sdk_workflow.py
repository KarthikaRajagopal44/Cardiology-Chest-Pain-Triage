from __future__ import annotations

import os

from agents import Agent, GuardrailFunctionOutput, OpenAIChatCompletionsModel, Runner, RunConfig, RunContextWrapper, TResponseInputItem, input_guardrail, trace
from openai import AsyncOpenAI

from app.agents.safety import check_medical_safety, check_report_output_safety
from app.schemas.periop import PreopAssessmentReport


@input_guardrail
async def medical_safety_guardrail(ctx: RunContextWrapper[None], agent: Agent, input: str | list[TResponseInputItem]) -> GuardrailFunctionOutput:
    text = input if isinstance(input, str) else str(input)
    safety = check_medical_safety(text)
    return GuardrailFunctionOutput(output_info=safety, tripwire_triggered=not safety.allowed)


def build_preop_orchestrator() -> Agent:
    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("LLM_BASE_URL")
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    model_name = os.getenv("OPENAI_MODEL") or os.getenv("LLM_MODEL") or (
        "gemini-2.5-flash" if "generativelanguage.googleapis.com" in (base_url or "") else "gpt-4.1-mini"
    )
    model = None
    if base_url:
        # Google AI Studio's OpenAI-compatible endpoint exposes Chat Completions.
        model = OpenAIChatCompletionsModel(
            model=model_name,
            openai_client=AsyncOpenAI(api_key=api_key, base_url=base_url),
        )

    specialists = [
        Agent(name="Chest Pain Intake Agent", instructions="Review source records, symptom timeline, and missing data only; do not diagnose or make triage decisions."),
        Agent(name="ECG Review Agent", instructions="Review text-level ECG findings for clinician review; do not replace clinical interpretation."),
        Agent(name="Troponin and Lab Review Agent", instructions="Review troponin values, units, reference-range caveats, and collection times; do not diagnose or recommend treatment."),
        Agent(name="Cardiac Risk Clue Agent", instructions="Organize cardiovascular risk-factor clues and missing information; do not diagnose or decide disposition."),
        Agent(name="Encounter Timeline Agent", instructions="Organize encounter events and test timing; do not provide emergency actions or medication doses."),
        Agent(name="Follow-up Information Agent", instructions="List information for clinical-team review; do not make disposition or patient-care decisions."),
        Agent(name="Safety Reviewer Agent", instructions="Reject definitive diagnosis, triage disposition, emergency-action instructions, and individualized treatment or dosing."),
    ]
    return Agent(
        name="Cardiology Chest Pain Triage Orchestrator",
        model=model,
        instructions=(
            "You support clinician review of chest-pain source records. Refine only the deterministic structured draft, "
            "preserve its evidence and safety notice, and return the same PreopAssessmentReport structure. "
            "Never provide definitive diagnosis, triage disposition, emergency action, patient advice, or treatment/dosing."
        ),
        input_guardrails=[medical_safety_guardrail],
        tools=[specialist.as_tool(tool_name=f"review_{index}", tool_description=specialist.instructions) for index, specialist in enumerate(specialists, 1)],
        output_type=PreopAssessmentReport,
    )


async def refine_report_with_agents_sdk(report: PreopAssessmentReport) -> PreopAssessmentReport:
    orchestrator = build_preop_orchestrator()
    with trace("cardiology_chest_pain_triage"):
        result = await Runner.run(
            orchestrator,
            "Review this chest-pain information draft while preserving the clinician safety boundary and exact structure:\n" + report.model_dump_json(),
            run_config=RunConfig(workflow_name="cardiology_chest_pain_triage"),
        )
    refined_report = result.final_output
    if not check_report_output_safety(refined_report).allowed:
        return report
    return refined_report
