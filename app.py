import os
import uuid

import streamlit as st
from dotenv import load_dotenv

from main import (
    AzurePolicySearch,
    ComplianceSentinel,
    PromptShield,
    ReconstructorAudit,
    SovereignDispatcher,
    configure_tracing,
)

load_dotenv()
configure_tracing()

st.set_page_config(
    page_title="SovereignGate | Enterprise LLM Governance",
    page_icon="🛡️",
    layout="wide",
)


@st.cache_resource
def get_foundry_client():
    from azure.ai.projects import AIProjectClient
    from azure.identity import AzureCliCredential

    endpoint = os.getenv("PROJECT_CONNECTION_STRING")
    if not endpoint:
        raise RuntimeError("PROJECT_CONNECTION_STRING is required.")
    return AIProjectClient(endpoint=endpoint, credential=AzureCliCredential())


@st.cache_resource
def get_policy_search():
    return AzurePolicySearch.from_environment()


st.title("🛡️ SovereignGate")
st.caption("Privacy-aware contract analysis with residency-aligned Azure AI routing")

with st.sidebar:
    st.header("Azure deployment integrations")
    st.markdown(f"**Configured default deployment:** `{os.getenv('DEPLOYMENT_NAME', 'gpt-5-mini')}`")
    st.markdown("**Application Insights:** " + (
        "configured" if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
        else "OpenTelemetry integration"
    ))
    st.markdown("**Azure AI Search policy index:** " + (
        "configured" if os.getenv("AZURE_SEARCH_ENDPOINT") and os.getenv("AZURE_SEARCH_INDEX")
        else "policy-grounded routing integration"
    ))
    st.markdown("**Prompt Shields:** " + (
        "configured" if os.getenv("CONTENT_SAFETY_ENDPOINT")
        else "Azure AI Content Safety integration"
    ))
    st.caption(
        "The MVP defines Sentinel, Dispatcher, and Reconstructor as distinct logical roles "
        "for Azure deployment."
    )
    st.divider()
    instruction_input = st.text_area(
        "Analysis instruction",
        value="Summarize the core financial obligations, liabilities, and legal jurisdiction.",
    )

default_contract = """This Master Services Agreement is entered into by Contoso Ltd and Fabrikam Inc.
The Client agrees to remit a total project fee of £250,000 to accounts@fabrikam.com.
Any dispute or claim arising out of this Agreement shall be governed by the laws of England and Wales under UK GDPR and the Data Protection Act 2018."""
raw_contract = st.text_area("Raw contract / document input:", value=default_contract, height=140)

if st.button("Run governed pipeline", type="primary"):
    try:
        separator = f"\n\n__SOVEREIGNGATE_BOUNDARY_{uuid.uuid4().hex}__\n\n"
        combined_request = f"{raw_contract}{separator}{instruction_input}"
        shield = PromptShield.from_environment()
        sentinel = ComplianceSentinel(mode="presidio")
        sanitized_request, vault, _ = sentinel.sanitize(combined_request)
        sanitized_text, sanitized_instruction = sanitized_request.split(separator, maxsplit=1)
        if shield:
            shield.check(sanitized_request)
        policy_search = get_policy_search()
        tier, allowed_regions = sentinel.decide_residency(raw_contract, policy_search)
        client = get_foundry_client()
        dispatcher = SovereignDispatcher(client)

        with st.spinner("Dispatching sanitized text to a policy-approved Foundry deployment..."):
            raw_response = dispatcher.dispatch(
                sanitized_text,
                tier,
                sanitized_instruction,
                allowed_regions=allowed_regions,
            )
        reconstructed = ReconstructorAudit().restore_and_log(
            raw_response,
            vault,
            tier,
            deployment=dispatcher.last_metrics["deployment"],
            policy_sources=policy_search.last_sources,
        )
        st.session_state["pipeline_result"] = {
            "sanitized": sanitized_text,
            "tier": tier,
            "allowed_regions": allowed_regions,
            "policy_sources": policy_search.last_sources,
            "raw_response": raw_response,
            "vault": vault,
            "reconstructed": reconstructed,
            "metrics": dispatcher.last_metrics,
        }
        st.session_state.pop("pipeline_error", None)
    except Exception as error:
        st.session_state["pipeline_error"] = str(error)
        st.session_state.pop("pipeline_result", None)

