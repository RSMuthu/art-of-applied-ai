# ticket-priority

Gives a customer's message a priority (high, normal or low) in two ways, and measures which one to use:

- **A classifier.** TF-IDF and logistic regression from scikit-learn, trained on 10,003 labelled messages. It runs inside your process.
- **A language model.** The three priorities and what they mean go into a prompt, with no examples. Any reply that isn't one of the three counts as no answer.
- **Both.** The classifier answers when it's at least 80% sure, and the language model gets the rest.

`ticket_priority/compare.py` runs all three on the same 1,000 test messages. It prints accuracy, the share of urgent messages found, the 95th percentile of the wait, and the price per 1,000 messages. Then it trains the classifier on 50 to 5,000 messages, to show how many labels you need.

## The data

The project uses [Banking77](https://github.com/PolyAI-LDN/task-specific-datasets) by PolyAI: 13,083 customer service queries for a bank, labelled with 77 topics, from Casanueva et al., [Efficient Intent Detection with Dual Sentence Encoders](https://arxiv.org/abs/2003.04807) (2020), licence CC BY 4.0.

The dataset is not part of this repository. The first run downloads two CSV files (1.1 MB) to `data/`, which git ignores, and checks that they are the files the project was tested with. The priorities are ours: `ticket_priority/data.py` lists which topics are high and which are normal. Change the lists and run the comparison again.

## Run it

From the repository root, with Ollama running and `llama3.1:8b` pulled:

```bash
cd chapters/02-machine-learning-algorithms/project
uv run python -m ticket_priority.compare --n 200
```

Leave `--n` out to use 1,000 messages, which takes about five minutes on an M1 Max. Set `COURSE_MODEL` to compare another model.

## Tests

```bash
uv run pytest chapters/02-machine-learning-algorithms/project          # offline, model stubbed
uv run pytest chapters/02-machine-learning-algorithms/project -m llm   # calls the local model
```
