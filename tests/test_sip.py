from voip.sip import SIPMessage


def test_defaults():
    m = SIPMessage("INVITE")
    assert m.command == "INVITE"
    assert m.headers == {}
    assert m.body == ""


def test_default_headers_not_shared():
    a, b = SIPMessage("A"), SIPMessage("B")
    a.headers["X"] = "1"
    assert b.headers == {}


def test_serialize():
    m = SIPMessage("REGISTER", {"From": "alice", "Seq": "1"}, "tijelo")
    assert m.serialize() == "REGISTER\nFrom: alice\nSeq: 1\n\ntijelo"


def test_serialize_without_headers():
    assert SIPMessage("200 OK").serialize() == "200 OK\n\n"


def test_parse():
    m = SIPMessage.parse("LOOKUP\nFrom: alice\nTo: bob\n\nbody")
    assert m.command == "LOOKUP"
    assert m.headers == {"From": "alice", "To": "bob"}
    assert m.body == "body"


def test_parse_value_with_colon():
    m = SIPMessage.parse("302 Moved Temporarily\nContact: 127.0.0.1:5070\n\n")
    assert m.headers["Contact"] == "127.0.0.1:5070"


def test_parse_strips_whitespace():
    m = SIPMessage.parse("  BYE  \n From :  alice \n\n")
    assert m.command == "BYE"
    assert m.headers == {"From": "alice"}


def test_parse_ignores_lines_without_colon():
    m = SIPMessage.parse("BYE\nnepravilno\nFrom: a\n\n")
    assert m.headers == {"From": "a"}


def test_parse_empty():
    m = SIPMessage.parse("")
    assert m.command == ""
    assert m.headers == {}
    assert m.body == ""


def test_roundtrip():
    original = SIPMessage("INVITE", {"Call-ID": "7", "From": "a"}, "sdp")
    copy = SIPMessage.parse(original.serialize())
    assert (copy.command, copy.headers, copy.body) == (
        original.command,
        original.headers,
        original.body,
    )
