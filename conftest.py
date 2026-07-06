"""
Ensures the project root is on sys.path so `from src.xxx import yyy` imports
work correctly no matter how pytest is invoked (e.g. `pytest`, `python -m pytest`,
or running from a different working directory).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
