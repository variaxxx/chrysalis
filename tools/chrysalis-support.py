"""Operations requiring API dependencies, run only inside the API image."""

import ipaddress
import json
import re
import socket
import sys
from io import StringIO
from secrets import token_urlsafe
from urllib.parse import quote, unquote, urlsplit, urlunsplit

import psycopg
from argon2 import PasswordHasher
from dotenv.parser import parse_stream
from psycopg import sql

DSN = "CHRYSALIS_DATABASE_URL"
DB_PASSWORD = "POSTGRES_PASSWORD"


def entries(content):
    """Parse dotenv assignments and retain their original text."""
    result = list(parse_stream(StringIO(content)))
    if any(entry.error for entry in result):
        raise ValueError("Проверьте синтаксис файла окружения.")
    return result


def update(content, changes):
    """Replace managed dotenv values while retaining unrelated settings."""
    seen = set()
    lines = []
    for entry in entries(content):
        if entry.key not in changes:
            lines.append(entry.original.string)
            continue
        if entry.key in seen:
            raise ValueError("В файле повторяется управляемая переменная.")
        seen.add(entry.key)
        original = entry.original.string
        prefix = original[: len(original) - len(original.lstrip("\n\r"))]
        suffix = re.match(
            r"\s*(?:export[ \t]+)?[^=]+=[ \t]*"
            r"(?:'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"|[^\r\n]*?)"
            r"([ \t]+#[^\r\n]*)?[ \t]*(?:\r?\n)?\Z",
            original,
        )
        comment = (suffix.group(1) or "") if suffix else ""
        value = changes[entry.key].replace("'", "\\'")
        lines.append(f"{prefix}{entry.key}='{value}'{comment}\n")
    result = "".join(lines)
    for key in changes.keys() - seen:
        value = changes[key].replace("'", "\\'")
        result = f"{result.rstrip(chr(10))}\n{key}='{value}'\n"
    return result


def database(rendered):
    """Validate the Compose database target and extract its credentials."""
    services = json.loads(rendered)["services"]
    api = services["api"]["environment"]
    postgres = services["postgres"]["environment"]
    url = urlsplit(api[DSN].replace("$$", "$"))
    user = postgres["POSTGRES_USER"].replace("$$", "$")
    password = postgres[DB_PASSWORD].replace("$$", "$")
    name = postgres["POSTGRES_DB"].replace("$$", "$")
    if (
        url.scheme not in ("postgresql", "postgres")
        or url.hostname != "postgres"
        or url.port not in (None, 5432)
        or unquote(url.username or "") != user
        or unquote(url.password or "") != password
        or unquote(url.path) != f"/{name}"
        or url.query
        or url.fragment
    ):
        raise ValueError("Ротация доступна для штатного PostgreSQL из Compose.")
    options = dict(
        host="postgres",
        port=5432,
        user=user,
        dbname=name,
        password=password,
        connect_timeout=3,
    )
    return url, options


def candidate(content, config, password):
    """Stage a new password and update a literal DSN when needed."""
    url, options = database(config)
    current_dsn = next(item.value for item in entries(content) if item.key == DSN)
    changes = {DB_PASSWORD: password}
    if "${POSTGRES_PASSWORD}" not in current_dsn:
        netloc = f"{quote(options['user'], safe='')}:{password}@postgres"
        if url.port:
            netloc += f":{url.port}"
        changes[DSN] = urlunsplit(url._replace(netloc=netloc))
    return update(content, changes)


def accepts(options):
    """Check password authentication without displaying libpq diagnostics."""
    try:
        with psycopg.connect(**options):
            return True
    except psycopg.OperationalError:
        return False


