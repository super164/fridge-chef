from fridgechef.chat import parse_args, run_once, run_repl
def test_parse_args_once():
    args = parse_args(["--once", "你好"])
    assert args.once == "你好"
    assert args.thread == "local"


def test_run_once_returns_responder_output():
    assert run_once(lambda q: f"echo:{q}", "你好") == "echo:你好"


def test_run_repl_prints_and_exits_on_exit_command():
    outputs = []
    inputs = iter(["第一句", "exit"])
    run_repl(lambda q: f"reply:{q}", input_fn=lambda _: next(inputs), output_fn=outputs.append)
    assert outputs == ["AI>reply:第一句"]