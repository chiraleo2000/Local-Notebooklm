from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.auth import (
    constant_time_equals,
    decrypt_secret,
    encrypt_secret,
    hash_password,
    hash_token,
    validate_password_strength,
    verify_password,
    verify_totp,
)
from app.schemas import RegisterIn, WorkspaceIn, ChatMessageIn, WebSourceIn
from app.services.chunking import approx_tokens, chunk_text, truncate_to_budget
from app.services.retrieve_rrf import rrf_fuse
from app.services.security import sanitize_filename, validate_public_http_url
import pyotp


class TestPassword:
    def test_strength_too_short(self):
        assert validate_password_strength("Ab1") is not None

    def test_strength_no_upper(self):
        assert validate_password_strength("password1") is not None

    def test_strength_no_digit(self):
        assert validate_password_strength("Password") is not None

    def test_strength_ok(self):
        assert validate_password_strength("Password1") is None

    def test_hash_and_verify(self):
        h = hash_password("Password1")
        assert verify_password("Password1", h)
        assert not verify_password("Password2", h)

    def test_long_password_truncated_to_72_bytes(self):
        long_pw = "A1" + ("x" * 200)
        h = hash_password(long_pw)
        assert verify_password(long_pw, h)


class TestCryptoSession:
    def test_token_hash_deterministic(self):
        first = hash_token("tok")
        second = hash_token("tok")
        other = hash_token("tok2")
        assert first == second
        assert first != other

    def test_fernet_roundtrip(self):
        enc = encrypt_secret("mfa-secret")
        assert enc != "mfa-secret"
        assert decrypt_secret(enc) == "mfa-secret"

    def test_constant_time_equals(self):
        left = "abc"
        assert constant_time_equals(left, "abc")
        assert not constant_time_equals(left, "abd")


class TestMfa:
    def test_totp_valid_and_invalid(self):
        secret = pyotp.random_base32()
        assert verify_totp(secret, pyotp.TOTP(secret).now())
        assert not verify_totp(secret, "999999")


class TestChunking:
    def test_empty(self):
        assert chunk_text("") == []
        assert chunk_text("   ") == []

    def test_overlap_produces_multiple(self):
        text = " ".join(f"w{i}" for i in range(1000))
        chunks = chunk_text(text, chunk_tokens=80, overlap_ratio=0.2)
        assert len(chunks) >= 3

    def test_approx_tokens_positive(self):
        assert approx_tokens("abcd") >= 1

    def test_truncate_budget_stops(self):
        parts = ["aaaa", "bbbb", "c" * 5000]
        out = truncate_to_budget(parts, budget_tokens=5)
        assert 1 <= len(out) <= 2


class TestRrf:
    def test_overlap_wins(self):
        scores = rrf_fuse([["a", "b"], ["b", "c"]], k=60)
        assert scores["b"] == max(scores.values())

    def test_empty_lists(self):
        assert rrf_fuse([]) == {}
        assert rrf_fuse([[], []]) == {}


class TestSecurity:
    @pytest.mark.parametrize(
        "name,expect_safe",
        [
            ("../../etc/passwd", True),
            ("a/b/c.txt", True),
            ("normal.pdf", True),
            ("", True),
            ("weird name!!.pdf", True),
        ],
    )
    def test_sanitize_filename(self, name, expect_safe):
        out = sanitize_filename(name)
        assert expect_safe
        assert ".." not in out
        assert "/" not in out
        assert "\\" not in out
        assert len(out) > 0

    @pytest.mark.parametrize(
        "url,ok",
        [
            ("https://example.com/doc", True),
            ("http://example.org", True),
            ("ftp://example.com", False),
            ("http://127.0.0.1/x", False),
            ("http://localhost/x", False),
            ("http://192.168.0.1/", False),
            ("http://10.0.0.5/", False),
            ("http://[::1]/", False),
            ("http://meta.local/", False),
            ("not-a-url", False),
        ],
    )
    def test_validate_public_http_url(self, url, ok):
        err = validate_public_http_url(url)
        assert (err is None) is ok


class TestSchemas:
    def test_register_valid(self):
        m = RegisterIn(email="a@b.com", username="alice_1", password="Password1")
        assert m.username == "alice_1"

    def test_register_bad_username(self):
        with pytest.raises(ValidationError):
            RegisterIn(email="a@b.com", username="bad user!", password="Password1")

    def test_register_weak_password(self):
        with pytest.raises(ValidationError):
            RegisterIn(email="a@b.com", username="alice_1", password="weak")

    def test_workspace_name_required(self):
        with pytest.raises(ValidationError):
            WorkspaceIn(name="")

    def test_chat_message_min_length(self):
        with pytest.raises(ValidationError):
            ChatMessageIn(content="")

    def test_web_source(self):
        m = WebSourceIn(url="https://example.com")
        assert m.url.startswith("https://")
