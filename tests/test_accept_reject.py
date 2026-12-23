import threading
from unittest.mock import MagicMock, patch

import pytest

from tests.conftest import FakeConn, msg


def set_call(client, state, call_id="c1", peer="bob", decision=None):
    client.state, client.call_id, client.peer, client.decision = (
        state,
        call_id,
        peer,
        decision,
    )


def incoming_invite():
    return msg("INVITE", call_id="c1", sender="bob", to="alice")


def ack(call_id="c1"):
    return msg("ACK", call_id=call_id, sender="bob", to="alice")


# ---------- receive_message / valid_message ----------


def test_receive_message_lf(real_client):
    c = FakeConn(b"180 Ringing\nCall-ID: 1\n\n")
    m = real_client.accept_reject.receive_message(c)
    assert m.command == "180 Ringing" and m.headers["Call-ID"] == "1"


def test_receive_message_crlf(real_client):
    c = FakeConn(b"BYE\r\nCall-ID: 1\r\n\r\n")
    assert real_client.accept_reject.receive_message(c).command == "BYE"


def test_receive_message_leaves_next_message(real_client):
    c = FakeConn(b"ACK\n\nBYE\n\n")
    real_client.accept_reject.receive_message(c)
    assert bytes(c.buf) == b"BYE\n\n"


def test_receive_message_connection_closed(real_client):
    with pytest.raises(ConnectionError):
        real_client.accept_reject.receive_message(FakeConn(b"BYE\nFrom"))


def test_valid_message(real_client):
    set_call(real_client, "ACTIVE")
    ar = real_client.accept_reject
    assert ar.valid_message(ack()) is True
    assert ar.valid_message(ack("other")) is False


def test_valid_message_no_call(real_client):
    assert real_client.accept_reject.valid_message(ack()) is False


# ---------- accept_call / reject_call ----------


@pytest.mark.parametrize(
    "method,decision", [("accept_call", "ACCEPT"), ("reject_call", "REJECT")]
)
def test_decision_recorded(real_client, method, decision):
    set_call(real_client, "INCOMING")
    assert getattr(real_client.accept_reject, method)() is True
    assert real_client.decision == decision
    assert real_client.state == "CONNECTING"
    assert real_client.event.is_set()


@pytest.mark.parametrize("method", ["accept_call", "reject_call"])
def test_decision_without_incoming(real_client, method, capsys):
    assert getattr(real_client.accept_reject, method)() is False
    assert "Nema dolaznog poziva" in capsys.readouterr().out


# ---------- handle_invite (puni tok) ----------


def decide(client, method):
    """Zamijeni event.wait tako da korisnik 'odluči' u trenutku čekanja."""

    def fake_wait(timeout=None):
        getattr(client.accept_reject, method)()
        return True

    client.event.wait = fake_wait


def test_invite_busy(real_client, conn):
    set_call(real_client, "ACTIVE", call_id="old")
    assert real_client.accept_reject.handle_invite(conn, incoming_invite()) is False
    assert conn.sent_commands() == ["486 Busy Here"]


def test_invite_accepted_full_flow(real_client):
    decide(real_client, "accept_call")
    conn = FakeConn(b"ACK\nCall-ID: c1\nSeq: 1\nFrom: bob\nTo: alice\n\n")
    assert real_client.accept_reject.handle_invite(conn, incoming_invite()) is True
    assert conn.sent_commands() == ["180 Ringing", "200 OK"]
    assert (
        real_client.state == "ACTIVE"
    )  # finally ne smije obrisati uspostavljeni poziv


def test_invite_rejected(real_client):
    decide(real_client, "reject_call")
    conn = FakeConn()
    assert real_client.accept_reject.handle_invite(conn, incoming_invite()) is False
    assert conn.sent_commands() == ["180 Ringing", "603 Decline"]
    assert real_client.state == "IDLE"


def test_invite_timeout_rejects(real_client, capsys):
    real_client.event.wait = lambda timeout=None: False
    conn = FakeConn()
    assert real_client.accept_reject.handle_invite(conn, incoming_invite()) is False
    assert conn.sent_commands()[-1] == "603 Decline"
    assert real_client.state == "IDLE"
    assert "isteklo" in capsys.readouterr().out


