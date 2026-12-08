"""A client that disconnects is not reported as a server error; real errors still are."""
from review import server


def _report(error, capsys):
    srv = server.Server.__new__(server.Server)      # handle_error needs no socket
    try:
        raise error
    except type(error):
        srv.handle_error(None, ("127.0.0.1", 1))
    return capsys.readouterr().err


def test_disconnect_is_silent(capsys):
    assert _report(BrokenPipeError(), capsys) == ""
    assert _report(ConnectionResetError(), capsys) == ""


def test_other_errors_are_still_printed(capsys):
    assert "ValueError" in _report(ValueError("boom"), capsys)
