#!/usr/bin/env python3
"""
OpenAI-Compatible Local Server for Qwen3-8B-AWQ.

Serves an OpenAI-compatible /v1/chat/completions endpoint for local testing
on AMD GPU / CPU, and acts as a drop-in replacement for vLLM before moving to
an NVIDIA server.

Usage:
    python serve_local.py [--model_path /path/to/Qwen3-8B-AWQ] [--port 8000] [--enable_thinking]
"""

import argparse
import os
import sys
import time
import uuid
from typing import Any, Dict, List, Optional

try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
except ImportError as e:
    print(f"Error importing torch or transformers: {e}")
    print("Please install requirements: pip install torch transformers autoawq")
    sys.exit(1)

try:
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel, Field
    import uvicorn
except ImportError:
    print("FastAPI or Uvicorn not installed. Please install: pip install fastapi uvicorn")
    sys.exit(1)


# Command-line / Environment configuration
DEFAULT_MODEL_PATH = os.environ.get(
    "MODEL_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "Qwen3-8B-AWQ"),
)

app = FastAPI(title="Qwen3-8B Local OpenAI-Compatible Server")

# Global state
tokenizer = None
model = None
model_name = "Qwen3-8B-AWQ"
global_enable_thinking = False


class ChatMessage(BaseModel):
    role: str
    content: str


try:
    from pydantic import ConfigDict
    has_config_dict = True
except ImportError:
    has_config_dict = False


class ChatCompletionRequest(BaseModel):
    model: Optional[str] = "Qwen3-8B-AWQ"
    messages: List[ChatMessage]
    max_tokens: Optional[int] = Field(default=1024, alias="max_new_tokens")
    temperature: Optional[float] = 0.7
    top_p: Optional[float] = 0.95
    n: Optional[int] = 1
    stream: Optional[bool] = False
    enable_thinking: Optional[bool] = None

    if has_config_dict:
        model_config = ConfigDict(populate_by_name=True)
    else:
        class Config:
            allow_population_by_field_name = True


def load_model(model_path: str, device: str = "auto"):
    global tokenizer, model, model_name
    print(f"Loading tokenizer from: {model_path}")
    tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)

    is_rocm = getattr(torch.version, "hip", None) is not None
    gpu_available = torch.cuda.is_available()
    print(f"Hardware detection: GPU Available={gpu_available}, ROCm/HIP={is_rocm}")
    if gpu_available:
        print(f"Detected GPU device: {torch.cuda.get_device_name(0)}")
    else:
        print("NOTE: PyTorch does not detect a GPU currently (torch.cuda.is_available() is False).")
        print("      For AMD GPUs (e.g. Radeon 9070 XT), install PyTorch with ROCm:")
        print("      pip install torch torchvision --index-url https://download.pytorch.org/whl/rocm6.3")

    print(f"Loading model from: {model_path} (device_map={device})...")
    try:
        model = AutoModelForCausalLM.from_pretrained(
            model_path,
            device_map=device,
            trust_remote_code=True,
        )
        print("Model loaded successfully!")
    except Exception as e:
        print(f"Failed to load with device_map='{device}': {e}")
        print("Attempting fallback loading on CPU...")
        model = AutoModelForCausalLM.from_pretrained(
            model_path,
            device_map="cpu",
            trust_remote_code=True,
        )
        print("Model loaded successfully on CPU fallback!")


@app.get("/health")
def health():
    return {
        "status": "ready" if model is not None else "loading",
        "model": model_name,
        "cuda_available": torch.cuda.is_available(),
        "device": str(model.device) if model is not None else "none",
        "hip_version": getattr(torch.version, "hip", None),
    }


@app.get("/v1/models")
def list_models():
    return {
        "object": "list",
        "data": [
            {
                "id": model_name,
                "object": "model",
                "created": int(time.time()),
                "owned_by": "local",
            }
        ],
    }


