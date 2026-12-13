from typing import Literal
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import case, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from ..errors import InvalidProxyConfiguration, ProxyConflict, ProxyNotFound
from ..model import ProxyConfig, ProxyProtocol
from .models import ProxyRecord


class ProxyRepository:
    """Persist reusable proxies in PostgreSQL."""

    def __init__(self, sessions: sessionmaker[Session]) -> None:
        """Use a separate transaction for each change."""
        self._sessions = sessions

    def list_proxies(
        self,
        *,
        q: str | None = None,
        protocol: ProxyProtocol | None = None,
        sort: Literal["name", "protocol", "address"] = "name",
        order: Literal["asc", "desc"] = "asc",
    ) -> list[ProxyRecord]:
        """List configured proxies by name."""
        statement = select(ProxyRecord)
        if term := (q or "").strip():
            address = case(
                (
                    ProxyRecord.host.contains(":"),
                    func.concat("[", ProxyRecord.host, "]:", ProxyRecord.port),
                ),
                else_=func.concat(ProxyRecord.host, ":", ProxyRecord.port),
            )
            statement = statement.where(
                or_(
                    ProxyRecord.name.collate("default").icontains(
                        term, autoescape=True
                    ),
                    ProxyRecord.protocol.icontains(term, autoescape=True),
                    address.icontains(term, autoescape=True),
                )
            )
        if protocol is not None:
            statement = statement.where(ProxyRecord.protocol == protocol)
        columns = {
            "name": (ProxyRecord.name,),
            "protocol": (ProxyRecord.protocol,),
            "address": (ProxyRecord.host, ProxyRecord.port),
        }[sort]
        ordering = [
            column.desc() if order == "desc" else column.asc()
            for column in columns
        ]
        with self._sessions() as session:
            return list(
                session.scalars(statement.order_by(*ordering, ProxyRecord.id))
            )

    def get(self, proxy_id: UUID) -> ProxyRecord:
        """Look up a proxy or report that it does not exist."""
        with self._sessions() as session:
            record = session.get(ProxyRecord, proxy_id)
            if record is None:
                raise ProxyNotFound("Proxy not found")
            return record

    def add(self, name: str, config: ProxyConfig) -> ProxyRecord:
        """Create a named reusable proxy."""
        record = ProxyRecord(name=name)
        record.apply_config(config)
        try:
            with self._sessions.begin() as session:
                session.add(record)
                session.flush()
                session.expunge(record)
        except IntegrityError as error:
            _raise_proxy_conflict(error)
            raise
        return record

    def update(self, proxy_id: UUID, changes: dict) -> ProxyRecord:
        """Merge edits while retaining any omitted credentials."""
        try:
            with self._sessions.begin() as session:
                record = session.get(
                    ProxyRecord, proxy_id, with_for_update=True
                )
                if record is None:
                    raise ProxyNotFound("Proxy not found")
                values = record.to_config().worker_payload()
                if "name" in changes:
                    record.name = changes["name"]
                connection_changes = {
                    field: value
                    for field, value in changes.items()
                    if field != "name"
                }
                protocol = connection_changes.get("protocol", record.protocol)
                if protocol in {"socks4", "socks4a"}:
                    values.update(username=None, password=None)
                else:
                    values["user_id"] = None
                if (
                    "username" in connection_changes
                    and connection_changes["username"] is None
                ):
                    values["password"] = None
                try:
                    config = ProxyConfig.model_validate(
                        values | connection_changes
                    )
                except ValidationError as error:
                    message = error.errors(include_input=False)[0]["msg"]
                    raise InvalidProxyConfiguration(message) from error
                record.apply_config(config)
                session.flush()
                session.expunge(record)
        except IntegrityError as error:
            _raise_proxy_conflict(error)
            raise
        return record

    def delete(self, proxy_id: UUID) -> None:
        """Delete a proxy only when no profile still references it."""
        try:
            with self._sessions.begin() as session:
                record = session.get(
                    ProxyRecord, proxy_id, with_for_update=True
                )
                if record is None:
                    raise ProxyNotFound("Proxy not found")
                session.delete(record)
        except IntegrityError as error:
            _raise_proxy_conflict(error)
            raise


def _raise_proxy_conflict(error: IntegrityError) -> None:
    """Translate known database constraints into proxy conflicts."""
    constraint = getattr(
        getattr(error.orig, "diag", None), "constraint_name", None
    )
    if constraint == "proxies_name_key":
        raise ProxyConflict("Proxy name already exists") from error
    if constraint == "fk_profiles_proxy_id":
        raise ProxyConflict("Proxy is assigned to a browser profile") from error
