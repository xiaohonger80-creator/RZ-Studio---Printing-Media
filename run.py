"""
Root runner for RZ Creative & Media Studio (វេឡូ & អ៊ែរហ្សិត ស្ទូឌីយោ).
Execute with:
    python run.py
"""

import sys
import os
from pathlib import Path

# Add current workspace directory to sys.path
root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

# Windows C-runtime DLL preload: load onnxruntime before PyQt5 if available
try:
    import onnxruntime
except Exception:
    pass

from rz_creative_suite.main import main

if __name__ == "__main__":
    main()
