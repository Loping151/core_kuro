import sys
from importlib import import_module

if __name__ == "core_kuro":
    api = import_module("plugins.core_kuro.core_kuro.api")
    sys.modules["core_kuro.api"] = api
