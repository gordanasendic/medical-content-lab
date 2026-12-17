# Lets the tests find the plugin's Python code in medical-content/scripts.
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # the project folder
SCRIPTS = ROOT / "medical-content" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
