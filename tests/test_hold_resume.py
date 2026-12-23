from unittest.mock import MagicMock, patch

import pytest

from tests.conftest import FakeClient, msg
from voip.hold_resume import HoldResume


def patched_socket():
    return patch("voip.hold_resume.socket.socket", return_value=MagicMock())


def test_handle_hold_ok(capsys):
    c = FakeClient("ACTIVE")
    assert HoldResume(c).handle_hold(MagicMock(), msg("HOLD")) is True
    assert c.state == "HELD"
    assert c.sent[0].command == "200 OK"
    assert "Na čekanju" in capsys.readouterr().out


def test_handle_resume_ok(capsys):
    c = FakeClient("HELD")
    assert HoldResume(c).handle_resume(MagicMock(), msg("RESUME")) is True
    assert c.state == "ACTIVE"
    assert "Aktivan" in capsys.readouterr().out


@pytest.mark.parametrize(
    "state,command",
    [
        ("HELD", "HOLD"),
        ("ACTIVE", "RESUME"),
        ("IDLE", "HOLD"),
    ],
)
def test_handle_wrong_state(state, command):
    c = FakeClient(state)
    h = HoldResume(c)
    fn = h.handle_hold if command == "HOLD" else h.handle_resume
    assert fn(MagicMock(), msg(command)) is False
    assert c.state == state
    assert c.sent[0].command == "400 Bad Request"


def test_handle_wrong_peer():
    c = FakeClient("ACTIVE")
    assert HoldResume(c).handle_hold(MagicMock(), msg("HOLD", sender="eve")) is False
    assert c.state == "ACTIVE"


def test_handle_send_failure_rolls_back():
    c = FakeClient("ACTIVE")
    c.call_ringing.send_message.side_effect = OSError("pukla veza")
    with pytest.raises(OSError):
        HoldResume(c).handle_hold(MagicMock(), msg("HOLD"))
    assert c.state == "ACTIVE"


def test_hold_call_sends_request():
    c = FakeClient("ACTIVE")
    with patched_socket():
        assert HoldResume(c).hold_call() is True
    assert c.sent[0].command == "HOLD"
    # dispatch je mockovan (potvrdu ne obrađuje), pa finally vraća prethodno stanje
    assert c.state == "ACTIVE"


def test_resume_call_sends_request():
    c = FakeClient("HELD")
    with patched_socket():
        assert HoldResume(c).resume_call() is True
    assert c.sent[0].command == "RESUME"


def test_change_state_not_allowed(capsys):
    c = FakeClient("HELD")
    assert HoldResume(c).hold_call() is False
    assert "nije dozvoljena" in capsys.readouterr().out
    assert c.state == "HELD"


def test_change_state_lookup_fails():
    c = FakeClient("ACTIVE")
    c.end_call.lookup_address.return_value = None
    assert HoldResume(c).hold_call() is False
    assert c.state == "ACTIVE"


def test_change_state_network_error(capsys):
    c = FakeClient("ACTIVE")
    with patched_socket() as s:
        s.return_value.__enter__.return_value.connect.side_effect = OSError("x")
        assert HoldResume(c).hold_call() is False
    assert "Greska pri promjeni" in capsys.readouterr().out
    assert c.state == "ACTIVE"


@pytest.mark.parametrize(
    "pending,target",
    [
        ("HOLD_PENDING", "HELD"),
        ("RESUME_PENDING", "ACTIVE"),
    ],
)
def test_confirmation_valid(pending, target):
    c = FakeClient(pending)
    assert HoldResume(c).handle_confirmation(MagicMock(), msg("200 OK")) is True
    assert c.state == target


def test_confirmation_not_pending():
    c = FakeClient("ACTIVE")
    assert HoldResume(c).handle_confirmation(MagicMock(), msg("200 OK")) is False


def test_confirmation_wrong_call_id():
    c = FakeClient("HOLD_PENDING")
    assert (
        HoldResume(c).handle_confirmation(MagicMock(), msg("200 OK", call_id="zz"))
        is False
    )
    assert c.state == "HOLD_PENDING"
