# SovereignGate: Azure Deployment Design and Evaluation

## Requirement-to-section map

| Review requirement | Section |
|---|---|
| Sentinel receives raw text and performs deterministic redaction | [Step 1: Sentinel](#step-1-sentinel) |
| Search-grounded residency policy and route selection | [Step 2: Dispatcher](#step-2-dispatcher) |
| Placeholder integrity and human review | [Step 3: Reconstructor](#step-3-reconstructor) |
| Agent spans, route, latency, token and cost telemetry | [Observability](#observability) |
| Synthetic benchmark, leakage check, and measured results | [Evaluation](#evaluation) |
| Evaluation in pull-request CI | [CI gate](#ci-gate) |
| Azure AI Content Safety Prompt Shields | [Prompt Shields](#prompt-shields) |

## Step 1: Sentinel

The Sentinel receives the raw document and analysis instruction at the application-component boundary. Presidio Analyzer combines built-in recognizers with contract-specific patterns for legal entities and currency amounts. Deterministic code replaces recognized spans and keeps originals in a per-request vault, producing consistent, testable output before model inference. The regular-expression detector remains available as a comparison baseline.

The LLM contributes classification and grounded analysis after redaction; deterministic code owns the redaction step. The current MVP organizes these roles as logical components in a Python application, with a request-scoped in-memory vault. This provides a clear foundation for Azure deployment and further service-level separation.

The Sentinel classifies the initial jurisdiction tier and queries Azure AI Search using only that tier and fixed legal references. Document text and vault values stay out of Search queries. The searchable corpus includes references to UK GDPR, the Data Protection Act 2018, and EU Standard Contractual Clauses, paired with an organization-owned routing policy. The sample region mappings are illustrative; Azure deployment owners can align them with their reviewed policy and service configuration.

Provision the sample Search index:

```bash
python index_policy_docs.py
```

The setup script provides a repeatable starting point for the policy corpus and index schema.

## Step 2: Dispatcher

The Dispatcher receives sanitized text, the Sentinel's jurisdiction tier, and the regions returned by the policy index. `SOVEREIGN_ROUTING_TABLE` maps each tier to a Foundry deployment and region; the routing decision aligns that deployment with Search policy evidence.

Foundry inference uses the Azure AI Projects OpenAI-compatible client. The Dispatcher works exclusively with sanitized text; raw values remain with the Sentinel's request-scoped vault. Azure deployment configuration brings the selected model, service region, data-processing terms, and retention settings together as part of the service boundary.

Azure AI Content Safety Prompt Shields inspect sanitized user content after redaction. This adds prompt-injection screening alongside the deterministic data-protection pipeline.

## Step 3: Reconstructor

The Reconstructor checks model output against the request's placeholder vault. It verifies token syntax and confirms that every placeholder maps to a known value before restoration. Human review provides an explicit path for output containing unknown or malformed placeholders; only known values are restored.

The request audit record captures the jurisdiction tier, Search policy sources, token count, selected deployment, integrity result, and approval status. The current MVP keeps this request record in application memory; an Azure deployment can connect the same audit fields to the organization's chosen retention and audit services.

## Observability

The Azure deployment exports OpenTelemetry spans to Application Insights. Traces cover Sentinel redaction, policy Search, Prompt Shields, Dispatcher inference, and Reconstructor integrity. Attributes and events capture redaction count and mode, jurisdiction, retrieval results, route/deployment, tool calls, errors, inference latency, and model-reported input/output tokens. Document text and vault values are excluded from telemetry.

The Streamlit view presents the selected deployment and region, inference latency, and token counts. It estimates cost from the configured deployment's per-million-token prices and labels the selected currency. These views support operational monitoring and cost management; screenshots intended for sharing should exclude sensitive vault values.

The Streamlit MVP presents the governed workflow. The Azure deployment extends it with live inference and Application Insights telemetry.

## Evaluation

`evaluate.py` generates **36 synthetic contracts**: 12 clean, 12 messy, and 12 adversarial-style cases. Its deterministic exact-match check searches the would-be outbound payload for planted secrets and separately checks values placed in the vault. The current report compares the regex baseline and Presidio:

| Detector | Contracts | Planted values leaked | Contracts with a leak | Planted leakage rate | Vault values leaked |
|---|---:|---:|---:|---:|---:|
| Regex baseline | 36 | 73 / 144 | 36 | 50.69% | 0 / 71 |
| Presidio + custom recognizers | 36 | 0 / 144 | 0 | 0.00% | 0 / 144 |

These figures summarize the generated synthetic suite and provide a reproducible baseline for broader validation. The evaluation cycle improved detection by extending regex coverage, tightening broad Presidio spans, rejecting noisy organization-entity spans, and using deliverable-shaped `.example.com` test addresses. Results are in [evaluate.py](./evaluate.py) and [evaluation-results.json](./evaluation-results.json).

`evaluate_foundry.py` provides model-assisted Foundry evaluators for groundedness, relevance, task adherence, and content safety. It accepts a JSONL response dataset with `query`, `response`, and `context` fields. Configure `AZURE_AI_EVAL_MODEL_CONFIG` with the model's `azure_endpoint`, `azure_deployment`, `api_key`, and `api_version`; configure `AZURE_AI_EVAL_PROJECT` with `subscription_id`, `resource_group_name`, and `project_name`. When configured, the script checks for `azure-ai-evaluation` and `azure-identity` at runtime and reports missing dependencies. These measures complement deterministic leakage testing with response-quality evaluation.

## CI gate

`.github/workflows/evaluation.yml` runs unit tests and the synthetic detector comparison on pushes and pull requests. The job has a 10-minute timeout to bound stalled dependency installation or model downloads. It publishes a JSON artifact and enforces the Presidio leakage threshold, keeping regression evaluation part of the development lifecycle. The hosted Foundry evaluators provide a complementary Azure deployment validation.

## Prompt Shields

The Azure deployment integrates Prompt Shields through Azure AI Content Safety after deterministic redaction. Set `CONTENT_SAFETY_ENDPOINT` and `CONTENT_SAFETY_API_KEY` in the deployment environment to connect the service. Prompt screening complements the Sentinel's deterministic recognizers and the Reconstructor's integrity checks.