def test_invite_unknown_decision_cleans_up(real_client):
    real_client.event.wait = lambda timeout=None: True  # decision ostaje None
    assert (
        real_client.accept_reject.handle_invite(FakeConn(), incoming_invite()) is False
    )
    assert real_client.state == "IDLE"


def test_invite_real_thread_accept(real_client):
    """Korisnik prihvata iz druge niti dok handle_invite čeka."""
    conn = FakeConn(b"ACK\nCall-ID: c1\nSeq: 1\nFrom: bob\nTo: alice\n\n")

    def user():
        while real_client.state != "INCOMING":
            pass
        real_client.accept_reject.accept_call()

    t = threading.Thread(target=user, daemon=True)
    t.start()
    assert real_client.accept_reject.handle_invite(conn, incoming_invite()) is True
    t.join(2)
    assert real_client.state == "ACTIVE"


# ---------- handle_ok / confirm_accept / handle_ack ----------


def test_handle_ok_unsupported_state(real_client, conn):
    assert real_client.accept_reject.handle_ok(conn, msg("200 OK")) is False


def test_handle_ok_routes_hold_confirmation(real_client, conn):
    set_call(real_client, "HOLD_PENDING")
    m = msg("200 OK", call_id="c1", sender="bob", to="alice")
    assert real_client.accept_reject.handle_ok(conn, m) is True
    assert real_client.state == "HELD"


def test_handle_ok_routes_bye_confirmation(real_client, conn):
    set_call(real_client, "BYE_PENDING")
    m = msg("200 OK", call_id="c1", sender="bob", to="alice")
    assert real_client.accept_reject.handle_ok(conn, m) is True
    assert real_client.state == "IDLE"


def test_confirm_accept_sends_ack(real_client, conn):
    set_call(real_client, "RINGING")
    m = msg("200 OK", call_id="c1", sender="bob", to="alice")
    assert real_client.accept_reject.handle_ok(conn, m) is True
    assert conn.sent_commands() == ["ACK"]
    assert real_client.state == "ACTIVE"


def test_confirm_accept_invalid(real_client, conn):
    set_call(real_client, "CALLING")
    m = msg("200 OK", call_id="x", sender="bob", to="alice")
    assert real_client.accept_reject.confirm_accept(conn, m) is False
    assert conn.sent == []


def test_confirm_accept_call_changed_meanwhile(real_client, conn):
    set_call(real_client, "CALLING", call_id="other")
    ar = real_client.accept_reject
    ar.valid_message = lambda m: True
    m = msg("200 OK", call_id="c1", sender="bob", to="alice")
    assert ar.confirm_accept(conn, m) is False
    assert real_client.state == "CALLING"


def test_handle_ack_ok(real_client, conn):
    set_call(real_client, "CONNECTING", decision="ACCEPT")
    assert real_client.accept_reject.handle_ack(conn, ack()) is True
    assert real_client.state == "ACTIVE"


@pytest.mark.parametrize(
    "state,decision", [("INCOMING", "ACCEPT"), ("CONNECTING", "REJECT")]
)
def test_handle_ack_wrong_state_or_decision(real_client, conn, state, decision):
    set_call(real_client, state, decision=decision)
    assert real_client.accept_reject.handle_ack(conn, ack()) is False
    assert real_client.state == state


def test_handle_ack_invalid_message(real_client, conn):
    set_call(real_client, "CONNECTING", decision="ACCEPT")
    assert real_client.accept_reject.handle_ack(conn, ack("zz")) is False


# ---------- reject / busy / bad request ----------


@pytest.mark.parametrize(
    "method,text", [("handle_reject", "odbio"), ("handle_busy", "zauzet")]
)
def test_outgoing_attempt_finished(real_client, conn, method, text, capsys):
    set_call(real_client, "RINGING")
    m = msg("603 Decline", call_id="c1", sender="bob", to="alice")
    assert getattr(real_client.accept_reject, method)(conn, m) is False
    assert real_client.state == "IDLE" and real_client.call_id is None
    assert text in capsys.readouterr().out


