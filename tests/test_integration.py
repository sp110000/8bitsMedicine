"""Integración director externo (ChatGPT/MCP/REST): pytest -q tests/test_integration.py"""
import json, sys, threading, urllib.request
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio import ops, mcp, server, remaster

EP02 = json.loads((ROOT / "projects/mkr/embriologia_ep02_teoria_cromosomica.mkr.json").read_text(encoding="utf-8"))
RM = json.loads((ROOT / "projects/remaster/embriologia_ep01_remaster.json").read_text(encoding="utf-8"))


def test_mcp_tools_list_has_all_operations():
    names = {t["name"] for t in mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]}
    assert {"list_voices", "preview_voice", "validate_project", "generate_narration", "render_preview",
            "render_video", "get_render_status", "get_render_result"} <= names


def test_no_espeak_and_male_default():
    v = ops.list_voices()
    assert v["default"] == "kokoro:em_alex" and not any("espeak" in x["id"] for x in v["voices"])


def test_validate_mkr_and_remaster():
    assert ops.validate_project(EP02)["valid"]
    assert ops.validate_project("projects/remaster/embriologia_ep01_remaster.json")["valid"]


@pytest.mark.parametrize("p", ["../../etc/passwd", "/etc/passwd", "studio/server.py"])
def test_path_traversal_rejected(p):
    assert not ops.validate_project(p)["valid"]


def test_remaster_rejects_commands_and_outside_video():
    bad = json.loads(json.dumps(RM)); bad["scenes"][0]["command"] = "rm -rf /"
    assert remaster.validate(bad)
    bad = json.loads(json.dumps(RM)); bad["source_video"] = "/etc/hosts"
    assert remaster.validate(bad)


def test_retime_keeps_or_extends_never_cuts():
    plan = [{"id": s["id"], "speech": (s["end"] - s["start"]) * f, "speed": 1, "marks": []}
            for s, f in zip(RM["scenes"], [0.5, 1.2, 2.0, 0.9, 0.5, 0.5, 0.5])]
    rm = dict(RM); rm.pop("duration", None)  # sin objetivo fijo: nunca recorta, sólo alarga
    rows = remaster.retime(rm, plan)
    for r, s in zip(rows, RM["scenes"]):
        assert r["new_len"] >= s["end"] - s["start"] - 1e-6 and r["slow"] <= remaster.MAX_SLOW + 1e-9


def test_http_auth_and_mcp_over_http():
    srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}).encode()
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/mcp", body, {"Content-Type": "application/json"}))
    assert e.value.code == 401
    r = json.loads(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/mcp", body,
                   {"Content-Type": "application/json", "Authorization": f"Bearer {server.TOKEN}"})).read())
    assert r["result"]["serverInfo"]["name"] == "8bitsmedicine-studio"
    srv.shutdown()


def test_signed_links_expire_and_resist_tampering(tmp_path, monkeypatch):
    import time as _t
    from studio import delivery
    from studio.config import OUTPUT
    d = OUTPUT / "api" / "_test_dl"; d.mkdir(parents=True, exist_ok=True); f = d / "video.mp4"; f.write_bytes(b"x" * 5000)
    monkeypatch.setenv("BITS_PUBLIC_URL", "https://ejemplo.trycloudflare.com")
    s = delivery.sign(f, ttl=120)
    assert s["url"].startswith("https://ejemplo.trycloudflare.com/dl/") and s["absolute"] and server.TOKEN not in s["url"]
    exp, sig, rel = s["url"].split("/dl/")[1].split("/", 2)
    assert delivery.verify(exp, sig, rel) == f.resolve()
    assert delivery.verify(str(int(exp) + 1), sig, rel) is None
    assert delivery.verify(exp, sig, "../../etc/passwd") is None
    assert delivery.verify(str(int(_t.time()) - 5), delivery._sig(int(_t.time()) - 5, rel), rel) is None  # caducado
    c = delivery.chunk(s["file_id"], 0, 64 * 1024); assert c["bytes_total"] == 5000 and c["chunks"] == 1


def test_mcp_lists_delivery_tools():
    names = {t["name"] for t in mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]}
    assert {"list_renders", "get_file_chunk", "get_render_result"} <= names
