from collections import OrderedDict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from hmac import compare_digest, digest
from ipaddress import ip_address
from secrets import token_urlsafe
from socket import SOCK_STREAM, getaddrinfo
from threading import BoundedSemaphore, Lock
from time import monotonic, time
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher, extract_parameters
from argon2.exceptions import VerificationError
from argon2.low_level import Type

from .config import AuthSettings
from .store import AuthStore

ISSUER = "chrysalis"
API = "chrysalis-api"
STREAM = "chrysalis-stream"


@dataclass(frozen=True)
class Login:
    """Identify a login and its current access deadline."""

    sid: UUID
    deadline: int


class AuthService:
    """Issue and verify credentials for the configured administrator."""

    def __init__(self, settings: AuthSettings, store: AuthStore) -> None:
        """Validate configuration and derive the current subject identifier."""
        self.store = store
        self.username = settings.auth_username.encode()
        self.password_hash = settings.auth_password_hash.get_secret_value()
        self.key = settings.auth_jwt_secret.get_secret_value().encode()
        if not self.username.strip() or len(self.username.decode()) > 128:
            raise ValueError(
                "CHRYSALIS_AUTH_USERNAME must contain 1–128 characters"
            )
        if len(self.key) < 32:
            raise ValueError(
                "CHRYSALIS_AUTH_JWT_SECRET must be at least 32 bytes"
            )
        try:
            if extract_parameters(self.password_hash).type != Type.ID:
                raise ValueError
        except ValueError:
            raise ValueError(
                "configure an Argon2id CHRYSALIS_AUTH_PASSWORD_HASH"
            ) from None
        self.subject = digest(
            self.key,
            b"credentials\0"
            + self.username
            + b"\0"
            + self.password_hash.encode(),
            "sha256",
        ).hex()
        self.hasher = PasswordHasher()
        self.web_host = settings.auth_web_host
        self.attempts: OrderedDict[str, deque[float]] = OrderedDict()
        self.password_checks = BoundedSemaphore(2)
        self.lock = Lock()

    def login_source(self, peer: str, forwarded: list[str]) -> str:
        """Accept Caddy's client address only from the Compose web peer."""
        if self.web_host and len(forwarded) == 1:
            try:
                address = ip_address(forwarded[0])
                web_addresses = getaddrinfo(
                    self.web_host, None, type=SOCK_STREAM
                )
                if any(peer == entry[4][0] for entry in web_addresses):
                    return str(getattr(address, "ipv4_mapped", None) or address)
            except (OSError, ValueError):
                pass
        return peer

    def allow_attempt(self, source: str) -> bool:
        """Allow ten password checks per source and keep the limiter bounded."""
        with self.lock:
            now = monotonic()
            while self.attempts:
                oldest = next(iter(self.attempts.values()))
                if oldest[-1] > now - 60:
                    break
                self.attempts.popitem(last=False)
            attempts = self.attempts.get(source)
            if attempts is None:
                if len(self.attempts) >= 16_384:
                    self.attempts.popitem(last=False)
                attempts = self.attempts[source] = deque()
            while attempts and attempts[0] <= now - 60:
                attempts.popleft()
            if len(attempts) >= 10:
                return False
            attempts.append(now)
            self.attempts.move_to_end(source)
            return True

    def sign_in(self, username: str, password: str) -> dict | None:
        """Verify credentials and open a seven-day login."""
        try:
            self.hasher.verify(self.password_hash, password)
        except VerificationError:
            return None
        if not compare_digest(self.username, username.encode()):
            return None
        sid = uuid4()
        expiry = datetime.now(timezone.utc) + timedelta(days=7)
        refresh = token_urlsafe(32)
        self.store.add(sid, self.subject, self._digest(refresh), expiry)
        return self._pair(sid, expiry, refresh)

    def refresh(self, token: str) -> dict | None:
        """Rotate the refresh token and issue a new access token."""
        replacement = token_urlsafe(32)
        row = self.store.rotate(
            self.subject, self._digest(token), self._digest(replacement)
        )
        return self._pair(*row, replacement) if row else None

    def logout(self, token: str) -> None:
        """Revoke the login associated with the current refresh token."""
        self.store.revoke(self.subject, self._digest(token))

    def verify(
        self, token: str, browser_session: UUID | None = None
    ) -> Login | None:
        """Check token scope, expiry and the backing login."""
        try:
            claims = jwt.decode(
                token,
                self.key,
                algorithms=["HS256"],
                issuer=ISSUER,
                audience=STREAM if browser_session else API,
                options={
                    "require": ["iss", "aud", "sub", "sid", "iat", "exp"],
                    "strict_aud": True,
                },
            )
            if claims["sub"] != self.subject:
                return None
            deadline = claims["exp"]
            if browser_session:
                if claims["browser_session"] != str(browser_session):
                    return None
                deadline = claims["access_exp"]
            if type(deadline) is not int:
                return None
            login = Login(UUID(claims["sid"]), deadline)
        except (
            jwt.InvalidTokenError,
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
        ):
            return None
        return login if self.active(login) else None

    def active(self, login: Login) -> bool:
        """Reject expired access and revoked sessions."""
        return time() < login.deadline and self.store.active(
            login.sid, self.subject
        )

    def stream_ticket(self, login: Login, browser_session: UUID) -> str:
        """Issue a one-minute ticket scoped to one browser stream."""
        return self._encode(
            login.sid,
            STREAM,
            min(int(time()) + 60, login.deadline),
            browser_session=str(browser_session),
            access_exp=login.deadline,
        )

    def _pair(self, sid: UUID, expiry: datetime, refresh: str) -> dict:
        """Build the public token response."""
        now = int(time())
        end = min(now + 900, int(expiry.timestamp()))
        return {
            "access_token": self._encode(sid, API, end),
            "refresh_token": refresh,
            "token_type": "bearer",
            "expires_in": max(0, end - now),
        }

    def _encode(
        self, sid: UUID, audience: str, end: int, **extra: object
    ) -> str:
        """Sign claims for a dedicated audience."""
        return jwt.encode(
            {
                "iss": ISSUER,
                "aud": audience,
                "sub": self.subject,
                "sid": str(sid),
                "iat": int(time()),
                "exp": end,
                **extra,
            },
            self.key,
            algorithm="HS256",
        )

    @staticmethod
    def _digest(token: str) -> str:
        """Hash a high-entropy refresh token for storage."""
        return sha256(token.encode()).hexdigest()
