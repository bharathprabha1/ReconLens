from __future__ import annotations

import os
from pathlib import Path

MODEL_PATH = Path(
    r"C:\Users\bhara\llama_models\Mistral-7B-Instruct"
    r"\mistral-7b-instruct-v0.2.Q4_K_M.gguf"
)

DEFAULT_GPU_LAYERS = 16
DEFAULT_CONTEXT_SIZE = 2048
DEFAULT_MAX_TOKENS = 350


class LocalMistralClient:
    """
    Local Mistral inference client for ReconLens.

    llama_cpp is imported lazily so the main ReconLens backend
    can run without requiring the GPU/LLM environment.
    """

    def __init__(
        self,
        model_path: str | Path = MODEL_PATH,
        n_ctx: int = DEFAULT_CONTEXT_SIZE,
        n_gpu_layers: int = DEFAULT_GPU_LAYERS,
    ) -> None:

        # IMPORTANT:
        # llama_cpp exists only in .llm-venv.
        try:
            from llama_cpp import Llama
        except ImportError as exc:
            raise RuntimeError(
                "llama_cpp is not installed in the current Python environment. "
                "Run Local Mistral using the .llm-venv environment."
            ) from exc

        self.model_path = Path(model_path)

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Mistral model not found: {self.model_path}"
            )

        env_gpu_layers = os.getenv("RECONLENS_GPU_LAYERS")

        if env_gpu_layers:
            try:
                n_gpu_layers = int(env_gpu_layers)
            except ValueError as exc:
                raise ValueError(
                    "RECONLENS_GPU_LAYERS must be an integer."
                ) from exc

        env_context = os.getenv("RECONLENS_CONTEXT_SIZE")

        if env_context:
            try:
                n_ctx = int(env_context)
            except ValueError as exc:
                raise ValueError(
                    "RECONLENS_CONTEXT_SIZE must be an integer."
                ) from exc

        if n_gpu_layers < 0:
            raise ValueError("n_gpu_layers cannot be negative.")

        if n_ctx <= 0:
            raise ValueError("n_ctx must be greater than zero.")

        self.n_gpu_layers = n_gpu_layers
        self.n_ctx = n_ctx

        print("Loading ReconLens Local Mistral...")
        print(f"Model: {self.model_path}")
        print(f"Context size: {self.n_ctx}")
        print(f"GPU layers: {self.n_gpu_layers}")

        self.llm = Llama(
            model_path=str(self.model_path),
            n_ctx=self.n_ctx,
            n_gpu_layers=self.n_gpu_layers,
            verbose=False,
        )

    def generate(
        self,
        prompt: str,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        temperature: float = 0.1,
    ) -> str:

        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        output = self.llm(
            prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            stop=["</s>", "[/INST]"],
        )

        return output["choices"][0]["text"].strip()