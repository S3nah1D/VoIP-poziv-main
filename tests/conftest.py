import threading
from unittest.mock import MagicMock

import pytest

from sip import SIPMessage


class FakeClient:
    """Minimalni klijent koji koriste EndCall i HoldResume."""

    def __init__(self, state="ACTIVE"):
        self.lock = threading.Lock()
        self.state = state
        self.call_id = "101"
        self.peer = "bob"
        self.username = "alice"
        self.sent = []

        self.call_ringing = MagicMock()
        self.call_ringing.create_message.side_effect = (
            lambda cmd, cid, to: SIPMessage(
                cmd, {"Call-ID": cid, "To": to}
            )
        )
        self.call_ringing.send_message.side_effect = (
            lambda conn, msg: self.sent.append(msg)
        )
        self.accept_reject = MagicMock()
        self.end_call = MagicMock()
        self.end_call.lookup_address.return_value = ("127.0.0.1", 6000)
        self.dispatch = MagicMock(return_value=True)
        self.lookup_user = MagicMock(return_value="resp")
        self.reset_call = MagicMock()


@pytest.fixture
def client():
    return FakeClient()


def msg(command, call_id="101", sender="bob", to="alice"):
    return SIPMessage(
        command, {"Call-ID": call_id, "From": sender, "To": to}
    )


class FakeConn:
    """Lažni TCP soket: recv čita iz bafera, sendall bilježi poslano."""

    def __init__(self, incoming=b""):
        self.buf = bytearray(incoming)
        self.sent = []

    def sendall(self, data):
        self.sent.append(data.decode("utf-8"))

    def recv(self, n):
        chunk = bytes(self.buf[:n])
        del self.buf[:n]
        return chunk

    def settimeout(self, t):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def sent_commands(self):
        return [s.split("\n", 1)[0] for s in self.sent]


@pytest.fixture
def conn():
    return FakeConn()


@pytest.fixture
def real_client():
    """Pravi VoIPClient sa pravim CallRinging/AcceptReject komponentama."""
    import importlib
    import sys

    for name in ("call_ringing", "accept_reject", "client"):
        mod = sys.modules.get(name)
        # ukloni eventualne zamjenske module iz test_client.py
        if mod is not None and not hasattr(mod, "__file__"):
            sys.modules.pop(name)
    client = importlib.import_module("client")
    return client.VoIPClient("alice", 6000)
