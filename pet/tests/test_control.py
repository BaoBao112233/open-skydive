import json
import threading
from unittest.mock import create_autospec

import pytest

import control
from conftest import connect


@pytest.fixture
def target():
    mock = create_autospec(control.PetTarget, instance=True)
    mock.set_skin.return_value = True
    mock.list_skins.return_value = ([{"id": "jarvis", "name": "Jarvis"}], "jarvis")
    mock.set_appearance.return_value = {"height": 112}
    return mock


@pytest.fixture
def server(target, tmp_path):
    srv = control.ControlServer(target, tmp_path, timeout=2.0)
    srv.start()
    done = threading.Event()

    def pump():
        while not done.wait(0.005):
            srv.pump()

    thread = threading.Thread(target=pump)
    thread.start()
    yield srv
    done.set()
    thread.join()
    srv.stop()


def raw(server, payload: bytes):
    with connect(server.port) as sock:
        sock.sendall(payload)
        return json.loads(sock.makefile("rb").readline())


def call(server, op, **args):
    return raw(server, json.dumps({"token": server.token, "op": op, **args}).encode() + b"\n")


def test_pet_json_lifecycle(target, tmp_path):
    srv = control.ControlServer(target, tmp_path)
    srv.start()
    info = json.loads((tmp_path / "pet.json").read_text())
    assert info == {"port": srv.port, "token": srv.token} and len(srv.token) >= 32
    srv.stop()
    assert not (tmp_path / "pet.json").exists()


@pytest.mark.parametrize("token", ["wrong", "", None, 7, "sai mật khẩu"])
def test_auth_failure(server, target, token):
    reply = raw(server, json.dumps({"token": token, "op": "quit"}).encode() + b"\n")
    assert reply == {"ok": False, "error": "unauthorized"}
    target.request_quit.assert_not_called()


def test_oversize_and_bad_json(server):
    assert raw(server, b"x" * (control.MAX_LINE + 10) + b"\n")["error"] == "line too long"
    assert raw(server, b"{nope\n")["error"] == "invalid JSON"
    assert raw(server, b"[1]\n")["error"] == "unauthorized"


def test_every_op(server, target):
    assert call(server, "ping") == {"ok": True}
    for value in control.STATES:
        assert call(server, "state", value=value)["ok"]
        target.set_state.assert_called_with(value)
    assert call(server, "say", text="xin chào")["ok"]
    target.say.assert_called_with("xin chào")
    assert call(server, "skins")["active"] == "jarvis"
    assert call(server, "set_skin", id="miu")["ok"]
    assert call(server, "appearance", hue=10, name=" Bo ") == {"ok": True, "height": 112}
    target.set_appearance.assert_called_with({"hue": 10, "name": "Bo"})
    assert call(server, "language", value="ja")["ok"]
    assert call(server, "quit")["ok"]
    target.request_quit.assert_called_once()


@pytest.mark.parametrize("op,args", [
    ("state", {"value": "dancing"}), ("say", {"text": "a" * 501}), ("say", {}),
    ("appearance", {"opacity": 5}), ("appearance", {"hue": True}), ("appearance", {"name": ""}),
    ("language", {"value": "xx"}), ("set_skin", {"id": 3}), ("nope", {}), (["a"], {}),
])
def test_invalid_requests(server, op, args):
    assert call(server, op, **args)["ok"] is False


def test_unknown_skin_and_internal_error(server, target):
    target.set_skin.return_value = False
    assert call(server, "set_skin", id="zzz")["error"] == "unknown skin id"
    target.say.side_effect = RuntimeError("boom")
    assert call(server, "say", text="hi")["error"] == "internal error: RuntimeError"
