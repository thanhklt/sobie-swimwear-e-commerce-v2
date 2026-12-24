"""UC-01 AC-13 and UC-02 AC-1/4: password handling without a database."""

import asyncio

import bcrypt
import pytest

from app.modules.identity.errors import AccountFormError
from app.modules.identity.services import _rules
from app.security.utils import generate_hash_password, verify_password


def test_uc01_ac13_new_password_counts_characters():
    assert _rules.password_validation_error("ệ" * 5, "ệ" * 5)
    assert _rules.password_validation_error("ệ" * 6, "ệ" * 6) is None
    with pytest.raises(AccountFormError) as problem:
        asyncio.run(_rules.hash_new_password("ệ" * 25))
    assert problem.value.field == "password"


def test_uc02_ac1_ac4_verify_legacy_password():
    legacy = bcrypt.hashpw(b"legacy", bcrypt.gensalt(rounds=10, prefix=b"2a")).decode()
    assert verify_password("legacy", legacy)
    assert not verify_password("wrong", legacy)
    assert not asyncio.run(_rules.password_matches("legacy", None))


def test_uc02_ac1_ac4_password_must_match_in_full():
    password = "ệ" * 24
    stored = generate_hash_password(password)
    assert stored.startswith("$2b$12$")
    assert stored != generate_hash_password(password)
    assert verify_password(password, stored)
    assert not verify_password(password + "x", stored)
