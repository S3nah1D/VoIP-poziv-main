from unittest.mock import MagicMock, patch

import pytest

from voip.registar import RegistrarServer
from voip.sip import SIPMessage


def req(command, **headers):
    headers.setdefault("Call-ID", "9")
    headers.setdefault("Seq", "2")
    return SIPMessage(command, headers)


@pytest.fixture
def server(tmp_path):
    return RegistrarServer(db_path=str(tmp_path / "test.db"))


def test_register_ok(server):
    r = server.dispatch(
        req("REGISTER", **{"From": "alice", "Reply-To": "127.0.0.1:6000"})
    )
    assert r.command == "200 OK"
    assert r.headers["To"] == "alice"
    assert r.headers["Call-ID"] == "9"
    assert r.headers["Seq"] == "2"
    assert server.find_user("alice") == "127.0.0.1:6000"


@pytest.mark.parametrize(
    "headers",
    [
        {"From": "alice"},
        {"Reply-To": "1.1.1.1:1"},
        {},
    ],
)
def test_register_missing_headers(server, headers):
    r = server.dispatch(req("REGISTER", **headers))
    assert r.command == "400 Bad Request"
    assert server.find_user("alice") is None


def test_register_overwrites(server):
    server.dispatch(req("REGISTER", **{"From": "a", "Reply-To": "1:1"}))
    server.dispatch(req("REGISTER", **{"From": "a", "Reply-To": "2:2"}))
    assert server.find_user("a") == "2:2"


def test_registration_survives_restart(server):
    server.dispatch(req("REGISTER", **{"From": "bob", "Reply-To": "127.0.0.1:7000"}))
    restarted = RegistrarServer(db_path=server.db_path)
    r = restarted.dispatch(req("LOOKUP", **{"From": "alice", "To": "bob"}))
    assert r.headers["Contact"] == "127.0.0.1:7000"


def test_lookup_found(server):
    server.save_user("bob", "127.0.0.1:7000")
    r = server.dispatch(req("LOOKUP", **{"From": "alice", "To": "bob"}))
    assert r.command == "302 Moved Temporarily"
    assert r.headers["Contact"] == "127.0.0.1:7000"


def test_lookup_not_found(server):
    r = server.dispatch(req("LOOKUP", **{"From": "alice", "To": "nema"}))
    assert r.command == "404 Not Found"


def test_lookup_missing_target(server):
    r = server.dispatch(req("LOOKUP", **{"From": "alice"}))
    assert r.command == "400 Bad Request"


def test_unknown_command(server):
    r = server.dispatch(req("DANCE"))
    assert r.command == "400 Bad Request"
    assert "Nepodrzana" in r.headers["Message"]


def test_dispatch_routes_to_handlers(server):
    server.handlers["REGISTER"] = MagicMock(return_value="R")
    server.handlers["LOOKUP"] = MagicMock(return_value="L")
    assert server.dispatch(req("REGISTER")) == "R"
    assert server.dispatch(req("LOOKUP")) == "L"


def test_create_response_defaults_and_override(server):
    r = server.create_response(SIPMessage("X"), "200 OK", {"Seq": "5"})
    assert r.headers == {"Call-ID": "0", "Seq": "5"}


def test_handle_connection_roundtrip(server):
    conn = MagicMock()
    conn.recv.return_value = "REGISTER\nFrom: alice\nReply-To: 127.0.0.1:1\n\n".encode()
    server.handle_connection(conn)
    sent = conn.sendall.call_args[0][0].decode()
    assert sent.startswith("200 OK")


def test_handle_connection_empty(server):
    conn = MagicMock()
    conn.recv.return_value = b""
    server.handle_connection(conn)
    conn.sendall.assert_not_called()


def _fake_socket_module(accept_side_effect):
    sock = MagicMock()
    sock.__enter__.return_value = sock
    sock.accept.side_effect = accept_side_effect
    return sock


def test_start_handles_request_and_keyboard_interrupt(server, capsys):
    conn = MagicMock()
    conn.__enter__.return_value = conn
    conn.recv.return_value = b"LOOKUP\nTo: x\n\n"
    sock = _fake_socket_module([(conn, ("1.1.1.1", 1)), KeyboardInterrupt()])
    with patch("voip.registar.socket.socket", return_value=sock):
        server.start()
    sock.bind.assert_called_once_with((server.host, server.port))
    assert "Zaustavljen" in capsys.readouterr().out


def test_start_survives_connection_error(server, capsys):
    conn = MagicMock()
    conn.__enter__.return_value = conn
    conn.recv.side_effect = OSError("puklo")
    sock = _fake_socket_module([(conn, ("1.1.1.1", 1)), KeyboardInterrupt()])
    with patch("voip.registar.socket.socket", return_value=sock):
        server.start()
    assert "Greška pri obradi" in capsys.readouterr().out
