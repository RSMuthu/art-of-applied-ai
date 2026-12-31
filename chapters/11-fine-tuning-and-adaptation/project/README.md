# ticket-tuner

Teaches a small model one narrow job, with one command. A large model writes the exercises, a second reader throws the bad ones away, soup-cli trains, and a gate decides if the new model may go out.

| File | What it does |
|---|---|
| `triage/job.toml` | The job: labels, topics, everyday requests, the settings for the training, and the gate |
| `triage/exam.jsonl` | 40 tickets with their right label. Nobody learns from them |
| `ticket_tuner/steps.py` | Write, clean, train, answer, grade |
| `ticket_tuner/__main__.py` | One step after the other. A second run goes on where the last one stopped |

## Run it

You need a Mac with Apple's chip, and Ollama running. From the root of the repository:

```bash
uv sync --group finetuning
```

```bash
cd chapters/11-fine-tuning-and-adaptation/project
```

```bash
uv run python -m ticket_tuner triage
```

The first run writes about 500 exercises and took between 18 and 34 minutes on an M1 Max. Everything lands in `triage/work/`, which git ignores. Delete a file there, and the next run makes it again:

- `raw.jsonl`: what the large model wrote
- `train.jsonl`: what's left after the cleaning, and 64 everyday requests, so that it doesn't forget its old skills
- `adapter/`: what the small model has learned
- `pupil/`: the small model with a fixed date in its template. It writes today's date above each text otherwise, and the same exercises would make another model tomorrow. The date is in `job.toml`

The command ends with exit code 1 if the gate says no, so you can use it in a build.

## Your own job

Copy the folder `triage`. Change the labels, the topics and the request in `job.toml`, and write your own `exam.jsonl` *by hand*. Then run the same command with the name of your folder.

## Tests

They need neither a model nor a graphics chip:

```bash
uv run pytest
```
