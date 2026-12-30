"""Search documents by meaning: cut them up, embed them, store them in Qdrant."""

import os
import re
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
import numpy as np  # noqa: E402
from qdrant_client import QdrantClient, models  # noqa: E402

MODEL = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")
CHAPTERS = Path(__file__).resolve().parents[3]
# Vectors of two models don't mix, so each model gets a collection of its own.
COLLECTION = "pages-" + re.sub(r"\W+", "-", MODEL)


def embed(texts, kind):
    """nomic-embed-text wants to know what a text is for: a document or a query."""
    vectors = []
    for start in range(0, len(texts), 64):
        batch = [f"search_{kind}: {text}" for text in texts[start:start + 64]]
        reply = litellm.embedding(model=MODEL, input=batch, timeout=300)
        vectors += [row["embedding"] for row in reply.data]
    return vectors


def chunk(text, limit=1200):
    """Cut at headings, then at empty lines. Code blocks and tables stay whole, and
    each chunk starts with the headings above it."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    chunks, path, current = [], {}, ""
    blocks = re.findall(r"```.*?```|(?:^\|[^\n]*\n?)+|[^\n]+(?:\n(?!\n)[^\n]+)*",
                        text, re.S | re.M)
    for block in blocks:
        if heading := re.match(r"(#+) (.+)", block):
            chunks.append(current)
            level = len(heading[1])
            path = {n: t for n, t in path.items() if n < level} | {level: heading[2]}
            current = " > ".join(path.values())
        elif len(current) + len(block) > limit:
            chunks.append(current)
            current = " > ".join(path.values()) + "\n\n" + block
        else:
            current += "\n\n" + block
    return [c for c in [*chunks, current] if "\n" in c]


def load():
    """Every chunk with an id made from its content, so that a change is a new id."""
    chunks = {}
    for path in (path for folder in folders() for path in pages(folder)):
        where = str(path.relative_to(CHAPTERS))
        for text in chunk(read(path)):
            chunks[str(uuid5(NAMESPACE_URL, where + text))] = {
                "text": text, "file": where, "chapter": int(where[:2])}
    return chunks


def ingest(db, chunks):
    """Embed what's new, delete what's gone, and leave the rest alone."""
    if not db.collection_exists(COLLECTION):
        size = len(embed(["How long is a vector?"], "query")[0])
        db.create_collection(COLLECTION, vectors_config=models.VectorParams(
            size=size, distance=models.Distance.COSINE))
    stored, page = set(), None
    while True:
        points, page = db.scroll(COLLECTION, limit=500, offset=page, with_payload=False)
        stored |= {str(p.id) for p in points}
        if page is None:
            break
    new, gone = [i for i in chunks if i not in stored], stored - chunks.keys()
    if new:
        vectors = embed([chunks[i]["text"] for i in new], "document")
        db.upsert(COLLECTION, [models.PointStruct(id=i, vector=v, payload=chunks[i])
                               for i, v in zip(new, vectors)])
    if gone:
        db.delete(COLLECTION, points_selector=list(gone))
    return {"added": len(new), "removed": len(gone), "kept": len(stored - gone)}


def search(db, question, chapter=None, k=5, same=0.95):
    """The k best chunks, without near copies of a better one."""
    only = chapter and models.Filter(must=[models.FieldCondition(
        key="chapter", match=models.MatchValue(value=chapter))])
    hits = db.query_points(COLLECTION, query=embed([question], "query")[0], limit=4 * k,
                           query_filter=only, with_vectors=True).points
    chosen = []
    for hit in hits:
        if all(np.dot(hit.vector, other.vector) < same for other in chosen):
            chosen.append(hit)
    return [{"score": round(h.score, 3), **h.payload} for h in chosen[:k]]


# What we search: the papers of some made-up companies, from the other projects.
SOURCES = ("10-*/project/handbook", "15-*/project/houses", "17-*/project/documents",
           "24-*/project/docs", "25-*/project/docs", "25-*/project/help")


def folders():
    return [folder for source in SOURCES for folder in CHAPTERS.glob(source)]


def pages(folder):
    return sorted(folder.rglob("*.md"))


def read(page):
    """Some pages keep their title in a block at the top. It becomes a heading."""
    return re.sub(r"\A---\ntitle: (.+?)\n.*?\n---\n", r"# \1\n", page.read_text(),
                  flags=re.S)


def documents():
    """One long text for each folder, the way a handbook often comes."""
    return ["\n\n".join(read(page).strip() for page in pages(folder))
            for folder in folders()]


def open_db():
    # ponytail: one folder for one process, and it compares with every vector.
    # Past some 20,000 chunks or with two processes, run the server: QdrantClient(url=…)
    return QdrantClient(path=os.getenv("DOCS_DB", "data/qdrant"))


if __name__ == "__main__":
    print(ingest(open_db(), load()))
