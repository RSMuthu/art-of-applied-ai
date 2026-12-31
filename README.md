# The Art of Applied AI

25 chapters on LLMs, RAG, agents and AI system architecture. Each has short snippets that you can run and one example project. The examples use open models that run on your own machine.

This is the code for the book *The Art of Applied AI: A Practical Guide to LLMs, RAG, Agents, and AI System Architecture* by Muthu Kumaran R. The paths here are the ones that the book shows. When a page quotes `code/04_baseline.py` in chapter 5, the file is `chapters/05-prompt-engineering/code/04_baseline.py`. The book quotes its code from these files, so you run the same code that you read. The text of the book isn't in this repository.

## Quick start

You need [Ollama](https://ollama.com/download), [uv](https://docs.astral.sh/uv/) and a machine with 16 GB of memory.

```bash
ollama pull llama3.1:8b
ollama pull nomic-embed-text
git clone https://github.com/RSMuthu/art-of-applied-ai.git
cd art-of-applied-ai
uv sync
uv run chapters/05-prompt-engineering/code/01_first_call.py
```

It prints the model's answer, and below it the tokens and the seconds. Some chapters need one more group of packages or another model, and their `README.md` says which. `uv sync --all-groups` installs everything (about 2.3 GB).

Clone all of it, because some chapters read files from another one. Chapter 9, for example, searches the papers in the projects of chapters 10, 15, 17, 24 and 25. Models and datasets aren't in the repository. They're downloaded or trained on your machine, and the `README.md` of the chapter says how.

Next to each snippet is a `.out.txt` file with the output of a real run. Yours will have other words in it, because models don't repeat themselves exactly.

## Use another model

Every call reads its model from an environment variable and goes through [LiteLLM](https://docs.litellm.ai/), so you can run a chapter against a hosted model:

```bash
export COURSE_MODEL=anthropic/claude-haiku-5-5
export ANTHROPIC_API_KEY=...
```

`.env.example` lists the variables that all chapters share.

## Tests

```bash
make test       # offline
make test-llm   # calls the local model
```

## Contents

**Part I: How Models Work**

| Chapter | Project |
|---|---|
| [01. The Applied AI Workbench](chapters/01-applied-ai-workbench/README.md) | [`hello-llm`](chapters/01-applied-ai-workbench/project/README.md) |
| [02. Machine Learning Algorithms](chapters/02-machine-learning-algorithms/README.md) | [`ticket-priority`](chapters/02-machine-learning-algorithms/project/README.md) |
| [03. Neural Networks and Transformers](chapters/03-neural-networks-and-transformers/README.md) | [`tiny-gpt`](chapters/03-neural-networks-and-transformers/project/README.md) |
| [04. LLM Architecture](chapters/04-llm-architecture/README.md) | [`llm-xray`](chapters/04-llm-architecture/project/README.md) |

**Part II: Talking to Models**

| Chapter | Project |
|---|---|
| [05. Prompt Engineering, Optimization and Compression](chapters/05-prompt-engineering/README.md) | [`ticket-triage`](chapters/05-prompt-engineering/project/README.md) |
| [06. Structured Outputs and Tool Calling](chapters/06-structured-outputs-and-tool-calling/README.md) | [`expense-extractor`](chapters/06-structured-outputs-and-tool-calling/project/README.md) |
| [07. Context Engineering and Memory](chapters/07-context-engineering-and-memory/README.md) | [`memory-chat`](chapters/07-context-engineering-and-memory/project/README.md) |
| [08. Model Selection and Evaluation](chapters/08-model-selection-and-evaluation/README.md) | [`model-bakeoff`](chapters/08-model-selection-and-evaluation/project/README.md) |

**Part III: Knowledge**

| Chapter | Project |
|---|---|
| [09. Embeddings and Vector Search](chapters/09-embeddings-and-vector-search/README.md) | [`doc-search`](chapters/09-embeddings-and-vector-search/project/README.md) |
| [10. Retrieval-Augmented Generation](chapters/10-retrieval-augmented-generation/README.md) | [`policy-qa`](chapters/10-retrieval-augmented-generation/project/README.md) |
| [11. Fine-Tuning and Model Adaptation](chapters/11-fine-tuning-and-adaptation/README.md) | [`ticket-tuner`](chapters/11-fine-tuning-and-adaptation/project/README.md) |

**Part IV: From Workflows to Agents**

| Chapter | Project |
|---|---|
| [12. Workflow Automation](chapters/12-workflow-automation/README.md) | [`invoice-pipeline`](chapters/12-workflow-automation/project/README.md) |
| [13. Harness Engineering](chapters/13-harness-engineering/README.md) | [`guarded-agent`](chapters/13-harness-engineering/project/README.md) |
| [14. Loop Engineering](chapters/14-loop-engineering/README.md) | [`fix-until-green`](chapters/14-loop-engineering/project/README.md) |
| [15. Agent Orchestration](chapters/15-agent-orchestration/README.md) | [`research-desk`](chapters/15-agent-orchestration/project/README.md) |
| [16. Model Context Protocol](chapters/16-model-context-protocol/README.md) | [`ticket-mcp`](chapters/16-model-context-protocol/project/README.md) |
| [17. Multi-Agent Systems](chapters/17-multi-agent-systems/README.md) | [`due-diligence-crew`](chapters/17-multi-agent-systems/project/README.md) |
| [18. AI Agent Evaluation](chapters/18-agent-evaluation/README.md) | [`agent-evals`](chapters/18-agent-evaluation/project/README.md) |

**Part V: Beyond Text**

| Chapter | Project |
|---|---|
| [19. Multimodal AI](chapters/19-multimodal-ai/README.md) | [`screen-helper`](chapters/19-multimodal-ai/project/README.md) |

**Part VI: Production**

| Chapter | Project |
|---|---|
| [20. Model Deployment and Inference Optimization](chapters/20-model-deployment/README.md) | [`ai-gateway`](chapters/20-model-deployment/project/README.md) |
| [21. LLMOps](chapters/21-llmops/README.md) | [`triage-ops`](chapters/21-llmops/project/README.md) |
| [22. AI Security and Legal Risk](chapters/22-ai-security-and-legal-risk/README.md) | [`break-and-fix`](chapters/22-ai-security-and-legal-risk/project/README.md) |
| [23. AI Safety and Responsible AI](chapters/23-ai-safety/README.md) | [`safety-layer`](chapters/23-ai-safety/project/README.md) |

**Part VII: Architecture**

| Chapter | Project |
|---|---|
| [24. Agentic AI Architecture](chapters/24-agentic-ai-architecture/README.md) | [`support-platform-design`](chapters/24-agentic-ai-architecture/project/README.md) |
| [25. Capstone: Design, Build, Ship](chapters/25-capstone/README.md) | [`support-copilot`](chapters/25-capstone/project/README.md) |

## News and corrections

News about the book and corrections to its text are listed here. There are none so far.

The printed book shows links as numbers. [`links/first-edition`](links/first-edition/README.md) has them all, by chapter. The code that it quotes has the tag `first-edition`, so `git checkout first-edition` gives you the lines that you see on the page.

If a snippet doesn't run, or a page is wrong, open an [issue](https://github.com/RSMuthu/art-of-applied-ai/issues) with the name of the file and the error, or with the number of the page. The book quotes these files by line, so read [AGENTS.md](AGENTS.md) before you send a change.

## Licence

The code is under the [MIT licence](LICENSE), so you can use it in your own work, also in a product. The font in `assets/fonts` has the SIL Open Font License. The book isn't covered by either.
