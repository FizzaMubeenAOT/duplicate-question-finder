# pytest reads this file first, before any test.
# These lines add the project folder to Python's search path,
# so tests can write:  from src.trigram_index import make_trigrams
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
