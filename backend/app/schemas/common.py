from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ErrorOut(BaseModel):
    """Błąd biznesowy lub autoryzacji."""

    detail: str = Field(description="Czytelny opis błędu", examples=["Nie znaleziono: głód"])
    code: str = Field(description="Stały kod błędu do obsługi w UI", examples=["not_found"])


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int = Field(description="Liczba wszystkich pasujących rekordów")
    limit: int
    offset: int
