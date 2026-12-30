"""HTTP front: uv run fastapi dev doc_search/app.py"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, Query

from doc_search.core import open_db, search

app = FastAPI(title="doc-search")
db = lru_cache(open_db)


@app.get("/search")
def find(db: Annotated[object, Depends(db)],
         q: Annotated[str, Query(min_length=1, max_length=500)],
         chapter: Annotated[int | None, Query(ge=1, le=25)] = None,
         k: Annotated[int, Query(ge=1, le=20)] = 5):
    return {"results": search(db, q, chapter, k)}
