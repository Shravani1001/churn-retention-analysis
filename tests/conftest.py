from pathlib import Path

import pytest

from churnlab import db

FIXTURE = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def fixture_dir():
    return FIXTURE


@pytest.fixture()
def con():
    c = db.load(FIXTURE)
    yield c
    c.close()
