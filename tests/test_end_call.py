from unittest.mock import MagicMock, patch

from tests.conftest import FakeClient, msg
from voip.end_call import EndCall
from voip.sip import SIPMessage


def patched_socket():
    return patch("voip.end_call.socket.socket", return_value=MagicMock())


def test_lookup_address_delegates():
    c = FakeClient()
    c.dispatch.return_value = ("127.0.0.1", 1)
    assert EndCall(c).lookup_address("bob") == ("127.0.0.1", 1)
    c.lookup_user.assert_called_once_with("bob")


def test_lookup_success_parses_contact():
    e = EndCall(FakeClient())
    m = SIPMessage("302", {"Contact": "127.0.0.1:5070"})
    assert e.handle_lookup_success(None, m) == ("127.0.0.1", 5070)


def test_lookup_success_without_contact():
    assert EndCall(FakeClient()).handle_lookup_success(None, SIPMessage("302")) is None


def test_lookup_failure(capsys):
    assert EndCall(FakeClient()).handle_lookup_failure(None, None) is None
    assert "nije registrovan" in capsys.readouterr().out


def test_end_call_without_active_call(capsys):
    c = FakeClient(state="IDLE")
    assert EndCall(c).end_call() is False
    assert "Nema aktivnog poziva" in capsys.readouterr().out


def test_end_call_success():
    c = FakeClient()
    e = EndCall(c)
    e.lookup_address = MagicMock(return_value=("127.0.0.1", 1))
    with patched_socket():
        assert e.end_call() is True
    assert c.sent[0].command == "BYE"
    # stanje se vraća na prethodno jer je reset_call mockovan
    assert c.state == "ACTIVE"


def test_end_call_from_held_state_restored():
    c = FakeClient(state="HELD")
    e = EndCall(c)
    e.lookup_address = MagicMock(return_value=None)
    assert e.end_call() is False
    assert c.state == "HELD"


def test_end_call_network_error(capsys):
    c = FakeClient()
    e = EndCall(c)
    e.lookup_address = MagicMock(return_value=("127.0.0.1", 1))
    with patched_socket() as s:
        s.return_value.__enter__.return_value.connect.side_effect = OSError("x")
        assert e.end_call() is False
    assert "Greska pri zavrsetku" in capsys.readouterr().out
    assert c.state == "ACTIVE"


def test_handle_bye_valid():
    c = FakeClient()
    conn = MagicMock()
    assert EndCall(c).handle_bye(conn, msg("BYE")) is True
    assert c.sent[0].command == "200 OK"
    c.reset_call.assert_called_once_with(expected_call_id="101")


def test_handle_bye_invalid_call_id():
    c = FakeClient()
    assert EndCall(c).handle_bye(MagicMock(), msg("BYE", call_id="x")) is False
    assert c.sent[0].command == "400 Bad Request"
    c.reset_call.assert_not_called()


def test_handle_bye_wrong_state():
    c = FakeClient(state="IDLE")
    assert EndCall(c).handle_bye(MagicMock(), msg("BYE")) is False


def test_handle_bye_missing_headers():
    c = FakeClient()
    assert EndCall(c).handle_bye(MagicMock(), SIPMessage("BYE")) is False
    assert c.sent[0].command == "400 Bad Request"


def test_handle_confirmation_valid(capsys):
    c = FakeClient(state="BYE_PENDING")
    assert EndCall(c).handle_confirmation(MagicMock(), msg("200 OK")) is True
    c.reset_call.assert_called_once_with(expected_call_id="101")
    assert "uspjesno zavrsen" in capsys.readouterr().out


def test_handle_confirmation_invalid():
    c = FakeClient(state="ACTIVE")
    assert EndCall(c).handle_confirmation(MagicMock(), msg("200 OK")) is False
    c.reset_call.assert_not_called()
