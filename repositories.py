"""Persistence boundary for application models.

Routes and services can depend on Repository operations rather than SQLite
syntax. SQLiteRepository is the current provider; another provider can
implement this protocol without changing model or business logic code.
"""
from dataclasses import fields
from typing import Protocol, TypeVar

from models import Model, ModelType


class Repository(Protocol):
    def get(self, model_type: type[ModelType], item_id: int | str) -> ModelType | None: ...
    def list(self, model_type: type[ModelType], *, filters: dict | None = None,
             order_by: str | None = None, descending: bool = False,
             limit: int | None = None) -> list[ModelType]: ...
    def create(self, model: ModelType) -> ModelType: ...
    def update(self, model: ModelType) -> bool: ...
    def delete(self, model_type: type[Model], item_id: int | str) -> bool: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...


class SQLiteRepository:
    """Model repository backed by the app's existing SQLite connection."""

    def __init__(self, connection):
        self.connection = connection

    @staticmethod
    def _columns(model_type):
        return {field.name for field in fields(model_type)}

    def get(self, model_type: type[ModelType], item_id: int | str) -> ModelType | None:
        primary_key = model_type.__pk__
        row = self.connection.execute(
            f'SELECT * FROM "{model_type.__table__}" WHERE "{primary_key}"=?', (item_id,)
        ).fetchone()
        return model_type.from_record(row) if row else None

    def list(self, model_type: type[ModelType], *, filters: dict | None = None,
             order_by: str | None = None, descending: bool = False,
             limit: int | None = None) -> list[ModelType]:
        columns = self._columns(model_type)
        filters = filters or {}
        if set(filters) - columns:
            raise ValueError("Unknown model filter")
        clauses = [f'"{key}"=?' for key in filters]
        sql = f'SELECT * FROM "{model_type.__table__}"'
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        if order_by is not None:
            if order_by not in columns:
                raise ValueError("Unknown model sort column")
            sql += f' ORDER BY "{order_by}" {"DESC" if descending else "ASC"}'
        params = tuple(filters.values())
        if limit is not None:
            sql += " LIMIT ?"
            params += (max(0, int(limit)),)
        return [model_type.from_record(row) for row in self.connection.execute(sql, params).fetchall()]

    def create(self, model: ModelType) -> ModelType:
        primary_key = model.__pk__
        record = model.to_record(include_id=primary_key != "id")
        if primary_key == "id" and getattr(model, "id", None) is None:
            record.pop("id", None)
        columns = tuple(record)
        placeholders = ",".join("?" for _ in columns)
        names = ",".join(f'"{name}"' for name in columns)
        cursor = self.connection.execute(
            f'INSERT INTO "{model.__table__}" ({names}) VALUES ({placeholders})',
            tuple(record[name] for name in columns),
        )
        if primary_key == "id" and hasattr(model, "id"):
            model.id = cursor.lastrowid
        return model

    def update(self, model: Model) -> bool:
        primary_key = model.__pk__
        primary_value = getattr(model, primary_key)
        if primary_value is None:
            raise ValueError(f"Cannot update {model.__class__.__name__} without its primary key")
        record = model.to_record(include_id=True)
        record.pop(primary_key, None)
        assignments = ",".join(f'"{name}"=?' for name in record)
        cursor = self.connection.execute(
            f'UPDATE "{model.__table__}" SET {assignments} WHERE "{primary_key}"=?',
            (*record.values(), primary_value),
        )
        return cursor.rowcount > 0

    def delete(self, model_type: type[Model], item_id: int | str) -> bool:
        primary_key = model_type.__pk__
        cursor = self.connection.execute(
            f'DELETE FROM "{model_type.__table__}" WHERE "{primary_key}"=?', (item_id,)
        )
        return cursor.rowcount > 0

    def commit(self) -> None:
        self.connection.commit()

    def rollback(self) -> None:
        self.connection.rollback()


class TenantScopedRepository:
    """Apply tenant ownership checks to repository model operations."""

    def __init__(self, repository: Repository, tenant_id: int):
        self.repository = repository
        self.tenant_id = int(tenant_id)

    @staticmethod
    def _tenant_owned(model_type):
        return "tenant_id" in {field.name for field in fields(model_type)}

    def get(self, model_type: type[ModelType], item_id: int | str) -> ModelType | None:
        model = self.repository.get(model_type, item_id)
        if model is not None and self._tenant_owned(model_type) and model.tenant_id != self.tenant_id:
            return None
        return model

    def list(self, model_type: type[ModelType], *, filters: dict | None = None,
             order_by: str | None = None, descending: bool = False,
             limit: int | None = None) -> list[ModelType]:
        filters = dict(filters or {})
        if self._tenant_owned(model_type):
            if "tenant_id" in filters and int(filters["tenant_id"]) != self.tenant_id:
                return []
            filters["tenant_id"] = self.tenant_id
        return self.repository.list(model_type, filters=filters, order_by=order_by, descending=descending, limit=limit)

    def create(self, model: ModelType) -> ModelType:
        if self._tenant_owned(type(model)):
            # Ownership comes from the trusted request scope, never the submitted model.
            model.tenant_id = self.tenant_id
        return self.repository.create(model)

    def update(self, model: Model) -> bool:
        if self._tenant_owned(type(model)) and model.tenant_id != self.tenant_id:
            return False
        return self.repository.update(model)

    def delete(self, model_type: type[Model], item_id: int | str) -> bool:
        if self._tenant_owned(model_type) and self.get(model_type, item_id) is None:
            return False
        return self.repository.delete(model_type, item_id)

    def commit(self) -> None:
        self.repository.commit()

    def rollback(self) -> None:
        self.repository.rollback()


_PROVIDERS = {}


def register_repository_provider(name: str, factory) -> None:
    """Register a provider factory taking Flask config and returning Repository."""
    if not name or name == "sqlite":
        raise ValueError("A non-default provider name is required")
    _PROVIDERS[name.lower()] = factory


def get_repository() -> Repository:
    """Resolve the configured provider; SQLite remains the default."""
    from flask import current_app, g, session
    from database import connect

    if "repository" not in g:
        provider = str(current_app.config.get("REPOSITORY_PROVIDER", "sqlite")).lower()
        if provider == "sqlite":
            g.repository = SQLiteRepository(connect())
        elif provider in _PROVIDERS:
            base = _PROVIDERS[provider](current_app.config)
        else:
            raise RuntimeError(f"No repository provider is registered for: {provider}")
        if provider == "sqlite":
            base = g.repository
        g.repository = TenantScopedRepository(base, session.get("tenant_id", 1))
    return g.repository
