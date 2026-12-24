import sys
from pathlib import Path

import pytest

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))


@pytest.fixture
def manajer(tmp_path):
    from database import Database
    from manajer_tugas import ManajerTugas

    return ManajerTugas(Database(tmp_path / "uji.db"))
