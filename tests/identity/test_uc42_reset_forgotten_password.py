import asyncio
import os
import re

import asyncpg
import bcrypt
import pytest
from fastapi.testclient import TestClient

from app.modules.identity.repository import sessions
from app.modules.identity.services import _rules
from app.modules.notification import facade
from identity_support import google, login, post, signed_in

NEW = "/password-resets/new"
OTP = "/password-resets/otp"
RESEND = OTP + "/resend"
SAVE = "/password-resets/password"
EMAIL = "a@example.com"
PASSWORD = "abcdef"
NOTICE = "Nếu email hợp lệ, mã đã được gửi."


def htmx_headers(client):
    return {"Origin": str(client.base_url).rstrip("/"), "HX-Request": "true"}


def begin(client, email=EMAIL):
    assert client.get(NEW, follow_redirects=False).status_code == 200
    return post(client, NEW, email=email)


def save(client, password=PASSWORD, confirmation=PASSWORD):
    return post(client, SAVE, password=password, password_confirmation=confirmation)


def issued(world, email=EMAIL):
    response = begin(world.client, email)
    assert response.status_code == 200 and NOTICE in response.text
    assert world.mail[-1][0] == email
    return world.mail[-1][1]


def verified(world, email=EMAIL):
    response = post(world.client, OTP, otp=issued(world, email))
    assert response.status_code == 200 and SAVE in response.text


def snapshot(world, key):
    password = world.sql("SELECT account_hash_password FROM identity.account WHERE account_key=$1", key)[0][0]
    sessions = world.sql("SELECT session_token_hash FROM identity.session WHERE session_account_key=$1 ORDER BY 1", key)
    return password, sessions


def timer(page, seconds):
    assert f'data-resend-after="{seconds}"' in page.text
    assert re.search(r'<button[^>]* disabled>Gửi lại mã sau', page.text)
    assert f"<span>{seconds // 60:02}:{seconds % 60:02}</span>" in page.text


def rejected(page):
    assert page.status_code == 400 and 'name="otp"' in page.text
    assert SAVE not in page.text and "Mã xác minh không đúng hoặc đã hết hạn." in page.text


# UC-42 AC-1: Mở chức năng từ storefront
def test_uc42_ac1_open_from_storefront(world):
    client = world.client
    for step in range(2):
        link = re.search(r'<a class="identity-forgot" href="([^"]+)">Quên mật khẩu\?</a>', client.get("/login").text)
        assert link and link[1] == NEW + "?restart=1"
        page = client.get(link[1], follow_redirects=False)
        assert page.status_code == 200 and ">Quên mật khẩu</h1>" in page.text and 'name="email"' in page.text
        if step == 0:
            assert 'name="otp"' in post(client, NEW, email=EMAIL).text


# UC-42 AC-2: Portal không có chức năng quên mật khẩu
def test_uc42_ac2_no_portal_forgot_password(world):
    page = world.client.get("/portal/identity/login", follow_redirects=False)
    assert page.status_code == 200
    assert "Quên mật khẩu" not in page.text and "password-resets" not in page.text and "identity-forgot" not in page.text


# UC-42 AC-3: Khách đã đăng nhập
def test_uc42_ac3_authenticated_customer_returns_home(world):
    world.seed_member(EMAIL)
    client = signed_in(world, EMAIL)
    for page in [client.get(NEW, follow_redirects=False), *(post(client, path) for path in (NEW, OTP, RESEND, SAVE))]:
        assert page.status_code == 303 and page.headers["location"] == "/" and 'name="email"' not in page.text


# UC-42 AC-3: Khách đã đăng nhập
def test_uc42_ac3_htmx_returns_home(world):
    world.seed_member(EMAIL)
    client = signed_in(world, EMAIL)
    for path in (NEW, OTP, RESEND, SAVE):
        page = post(client, path, headers=htmx_headers(client))
        assert page.status_code == 200 and page.headers["HX-Redirect"] == "/" and page.content == b""
        assert page.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("email", ["", "bad"])