def rotate(old_config, new_config):
    """Change the role password once and verify it after interruption."""
    _, old = database(old_config)
    _, new = database(new_config)
    if {**old, "password": new["password"]} != new:
        raise ValueError("Параметры БД изменились после начала ротации.")
    if accepts({**new, "password": token_urlsafe(32)}):
        raise ValueError("PostgreSQL принимает подключения без проверки пароля.")
    if accepts(new):
        return
    if not accepts(old):
        raise ValueError("БД недоступна с обоими паролями. Проверьте PostgreSQL.")
    with psycopg.connect(**old) as connection:
        verifier = connection.pgconn.encrypt_password(
            new["password"].encode(),
            old["user"].encode(),
            b"scram-sha-256",
        ).decode("ascii")
        connection.execute(
            sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                sql.Identifier(old["user"]),
                sql.Literal(verifier),
            )
        )
    if not accepts(new):
        raise ValueError("Не удалось подтвердить новый пароль. Повторите ротацию.")


def merge(current, pending):
    """Apply just the staged database changes to the current file."""
    original = {item.key: item.value for item in entries(current)}
    changes = {
        item.key: item.value
        for item in entries(pending)
        if item.key in (DSN, DB_PASSWORD) and original.get(item.key) != item.value
    }
    return update(current, changes)


def resolve_domain(domain):
    """Normalize a public hostname and verify its IPv4 or IPv6 resolution."""
    try:
        domain = domain.strip().removesuffix(".").encode("idna").decode().lower()
    except UnicodeError:
        raise ValueError("Введите доменное имя без схемы, порта или пути.") from None
    labels = domain.split(".")
    if (
        len(domain) > 253
        or len(labels) < 2
        or labels[-1].isdigit()
        or any(
            not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
            for label in labels
        )
    ):
        raise ValueError("Введите доменное имя без схемы, порта или пути.")
    try:
        records = socket.getaddrinfo(domain + ".", 443, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise ValueError(
            "DNS не вернул запись A или AAAA. Проверьте настройки домена."
        ) from None
    addresses = sorted({record[4][0] for record in records})
    if not addresses or any(
        not (address := ipaddress.ip_address(value)).is_global or address.is_multicast
        for value in addresses
    ):
        raise ValueError("Записи A и AAAA должны указывать на публичные IP-адреса.")
    print(f"DNS: {domain} → {', '.join(addresses)}", file=sys.stderr)
    print(
        "Проверьте, что эти адреса принадлежат серверу или его балансировщику.",
        file=sys.stderr,
    )
    return f"https://{domain}"


def enable_https(content, origin):
    """Enable Caddy while retaining any existing Compose profiles."""
    configured = {item.key: item.value for item in entries(content)}
    profiles = [
        profile.strip()
        for profile in (configured.get("COMPOSE_PROFILES") or "").split(",")
    ]
    if "https" not in profiles:
        profiles.append("https")
    return update(
        content,
        {
            "CHRYSALIS_PUBLIC_ORIGIN": origin,
            "COMPOSE_PROFILES": ",".join(filter(None, profiles)),
        },
    )


def main():
    """Execute the requested container operation over standard input."""
    task = sys.argv[1]
    parts = sys.stdin.read().split("\0")
    try:
        if task == "generate":
            print(token_urlsafe(int(sys.argv[2])))
        elif task == "hash":
            if not 1 <= len(parts[0]) <= 1024:
                raise ValueError("Пароль должен содержать от 1 до 1024 символов.")
            print(PasswordHasher().hash(parts[0]))
        elif task == "update":
            print(update(parts[0], dict(zip(parts[1::2], parts[2::2]))), end="")
        elif task == "candidate":
            print(candidate(*parts), end="")
        elif task == "merge":
            print(merge(*parts), end="")
        elif task == "resolve-domain":
            print(resolve_domain(parts[0]))
        elif task == "enable-https":
            print(enable_https(*parts), end="")
        elif task == "rotate":
            rotate(*parts)
        elif task == "validate-db":
            if database(parts[0])[1] != database(parts[1])[1]:
                raise ValueError("Настройки PostgreSQL в .env не совпадают.")
        elif task == "validate-access":
            environment = json.loads(parts[0])["services"]["api"]["environment"]
            for key, value in zip(parts[1::2], parts[2::2]):
                if environment[key].replace("$$", "$") != value:
                    raise ValueError("Compose изменил значение настройки доступа.")
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    except (psycopg.Error, KeyError, StopIteration):
        print("Проверьте параметры PostgreSQL и повторите операцию.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
