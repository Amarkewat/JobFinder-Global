"""Local engine adapter boundaries. No HTTP, scheduler or imports at startup."""
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from backend.app.schemas import CompanyIn, JobIn


@dataclass(frozen=True)
class Target:
    site_id: int
    url: str
    approved_addresses: frozenset[str]


class CompanyDiscovery(Protocol):
    def candidates(self, country: str, cursor: str | None) -> Iterable[CompanyIn]: ...


class Extractor(Protocol):
    def extract(self, target: Target, content: bytes) -> Iterable[JobIn]: ...


class Reviewer(Protocol):
    def flag(self, candidate: JobIn) -> Iterable[str]: ...