# UC-42 AC-4: Email không hợp lệ
def test_uc42_ac4_invalid_email(world, email):
    page = begin(world.client, email)
    assert page.status_code == 400 and re.search(r'<input id="email"[^>]*aria-invalid="true"', page.text)
    assert 'id="email-error"' in page.text and world.mail == []
    assert 'name="email"' in world.client.get(NEW).text
    assert post(world.client, RESEND).status_code == 400


# UC-42 AC-5: So sánh phản hồi theo trạng thái tài khoản
def test_uc42_ac5_same_response_for_customer_missing_and_locked(world, monkeypatch):
    world.seed_member(EMAIL)
    world.seed_member("locked@example.com", status="LOCKED")
    calls = []

    async def capture(to, template, data):
        calls.append((to, template, data))

    monkeypatch.setattr(facade, "send_email", capture)
    pages = [begin(world.new_client(), email) for email in (EMAIL, "missing@example.com", "locked@example.com")]
    for page in pages:
        assert page.status_code == 200 and page.text == pages[0].text and NOTICE in page.text
        assert 'name="otp"' in page.text and EMAIL not in page.text
        timer(page, 300)
    assert calls == [(EMAIL, "password_reset_otp", {"otp": "100000"})]


# UC-42 AC-5: So sánh phản hồi theo trạng thái tài khoản
def test_uc42_ac5_mail_after_response(world, monkeypatch):
    world.seed_member(EMAIL)
    events = []

    async def capture(to, template, data):
        events.append("mail")

    async def wrapped(scope, receive, send):
        async def observe(message):
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                events.append("end")
        await world.client.app(scope, receive, observe)

    monkeypatch.setattr(facade, "send_email", capture)
    client = TestClient(wrapped, base_url="https://testserver")
    client.get(NEW)
    events.clear()
    assert post(client, NEW, email=EMAIL).status_code == 200
    assert events == ["end", "mail"]


# UC-42 AC-6: Email nội bộ
def test_uc42_ac6_internal_email_is_indistinguishable(world):
    missing = begin(world.client)
    assert missing.status_code == 200 and NOTICE in missing.text
    for role, phone in (("employee", "0901000001"), ("admin", "0901000002")):
        email = role + "@example.com"
        world.seed_member(email, role=role, phone=phone)
        page = begin(world.new_client(), email)
        assert page.status_code == 200 and page.text == missing.text
        timer(page, 300)
    assert world.mail == []


# UC-42 AC-7: Không phân biệt email qua bước nhập mã
def test_uc42_ac7_fake_and_real_challenges_match_all_steps(world):
    world.seed_member(EMAIL)
    world.seed_member("locked@example.com", status="LOCKED")
    for role, phone in (("employee", "0901000001"), ("admin", "0901000002")):
        world.seed_member(role + "@example.com", role=role, phone=phone)
    reference = None
    for email in (EMAIL, "missing@example.com", "locked@example.com", "employee@example.com", "admin@example.com"):
        client = world.new_client()
        pages = [begin(client, email)]
        world.advance(120)
        pages.append(client.get(NEW))
        timer(pages[-1], 180)
        pages.extend(post(client, OTP, otp="000000") for _ in range(6))
        pages.append(post(client, RESEND))
        timer(pages[-1], 300)
        world.advance(300)
        pages.append(post(client, RESEND))
        timer(pages[-1], 300)
        assert [p.status_code for p in pages] == [200, 200, 400, 400, 400, 400, 429, 429, 429, 200]
        assert all(SAVE not in p.text for p in pages)
        results = [(p.status_code, p.text) for p in pages]
        if reference is None:
            reference = results
        assert results == reference
    assert world.mail == [(EMAIL, "100000"), (EMAIL, "100001")]


# UC-42 AC-7: Không phân biệt email qua bước nhập mã
def test_uc42_ac7_fake_challenge_rejects_generated_code(world, monkeypatch):
    from app.modules.identity.services import registration

    monkeypatch.setattr(registration, "generate_otp", lambda: "123789")
    assert begin(world.client).status_code == 200
    rejected(post(world.client, OTP, otp="123789"))
    assert world.mail == []


