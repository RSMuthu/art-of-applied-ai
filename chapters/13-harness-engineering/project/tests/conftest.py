import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

FILES = {"reports/q1.md": "We sold 412 bikes.", "exports/2024.csv": "a,b\n" * 50,
         "exports/2025.csv": "a,b\n" * 90, "notes/shop.txt":
         "The shop: SHOP_API_KEY=sk-live-51f0c2a9d77e4b8812aa90", ".env": "KEY=1"}


@pytest.fixture
def drive(tmp_path, monkeypatch):
    for name, text in FILES.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    monkeypatch.setenv("GUARDED_DRIVE", str(tmp_path))
    return tmp_path
