from __future__ import annotations

import json
import os
import sys


MODEL_PATH = os.environ.get(
    "RECONLENS_MODEL_PATH",
    r"C:\Users\bhara\llama_models\Mistral-7B-Instruct\mistral-7b-instruct-v0.2.Q4_K_M.gguf",
)

GPU_LAYERS = int(
    os.environ.get(
        "RECONLENS_GPU_LAYERS",
        "16",
    )
)

CONTEXT_SIZE = int(
    os.environ.get(
        "RECONLENS_CONTEXT_SIZE",
        "2048",
    )
)


def build_prompt(data: dict) -> str:
    exception = data.get("exception", {})
    investigation = data.get("investigation", {})
    evidence = data.get("evidence", {})

    return f"""<s>[INST]
You are ReconLens, an explainable AI finance investigation assistant.

Your job is to explain a financial reconciliation exception using ONLY the evidence supplied below.

Do NOT invent transactions, fees, policies, causes, dates, amounts, or references.

The deterministic reconciliation engine is authoritative.
AI must explain the evidence, not override it.

Exception:
{json.dumps(exception, indent=2, default=str)}

Deterministic investigation:
{json.dumps(investigation, indent=2, default=str)}

Evidence:
{json.dumps(evidence, indent=2, default=str)}

Provide a concise investigation in this exact structure:

ROOT CAUSE:
Explain the most likely reason for the exception based only on the evidence.

EVIDENCE INTERPRETATION:
Explain what the strongest evidence and candidate records indicate.

NEXT INVESTIGATION:
State what a finance operator should verify before approving or rejecting the resolution.

Keep the response concise and factual.
Do not make the financial decision.
[/INST]"""


def main() -> None:
    try:
        from llama_cpp import Llama

        raw = sys.stdin.read()

        if not raw:
            print(
                json.dumps(
                    {
                        "error": "No investigation payload received."
                    }
                )
            )
            return

        data = json.loads(raw)

        if not os.path.exists(MODEL_PATH):
            print(
                json.dumps(
                    {
                        "error": (
                            "Mistral model not found at: "
                            + MODEL_PATH
                        )
                    }
                )
            )
            return

        llm = Llama(
            model_path=MODEL_PATH,
            n_ctx=CONTEXT_SIZE,
            n_gpu_layers=GPU_LAYERS,
            verbose=False,
        )

        prompt = build_prompt(data)

        output = llm(
            prompt,
            max_tokens=350,
            temperature=0.1,
            top_p=0.9,
            stop=[
                "</s>",
                "[/INST]",
            ],
        )

        text = (
            output.get("choices", [{}])[0]
            .get("text", "")
            .strip()
        )

        print(
            json.dumps(
                {
                    "ai_explanation": text,
                    "model": "Mistral-7B-Instruct",
                    "mode": "local",
                    "gpu_layers": GPU_LAYERS,
                }
            )
        )

    except Exception as exc:
        print(
            json.dumps(
                {
                    "error": f"Local Mistral error: {exc}"
                }
            )
        )


if __name__ == "__main__":
    main()