# UC-42 AC-8: Gửi email lỗi
def test_uc42_ac8_delivery_failure_keeps_generic_response_and_cooldown(world, monkeypatch, caplog):
    world.seed_member(EMAIL)
    world.seed_member("ok@example.com")
    ok = begin(world.new_client(), "ok@example.com")
    calls = []

    async def fail(to, template, data):
        calls.append(data["otp"])
        raise RuntimeError(f"{to} {data['otp']}")

    with monkeypatch.context() as patch:
        patch.setattr(facade, "send_email", fail)
        page = begin(world.client)
    assert calls == ["100001"]
    assert page.status_code == ok.status_code == 200 and page.text == ok.text
    assert any(r.levelname == "WARNING" and "RuntimeError" in r.message for r in caplog.records)
    assert EMAIL not in caplog.text and calls[0] not in caplog.text
    world.advance(299)
    assert post(world.client, RESEND).status_code == 400 and len(world.mail) == 1
    world.advance(1)
    assert post(world.client, RESEND).status_code == 200
    assert world.mail == [("ok@example.com", "100000"), (EMAIL, "100002")]


# UC-42 AC-9: Mã còn hạn và chỉ dùng một lần
def test_uc42_ac9_code_valid_once_at_299_seconds(world):
    world.seed_member(EMAIL)
    code = issued(world)
    world.advance(299)
    page = post(world.client, OTP, otp=code)
    assert page.status_code == 200 and SAVE in page.text
    rejected(post(world.client, OTP, otp=code))
    assert save(world.client).status_code == 303


# UC-42 AC-9: Mã còn hạn và chỉ dùng một lần
def test_uc42_ac9_overlapping_verifications(world, monkeypatch):
    world.seed_member(EMAIL)
    code = issued(world)
    from app.modules.identity.repository import challenges
    from app.modules.identity.services import password_resets

    browser = world.client.cookies["__Host-sobie-registration"]
    read = challenges.read_a_challenge
    reads = []

    async def yielding_read(key):
        value = await read(key)
        reads.append(value)
        await asyncio.sleep(0)
        return value

    async def race():
        return await asyncio.gather(*(password_resets.verify_reset_otp(browser, code) for _ in range(2)))

    monkeypatch.setattr(challenges, "read_a_challenge", yielding_read)
    results = asyncio.run(race())
    assert reads[0] == reads[1] and reads[0] is not None
    assert sorted((r.status, r.stage) for r in results) == [(200, "password"), (400, "otp")]


# UC-42 AC-10: Mã hết hạn
def test_uc42_ac10_code_expires_at_301_seconds(world):
    world.seed_member(EMAIL)
    code = issued(world)
    world.advance(301)
    rejected(post(world.client, OTP, otp=code))
    assert save(world.client).status_code == 400


# UC-42 AC-11: Mã của email khác hoặc luồng khác
def test_uc42_ac11_code_bound_to_email_and_flow(world):
    world.seed_member(EMAIL)
    world.seed_member("b@example.com")
    issued(world)
    assert begin(world.new_client(), "b@example.com").status_code == 200
    rejected(post(world.client, OTP, otp=world.mail[-1][1]))
    world.client.get("/register")
    assert post(world.client, "/register/email", email="c@example.com").status_code == 200
    rejected(post(world.client, OTP, otp=world.mail[-1][1]))
    assert save(world.client).status_code == 400


@pytest.mark.parametrize("lock", [False, True])
# UC-42 AC-12: Giới hạn số lần nhập sai
def test_uc42_ac12_fifth_wrong_code_locks_challenge(world, lock):
    world.seed_member(EMAIL)
    code = issued(world)
    world.advance(60)
    for _ in range(4):
        rejected(post(world.client, OTP, otp="000000"))
    if not lock:
        page = post(world.client, OTP, otp=code)
        assert page.status_code == 200 and SAVE in page.text
        return
    for attempt in ("000000", code, "000000"):
        page = post(world.client, OTP, otp=attempt)
        assert page.status_code == 429 and 'name="otp"' not in page.text
        timer(page, 300)