if st.session_state.get("pipeline_error"):
    st.error(f"Execution blocked or failed: {st.session_state['pipeline_error']}")

result = st.session_state.get("pipeline_result")
if result:
    left, right = st.columns(2)
    with left:
        st.subheader("1. Sentinel: local redaction and policy evidence")
        st.info(
            f"Policy: **{result['tier']}** | Search-approved regions: "
            f"**{', '.join(result['allowed_regions'])}**"
        )
        st.caption(
            "Policy references: "
            + ", ".join(
                f"[{source['id']}]({source['source']})"
                for source in result["policy_sources"]
            )
        )
        st.text_area(
            "Sanitized payload",
            value=result["sanitized"],
            height=180,
            disabled=True,
        )
        with st.expander("Ephemeral value vault (sensitive)"):
            st.warning("Contains original request values; keep this panel within authorized review.")
            st.json(result["vault"])

    with right:
        st.subheader("2. Dispatcher: output and route")
        st.write(f"Deployment: `{result['metrics']['deployment']}`")
        st.write(f"Region: `{result['metrics']['region']}`")
        with st.expander("Raw model output"):
            st.write(result["raw_response"])
        metrics = result["metrics"]
        metric_columns = st.columns(3)
        metric_columns[0].metric("Latency", f"{metrics['latency_ms']} ms")
        metric_columns[1].metric("Input tokens", metrics["input_tokens"] or "n/a")
        metric_columns[2].metric("Output tokens", metrics["output_tokens"] or "n/a")

        prompt_price = os.getenv("INPUT_COST_PER_MILLION_TOKENS")
        completion_price = os.getenv("OUTPUT_COST_PER_MILLION_TOKENS")
        if (
            prompt_price
            and completion_price
            and metrics["input_tokens"] is not None
            and metrics["output_tokens"] is not None
        ):
            try:
                cost = (
                    metrics["input_tokens"] * float(prompt_price)
                    + metrics["output_tokens"] * float(completion_price)
                ) / 1_000_000
            except ValueError:
                st.error("Configured token prices must be numeric.")
            else:
                currency = os.getenv("MODEL_COST_CURRENCY", "USD").upper()
                st.metric("Estimated model cost", f"{currency} {cost:.6f}")
        else:
            st.caption("Add this deployment's per-million-token prices to view a cost estimate.")

        delivery = result["reconstructed"]
        if delivery["audit"]["status"] == "REVIEW_REQUIRED":
            st.warning(
                "Integrity review is required before delivery. "
                f"Unknown placeholders: {delivery['audit']['unknown_placeholders']}; "
                f"malformed: {delivery['audit']['malformed_placeholders']}"
            )
            with st.form("integrity_review"):
                approved = st.checkbox(
                    "I reviewed the model output and approve delivery with unresolved placeholders."
                )
                submitted = st.form_submit_button("Approve reviewed output")
            if submitted:
                if not approved:
                    st.error("Select the approval checkbox before delivery.")
                else:
                    result["reconstructed"] = ReconstructorAudit().restore_and_log(
                        result["raw_response"],
                        result["vault"],
                        result["tier"],
                        deployment=metrics["deployment"],
                        approved=True,
                        policy_sources=result["policy_sources"],
                    )
                    st.session_state["pipeline_result"] = result
                    st.rerun()
        else:
            st.success("Reconstructed output")
            st.write(delivery["result"])
            with st.expander("Compliance audit record"):
                st.json(delivery["audit"])
