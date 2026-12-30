import subprocess
import sys
from pathlib import Path

import pytest
from llm_xray.__main__ import memory_gb, shape, speeds

PROJECT = Path(__file__).resolve().parents[1]
LLAMA = {"general.architecture": "llama", "llama.block_count": 32,
         "llama.attention.head_count": 32, "llama.attention.head_count_kv": 8,
         "llama.embedding_length": 4096}


def test_memory_matches_llama_by_hand():
    assert shape(LLAMA) == {"layers": 32, "kv_heads": 8, "head_size": 128}
    weights, cache = memory_gb(8.03e9, 16, 131072, **shape(LLAMA))
    assert weights == pytest.approx(16.06) and cache == pytest.approx(17.18, abs=0.01)


def test_cached_tokens_do_not_count_as_reading_speed():
    reply = {"prompt_eval_count": 1000, "prompt_eval_cached_count": 900,
             "prompt_eval_duration": 5e8, "eval_count": 30, "eval_duration": 1e9}
    assert speeds(reply) == (200, 30, 0.5)


def xray(*args, **env):
    return subprocess.run([sys.executable, "-m", "llm_xray", *args], cwd=PROJECT,
                          env={"PATH": "", **env}, capture_output=True, text=True)


def test_a_dead_server_gives_one_line():
    out = xray("tokens", "hi", OLLAMA_API_BASE="http://127.0.0.1:9")
    assert out.returncode == 1 and "didn't answer" in out.stderr
    assert "Traceback" not in out.stderr


@pytest.mark.llm
@pytest.mark.parametrize("args", [
    ("tokens",), ("speed", "--lines", "10"), ("sampling", "--times", "2"), ("memory",)])
def test_commands_run(args):
    out = xray(*args)
    assert out.returncode == 0, out.stderr
    assert len(out.stdout.splitlines()) >= 2
