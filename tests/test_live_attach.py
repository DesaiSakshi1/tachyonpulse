"""Real end-to-end test: attach to a real process and find its hidden 50 ms sleep."""

from tachyonpulse import folded, recorder, sampler, storage


def test_finds_hidden_sleep_in_a_live_process(target_pid):
    profile = storage.get_profile(recorder.record(target_pid, duration=2))
    assert profile["name"] == "target.py"
    assert 0 < profile["computer_busy"] <= 100
    assert profile["kinds"]["target.py:hidden"] == "own" and "python" in profile["kinds"].values()
    assert profile["blockers"]
    block = profile["blockers"][len(profile["blockers"]) // 2]
    assert block["code"] == "time.sleep(0.05)"
    assert 40 < block["duration_ms"] < 80


def test_light_mode_finds_it_too_with_a_tenth_of_the_samples(target_pid):
    profile = storage.get_profile(recorder.record(target_pid, duration=2, mode="light"))
    assert (profile["mode"], profile["detector"]) == ("threads", "light")
    assert any(block["code"] == "time.sleep(0.05)" for block in profile["blockers"])
    main_thread = max(folded.parse(profile["folded"]).values())
    assert main_thread < 2 * 2 * sampler.LIGHT_RATE_HZ  # 2 seconds, not 1000 samples a second


def test_async_mode_shows_the_await_chain(target_pid):
    profile = storage.get_profile(recorder.record(target_pid, duration=1, mode="async"))
    assert "target.py:main:10;target.py:hidden:5" in profile["folded"]
