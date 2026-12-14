import pytest

from tachyonpulse import folded
from tachyonpulse.sampler import Frame

TEXT = """\
tid:1;app.py:main:3;app.py:slow:9 6
tid:1;app.py:main:4;app.py:slow:10 2
tid:1;app.py:main:5 2
"""


def test_parse_adds_up_repeated_stacks():
    assert folded.parse("a;b 2\n\na;b 3\n") == {("a", "b"): 5}


@pytest.mark.parametrize("bad", ["no count here", "a;b x", "12"])
def test_parse_rejects_broken_lines(bad):
    with pytest.raises(ValueError, match="line 1"):
        folded.parse(bad)


def test_top_functions_separates_self_and_total():
    slow, main = folded.top_functions(folded.parse(TEXT))
    assert slow == {"function": "app.py:slow", "self": 8, "total": 8, "self_pct": 80.0}
    assert main == {"function": "app.py:main", "self": 2, "total": 10, "self_pct": 20.0}


def test_recursive_function_is_counted_once():
    assert folded.top_functions(folded.parse("a.py:f:1;a.py:f:1;a.py:f:1 4"))[0]["total"] == 4


def test_tree_merges_lines_of_the_same_function():
    tree = folded.to_tree(folded.parse(TEXT))
    main = tree["children"][0]["children"][0]
    assert (tree["value"], main["name"], main["value"]) == (10, "app.py:main", 10)
    assert main["children"] == [{"name": "app.py:slow", "value": 8, "children": []}]


def test_automatic_task_names_are_merged():
    assert folded.function_name("<task>:Task-12:0") == "<task>"
    assert folded.function_name("<task>:consumer:0") == "<task> consumer"


def test_from_timeline_counts_samples():
    stack = (Frame(r"C:\x\app.py", "main", 3),)
    assert folded.from_timeline({7: [(0, stack), (1, stack)]}) == "tid:7;app.py:main:3 2"
