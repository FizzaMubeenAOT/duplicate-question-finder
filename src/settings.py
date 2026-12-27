"""
settings.py  (RABBANIA)

The choices on the Settings page: the colour, the text size, how many results we show, and
if we save the history.
This file knows which choices are allowed and what each colour looks like. The choices are
saved in SQLite by db.py, so they are still there after a restart.

The threshold (0.40) is NOT a setting. We measured our F1 score with it, so the app must
always use the same number.
"""

# What a new user gets.
DEFAULT_SETTINGS = {"colour": "Pink", "text_size": "Normal", "results": 10, "history": "On"}

# Every choice the user has. The first one is not always the default.
CHOICES = {
    "colour": ["Pink", "Lavender", "Blue"],
    "text_size": ["Normal", "Large"],
    "results": [5, 10, 20],
    "history": ["On", "Off"],
}

# How big normal text is, in pixels. All other sizes grow with it.
TEXT_SIZES = {"Normal": 16, "Large": 18}

# What each colour name in style.css means:
#   main = buttons and bars         dark = text on light colours   band = side panel and header
#   pale = same words, labels       page = behind the cards        line = thin lines
#   soft = the empty part of a bar  mid  = lighter bars            text, grey = normal text
#   other, other-pale, other-dark = different words and "not a duplicate"
COLOURS = {
    "Pink": {
        "main": "#C2326F", "dark": "#8A1C4A", "band": "#FFD1DC", "pale": "#FFE4EE",
        "page": "#FFF5F8", "line": "#F3CFDD", "soft": "#F6E1EA", "mid": "#E79ABB",
        "text": "#3D2430", "grey": "#7A5A68",
        "other": "#7C5CC4", "other-pale": "#ECE6FB", "other-dark": "#4B2E83",
    },
    "Lavender": {
        "main": "#6D4BC0", "dark": "#4B2E83", "band": "#DDD1F7", "pale": "#ECE6FB",
        "page": "#F9F7FE", "line": "#DCD2F3", "soft": "#EAE4F8", "mid": "#B39FE3",
        "text": "#2C2440", "grey": "#665C7A",
        "other": "#C2326F", "other-pale": "#FFE4EE", "other-dark": "#8A1C4A",
    },
    "Blue": {
        "main": "#185FA5", "dark": "#0C447C", "band": "#CFE5FA", "pale": "#E6F1FB",
        "page": "#F5F9FD", "line": "#CBDDEF", "soft": "#E1E9F2", "mid": "#85B7EB",
        "text": "#1C2733", "grey": "#55606E",
        "other": "#D85A30", "other-pale": "#FAECE7", "other-dark": "#712B13",
    },
}


# clean_settings
# What goes in:  the settings from the database, as {name: text}. SQLite gives them back as
#                text, and some can be missing or wrong.
# What comes out: a full dictionary of settings. A choice that is missing or not allowed
#                 becomes the default, so the app never crashes on it.
# Tiny example:  clean_settings({"results": "20", "colour": "Rainbow"})
#                -> {"colour": "Pink", "text_size": "Normal", "results": 20, "history": "On"}
def clean_settings(saved):
    settings = dict(DEFAULT_SETTINGS)
    for name, choices in CHOICES.items():
        for choice in choices:
            if str(choice) == str(saved.get(name)):
                settings[name] = choice
    return settings


# settings_css
# What goes in:  the settings.
# What comes out: a small piece of CSS (the code that styles web pages). It gives every
#                 colour name in style.css its real colour, and sets the text size.
# Tiny example:  settings_css({"colour": "Pink", "text_size": "Large", "results": 10})
#                -> ":root { font-size: 18px; --main: #C2326F; ... }"
def settings_css(settings):
    lines = [f"font-size: {TEXT_SIZES[settings['text_size']]}px;"]
    for name, colour in COLOURS[settings["colour"]].items():
        lines.append(f"--{name}: {colour};")
    return ":root { " + " ".join(lines) + " }"
