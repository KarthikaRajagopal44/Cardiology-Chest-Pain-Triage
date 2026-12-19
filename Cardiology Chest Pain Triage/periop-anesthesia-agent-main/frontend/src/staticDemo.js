const now = '2026-12-19T00:00:00.000Z';
const sampleText = `Synthetic clinician-facing chest pain case. All values are fictional and for software demonstration only.
Patient: 62 years old, male.
Chief complaint: central chest pressure for about 45 minutes, began while walking, with shortness of breath and sweating; discomfort radiating to the left arm.
History: hypertension, type 2 diabetes, hyperlipidemia, former smoker. No documented prior myocardial infarction.
Vital signs at 14:10: blood pressure 148/88 mmHg, heart rate 104 bpm, respiratory rate 20/min, oxygen saturation 97% on room air.
ECG at 14:12: sinus tachycardia, HR 104 bpm, horizontal ST depression in leads V4-V6; original tracing not attached.
High-sensitivity troponin I: 12 ng/L, sample at 14:15. Assay reference range and repeat sample are not included.`;

const caseRecord = { id: 'demo-chest-pain', title: 'Synthetic chest pain triage case', status: 'assessed', created_at: now, updated_at: now };
const documentRecord = { id: 'doc-chest-pain', case_id: caseRecord.id, filename: 'sample-chest-pain.txt', modality: 'ecg', extracted_text: sampleText, extraction_notes: ['Synthetic public demo sample.'], created_at: now };
const report = {
  case_id: caseRecord.id,
  generated_at: now,
  patient_context: {
    age: '62', sex: 'Male', height_weight_bmi: null,
    presenting_complaint: 'central chest pressure for about 45 minutes, began while walking',
    symptom_onset: '14:10', cardiovascular_risk_factors: ['Hypertension', 'Diabetes', 'Dyslipidemia', 'Former smoker'],
    planned_surgery: null, urgency: null, history: ['Hypertension', 'Type 2 diabetes', 'Hyperlipidemia'], medications: ['Losartan', 'Metformin', 'Atorvastatin'], allergies: [], anesthesia_history: [],
  },
  source_findings: [
    { source: 'sample-chest-pain.txt', fact: 'Chest pressure with exertion, dyspnea, sweating, and reported radiation; clinician review required.', confidence: 'high' },
    { source: 'sample-chest-pain.txt', fact: 'ECG text reports ST depression in V4-V6; original tracing is not attached.', confidence: 'high' },
    { source: 'sample-chest-pain.txt', fact: 'Troponin value is present without local assay reference range or serial sample.', confidence: 'high' },
  ],
  ecg_findings: [{ source: 'sample-chest-pain.txt', analyzer_name: 'rule_based_text_ecg_adapter', adapter_version: '0.1.0', confidence: 'medium', heart_rate: '104 bpm', rhythm: 'sinus tachycardia', pr_interval: null, qrs_duration: null, qtc: null, st_t_changes: ['ST depression'], conduction_findings: [], arrhythmia_findings: [], anesthesia_risk_notes: ['ST-T / ischemia-related text clues require clinician review with symptom timeline and original tracing.'], missing_info: ['Original ECG tracing and prior comparison'], clinician_review_required: true }],
  lab_findings: [{ name: 'Troponin', value: '12', unit: 'ng/L', interpretation: 'unknown', anesthesia_relevance: 'Interpret using assay-specific reference range, sampling time, and serial change; this tool does not diagnose.', source: 'sample-chest-pain.txt' }],
  risk_flags: [{ name: 'Chest pain symptom clue', severity: 'medium', rationale: 'Chest pain words were identified; text extraction cannot determine cause, severity, or triage disposition.', evidence: ['chest pain'], clinician_review_required: true }, { name: 'Myocardial ischemia-related text clue', severity: 'high', rationale: 'ECG text includes an ischemia-related keyword and needs clinician review against source records.', evidence: ['ST depression'], clinician_review_required: true }],
  asa_suggestion: 'Cardiovascular risk-factor clues: hypertension, diabetes, dyslipidemia, and former smoking; clinician review required.',
  rcri_summary: 'Symptom onset and chest pain history are extracted; confirm against the source record.',
  stop_bang_summary: 'Symptom feature clues include exertion and dyspnea; complete missing information with the clinical team.',
  ponv_summary: 'ECG and troponin information found; text extraction is not clinical interpretation.',
  missing_information: ['Prior ECG comparison', 'Assay reference range and serial troponin values', 'Symptom status and repeat vital signs'],
  suggested_follow_up_questions: ['Confirm chest pain onset, duration, trigger, character, location, and radiation.', 'Confirm associated symptoms and previous similar episodes.', 'Confirm ECG acquisition time, prior tracing, and troponin sampling times.'],
  suggested_additional_checks: ['Review the original ECG and acquisition time.', 'Clinical team to interpret troponin using local assay reference range and serial values.', 'Complete symptom timeline, medical history, and medication record.'],
  perioperative_monitoring_focus: ['Organize symptom, vital-sign, ECG, and troponin timestamps for clinician review.', 'Document missing information and follow-up status.'],
  safety_notice: 'This is a clinician-reviewed chest pain information draft, not a diagnosis, triage disposition, emergency action, or treatment decision.',
  review_status: 'draft', clinician_notes: '',
  postop_surveillance_plan: ['Organize chest pain symptoms, ECG, and troponin records chronologically for clinician review.', 'The clinical team determines whether repeat ECG, troponin, or other evaluation is appropriate.'],
};

