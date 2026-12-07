# SovereignGate

![SovereignGate](./thumbnail.svg)

> **An Azure-focused MVP for privacy-aware contract analysis.**
> Built for the Microsoft Agentathon (Track 3: Architect).

## Product design

SovereignGate brings deterministic privacy controls and policy-grounded model routing to contract analysis:

- The **Sentinel** receives raw document text and applies deterministic Presidio and custom contract recognizers. An in-memory request vault maps placeholders back to original values.
- The **Dispatcher** receives sanitized text only. Azure AI Search retrieves UK GDPR, Data Protection Act 2018, and EU Standard Contractual Clauses references alongside the organization's routing policy; document text is not sent to Search. The routing table selects a Foundry deployment aligned with the retrieved policy.
- The **Reconstructor** verifies model-output placeholders before restoring known values. Human review supports cases with unknown or malformed placeholders.

These components define a clear privilege flow in the current Python MVP: only the Sentinel handles raw input, while the Dispatcher works with sanitized text. Deterministic redaction keeps sensitive-data handling repeatable; the LLM adds value through classification and grounded analysis. Azure deployment can extend these logical boundaries with service identities and operational controls.

The Azure deployment path integrates Azure AI Content Safety Prompt Shields for sanitized prompts and OpenTelemetry tracing to Application Insights. The UI presents route, inference latency, token usage, and an estimated model cost.

## Requirement-to-section map

| Requirement | Where to verify it |
|---|---|
| Privilege boundaries and deterministic redaction | [Step 1: Sentinel](./NextStep.md#step-1-sentinel) |
| Policy retrieval and residency-aware routing | [Step 2: Dispatcher](./NextStep.md#step-2-dispatcher) |
| Placeholder integrity and human review | [Step 3: Reconstructor](./NextStep.md#step-3-reconstructor) |
| Traces, latency, token counts, routing, and cost | [Observability](./NextStep.md#observability) |
| Synthetic leakage evaluation and measured results | [Evaluation](./NextStep.md#evaluation) |
| Automated evaluation in pull-request CI | [CI gate](./NextStep.md#ci-gate) |
| Azure AI Content Safety Prompt Shields | [Prompt Shields](./NextStep.md#prompt-shields) |

## Quickstart

Use Python 3.11. Install runtime dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

Configure `.env` (do not commit credentials):

```dotenv
PROJECT_CONNECTION_STRING=https://<resource>.services.ai.azure.com/api/projects/<project>
DEPLOYMENT_NAME=gpt-5-mini
AZURE_SEARCH_ENDPOINT=https://<search-service>.search.windows.net
AZURE_SEARCH_INDEX=<policy-index>
AZURE_SEARCH_API_KEY=<optional-key-if-not-using-Azure-identity>
SOVEREIGN_ROUTING_TABLE={"UK_ONLY":{"deployment":"<uk-deployment>","region":"uk-south"},"EU_ONLY":{"deployment":"<eu-deployment>","region":"west-europe"}}
APPLICATIONINSIGHTS_CONNECTION_STRING=<application-insights-connection-string>
CONTENT_SAFETY_ENDPOINT=https://<content-safety-resource>.cognitiveservices.azure.com
CONTENT_SAFETY_API_KEY=<key>
INPUT_COST_PER_MILLION_TOKENS=<optional-deployment-price>
OUTPUT_COST_PER_MILLION_TOKENS=<optional-deployment-price>
MODEL_COST_CURRENCY=USD
```

The Search index contains `content`, `jurisdiction`, `allowed_regions`, and `source` fields. `allowed_regions` is a collection of region names, and `jurisdiction` identifies the applicable tier (for example `UK_ONLY`, `EU_ONLY`, or `ALL`). The sample corpus seeds an illustrative organization routing policy; adapt it to the deployment's approved regions and governance. Create or update the index with `python index_policy_docs.py`, then authenticate using Azure CLI or another supported Azure identity.

Run local deterministic tests and compare the old regex baseline with Presidio:

```bash
python -m unittest discover -s tests -v
python evaluate.py --gate presidio --output evaluation-results.json
```

The local evaluation checks for known synthetic values in outbound test payloads and compares the regex baseline with Presidio. It runs without a model call, making the result repeatable in development and CI. Foundry evaluators extend this assessment with model-assisted quality measures; see [evaluate_foundry.py](./evaluate_foundry.py) and [Evaluation](./NextStep.md#evaluation).

Latest synthetic run: 36 contracts (12 clean, 12 messy, 12 adversarial-style) and 144 planted sensitive values.

| Detector | Values leaked | Leakage rate | Vault values leaked |
|---|---:|---:|---:|
| Regex baseline | 73 / 144 | 50.69% | 0 / 71 |
| Presidio + custom recognizers | 0 / 144 | 0.00% | 0 / 144 |

The results establish a reproducible baseline for this synthetic suite. Evaluation improvements addressed regex misses and overly broad Presidio spans, and the report is available at [evaluation-results.json](./evaluation-results.json). The next validation step is to expand coverage with representative, approved contract data and model-quality evaluation.

The [GitHub Actions workflow](./.github/workflows/evaluation.yml) runs unit tests and the synthetic evaluation on pushes and pull requests, with a 10-minute job timeout to bound stalled dependency downloads. Foundry evaluators for groundedness, relevance, task adherence, and safety are available in [evaluate_foundry.py](./evaluate_foundry.py) for Azure-hosted evaluation; missing `azure-ai-evaluation` or `azure-identity` dependencies are reported when the configured evaluator is run.

Run the application:

```bash
az login
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

The routing layer aligns each request with the residency tier, Search policy evidence, and a matching Foundry deployment.

## Observability and cost

The Azure deployment uses OpenTelemetry spans for redaction, policy Search, Prompt Shields, inference, and placeholder integrity. Telemetry captures operational details such as redaction count, latency, token usage, routing, tool calls, and errors, without attaching document text or vault values. The UI presents inference latency and token counts, plus an estimated cost based on deployment token prices. These metrics support ongoing operational visibility and cost management.

## Architecture

See the detailed, evidence-oriented design and evaluation notes in [NextStep.md](./NextStep.md) and [architecture.svg](./architecture.svg).

![SovereignGate Azure deployment architecture](./architecture.svg)
