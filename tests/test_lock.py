"""Locked client review sites: pages are encrypted, and with no credentials nothing is published."""
import base64
import json
import re

import pytest
from cryptography.exceptions import InvalidTag

from outfall.lock import credentials, decrypt_page, derive_key, env_name, lock_site


def _site(tmp_path):
    site = tmp_path / "falls-church-va"
    (site / "tracks" / "inspectors").mkdir(parents=True)
    (site / "index.html").write_text("<html><body><h1>Secret home VAR040065</h1></body></html>")
    (site / "tracks" / "inspectors" / "index.html").write_text("<html><body>Secret track</body></html>")
    (site / "player.css").write_text("body{}")
    return site


def _payload(path):
    return json.loads(re.search(r"window.__LOCK__=(\{.*?\});", path.read_text()).group(1))


def test_env_name():
    assert env_name("falls-church-va") == "OUTFALL_LOGIN_FALLS_CHURCH_VA"
    assert credentials("x", {"OUTFALL_LOGIN_X": "user:pa:ss"}) == ("user", "pa:ss")
    assert credentials("x", {"OUTFALL_LOGIN_X": "nopassword"}) is None
    assert credentials("x", {}) is None


def test_pages_are_encrypted_and_open_with_the_right_login(tmp_path):
    site = _site(tmp_path)
    env = {"OUTFALL_LOGIN_FALLS_CHURCH_VA": "Reviewer:s3cret pass"}
    assert lock_site(site, client_id="falls-church-va", title="Falls Church", accent="#1F4E5F", environ=env, iterations=1000)
    for page in site.rglob("*.html"):
        text = page.read_text()
        assert "Secret" not in text and "VAR040065" not in text
        assert 'name="password"' in text and "noindex" in text
    data = _payload(site / "index.html")
    salt = base64.b64decode(data["salt"])
    key = derive_key("  reviewer ", "s3cret pass", salt, data["iter"])   # username is not case or space sensitive
    assert "Secret home" in decrypt_page(data["iv"], data["ct"], key)
    with pytest.raises(InvalidTag):
        decrypt_page(data["iv"], data["ct"], derive_key("reviewer", "S3cret pass", salt, data["iter"]))
    assert (site / "player.css").exists()


def test_no_credentials_fails_closed(tmp_path):
    site = _site(tmp_path)
    assert not lock_site(site, client_id="falls-church-va", title="Falls Church", accent="#1F4E5F", environ={})
    assert [p.name for p in site.iterdir()] == ["index.html"]
    text = (site / "index.html").read_text()
    assert "Secret" not in text and "not been set up" in text
