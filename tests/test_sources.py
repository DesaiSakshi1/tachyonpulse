"""Telling your code apart from libraries and from Python itself."""

import sysconfig

import pytest

from tachyonpulse import sources
from tachyonpulse.sampler import Frame


@pytest.mark.parametrize(
    ("file", "kind"),
    [
        (r"C:\shop\app.py", "own"),
        ("/srv/shop/app.py", "own"),
        (r"C:\shop\.venv\Lib\site-packages\uvicorn\server.py", "library"),
        ("/usr/lib/python3/dist-packages/yaml/loader.py", "library"),
        ("/usr/lib/python3.15/asyncio/events.py", "python"),
        (sysconfig.get_path("stdlib") + "/threading.py", "python"),
        ("<frozen runpy>", "python"),
        ("", "python"),
    ],
)
def test_kind_of_file(file, kind):
    assert sources.kind(file) == kind


def test_kinds_use_the_flamegraph_names_and_your_code_wins_a_clash():
    library = Frame("/x/site-packages/uvicorn/main.py", "run", 5)
    own = Frame("/shop/main.py", "run", 9)
    assert sources.kinds({1: [(0.0, (own, library)), (1.0, (library,))]}) == {"main.py:run": "own"}


def test_source_shows_the_lines_around_a_blocker(tmp_path):
    file = tmp_path / "app.py"
    file.write_text("import time\n\ndef slow():\n    time.sleep(1)\n    return 1\n")
    blocker = {"file": str(file), "line": 4, "code": "time.sleep(1)"}
    assert sources.around(blocker) == [
        {"line": 2, "code": ""},
        {"line": 3, "code": "def slow():"},
        {"line": 4, "code": "    time.sleep(1)"},
        {"line": 5, "code": "    return 1"},
    ]
    file.write_text("# edited since the recording\n" * 9)
    assert sources.around(blocker) == []  # showing the wrong lines is worse than showing none
    assert sources.around({**blocker, "file": str(tmp_path / "gone.py")}) == []
