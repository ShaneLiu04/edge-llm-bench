# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Allow ``python -m gguf_verify`` as a pip-less invocation."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
