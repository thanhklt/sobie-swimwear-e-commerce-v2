import logging
from dataclasses import replace
from hmac import compare_digest
from secrets import token_urlsafe
from uuid import UUID

from app.database.transaction import transaction
from app.modules.notification import facade as notification_facade

from ..errors import AccountFormError
from ..repository import accounts, challenges, sessions
from ..schemas import RegistrationResult, Role
from . import _rules, registration
from .registration import _Flow, _locked_otp, _otp_digest, _read_flow, _verify_otp, _write_flow

logger = logging.getLogger(__name__)
_SECONDS = 300
_SENT = "Nếu email hợp lệ, mã đã được gửi."
_BUSY = RegistrationResult(message="Yêu cầu đang được xử lý. Vui lòng thử lại.", status=409)
_RESTART = RegistrationResult(message="Vui lòng nhập lại email để bắt đầu lại.", status=400)


def _flow_key(browser: str) -> str:
    return "identity:password-reset:flow:" + _rules.hash_token(browser)


def _cooldown_key(email: str) -> str:
    return "identity:password-reset:cooldown:" + _rules.hash_token(email)


async def _with_timer(result: RegistrationResult) -> RegistrationResult:
    seconds = await challenges.read_a_challenge_ttl(_cooldown_key(result.email))
    return replace(result, resend_after=seconds)


# UC-42 Quên mật khẩu — Main 1, 4, 6; 1a (specs/use-cases/identity/UC-42-reset-forgotten-password.md)
async def get_reset_stage(browser: str, restart: bool = False) -> RegistrationResult:
    if restart:
        return RegistrationResult()
    _, flow = await _read_flow(challenges, _flow_key(browser))
    if not flow:
        return RegistrationResult()
    if flow.kind == "busy":
        return _BUSY
    if flow.kind == "password":
        return RegistrationResult("password")
    if flow.attempts <= 0:
        return await _with_timer(replace(_locked_otp(flow), status=200))
    return await _with_timer(RegistrationResult("otp", _SENT, flow.email))


async def _deliver(email: str, otp: str) -> None:
    try:
        await notification_facade.send_email(email, "password_reset_otp", {"otp": otp})
    except Exception as exc:
        logger.warning("Password reset delivery failed (%s)", type(exc).__name__)


async def _issue(session_factory, key, raw, previous, email, schedule) -> RegistrationResult:
    if previous and previous.kind == "busy":
        return _BUSY
    now = _rules.utc_timestamp()
    async with session_factory() as db, transaction(db):
        account = await accounts.read_a_account(db, email=email)
    eligible = account and account.role == Role.CUSTOMER and account.status == "ACTIVE"
    cooldown = _cooldown_key(email)
    claim = token_urlsafe(32)
    same = previous and previous.email == email
    if not await challenges.update_a_challenge_if_unchanged(cooldown, None, claim, _SECONDS):
        if same and previous.kind == "otp" and previous.attempts <= 0:
            return await _with_timer(_locked_otp(previous))
        result = RegistrationResult("otp" if same else "email", registration._RESEND_EARLY, email, status=400)
        return await _with_timer(result) if same else result

    otp = registration.generate_otp()
    while same and compare_digest(_otp_digest(previous, otp), previous.otp_digest):
        otp = registration.generate_otp()
    flow = _Flow.new("otp", registration._OTP_FLOW_SECONDS, email=email,
                     attempts=registration._OTP_TRIES, expires_at=now + _SECONDS)
    if eligible:
        flow = replace(flow, account_key=str(account.account_key), otp_digest=_otp_digest(flow, otp))
    if not await _write_flow(challenges, key, raw, flow):
        await challenges.update_a_challenge_if_unchanged(cooldown, claim, None)
        return _BUSY
    if eligible:
        schedule(_deliver, email, otp)
    return await _with_timer(RegistrationResult("otp", _SENT, email))


