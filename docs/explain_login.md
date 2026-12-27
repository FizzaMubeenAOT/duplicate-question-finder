# Explain: Log in

Files: `src/login.py` (Rabbania), the table `users` in `src/db.py`, and the page in `app.py`.

## What it does
A user can create an account. Then they have their own history, saved answers and settings.
Nobody has to log in: **Continue as guest** can use everything.

**The app starts with this page.** The side panel and the other pages only open after a login or a click
on **Continue as guest**. Then the Search page opens.

## The most important idea: we never save the password
We save a **scrambled** password (the real word is **hash**).
- The same password always gives the same hash, so we can check it.
- Nobody can go back from the hash to the password.

Every user also gets a **salt**: random text that we mix with the password. So two people with the
same password still have different hashes.

We use Python's own `hashlib.scrypt`. It is slow on purpose (about 0.1 seconds). One login does not
feel slow, but trying millions of passwords takes too long.

## The functions

| Function | File | What it does |
|---|---|---|
| `account_problem(name, password, password_again)` | `src/login.py` | a message if something is not allowed |
| `scramble_password(password, salt)` | `src/login.py` | makes the hash |
| `create_account(conn, name, password)` | `src/login.py` | saves the new user, or says that the name is taken |
| `check_login(conn, name, password)` | `src/login.py` | gives back the user, or None |
| `current_user()` | `app.py` | who is using the app now |
| `use_library(function, ...)` | `app.py` | runs a database function for this user |
| `log_in(user)`, `log_out()` | `app.py` | change the user, and forget what was typed |
| `must_log_in()` | `app.py` | True if we must show the Log in page first |
| `show_login_page()` | `app.py` | draws the page |

## Worked example: Sara makes an account and logs in
1. Sara types a name and a password. `account_problem` gives back "", so everything is fine.
2. `create_account` makes a random salt, and saves:
   `sara | Sara | (salt) | (hash with 128 signs) | (time)`
3. The next day, Sara types `SARA` and the same password.
4. `check_login` makes the name small: `sara`. It finds the row, and reads the salt.
5. It scrambles the typed password with this salt. The hash is the same, so Sara is logged in.
6. `use_library(library.load_history)` now loads only the rows with the user name `sara`.

## Edge cases

| Situation | What happens |
|---|---|
| Wrong name, or wrong password | the same message for both, so nobody can find out which one is wrong |
| Empty boxes | the same message, no crash |
| The name is already taken (`SARA` and `sara` are the same) | a message, and the old account stays the same |
| A password with fewer than 8 characters | a message |
| Two different passwords in "Create account" | a message |
| The name "guest" | not allowed, because it is for people without an account |
| Somebody opens another address, like `/history`, without a login | they still see the Log in page |
| The page is reloaded, or the app starts again | the Log in page comes first again |
| Log out | the Log in page comes back, and the boxes are empty. The history stays in the database |

## What this small login does not have
- No "forgot my password".
- It does not stop somebody who tries many passwords.
- The database file itself is not locked. Somebody who can open the file can read the history, but
  not the passwords.

This is fine for a school project on one computer, but not for a real website. So the page says:
do not use a password that you use somewhere else.
