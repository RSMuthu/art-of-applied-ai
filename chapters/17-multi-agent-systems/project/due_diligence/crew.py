"""A lead splits the question, workers read, a critic compares, the lead writes."""

import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import litellm
from pydantic import BaseModel, Field

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")


class OverBudget(Exception):
    pass


class Meter:
    """One budget for the whole crew, no matter how many agents are at work."""

    def __init__(self, limit):
        self.limit, self.spent, self.lock = limit, {}, threading.Lock()

    def add(self, who, tokens):
        with self.lock:
            self.spent[who] = self.spent.get(who, 0) + tokens
            if sum(self.spent.values()) > self.limit:
                raise OverBudget(f"more than {self.limit:,} tokens: {self.spent}")


class Brief(BaseModel):
    topic: str = Field(description="one or two words")
    find: str = Field(description="what this researcher has to find out")
    documents: list[str]


class Split(BaseModel):
    briefs: list[Brief]


class Finding(BaseModel):
    claim: str = Field(description="one fact in one sentence, with its number")
    quote: str = Field(description="the words that prove it, copied from the document")
    document: str = ""


class Findings(BaseModel):
    findings: list[Finding]


class Question(BaseModel):
    question: str


class Answer(BaseModel):
    mentioned: bool
    quote: str = Field(description="the words with the answer, copied, or nothing")
    answer: str


def call_model(prompt, form):
    local = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
    reply = litellm.completion(
        model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0,
        max_tokens=900, timeout=300, response_format=form, **local)
    text = reply.choices[0].message.content
    return (form.model_validate_json(text) if form else text), reply.usage.total_tokens


def flat(text):
    """Tables and line breaks shouldn't decide whether a quote is there."""
    return " ".join(re.sub(r"[|*#]", " ", text).split()).lower()


def numbers(text):
    """4.2 million and 4,200,000 are the same."""
    text = re.sub(r"(\d+)\.(\d) million", r"\g<1>\g<2>00000", text)
    return set(re.findall(r"\d+", text.replace(",", "")))


def cited(text):
    """The numbers in [3] and in [12, 13]."""
    return {int(n) for mark in re.findall(r"\[([\d, ]+)\]", text)
            for n in re.findall(r"\d+", mark)}


def words(text):
    return set(re.findall(r"[a-zäöüõ]{4,}", text.lower()))


