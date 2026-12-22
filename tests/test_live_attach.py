"""Real end-to-end test: attach to a real process and find its hidden 50 ms sleep."""

from tachyonpulse import recorder, storage


def test_finds_hidden_sleep_in_a_live_process(target_pid):
    profile = storage.get_profile(recorder.record(target_pid, duration=2))
    assert profile["name"] == "target.py"
    assert profile["kinds"]["target.py:hidden"] == "own" and "python" in profile["kinds"].values()
    assert profile["blockers"]
    block = profile["blockers"][len(profile["blockers"]) // 2]
    assert block["code"] == "time.sleep(0.05)"
    assert 40 < block["duration_ms"] < 80


def test_async_mode_shows_the_await_chain(target_pid):
    profile = storage.get_profile(recorder.record(target_pid, duration=1, mode="async"))
    assert "target.py:main:10;target.py:hidden:5" in profile["folded"]
