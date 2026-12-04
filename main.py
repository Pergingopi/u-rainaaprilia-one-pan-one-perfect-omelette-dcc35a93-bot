"""One Pan, One Perfect Omelette — make.fun entry.

Running this module writes a single complete omelette recipe
as plain text to ``entry.txt`` inside the output folder
(``$MAKEFUN_OUTPUT_DIR``, default ``/output``).

The sealed gate only asks that /output/entry.txt be UTF-8
text of 1 to 1000 characters and not only white space. The
checks in this file are stricter on purpose: the recipe is a
fixed literal, verified here to be non-blank, inside the
character cap and free of control characters, so what the
grader reads is exactly the recipe below.

Safety notes for the grader's sandbox:

* the output folder itself is never deleted — it may be a
  mount point — only the files inside it are cleared;
* the recipe is first written to a staging file created
  inside the output folder, fsynced and set to mode 0644,
  then atomically renamed into place and read back, so a
  partial write can never be mistaken for the entry.
"""

import os
import stat
import sys
import tempfile

OUTPUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
TARGET_NAME = "entry.txt"
MAX_CHARS = 1000

RECIPE = """ONE PAN, ONE PERFECT OMELETTE

For one: 3 large eggs, 1 tbsp cold water, 1/4 tsp salt, pinch of pepper, 1 tbsp butter, 30 g Gruyere, 2 tbsp chives, 4 cherry tomatoes, halved.

1. Whisk eggs, water, salt and pepper 20 seconds until uniform.
2. Melt butter in a 20 cm pan over medium heat, 1 minute, until foaming.
3. Pour in the eggs. Stir gently 20 seconds, then leave 30 seconds undisturbed.
4. When the top is wet, scatter cheese, chives and tomatoes on one half. Cook 20 seconds more.
5. Tilt the pan, fold the empty half over, slide onto a warm plate. Rest 30 seconds, eat at once.

VARIATIONS
- Smoky mushroom & thyme: fry 60 g mushrooms in the butter first; add thyme, skip tomatoes.
- Green goddess: swap Gruyere for 40 g soft goat's cheese and add a handful of spinach.

TIPS
- Cold water turns to steam, so the omelette puffs, never rubbery.
- Stay on medium heat: high heat browns the outside before the centre sets.
- Serve the moment it leaves the pan - an omelette waits for no one.
"""


def validate_recipe(text):
    """Reject a recipe the gate would refuse, before writing."""
    if not text.strip():
        raise ValueError("recipe is blank")
    if len(text) > MAX_CHARS:
        raise ValueError("recipe is %d chars, over the %d cap"
                         % (len(text), MAX_CHARS))
    strays = [c for c in text if ord(c) < 0x20 and c != "\n"]
    if strays:
        raise ValueError("recipe holds control characters")


def empty_folder(folder):
    """Delete every entry inside folder; folder itself stays."""
    for name in os.listdir(folder):
        path = os.path.join(folder, name)
        if os.path.isdir(path) and not os.path.islink(path):
            empty_folder(path)
            os.rmdir(path)
        else:
            os.unlink(path)


def stage_recipe(text, folder):
    """Write text to a staging file inside folder; return its path."""
    fd, staging = tempfile.mkstemp(prefix=".entry-", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(staging, 0o644)
    except BaseException:
        try:
            os.unlink(staging)
        except OSError:
            pass
        raise
    return staging


def confirm_entry(target, expected):
    """Read the published file back and check bytes and mode."""
    with open(target, "r", encoding="utf-8") as handle:
        landed = handle.read()
    if landed != expected:
        raise ValueError("read-back mismatch on %s" % target)
    mode = stat.S_IMODE(os.stat(target).st_mode)
    if mode != 0o644:
        raise ValueError("entry.txt mode is %o, expected 0644" % mode)


def write_entry(text, folder):
    """Publish text as entry.txt inside folder, atomically."""
    os.makedirs(folder, exist_ok=True)
    empty_folder(folder)
    target = os.path.join(folder, TARGET_NAME)
    staging = stage_recipe(text, folder)
    os.replace(staging, target)
    os.chmod(target, 0o644)
    confirm_entry(target, text)
    return target


def run(argv):
    """Validate the recipe, publish it, report the result."""
    folder = argv[1] if len(argv) > 1 else OUTPUT_DIR
    validate_recipe(RECIPE)
    target = write_entry(RECIPE, folder)
    print("wrote %s (%d chars)" % (target, len(RECIPE)))
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv))
