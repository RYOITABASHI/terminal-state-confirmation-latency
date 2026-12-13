import os, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_EXP_C = os.path.dirname(_HERE)
for _p in (_EXP_C, os.path.expanduser("[MASKED]")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
