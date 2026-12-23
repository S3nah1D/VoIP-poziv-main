import pytest

from tests.conftest import FakeConn, msg


def test_create_message(real_client):
    m = real_client.call_ringing.create_message("INVITE", "7", "bob", seq="3")
    assert m.command == "INVITE"
    assert m.headers == {"Call-ID": "7", "Seq": "3", "From": "alice", "To": "bob"}


def test_send_message(real_client, conn):
    cr = real_client.call_ringing
    cr.send_message(conn, cr.create_message("BYE", "7", "bob"))
    assert conn.sent[0].startswith("BYE\n")


# ---------- initiate_call ----------


def test_initiate_call_ok(real_client, conn, capsys):
    call_id = real_client.call_ringing.initiate_call(conn, "bob")
    assert real_client.state == "CALLING"
    assert real_client.call_id == call_id
    assert real_client.peer == "bob"
    assert conn.sent_commands() == ["INVITE"]
    assert call_id in capsys.readouterr().out


@pytest.mark.parametrize("target", ["", None])
def test_initiate_call_missing_target(real_client, conn, target):
    with pytest.raises(ValueError):
        real_client.call_ringing.initiate_call(conn, target)


def test_initiate_call_self(real_client, conn):
    with pytest.raises(ValueError):
        real_client.call_ringing.initiate_call(conn, "alice")


def test_initiate_call_when_busy(real_client, conn):
    real_client.state = "ACTIVE"
    with pytest.raises(RuntimeError):
        real_client.call_ringing.initiate_call(conn, "bob")
    assert real_client.state == "ACTIVE"


def test_initiate_call_send_failure_resets(real_client):
    class Broken(FakeConn):
        def sendall(self, data):
            raise OSError("pukla veza")

    with pytest.raises(OSError):
        real_client.call_ringing.initiate_call(Broken(), "bob")
    assert real_client.state == "IDLE"
    assert real_client.call_id is None


# ---------- handle_invite ----------


def invite(**kw):
    m = msg("INVITE", call_id="c1", sender="bob", to="alice")
    m.headers.update(kw)
    return m


def test_handle_invite_free_client(real_client, conn):
    assert real_client.call_ringing.handle_invite(conn, invite()) is True
    assert real_client.state == "INCOMING"
    assert real_client.call_id == "c1"
    assert real_client.peer == "bob"
    assert conn.sent_commands() == ["180 Ringing"]


def test_handle_invite_busy_keeps_existing_call(real_client, conn):
    real_client.state, real_client.call_id, real_client.peer = "ACTIVE", "old", "eve"
    assert real_client.call_ringing.handle_invite(conn, invite()) is False
    assert conn.sent_commands() == ["486 Busy Here"]
    assert (real_client.state, real_client.call_id, real_client.peer) == (
        "ACTIVE",
        "old",
        "eve",
    )


def test_handle_invite_missing_headers(real_client, conn):
    m = invite()
    del m.headers["Call-ID"]
    with pytest.raises(ValueError):
        real_client.call_ringing.handle_invite(conn, m)


def test_handle_invite_wrong_target(real_client, conn):
    with pytest.raises(ValueError):
        real_client.call_ringing.handle_invite(conn, invite(To="carol"))


def test_handle_invite_send_failure_resets(real_client):
    class Broken(FakeConn):
        def sendall(self, data):
            raise OSError("x")

    with pytest.raises(OSError):
        real_client.call_ringing.handle_invite(Broken(), invite())
    assert real_client.state == "IDLE"


# ---------- handle_ringing ----------


def outgoing(client, state="CALLING"):
    client.state, client.call_id, client.peer = state, "c9", "bob"


@pytest.mark.parametrize("state", ["CALLING", "RINGING"])
def test_handle_ringing_ok(real_client, conn, state, capsys):
    outgoing(real_client, state)
    m = msg("180 Ringing", call_id="c9", sender="bob", to="alice")
    assert real_client.call_ringing.handle_ringing(conn, m) is True
    assert real_client.state == "RINGING"
    assert "Zvoni" in capsys.readouterr().out


def test_handle_ringing_wrong_call_id(real_client, conn):
    outgoing(real_client)
    m = msg("180 Ringing", call_id="zz", sender="bob", to="alice")
    assert real_client.call_ringing.handle_ringing(conn, m) is False
    assert real_client.state == "CALLING"


def test_handle_ringing_wrong_state(real_client, conn):
    outgoing(real_client, "ACTIVE")
    m = msg("180 Ringing", call_id="c9", sender="bob", to="alice")
    assert real_client.call_ringing.handle_ringing(conn, m) is False


def test_handle_ringing_without_call(real_client, conn):
    m = msg("180 Ringing", call_id="c9", sender="bob", to="alice")
    assert real_client.call_ringing.handle_ringing(conn, m) is False
