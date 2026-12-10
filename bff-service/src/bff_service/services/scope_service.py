from dataclasses import dataclass

from auth_shared import Claims, Role

from bff_service.clients.import_service_client import ImportServiceClient


@dataclass(frozen=True)
class Scope:
    group_ids: frozenset[int] | None

    @property
    def is_everything(self) -> bool:
        return self.group_ids is None

    def allows(self, group_id: int) -> bool:
        return self.group_ids is None or group_id in self.group_ids

    def narrow(self, requested: list[int] | None) -> list[int] | None:
        if self.group_ids is None:
            return sorted(set(requested)) if requested is not None else None
        if requested is None:
            return sorted(self.group_ids)
        return sorted(self.group_ids & set(requested))


@dataclass(frozen=True)
class Viewer:
    claims: Claims
    scope: Scope
    access_token: str

    @property
    def user_id(self) -> int:
        return self.claims.user_id

    @property
    def role(self) -> Role:
        return self.claims.role


class ScopeResolver:
    def __init__(self, import_client: ImportServiceClient):
        self.import_client = import_client

    def resolve(self, claims: Claims) -> Scope:
        if claims.role is Role.admin:
            return Scope(None)
        if claims.role is Role.curator:
            return Scope(frozenset(claims.group_ids))
        if claims.role is Role.dean:
            faculties = set(claims.faculty_ids)
            if not faculties:
                return Scope(frozenset())
            return Scope(frozenset(
                group["id"] for group in self.import_client.get_groups() if group["faculty_id"] in faculties
            ))
        return Scope(frozenset())