# UC-42 AC-13: Gửi lại theo lần gửi gần nhất
def test_uc42_ac13_resend_cooldown_is_per_email(world):
    world.seed_member(EMAIL)
    client = world.client
    old = issued(world)
    world.advance(299)
    timer(client.get(NEW), 1)
    assert post(client, RESEND).status_code == 400
    assert post(client, NEW, email=EMAIL.upper()).status_code == 400
    other = begin(world.new_client())
    assert other.status_code == 400 and 'name="email"' in other.text and len(world.mail) == 1
    world.advance(1)
    button = re.search(r"<button[^>]*>Gửi lại mã</button>", client.get(NEW).text)
    assert button and "disabled" not in button.group()
    assert post(client, RESEND).status_code == 200 and len(world.mail) == 2
    rejected(post(client, OTP, otp=old))
    world.advance(299)
    page = post(client, OTP, otp=world.mail[-1][1])
    assert page.status_code == 200 and SAVE in page.text


# UC-42 AC-14: Gửi lại sau khi khóa mã
def test_uc42_ac14_locked_code_starts_new_cooldown(world):
    world.seed_member(EMAIL)
    issued(world)
    world.advance(120)
    for status in (400, 400, 400, 400, 429):
        assert post(world.client, OTP, otp="000000").status_code == status
    world.advance(299)
    timer(world.client.get(NEW), 1)
    assert post(world.client, RESEND).status_code == 429 and len(world.mail) == 1
    world.advance(1)
    assert post(world.client, RESEND).status_code == 200 and len(world.mail) == 2
    page = post(world.client, OTP, otp=world.mail[-1][1])
    assert page.status_code == 200 and SAVE in page.text


@pytest.mark.parametrize("stage", ["none", "otp", "register"])
# UC-42 AC-15: Gửi thẳng yêu cầu đặt mật khẩu
def test_uc42_ac15_password_post_without_grant(world, stage):
    key = world.seed_member(EMAIL)
    other = signed_in(world, EMAIL)
    before = snapshot(world, key)
    assert len(before[1]) == 1
    if stage == "otp":
        issued(world)
    elif stage == "register":
        world.client.get("/register")
        assert post(world.client, "/register/email", email="new@example.com").status_code == 200
        page = post(world.client, "/register/otp", otp=world.mail[-1][1])
        assert page.status_code == 200 and "/register/password" in page.text
    page = save(world.client)
    assert page.status_code == 400 and 'name="email"' in page.text
    assert snapshot(world, key) == before
    assert other.get("/account/profile", follow_redirects=False).status_code == 200


# UC-42 AC-16: Đặt mật khẩu thành công
def test_uc42_ac16_reset_password_success(world):
    key = world.seed_member(EMAIL)
    signed_in(world, EMAIL)
    verified(world)
    world.advance(299)
    page = save(world.client)
    assert page.status_code == 303 and page.headers["location"] == "/login?password_reset=1"
    assert "storefront_session" not in world.client.cookies and "storefront_session" not in page.headers.get("set-cookie", "")
    password, sessions = snapshot(world, key)
    assert sessions == [] and bcrypt.checkpw(PASSWORD.encode(), password.encode())
    assert not bcrypt.checkpw(b"123456", password.encode())
    assert "Đặt lại mật khẩu thành công." in world.client.get(page.headers["location"]).text
    assert save(world.client).status_code == 400
    assert login(world.client, EMAIL).status_code == 401
    assert login(world.client, EMAIL, PASSWORD).status_code == 303


# UC-42 AC-16: Đặt mật khẩu thành công
def test_uc42_ac16_htmx_success_opens_login(world):
    key = world.seed_member(EMAIL)
    signed_in(world, EMAIL)
    verified(world)
    world.advance(299)
    page = post(world.client, SAVE, headers=htmx_headers(world.client),
                password=PASSWORD, password_confirmation=PASSWORD)
    assert page.status_code == 200 and page.content == b""
    assert page.headers["HX-Redirect"] == "/login?password_reset=1"
    assert page.headers["Cache-Control"] == "no-store"
    assert "storefront_session" not in world.client.cookies and "storefront_session" not in page.headers.get("set-cookie", "")
    password, remaining = snapshot(world, key)
    assert remaining == [] and bcrypt.checkpw(PASSWORD.encode(), password.encode())


