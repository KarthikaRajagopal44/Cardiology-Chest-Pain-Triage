# Cardiology Chest Pain Triage Workbench

A doctor-facing, human-in-the-loop prototype for organizing synthetic chest pain records. It preserves the existing React workbench, FastAPI + SQLite backend, deterministic extraction workflow, optional OpenAI Agents SDK refinement, and collaboration trace.

This is a software demonstration, not a medical device or autonomous clinical system. It does not diagnose, set triage disposition, give emergency actions, or recommend individualized treatment. All output is a draft for qualified clinical review. Sample case data is synthetic.

## Workflow and architecture

```text
Synthetic notes, ECG text, and laboratory snippets
  -> React clinician workbench
  -> FastAPI routes and SQLite case store
  -> deterministic symptom, ECG, and lab extraction
  -> optional OpenAI Agents SDK refinement
  -> clinician review, notes, and Markdown export
```

The deterministic workflow runs locally without model credentials. The optional SDK layer can use OpenAI or a compatible service. SQLite stores local case data. Four explicit safety categories block definitive diagnosis, triage disposition, emergency action instructions, and individualized treatment or dosing.

## Quickstart

From the repository root:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
uvicorn app.main:app --reload --port 8010
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the forwarded Vite port (5173) in Codespaces or `http://127.0.0.1:5173` locally. The Vite dev server proxies `/api` and `/health` to `http://127.0.0.1:8010`; browser requests are same-origin and do not need CORS configuration.

Click **Load sample case** to load the synthetic chest pain case. Review extracted symptom timing, ECG text, troponin context, cardiovascular risk clues, and missing information. Clinician review and Markdown export remain part of the workflow.

## Optional model refinement

Set an OpenAI API key for the default OpenAI endpoint:

```bash
export OPENAI_API_KEY='...'
```

For a compatible endpoint, set a base URL and API key. The Agents SDK uses its Chat Completions model adapter for compatible endpoints such as Google AI Studio's OpenAI-compatible API:

```bash
export OPENAI_BASE_URL='https://generativelanguage.googleapis.com/v1beta/openai/'
export OPENAI_API_KEY='your-google-ai-studio-key'
export OPENAI_MODEL='gemini-2.5-flash'
```

`LLM_BASE_URL` and `LLM_MODEL` are accepted aliases. `GEMINI_API_KEY` and `GOOGLE_API_KEY` are accepted as key aliases. Use a model name supported by the configured provider. Without credentials, deterministic local extraction remains available.

## Safety boundary

The API and Agents SDK guardrails explicitly block these four categories:

1. Definitive diagnosis, including confirming or ruling out myocardial infarction.
2. Triage disposition, including deciding whether someone can wait, go home, or needs admission.
3. Emergency action instructions or resuscitation steps.
4. Individualized treatment, medication selection, or dosing.

The workbench organizes source information and missing fields for clinicians. It does not interpret an ECG tracing, infer an assay-specific troponin threshold, or replace local clinical protocols. Chest pain may require urgent clinical assessment; the treating team determines next steps.

## Verification

```bash
cd backend
python -m pytest
cd ../frontend
npm run build
```

The frontend build creates the production React bundle. Backend tests cover the API, deterministic ECG/lab extraction, safety checks, and optional SDK setup.

## License

MIT. See [LICENSE](LICENSE).