@pytest.mark.parametrize("state,call_id", [("ACTIVE", "c1"), ("CALLING", "zz")])
def test_late_reject_does_not_touch_call(real_client, conn, state, call_id):
    set_call(real_client, state)
    m = msg("603 Decline", call_id=call_id, sender="bob", to="alice")
    assert real_client.accept_reject.handle_reject(conn, m) is False
    assert real_client.state == state and real_client.call_id == "c1"


def test_handle_bad_request(real_client, conn, capsys):
    assert (
        real_client.accept_reject.handle_bad_request(conn, msg("400 Bad Request"))
        is False
    )
    assert "nije prihvacen" in capsys.readouterr().out


# ---------- make_call ----------


def scripted(client, *commands):
    """receive_message koji vraća odgovore peera za tekući Call-ID."""
    it = iter(commands)

    def receive(connection):
        return msg(next(it), call_id=client.call_id, sender="bob", to="alice")

    client.accept_reject.receive_message = receive


def test_make_call_success(real_client):
    scripted(real_client, "180 Ringing", "200 OK")
    with patch("voip.accept_reject.socket.socket") as s:
        conn = s.return_value.__enter__.return_value
        assert real_client.accept_reject.make_call("bob", ("127.0.0.1", 7000)) is True
    conn.connect.assert_called_once_with(("127.0.0.1", 7000))
    assert real_client.state == "ACTIVE"


def test_make_call_busy(real_client):
    scripted(real_client, "486 Busy Here")
    with patch("voip.accept_reject.socket.socket"):
        assert real_client.accept_reject.make_call("bob", ("h", 1)) is False
    assert real_client.state == "IDLE"


def test_make_call_declined_after_ringing(real_client):
    scripted(real_client, "180 Ringing", "603 Decline")
    with patch("voip.accept_reject.socket.socket"):
        assert real_client.accept_reject.make_call("bob", ("h", 1)) is False
    assert real_client.state == "IDLE"


def test_make_call_unmatched_reply_aborts_and_resets(real_client):
    real_client.accept_reject.receive_message = lambda c: msg(
        "180 Ringing", call_id="tudji", sender="bob", to="alice"
    )
    with patch("voip.accept_reject.socket.socket"):
        assert real_client.accept_reject.make_call("bob", ("h", 1)) is False
    assert real_client.state == "IDLE"


def test_make_call_connect_error(real_client, capsys):
    with patch("voip.accept_reject.socket.socket") as s:
        s.return_value.__enter__.return_value.connect.side_effect = OSError("odbijeno")
        assert real_client.accept_reject.make_call("bob", ("h", 1)) is False
    assert "Greska pri pozivanju" in capsys.readouterr().out


def test_make_call_already_in_call(real_client):
    set_call(real_client, "ACTIVE")
    with patch("voip.accept_reject.socket.socket"):
        assert real_client.accept_reject.make_call("bob", ("h", 1)) is False
    assert real_client.state == "ACTIVE"


# ---------- handle_connection / listen ----------


def test_handle_connection_ok(real_client):
    conn = MagicMock()
    ar = real_client.accept_reject
    ar.receive_message = MagicMock(return_value=msg("BYE"))
    real_client.dispatch = MagicMock(return_value="rez")
    assert ar.handle_connection(conn) == "rez"
    conn.settimeout.assert_called_once_with(5)
    conn.__exit__.assert_called()


def test_handle_connection_error(real_client, capsys):
    conn = MagicMock()
    real_client.accept_reject.receive_message = MagicMock(
        side_effect=ConnectionError("x")
    )
    assert real_client.accept_reject.handle_connection(conn) is False
    assert "Greska" in capsys.readouterr().out


def test_handle_connection_unknown_command(real_client):
    conn = FakeConn(b"DANCE\n\n")
    assert real_client.accept_reject.handle_connection(conn) is False


def test_listen_spawns_thread_and_stops_on_oserror(real_client):
    server = MagicMock()
    c = MagicMock()
    server.accept.side_effect = [(c, ("h", 1)), OSError("zatvoren")]
    with patch("voip.accept_reject.threading.Thread") as T:
        real_client.accept_reject.listen(server)
    T.assert_called_once_with(
        target=real_client.accept_reject.handle_connection, args=(c,), daemon=True
    )
    T.return_value.start.assert_called_once()
