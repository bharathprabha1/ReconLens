import pytest


@pytest.mark.llm
def test_mistral_gpu_inference():
    from llama_cpp import Llama

    model_path = (
        r"C:\Users\bhara\llama_models\Mistral-7B-Instruct"
        r"\mistral-7b-instruct-v0.2.Q4_K_M.gguf"
    )

    llm = Llama(
        model_path=model_path,
        n_ctx=2048,
        n_gpu_layers=16,
        verbose=False,
    )

    output = llm(
        "Explain financial reconciliation in one sentence.",
        max_tokens=50,
        temperature=0.1,
    )

    text = output["choices"][0]["text"].strip()

    assert text