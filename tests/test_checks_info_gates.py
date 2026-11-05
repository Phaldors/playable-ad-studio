"""Regresyon (2026-11-05): bilgi kapıları (info_*, ör. sıkı 3:1 kontrast) üretimi durdurmamalı; zorunlu kapılar durdurur."""
from studio import checks


def run(monkeypatch, flat):
    monkeypatch.setattr(checks.gates, "check_file", lambda b, p: {"flat": flat, "details": {}})
    monkeypatch.setattr(checks, "check_g15", lambda b, p, m: {})
    monkeypatch.setattr(checks, "check_g17", lambda h, r: (True, ""))
    monkeypatch.setattr(checks.Path, "read_text", lambda self: "")
    return checks.check_playable(None, "x.html", "memory")


def test_failing_info_gate_does_not_fail_the_run(monkeypatch):
    c = run(monkeypatch, {"G1[p]": True, "info_G6_siki_3to1[p]": False})
    assert c["ok"] and c["failed"] == []


def test_failing_mandatory_gate_still_fails(monkeypatch):
    c = run(monkeypatch, {"G1[p]": False, "info_G6_siki_3to1[p]": False})
    assert not c["ok"] and c["failed"] == ["G1[p]"]


def test_g16_single_call_promoted_from_info_is_mandatory(monkeypatch):
    c = run(monkeypatch, {"info_G3d_tek_cagri[p]": False})
    assert not c["ok"] and c["failed"] == ["G16_tek_cagri[p]"]
