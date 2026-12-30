"""The same search in a vector database, with a filter, an update and a delete."""

import sys
import tempfile
from pathlib import Path

from qdrant_client import QdrantClient, models

sys.path.insert(0, str(Path(__file__).parent))
from embed import embed  # noqa: E402

NOTES = [  # text, team, year
    ("Refunds are paid within 14 days.", "billing", 2026),
    ("Refunds are paid within 30 days.", "billing", 2024),
    ("Reset a password from the login page.", "account", 2026),
    ("Exports run every night at two.", "product", 2025),
    ("A late payment costs 8 euros.", "billing", 2026),
]


def equals(key, value):
    return models.FieldCondition(key=key, match=models.MatchValue(value=value))


def show(db, question, *conditions):
    hits = db.query_points(
        "notes", query=embed([question], kind="search_query")[0].tolist(), limit=2,
        query_filter=models.Filter(must=list(conditions))).points
    for hit in hits:
        print(f"  {hit.score:.2f}  {hit.payload['text']}  ({hit.payload['year']})")


if __name__ == "__main__":
    # A folder on disk. With a server, it's QdrantClient(url="http://localhost:6333").
    db = QdrantClient(path=tempfile.mkdtemp())
    vectors = embed([text for text, *_ in NOTES])
    db.create_collection("notes", vectors_config=models.VectorParams(
        size=vectors.shape[1], distance=models.Distance.COSINE))
    db.upsert("notes", [
        models.PointStruct(id=i, vector=vector.tolist(),
                           payload={"text": text, "team": team, "year": year})
        for i, (vector, (text, team, year)) in enumerate(zip(vectors, NOTES))])

    question = "How long does a refund take?"
    print("no filter")
    show(db, question)
    print("only 2026")
    show(db, question, equals("year", 2026))
    print("only the product team")
    show(db, question, equals("team", "product"))
    db.delete("notes", points_selector=[0])
    print("only 2026, after deleting note 0")
    show(db, question, equals("year", 2026))
    db.close()