class Crew:
    def __init__(self, folder, model=call_model, workers=3, budget=80_000):
        self.docs = {p.name: p.read_text() for p in sorted(Path(folder).glob("*.md"))}
        if not self.docs:
            raise ValueError(f"there are no .md files in {folder}")
        self.model, self.workers, self.meter = model, workers, Meter(budget)

    def ask(self, who, prompt, form=None):
        result, tokens = self.model(prompt, form)
        self.meter.add(who, tokens)
        return result

    def split(self, question):
        """The lead plans, and this function makes sure that the plan covers it all."""
        titles = "\n".join(f"{name}: {text.splitlines()[0].strip('# ')}"
                           for name, text in self.docs.items())
        briefs = self.ask("lead", f"{question}\n\nThe documents:\n{titles}\n\nWrite a "
                          f"brief for each of your {self.workers} researchers. They "
                          "can't talk to each other, so give each a topic of its own. "
                          "Each document goes to one of them.", Split
                          ).briefs[:self.workers]
        if not briefs:
            raise ValueError("the lead has made no plan")
        open_docs = dict.fromkeys(self.docs)
        for brief in briefs:  # nobody reads twice, and nobody reads what isn't there
            brief.documents = [d for d in dict.fromkeys(brief.documents)
                               if d in open_docs and open_docs.pop(d, 1) is None]
        for name in open_docs:
            min(briefs, key=lambda b: len(b.documents)).documents.append(name)
        return briefs

    def research(self, question, brief, others):
        """One call for each document. A claim without its quote doesn't get through."""
        found = []
        for name in brief.documents:
            reply = self.ask(brief.topic, f"{self.docs[name]}\n\nOur question: "
                             f"{question}\nYour part: {brief.topic}. {brief.find}\n"
                             f"Others look after: {', '.join(others) or 'nothing'}.\n"
                             "Write down at most 4 facts from this document that "
                             "matter for the question.", Findings)
            for finding in reply.findings[:4]:
                if flat(finding.quote) and flat(finding.quote) in flat(self.docs[name]):
                    finding.document = name
                    found.append(finding)
        return found

    def critic(self, finding):
        """Asks the two documents that fit best for the same number."""
        if not numbers(finding.claim):
            return None
        question = self.ask("critic", f"{finding.claim}\n\nTurn this fact into a "
                            "question that asks for its number.", Question).question
        claim = words(finding.claim)
        others = sorted((name for name in self.docs if name != finding.document),
                        key=lambda name: -len(claim & words(self.docs[name])))
        for name in others[:2]:  # they never see the claim, so they can't agree with it
            reply = self.ask("critic", f"{self.docs[name]}\n\nQuestion: {question}\n"
                             "Can you answer that from this document alone?", Answer)
            quote, found = flat(reply.quote), numbers(reply.answer)
            if (reply.mentioned and quote and quote in flat(self.docs[name])
                    and found and not found & numbers(finding.claim)):
                return name, reply.quote
        return None

    def write(self, question, findings, conflicts):
        facts = "\n".join(f"[{n}] {f.claim}" + (
            f" BUT {conflicts[n][0]} says: {conflicts[n][1]}" if n in conflicts else "")
            for n, f in enumerate(findings, 1))
        prompt = (f"{question}\n\nThe facts:\n{facts}\n\nAnswer in at most 180 words. "
                  "Only use these facts, and put the number of the fact, such as [3], "
                  "at the end of each sentence. Where two sources disagree, say so.")
        text = self.ask("lead", prompt)
        if problems := self.unproven(text, len(findings)):
            text = self.ask("lead", f"{prompt}\n\nYour last answer:\n{text}\n\nThese "
                            "sentences have no source, or one that doesn't exist:\n"
                            + "\n".join(problems) + "\nRepair them, or leave them out.")
        return text

    @staticmethod
    def unproven(text, count):
        """The sentences with a number in them that name no fact from the list."""
        bad = []
        for line in text.splitlines():
            line = re.sub(r"^\s*(?:\d+\.|[-*•])\s+", "", line).strip()
            if line.strip("*").endswith(":"):  # a heading
                continue
            for sentence in re.split(r"(?<=[.!?\]])\s+(?=[A-Z*-])", line):
                sources = cited(sentence)
                plain = re.sub(r"\[[\d, ]+\]", "", sentence)
                if any(not 1 <= n <= count for n in sources) or (
                        re.search(r"\d", plain) and not sources):
                    bad.append(sentence)
        return bad

    def run(self, question):
        briefs = self.split(question)
        with ThreadPoolExecutor(self.workers) as pool:
            jobs = [pool.submit(self.research, question, brief,
                                [b.topic for b in briefs if b is not brief])
                    for brief in briefs]
            findings = [finding for job in jobs for finding in job.result()]
            checks = list(pool.map(self.critic, findings))
        if not findings:
            raise ValueError("nobody has found anything")
        conflicts = {n: c for n, c in enumerate(checks, 1) if c}
        text = self.write(question, findings, conflicts)
        return Report(question, briefs, findings, conflicts, text,
                      self.unproven(text, len(findings)), self.meter.spent)


@dataclass
class Report:
    question: str
    briefs: list
    findings: list
    conflicts: dict
    text: str
    unproven: list
    spent: dict

    def __str__(self):
        parts = [f"# {self.question}", self.text.strip(), "## Sources", "\n".join(
            f"{n}. {f.document}: \"{' '.join(f.quote.split())}\""
            for n, f in enumerate(self.findings, 1))]
        if self.conflicts:
            parts += ["## The sources disagree", "\n".join(
                f"- [{n}] {self.findings[n - 1].claim} But {name}: "
                f"\"{' '.join(quote.split())}\""
                for n, (name, quote) in self.conflicts.items())]
        if unused := [(n, f) for n, f in enumerate(self.findings, 1)
                      if n not in cited(self.text)]:
            parts += ["## Found, and not in the answer", "\n".join(
                f"- [{n}] {f.claim}" for n, f in unused)]
        if self.unproven:
            parts += ["## No source for these sentences", "\n".join(
                f"- {sentence}" for sentence in self.unproven)]
        parts += ["## Who did what", "\n".join(
            f"- {b.topic}: {', '.join(b.documents)}" for b in self.briefs),
            "Tokens: " + ", ".join(f"{who} {n:,}" for who, n in self.spent.items())]
        return "\n\n".join(parts) + "\n"
