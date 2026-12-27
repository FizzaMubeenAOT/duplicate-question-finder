# pytest reads this file first, before any test.
# These lines add the project folder to Python's search path,
# so tests can write:  from src.trigram_index import make_trigrams
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from src import login


# start_as_guest
# What goes in:  monkeypatch (from pytest).
# What comes out: nothing. The real app starts with the Log in page. Most tests are about another
#                 page, so in the tests the app starts with the Search page, as a guest.
#                 The tests in test_login.py turn the real start on again.
@pytest.fixture(autouse=True)
def start_as_guest(monkeypatch):
    monkeypatch.setattr(login, "LOGIN_FIRST", False)