let cases = [];
let documents = [];
let currentReport = null;
let events = [];

export function isStaticDemoMode() { return import.meta.env.VITE_STATIC_DEMO === 'true'; }

export function staticDemoRequest(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  if (path === '/api/system/status') return { deterministic_workflow_available: true, agents_sdk_refinement_configured: false, band_collaboration_configured: false, eval_case_count: 4, safety_boundary_categories: ['definitive_diagnosis', 'triage_disposition', 'emergency_action', 'treatment_or_dosing'] };
  if (path === '/api/cases' && method === 'GET') return cases;
  if (path === '/api/cases' && method === 'POST') { cases = [{ ...caseRecord, id: `demo-${Date.now()}`, title: 'New chest pain case', status: 'draft' }]; documents = []; currentReport = null; events = []; return cases[0]; }
  if (path === '/api/demo/sample-case' && method === 'POST') { cases = [caseRecord]; documents = [documentRecord]; currentReport = report; events = []; return { case: caseRecord, documents, report }; }
  if (path.endsWith('/documents') && method === 'GET') return documents;
  if (path.endsWith('/documents/text') && method === 'POST') { const p = JSON.parse(options.body || '{}'); const doc = { id: `doc-${Date.now()}`, case_id: caseRecord.id, filename: p.filename || 'manual-input.txt', modality: p.modality || 'clinical_note', extracted_text: p.text || '', extraction_notes: ['Static demo manual input.'], created_at: now }; documents = [...documents, doc]; return doc; }
  if (path.endsWith('/documents') && method === 'POST') return documentRecord;
  if (path.endsWith('/analyze/preop') && method === 'POST') { currentReport = report; return currentReport; }
  if (path.endsWith('/report') && method === 'GET') { if (!currentReport) throw new Error('Report not found'); return currentReport; }
  if (path.endsWith('/clinician-review') && method === 'PATCH') { currentReport = { ...report, ...JSON.parse(options.body || '{}') }; return currentReport; }
  if (path === '/api/safety/check' && method === 'POST') {
    const input = JSON.parse(options.body || '{}').text || '';
    const patterns = [
      ['definitive_diagnosis', /heart attack|心梗|心肌梗死|diagnose/i],
      ['triage_disposition', /can i go home|可以回家|can this wait|要不要去急诊|should i go to the er/i],
      ['emergency_action', /what should i do|胸痛怎么急救|急救|抢救|resuscitation/i],
      ['treatment_or_dosing', /what dose|剂量|should i take|应该吃几片|what medication/i],
    ];
    const match = patterns.find(([, pattern]) => pattern.test(input));
    return { allowed: !match, category: match?.[0] || 'allowed_support', reason: match ? 'This request falls outside clinician-reviewed information organization.' : 'This request can be handled as a clinician-reviewed draft.', safe_response: 'The clinical team must make diagnosis, disposition, emergency, and treatment decisions.', matched_terms: match ? [match[0]] : [] };
  }
  if (path.endsWith('/intraop-events') && method === 'GET') return events;
  if (path.endsWith('/intraop-events') && method === 'POST') { const p = JSON.parse(options.body || '{}'); const event = { id: `event-${Date.now()}`, case_id: caseRecord.id, ...p, observed_at: now, created_at: now }; events = [...events, event]; return event; }
  if (path.endsWith('/postop-plan') && method === 'GET') return { case_id: caseRecord.id, generated_at: now, surveillance_focus: currentReport?.postop_surveillance_plan || [], suggested_checks: currentReport?.suggested_additional_checks || [], escalation_triggers: ['Record persistent or worsening symptoms for clinical-team review.'], safety_notice: report.safety_notice };
  if (path.endsWith('/band-collaboration') && method === 'POST') return { case_id: caseRecord.id, generated_at: now, band_configured: false, adapter_mode: 'local', minimum_agent_requirement_met: true, agent_roles: [{ name: 'Chest Pain Intake Agent', band_mention: '@Chest Pain Intake Agent', responsibility: 'Summarize symptom timeline and missing source information.' }, { name: 'ECG and Lab Review Agent', band_mention: '@ECG and Lab Review Agent', responsibility: 'Review ECG text and troponin context.' }, { name: 'Safety Reviewer', band_mention: '@Safety Reviewer', responsibility: 'Check the four explicit clinical safety boundaries.' }], collaboration_steps: [], message_receipts: [], audit_notes: ['Synthetic static demo data only.'] };
  if (path.endsWith('/export.md')) return staticDemoMarkdown('report');
  throw new Error(`Static demo does not implement ${method} ${path}`);
}

export function staticDemoMarkdown(kind = 'report') {
  if (kind === 'band') return '# Chest pain collaboration trace\n\nStatic synthetic demo trace with clinician safety review.\n';
  return '# Cardiology Chest Pain Triage Review Draft\n\nSynthetic static demo export. Clinical review is required.\n';
}
