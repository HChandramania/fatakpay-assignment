"""Create only the configured test scratch parent, including on a clean checkout."""
from pathlib import Path


def pytest_configure(config):
    if config.option.basetemp:
        Path(config.option.basetemp).parent.mkdir(parents=True,exist_ok=True)
