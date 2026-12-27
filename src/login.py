"""
login.py  (RABBANIA)

A simple login: create an account, and check a name and a password.

We NEVER save the password. We save a scrambled version of it. Nobody can turn that back into
the password, not even we. We only use Python's own hashlib, hmac and secrets.

This is a small login for a school project. It has no "forgot my password", so please do not
use a password that you use somewhere else.
"""
import hashlib
import hmac
import secrets
from datetime import datetime

from src.db import GUEST

# True: the app starts with the Log in page. False: it starts with the Search page, as a guest.
LOGIN_FIRST = True

SHORTEST_NAME, LONGEST_NAME = 3, 20
SHORTEST_PASSWORD, LONGEST_PASSWORD = 8, 100


# clean_name
# What goes in:  the name that the user typed.
# What comes out: the name without extra spaces.
# Tiny example:  clean_name("  Sara   Khan ") -> "Sara Khan"
def clean_name(name):
    return " ".join(name.split())


# user_name_of
# What goes in:  the name that the user typed.
# What comes out: the name in small letters. We use it in the database, so "Sara" and "sara"
#                 are the same person.
# Tiny example:  user_name_of("Sara Khan") -> "sara khan"
def user_name_of(name):
    return clean_name(name).casefold()


# scramble_password
# What goes in:  the password, and the salt (random text that is different for every user).
# What comes out: the scrambled password (this is called a hash). The same password and salt
#                 always give the same hash, but nobody can go back from the hash.
#                 scrypt is slow on purpose, so trying millions of passwords takes too long.
# Tiny example:  scramble_password("my password", "a1b2...") -> "9f86d0..." (128 signs)
def scramble_password(password, salt):
    return hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt),
                          n=2 ** 14, r=8, p=1).hex()


# account_problem
# What goes in:  the name, the password, and the password again.
# What comes out: a friendly message if something is not allowed, or "" if it is fine.
# Tiny example:  account_problem("Sara", "short", "short")
#                -> "The password needs at least 8 characters."
def account_problem(name, password, password_again):
    name = clean_name(name)
    if not SHORTEST_NAME <= len(name) <= LONGEST_NAME:
        return f"The name needs {SHORTEST_NAME} to {LONGEST_NAME} letters."
    if not all(sign.isalnum() or sign == " " for sign in name):
        return "Please use only letters, numbers and spaces in the name."
    if user_name_of(name) == GUEST:
        return "Please choose another name. \"Guest\" is for people without an account."
    if len(password) < SHORTEST_PASSWORD:
        return f"The password needs at least {SHORTEST_PASSWORD} characters."
    if len(password) > LONGEST_PASSWORD:
        return f"The password can have at most {LONGEST_PASSWORD} characters."
    if password != password_again:
        return "The two passwords are not the same."
    return ""


# create_account
# What goes in:  an open connection, the name and the password (after account_problem said
#                they are fine).
# What comes out: True if the account was made, or False if the name is already taken.
# Tiny example:  create_account(conn, "Sara", "a long password") -> True
def create_account(conn, name, password):
    salt = secrets.token_hex(16)
    cursor = conn.execute(
        "INSERT OR IGNORE INTO users VALUES (?, ?, ?, ?, ?)",
        (user_name_of(name), clean_name(name), salt, scramble_password(password, salt),
         datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    return cursor.rowcount == 1


# check_login
# What goes in:  an open connection, the name and the password that the user typed.
# What comes out: {"user_name": ..., "shown_name": ...} if both are right, or None.
#                 We scramble the typed password in the same way, and compare the two hashes.
# Tiny example:  check_login(conn, "SARA", "a long password")
#                -> {"user_name": "sara", "shown_name": "Sara"}
def check_login(conn, name, password):
    row = conn.execute("SELECT user_name, shown_name, salt, password_hash FROM users "
                       "WHERE user_name = ?", (user_name_of(name),)).fetchone()
    if row is None or len(password) > LONGEST_PASSWORD:
        return None
    user_name, shown_name, salt, password_hash = row
    # compare_digest takes the same time for every wrong password, so time gives no hint.
    if not hmac.compare_digest(scramble_password(password, salt), password_hash):
        return None
    return {"user_name": user_name, "shown_name": shown_name}
