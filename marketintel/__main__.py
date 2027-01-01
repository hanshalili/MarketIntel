"""Run the whole pipeline once: uv run marketintel"""

import subprocess
import sys

from marketintel import config, steps
from marketintel.prices import SourceError


def main() -> int:
    try:
        steps.load([steps.fetch(symbol) for symbol in config.SYMBOLS])
        steps.build()
    except SourceError as problem:
        print(problem, file=sys.stderr)
        return 1
    except subprocess.CalledProcessError:
        print("dbt found a problem, so the page was not changed.", file=sys.stderr)
        return 1
    print(f"Open {steps.draw()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
