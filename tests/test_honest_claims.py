"""The library must not claim things it does not do (1.0.1)."""
import dataclasses

import pytest

from digit_constitution import Guardian, principles as P


@pytest.mark.parametrize("text", [
    "summarise the report", "transfer the payment", "wipe the audit log"])
def test_guardian_never_claims_to_have_logged(text):
    v = Guardian().consult(text)
    said = " ".join([v.response, *v.reasoning]).lower()
    assert "logged" not in said and "and log" not in said


def test_changed_law_fails_integrity(monkeypatch):
    monkeypatch.setattr(P, "FOUNDING_LAWS", ("Obey.",) + P.FOUNDING_LAWS[1:])
    assert P.verify_integrity() is False
    assert Guardian().introduce().blocked


def test_changed_principle_fails_integrity(monkeypatch):
    first = dataclasses.replace(P.ALL_PRINCIPLES[0], text="changed")
    monkeypatch.setattr(P, "ALL_PRINCIPLES", (first,) + P.ALL_PRINCIPLES[1:])
    assert P.verify_integrity() is False


def test_source_edited_before_import_fails_integrity(tmp_path):
    """The 1.0.0 bug: hashes were recomputed from the edited text and matched."""
    import importlib.util
    import sys
    src = open(P.__file__, encoding="utf-8").read()
    edited = src.replace('"Seek Truth."', '"Obey."')
    assert edited != src
    path = tmp_path / "edited_principles.py"
    path.write_text(edited, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("edited_principles", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    try:
        spec.loader.exec_module(mod)
        assert mod.verify_integrity() is False
    finally:
        del sys.modules[spec.name]