# UC-42 Quên mật khẩu — Main 2–4; 3a; E1–E3 (specs/use-cases/identity/UC-42-reset-forgotten-password.md)
async def start_password_reset(session_factory, browser: str, email: str, schedule) -> RegistrationResult:
    try:
        email = _rules.normalize_email(email)
    except ValueError as exc:
        return RegistrationResult("email", str(exc), email[:255], "email", 400)
    key = _flow_key(browser)
    raw, previous = await _read_flow(challenges, key)
    return await _issue(session_factory, key, raw, previous, email, schedule)


# UC-42 Quên mật khẩu — Main 3–4; 3a, 4a; E2–E3 (specs/use-cases/identity/UC-42-reset-forgotten-password.md)
async def resend_reset_challenge(session_factory, browser: str, schedule) -> RegistrationResult:
    key = _flow_key(browser)
    raw, previous = await _read_flow(challenges, key)
    if not previous:
        return _RESTART
    return await _issue(session_factory, key, raw, previous, previous.email, schedule)


# UC-42 Quên mật khẩu — Main 5–6; E4–E5 (specs/use-cases/identity/UC-42-reset-forgotten-password.md)
async def verify_reset_otp(browser: str, otp: str) -> RegistrationResult:
    key = _flow_key(browser)
    grant, problem = await _verify_otp(
        challenges, key, otp, cooldown_key=_cooldown_key, grant_seconds=_SECONDS
    )
    if grant:
        return RegistrationResult("password")
    if problem.stage == "otp":
        return await _with_timer(problem)
    _, flow = await _read_flow(challenges, key)
    if flow and flow.kind == "password":
        return await _with_timer(RegistrationResult("otp", registration._OTP_INVALID, flow.email, status=400))
    return _BUSY if flow and flow.kind == "busy" else _RESTART


async def _save(db, grant: _Flow, password: str, password_hash: str) -> RegistrationResult:
    record = await accounts.read_a_account_record_for_update(db, UUID(grant.account_key))
    if not record or record[1] != Role.CUSTOMER:
        return _RESTART
    account = record[0]
    if (account.account_email or "").lower() != grant.email:
        return _RESTART
    if account.account_status != "ACTIVE":
        return RegistrationResult(message="Tài khoản đã bị khóa", status=403)
    if account.account_hash_password and await _rules.password_matches(password, account.account_hash_password):
        return RegistrationResult("password", "Mật khẩu mới phải khác mật khẩu hiện tại", field="password", status=400)
    account.account_hash_password = password_hash
    await accounts.update_a_account(db, account)
    await sessions.delete_sessions_for_account(db, account.account_key)
    return RegistrationResult("reset", status=303)


# UC-42 Quên mật khẩu — Main 7–9; 7a; E6–E10 (specs/use-cases/identity/UC-42-reset-forgotten-password.md)
async def complete_password_reset(session_factory, browser: str, password: str, confirmation: str) -> RegistrationResult:
    key = _flow_key(browser)
    raw, grant = await _read_flow(challenges, key)
    if grant and grant.kind == "busy":
        return _BUSY
    if not grant or grant.kind != "password" or not grant.account_key:
        return _RESTART
    try:
        _rules.check_new_password(password, confirmation)
        password_hash = await _rules.hash_new_password(password)
    except AccountFormError as exc:
        return RegistrationResult("password", str(exc), field=exc.field, status=400)

    pending = _Flow.new("busy", _SECONDS)
    if not await _write_flow(challenges, key, raw, pending):
        return _BUSY
    try:
        async with session_factory() as db, transaction(db):
            result = await _save(db, grant, password, password_hash)
    except Exception as exc:
        logger.warning("Password reset rolled back (%s)", type(exc).__name__)
        result = RegistrationResult("password", "Đặt lại mật khẩu không thành công. Vui lòng thử lại.", status=500)

    try:
        if result.stage == "password":
            if not await _write_flow(challenges, key, pending.encode(), grant):
                await _write_flow(challenges, key, pending.encode(), None)
                result = RegistrationResult(
                    "email", "Đặt lại mật khẩu không thành công. Vui lòng nhập lại email để bắt đầu lại.",
                    status=result.status,
                )
        else:
            await _write_flow(challenges, key, pending.encode(), None)
    except Exception as exc:
        logger.warning("Password reset state cleanup failed (%s)", type(exc).__name__)
    return result