# UC-42 AC-17: Hết thời gian đặt mật khẩu
def test_uc42_ac17_password_grant_expires_at_301_seconds(world):
    key = world.seed_member(EMAIL)
    signed_in(world, EMAIL)
    verified(world)
    before = snapshot(world, key)
    world.advance(301)
    page = save(world.client)
    assert page.status_code == 400 and 'name="email"' in page.text
    assert snapshot(world, key) == before


@pytest.mark.parametrize("password,confirmation,field", [
    ("", PASSWORD, "password"),
    (PASSWORD, "", "password_confirmation"),
    ("12345", "12345", "password"),
    ("123456", "123456", "password"),
    (PASSWORD, "abcdefg", "password_confirmation"),
])
# UC-42 AC-18: Mật khẩu hoặc xác nhận không hợp lệ
def test_uc42_ac18_password_errors_target_correct_field(world, password, confirmation, field):
    key = world.seed_member(EMAIL)
    signed_in(world, EMAIL)
    verified(world)
    before = snapshot(world, key)
    world.advance(120)
    page = save(world.client, password, confirmation)
    assert page.status_code == 400 and SAVE in page.text and f'id="{field}-error"' in page.text
    assert SAVE in world.client.get(NEW).text and snapshot(world, key) == before
    world.advance(181)
    page = save(world.client)
    assert page.status_code == 400 and 'name="email"' in page.text and snapshot(world, key) == before


# UC-42 AC-18: Mật khẩu hoặc xác nhận không hợp lệ
def test_uc42_ac18_same_password_after_grant_expires(world, monkeypatch):
    key = world.seed_member(EMAIL)
    signed_in(world, EMAIL)
    verified(world)
    before = snapshot(world, key)
    matches = _rules.password_matches

    async def slow_match(password, password_hash):
        world.advance(2)
        return await matches(password, password_hash)

    monkeypatch.setattr(_rules, "password_matches", slow_match)
    world.advance(299)
    page = save(world.client, "123456", "123456")
    assert page.status_code == 400 and 'name="email"' in page.text
    assert "Đặt lại mật khẩu không thành công. Vui lòng nhập lại email để bắt đầu lại." in page.text
    assert snapshot(world, key) == before
    assert post(world.client, NEW, email=EMAIL).status_code == 200
    assert len(world.mail) == 2 and world.mail[1][1] != world.mail[0][1]


# UC-42 AC-19: Kết thúc phiên trên thiết bị khác
def test_uc42_ac19_reset_ends_sessions_on_all_devices(world):
    key = world.seed_member(EMAIL)
    devices = [signed_in(world, EMAIL) for _ in range(2)]
    assert len(snapshot(world, key)[1]) == 2
    verified(world)
    assert save(world.client).status_code == 303
    for device in devices:
        page = device.get("/account/profile", follow_redirects=False)
        assert page.status_code == 303 and page.headers["location"] == "/login"


# UC-42 AC-20: Tạo mật khẩu đầu tiên cho tài khoản chỉ dùng Google
def test_uc42_ac20_google_only_customer_gets_sobie_password(world):
    email = "google@example.com"
    key = world.seed_member(email, password=False, google_sub="google-sub")
    assert snapshot(world, key)[0] is None
    verified(world, email)
    assert save(world.client).status_code == 303
    assert bcrypt.checkpw(PASSWORD.encode(), snapshot(world, key)[0].encode())
    assert world.google_sub(str(key)) == "google-sub"
    assert login(world.client, email, PASSWORD).status_code == 303 and world.session_account() == str(key)
    world.client.cookies.clear()
    assert google(world.client, world.oidc, login_only=True).status_code == 303
    assert world.session_account() == str(key)


