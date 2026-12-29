"""Exercise the examples in the public API reference."""

import doctest
from pathlib import Path


def test_api_index_examples() -> None:
    index = Path(__file__).resolve().parents[1] / "docs" / "api" / "index.md"
    result = doctest.testfile(str(index), module_relative=False, encoding="utf-8")
    assert result.attempted > 0, "The API index must include a runnable example"
    assert result.failed == 0
