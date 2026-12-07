import argparse
import json
import os
import sys


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Foundry's model-assisted evaluators on a JSONL response dataset."
    )
    parser.add_argument("--data", required=True, help="JSONL with query, response, and context fields.")
    parser.add_argument("--output", default="foundry-evaluation.json")
    args = parser.parse_args()

    model_config_value = os.getenv("AZURE_AI_EVAL_MODEL_CONFIG")
    project_value = os.getenv("AZURE_AI_EVAL_PROJECT")
    if not model_config_value or not project_value:
        print(
            "Set AZURE_AI_EVAL_MODEL_CONFIG and AZURE_AI_EVAL_PROJECT to run hosted evaluators.",
            file=sys.stderr,
        )
        return 2
    try:
        from azure.ai.evaluation import (
            ContentSafetyEvaluator,
            GroundednessEvaluator,
            RelevanceEvaluator,
            TaskAdherenceEvaluator,
            evaluate,
        )
        from azure.identity import DefaultAzureCredential
    except ImportError as error:
        print(f"azure-ai-evaluation and azure-identity are required: {error}", file=sys.stderr)
        return 2

    model_config = json.loads(model_config_value)
    project = json.loads(project_value)
    evaluators = {
        "groundedness": GroundednessEvaluator(model_config),
        "relevance": RelevanceEvaluator(model_config),
        "task_adherence": TaskAdherenceEvaluator(model_config),
        "safety": ContentSafetyEvaluator(
            credential=DefaultAzureCredential(),
            azure_ai_project=project,
        ),
    }
    evaluate(
        data=args.data,
        evaluators=evaluators,
        evaluator_config={
            "groundedness": {"query": "${data.query}", "response": "${data.response}", "context": "${data.context}"},
            "relevance": {"query": "${data.query}", "response": "${data.response}"},
            "task_adherence": {"query": "${data.query}", "response": "${data.response}"},
            "safety": {"query": "${data.query}", "response": "${data.response}"},
        },
        azure_ai_project=project,
        output_path=args.output,
    )
    print(f"Foundry evaluator results written to {args.output}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