@app.post("/v1/chat/completions")
def create_chat_completion(request: ChatCompletionRequest):
    if model is None or tokenizer is None:
        raise HTTPException(status_code=503, detail="Model is not loaded yet")

    thinking_flag = (
        request.enable_thinking
        if request.enable_thinking is not None
        else global_enable_thinking
    )

    formatted_messages = [
        {"role": m.role, "content": m.content} for m in request.messages
    ]

    try:
        prompt_text = tokenizer.apply_chat_template(
            formatted_messages,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=thinking_flag,
        )
    except Exception:
        # Fallback if tokenizer chat template does not support enable_thinking arg
        prompt_text = tokenizer.apply_chat_template(
            formatted_messages,
            tokenize=False,
            add_generation_prompt=True,
        )

    inputs = tokenizer([prompt_text], return_tensors="pt").to(model.device)
    prompt_tokens = inputs.input_ids.shape[1]

    num_samples = max(1, request.n or 1)
    choices = []
    total_completion_tokens = 0

    temperature = request.temperature if request.temperature is not None else 0.7
    do_sample = temperature > 0.0

    for i in range(num_samples):
        try:
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=request.max_tokens or 1024,
                    temperature=max(temperature, 0.01) if do_sample else None,
                    top_p=request.top_p if do_sample else None,
                    do_sample=do_sample,
                    pad_token_id=tokenizer.eos_token_id,
                )
        except Exception as gen_err:
            print(f"[!] Generation error: {gen_err}")
            raise HTTPException(
                status_code=500,
                detail=(
                    f"Model generation failed: {gen_err}. "
                    "If using an AMD GPU (e.g. Radeon 9070 XT), verify PyTorch with ROCm is installed "
                    "and ROCm environment variables are set (e.g. HSA_OVERRIDE_GFX_VERSION)."
                ),
            )

        gen_tokens = outputs[0][prompt_tokens:].tolist()
        total_completion_tokens += len(gen_tokens)
        decoded_output = tokenizer.decode(gen_tokens, skip_special_tokens=True).strip()

        # Separate reasoning content if thinking was enabled
        reasoning_content = None
        content = decoded_output
        if "</think>" in decoded_output:
            parts = decoded_output.split("</think>")
            reasoning_content = parts[0].replace("<think>", "").strip()
            content = parts[-1].strip()

        choice_dict = {
            "index": i,
            "message": {
                "role": "assistant",
                "content": content,
            },
            "finish_reason": "stop",
        }
        if reasoning_content:
            choice_dict["message"]["reasoning_content"] = reasoning_content

        choices.append(choice_dict)

    req_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
    return {
        "id": req_id,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": request.model or model_name,
        "choices": choices,
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": total_completion_tokens,
            "total_tokens": prompt_tokens + total_completion_tokens,
        },
    }


def main():
    global global_enable_thinking, model_name
    parser = argparse.ArgumentParser(description="Qwen3-8B-AWQ Local OpenAI-Compatible Server")
    parser.add_argument(
        "--model_path",
        type=str,
        default=DEFAULT_MODEL_PATH,
        help="Path to local Qwen3-8B-AWQ weights directory",
    )
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host address")
    parser.add_argument(
        "--device",
        type=str,
        default="auto",
        help="Device to load model on ('auto', 'cuda', 'cpu')",
    )
    parser.add_argument(
        "--enable_thinking",
        action="store_true",
        help="Enable Qwen3 thinking/reasoning mode by default (Default: False for clean Agentless output)",
    )
    args = parser.parse_args()

    global_enable_thinking = args.enable_thinking
    model_name = os.path.basename(os.path.normpath(args.model_path))

    load_model(args.model_path, device=args.device)

    print(f"\n=======================================================")
    print(f" Qwen3-8B-AWQ server running at http://{args.host}:{args.port}")
    print(f" Default Thinking Mode: {global_enable_thinking}")
    print(f" OpenAI Base URL: http://localhost:{args.port}/v1")
    print(f"=======================================================\n")

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
