# 11. Fine-Tuning and Model Adaptation

## Set up

`uv sync --group finetuning` and `ollama pull llama3.1:8b`. You need a Mac with Apple's chip and 8 GB of memory. The first run downloads Llama 3.2 1B (713 MB, Llama 3.2 Community License). On a machine with an NVIDIA card, take `backend: mlx` out of `triage.yaml` and set `COURSE_TUNE` to weights that fit.

The trained models aren't in this repository. Run `05_train.py`, `06_second_round.py` and `08_into_ollama.py` in this order, because `09_wrong_template.py` and `10_forgot.py` use what they make.

Run the snippets from this folder:

```bash
cd chapters/11-fine-tuning-and-adaptation
uv run code/01_prompt_first.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_prompt_first.py`](code/01_prompt_first.py) | The same exam for a large and a small model, before anybody trains anything. |
| [`02_make_data.py`](code/02_make_data.py) | A large model writes the exercises for the small one. |
| [`03_clean_data.py`](code/03_clean_data.py) | Throw away the bad exercises before the small model learns from them. |
| [`04_lora_by_hand.py`](code/04_lora_by_hand.py) | LoRA by hand: freeze the large matrix, and learn two thin ones next to it. |
| [`05_train.py`](code/05_train.py) | The same with soup-cli: one YAML file, one command. And then the exam. |
| [`06_second_round.py`](code/06_second_round.py) | The exam says no. So we compare our exercises with real tickets, and write others. |
| [`07_how_many.py`](code/07_how_many.py) | How many exercises are enough? And what if the model has only one thing to decide? |
| [`08_into_ollama.py`](code/08_into_ollama.py) | Melt the adapter into the model, give it to Ollama, and compare it there. |
| [`09_wrong_template.py`](code/09_wrong_template.py) | The same weights with another template. What does the model see now? |
| [`10_forgot.py`](code/10_forgot.py) | It's good at tickets now. What has it forgotten? |
| [`11_parrot.py`](code/11_parrot.py) | Eight letters, sixty times over. What does the model learn from that? |
| [`12_prefer.py`](code/12_prefer.py) | Which of two answers is better? Learn from pairs, and stop promising things. |
| [`13_licence.py`](code/13_licence.py) | May we ship it? What do the licences of the ingredients ask for? |
| [`14_ticket_tuner.py`](code/14_ticket_tuner.py) | The whole way with one command, and once more with another date. |
| [`15_another_day.py`](code/15_another_day.py) | The same recipe on another day. Why is it another model, and how do we stop that? |
| [`16_ollama_again.py`](code/16_ollama_again.py) | Seven trainings in Ollama. What do 4 bits cost, and what do the marks from memory? |
| [`small.py`](code/small.py) | What this chapter's snippets share: the exam, the small model and the score. |

## Project

[`ticket-tuner`](project/README.md)
