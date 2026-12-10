from tachyonpulse.cli import build_command


def test_build_command_with_flamegraph():
    cmd = build_command(1234, 5, "out.html")
    assert cmd[1:] == ["-m", "profiling.sampling", "attach", "1234", "-d", "5",
                       "--flamegraph", "-o", "out.html"]