# UC-42 AC-21: Tài khoản bị khóa trước khi lưu
def test_uc42_ac21_locked_after_verification_is_not_reset(world):
    key = world.seed_member(EMAIL)
    world.seed_member("admin@example.com", role="admin", phone="0901000001")
    admin = signed_in(world, "admin@example.com", portal=True)
    signed_in(world, EMAIL)
    verified(world)
    password, sessions = snapshot(world, key)
    assert len(sessions) == 1
    assert post(admin, f"/portal/identity/accounts/{key}/lock", confirm="yes").status_code == 303
    assert snapshot(world, key) == (password, [])
    page = save(world.client)
    assert page.status_code == 403 and "Tài khoản đã bị khóa" in page.text and 'name="email"' in page.text
    assert snapshot(world, key) == (password, [])
    assert save(world.client).status_code == 400


# UC-42 AC-21: Tài khoản bị khóa trước khi lưu
def test_uc42_ac21_waits_for_lock_transaction(world):
    key = world.seed_member(EMAIL)
    verified(world)
    before = snapshot(world, key)

    async def race():
        dsn = os.environ["UC01_TEST_DATABASE_URL"]
        db = await asyncpg.connect(dsn)
        try:
            async with db.transaction():
                await db.execute("UPDATE identity.account SET account_status='LOCKED' WHERE account_key=$1", key)
                request = asyncio.create_task(asyncio.to_thread(save, world.client))
                async with asyncio.timeout(10):
                    while not await db.fetchval("""
                        SELECT EXISTS (
                            SELECT 1 FROM pg_stat_activity
                            WHERE pg_backend_pid() = ANY(pg_blocking_pids(pid))
                              AND query ILIKE '%FOR UPDATE%'
                        )
                    """):
                        assert not request.done()
                        await db.execute("SELECT pg_stat_clear_snapshot()")
                        await asyncio.sleep(0.025)
                assert not request.done()
            return await request
        finally:
            await db.close()

    page = asyncio.run(race())
    assert page.status_code == 403 and "Tài khoản đã bị khóa" in page.text
    assert snapshot(world, key) == before


@pytest.mark.parametrize("failure", ["save_account", "revoke"])
# UC-42 AC-22: Hoàn tác khi lưu thất bại
def test_uc42_ac22_password_and_session_delete_roll_back(world, failure):
    key = world.seed_member(EMAIL)
    devices = [signed_in(world, EMAIL) for _ in range(2)]
    verified(world)
    before = snapshot(world, key)
    assert len(before[1]) == 2
    with world.fail_at(failure):
        page = save(world.client)
    assert page.status_code == 500 and "Đặt lại mật khẩu không thành công. Vui lòng thử lại." in page.text
    assert snapshot(world, key) == before
    for device in devices:
        assert device.get("/account/profile", follow_redirects=False).status_code == 200
    world.advance(299)
    assert save(world.client).status_code == 303 and snapshot(world, key)[1] == []


# UC-42 AC-22: Hoàn tác khi lưu thất bại
def test_uc42_ac22_failed_save_after_grant_expires(world, monkeypatch):
    key = world.seed_member(EMAIL)
    signed_in(world, EMAIL)
    signed_in(world, EMAIL)
    verified(world)
    before = snapshot(world, key)
    assert len(before[1]) == 2
    revoke = sessions.delete_sessions_for_account

    async def fail_after_revoke(db, account_key):
        await revoke(db, account_key)
        world.advance(2)
        raise RuntimeError("injected revoke failure")

    monkeypatch.setattr(sessions, "delete_sessions_for_account", fail_after_revoke)
    world.advance(299)
    page = save(world.client)
    assert page.status_code == 500 and 'name="email"' in page.text
    assert "Đặt lại mật khẩu không thành công. Vui lòng nhập lại email để bắt đầu lại." in page.text
    assert snapshot(world, key) == before
    assert post(world.client, NEW, email=EMAIL).status_code == 200
    assert len(world.mail) == 2 and world.mail[1][1] != world.mail[0][1]
