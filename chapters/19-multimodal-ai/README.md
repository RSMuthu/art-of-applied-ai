# 19. Multimodal AI

## Set up

`uv sync --group multimodal --group voice`, `ollama pull llama3.1:8b` and `ollama pull qwen3-vl:4b` (3.3 GB). Whisper `base` (about 145 MB) and the Kokoro voice (about 350 MB) are downloaded on the first run of `09_whisper.py` and `11_speak.py`.

Run the snippets from this folder:

```bash
cd chapters/19-multimodal-ai
uv run code/01_patches.py
```

## Snippets

Each `code/NN_name.out.txt` holds the output of a real run.

| File | What it does |
|---|---|
| [`01_patches.py`](code/01_patches.py) | How a picture becomes tokens, and what they cost. |
| [`02_too_small.py`](code/02_too_small.py) | How small may a picture get, until the model reads something that isn't there? |
| [`03_flat_or_table.py`](code/03_flat_or_table.py) | A price list with three columns. The same words, once flat and once as a table. |
| [`04_does_it_add_up.py`](code/04_does_it_add_up.py) | Receipts, clear and blurred. The model reads them, and a sum finds its mistakes. |
| [`05_read_a_screen.py`](code/05_read_a_screen.py) | A colleague sends a screenshot. What does a model on our laptop read there? |
| [`06_whats_on_it.py`](code/06_whats_on_it.py) | A screenshot shows more than its sender thinks. Cover it before it leaves. |
| [`07_a_picture_of_sound.py`](code/07_a_picture_of_sound.py) | A sentence as numbers, and then as a picture. That's what a speech model gets. |
| [`08_eight_questions.py`](code/08_eight_questions.py) | Understands eight questions without any training, as they did in the 1970s. |
| [`09_whisper.py`](code/09_whisper.py) | Whisper on a laptop: what does it hear in a quiet room, in noise, and in silence? |
| [`10_when_is_it_over.py`](code/10_when_is_it_over.py) | When has somebody finished speaking? Loudness and a little patience. |
| [`11_speak.py`](code/11_speak.py) | How long does a computer need to say something, and when is the first word there? |
| [`12_first_sound.py`](code/12_first_sound.py) | You ask something out loud. How long is it quiet, and where does the time go? |
| [`pages.py`](code/pages.py) | Pages that we draw ourselves, so we know every word on them and where it is. |
| [`sound.py`](code/sound.py) | A voice for our experiments, and the picture that a computer makes of a sound. |

## Project

[`screen-helper`](project/README.md)
