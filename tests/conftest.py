from __future__ import annotations

import pytest

from dispute_agent.bank import Bank
from dispute_agent.tools import Executor


@pytest.fixture
def bank() -> Bank:
    return Bank.load()


@pytest.fixture
def ex(bank: Bank) -> Executor:
    return Executor(bank, "C100")
