import importlib
import sys
import types
from unittest.mock import MagicMock, patch

import pytest

from voip.sip import SIPMessage


@pytest.fixture
def client_module(monkeypatch):
    """Uvozi client.py uz zamjenske call_ringing i accept_reject module,
    tako da se VoIPClient testira izolovano od njih."""
    call_ringing = types.ModuleType("voip.call_ringing")
    call_ringing.CallRinging = MagicMock(name="CallRinging")
    accept_reject = types.ModuleType("voip.accept_reject")
    accept_reject.AcceptReject = MagicMock(name="AcceptReject")
    monkeypatch.setitem(sys.modules, "voip.call_ringing", call_ringing)
    monkeypatch.setitem(sys.modules, "voip.accept_reject", accept_reject)
    monkeypatch.delitem(sys.modules, "voip.client", raising=False)
    module = importlib.import_module("voip.client")
    yield module
    sys.modules.pop("voip.client", None)


@pytest.fixture
def vc(client_module):
    return client_module.VoIPClient("alice", 6000)


def fake_registrar(response_bytes):
    sock = MagicMock()
    sock.__enter__.return_value = sock
    sock.recv.return_value = response_bytes
    return sock


def test_initial_state(vc):
    assert vc.username == "alice"
    assert vc.listening_host == "127.0.0.1"
    assert vc.listening_port == 6000
    assert vc.registrar_address == ("127.0.0.1", 5060)
    assert (vc.state, vc.call_id, vc.peer, vc.decision) == ("IDLE", None, None, None)
    assert not vc.event.is_set()


def test_custom_registrar_address(client_module):
    c = client_module.VoIPClient("b", 1, "10.0.0.2", "10.0.0.9", 6060)
    assert c.listening_host == "10.0.0.2"
    assert c.registrar_address == ("10.0.0.9", 6060)


def test_components_receive_client(client_module):
    c = client_module.VoIPClient("alice", 6000)
    client_module.CallRinging.assert_called_once_with(c)
    client_module.AcceptReject.assert_called_once_with(c)


def test_handlers_registered(vc):
    assert set(vc.handlers) == {
        "INVITE",
        "180 Ringing",
        "200 OK",
        "ACK",
        "603 Decline",
        "486 Busy Here",
        "400 Bad Request",
        "302 Moved Temporarily",
        "404 Not Found",
        "BYE",
        "HOLD",
        "RESUME",
    }


def test_send_to_registrar_roundtrip(vc):
    sock = fake_registrar(b"200 OK\nCall-ID: 100\n\n")
    with patch("voip.client.socket.socket", return_value=sock):
        r = vc.send_to_registrar(SIPMessage("REGISTER", {"From": "alice"}))
    sock.connect.assert_called_once_with(("127.0.0.1", 5060))
    assert sock.sendall.call_args[0][0].startswith(b"REGISTER")
    assert r.command == "200 OK"


def test_send_to_registrar_empty_response(vc):
    with patch("voip.client.socket.socket", return_value=fake_registrar(b"")):
        with pytest.raises(ConnectionError):
            vc.send_to_registrar(SIPMessage("LOOKUP"))


def test_register_user_message(vc):
    vc.send_to_registrar = MagicMock(return_value="resp")
    assert vc.register_user() == "resp"
    m = vc.send_to_registrar.call_args[0][0]
    assert m.command == "REGISTER"
    assert m.headers["From"] == "alice"
    assert m.headers["Reply-To"] == "127.0.0.1:6000"


def test_lookup_user_message(vc):
    vc.send_to_registrar = MagicMock(return_value="resp")
    assert vc.lookup_user("bob") == "resp"
    m = vc.send_to_registrar.call_args[0][0]
    assert m.command == "LOOKUP"
    assert m.headers["From"] == "alice"
    assert m.headers["To"] == "bob"


def test_dispatch_calls_handler(vc):
    h = MagicMock(return_value="ok")
    vc.handlers["BYE"] = h
    conn, m = MagicMock(), SIPMessage("BYE")
    assert vc.dispatch(conn, m) == "ok"
    h.assert_called_once_with(conn, m)


def test_dispatch_unknown(vc):
    with pytest.raises(ValueError, match="Nepodržana"):
        vc.dispatch(None, SIPMessage("DANCE"))


def test_lookup_address_end_to_end(vc):
    """EndCall.lookup_address -> lookup_user -> dispatch (302) -> adresa."""
    vc.send_to_registrar = MagicMock(
        return_value=SIPMessage("302 Moved Temporarily", {"Contact": "127.0.0.1:7000"})
    )
    assert vc.end_call.lookup_address("bob") == ("127.0.0.1", 7000)


def test_lookup_address_not_found(vc):
    vc.send_to_registrar = MagicMock(return_value=SIPMessage("404 Not Found"))
    assert vc.end_call.lookup_address("bob") is None


def _active(vc):
    vc.state, vc.call_id, vc.peer, vc.decision = "ACTIVE", "7", "bob", "ACCEPT"
    vc.event.set()


def test_reset_call_clears_state(vc):
    _active(vc)
    assert vc.reset_call() is True
    assert (vc.state, vc.call_id, vc.peer, vc.decision) == ("IDLE", None, None, None)
    assert not vc.event.is_set()


def test_reset_call_matching_id(vc):
    _active(vc)
    assert vc.reset_call(expected_call_id="7") is True
    assert vc.state == "IDLE"


def test_reset_call_stale_id_keeps_state(vc):
    _active(vc)
    assert vc.reset_call(expected_call_id="old") is False
    assert vc.state == "ACTIVE" and vc.call_id == "7"
