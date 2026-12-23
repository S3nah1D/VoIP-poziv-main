import sys
from unittest.mock import MagicMock, patch

import pytest

from voip import run_client


@pytest.fixture
def cl():
    c = MagicMock()
    c.username = "alice"
    c.state = "IDLE"
    c.peer = None
    return c


def test_parse_args_defaults():
    with patch.object(sys, "argv", ["run_client.py", "alice"]):
        a = run_client.parse_args()
    assert (a.username, a.port, a.host) == ("alice", 0, "127.0.0.1")
    assert (a.registrar_host, a.registrar_port) == ("127.0.0.1", 5060)


def test_parse_args_custom():
    argv = ["run_client.py", "bob", "--port", "7000", "--registrar-port", "6000"]
    with patch.object(sys, "argv", argv):
        a = run_client.parse_args()
    assert (a.port, a.registrar_port) == (7000, 6000)


@pytest.mark.parametrize(
    "line,target,method",
    [
        ("accept", "accept_reject", "accept_call"),
        ("reject", "accept_reject", "reject_call"),
        ("hold", "hold_resume", "hold_call"),
        ("resume", "hold_resume", "resume_call"),
        ("end", "end_call", "end_call"),
    ],
)
def test_simple_commands(cl, line, target, method):
    assert run_client.run_command(cl, line) is True
    getattr(getattr(cl, target), method).assert_called_once()


def test_empty_and_unknown(cl, capsys):
    assert run_client.run_command(cl, "") is True
    assert run_client.run_command(cl, "foo") is True
    assert "Nepoznata komanda" in capsys.readouterr().out


def test_exit(cl):
    assert run_client.run_command(cl, "exit") is False


def test_status_and_help(cl, capsys):
    run_client.run_command(cl, "status")
    run_client.run_command(cl, "help")
    out = capsys.readouterr().out
    assert "IDLE" in out and "Dostupne komande" in out


def test_command_case_insensitive(cl):
    run_client.run_command(cl, "ACCEPT")
    cl.accept_reject.accept_call.assert_called_once()


def test_call_starts_thread(cl):
    cl.end_call.lookup_address.return_value = ("127.0.0.1", 7000)
    with patch("voip.run_client.threading.Thread") as T:
        run_client.run_command(cl, "call bob")
    T.assert_called_once_with(
        target=cl.accept_reject.make_call,
        args=("bob", ("127.0.0.1", 7000)),
        daemon=True,
    )
    T.return_value.start.assert_called_once()


def test_call_prompts_for_target(cl):
    cl.end_call.lookup_address.return_value = ("h", 1)
    with (
        patch("builtins.input", return_value="bob"),
        patch("voip.run_client.threading.Thread"),
    ):
        run_client.run_command(cl, "call")
    cl.end_call.lookup_address.assert_called_once_with("bob")


def test_call_self(cl, capsys):
    run_client.start_call(cl, "alice")
    assert "sami sebe" in capsys.readouterr().out
    cl.end_call.lookup_address.assert_not_called()


def test_call_when_busy(cl, capsys):
    cl.state = "ACTIVE"
    run_client.start_call(cl, "bob")
    assert "Vec imate poziv" in capsys.readouterr().out


def test_call_unregistered(cl):
    cl.end_call.lookup_address.return_value = None
    with patch("voip.run_client.threading.Thread") as T:
        run_client.start_call(cl, "nema")
    T.assert_not_called()


def test_call_registrar_down(cl, capsys):
    cl.end_call.lookup_address.side_effect = OSError("odbijeno")
    run_client.start_call(cl, "bob")
    assert "Greska pri pronalazenju" in capsys.readouterr().out


# ---------- main ----------


def run_main(register_result=None, register_error=None, inputs=("exit",)):
    server = MagicMock()
    server.getsockname.return_value = ("127.0.0.1", 6001)
    vc = MagicMock()
    if register_error:
        vc.register_user.side_effect = register_error
    else:
        vc.register_user.return_value = register_result
    with (
        patch.object(sys, "argv", ["run_client.py", "alice"]),
        patch("voip.run_client.socket.socket", return_value=server),
        patch("voip.run_client.VoIPClient", return_value=vc),
        patch("voip.run_client.threading.Thread") as T,
        patch("builtins.input", side_effect=list(inputs)),
    ):
        code = run_client.main()
    return code, server, vc, T


def test_main_ok():
    resp = MagicMock(command="200 OK")
    code, server, vc, T = run_main(resp)
    assert code == 0
    T.return_value.start.assert_called_once()
    server.close.assert_called()


def test_main_eof_exits():
    code, *_ = run_main(MagicMock(command="200 OK"), inputs=[EOFError()])
    assert code == 0


def test_main_keyboard_interrupt():
    code, *_ = run_main(MagicMock(command="200 OK"), inputs=[KeyboardInterrupt()])
    assert code == 0


def test_main_registrar_down(capsys):
    code, server, *_ = run_main(register_error=ConnectionRefusedError("x"))
    assert code == 1
    assert "python registar.py" in capsys.readouterr().out
    server.close.assert_called()


def test_main_registration_rejected(capsys):
    code, *_ = run_main(MagicMock(command="400 Bad Request"))
    assert code == 1
    assert "Registracija nije uspjela" in capsys.readouterr().out
