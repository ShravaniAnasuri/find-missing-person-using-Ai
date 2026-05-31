from uuid import uuid4
from datetime import datetime
from typing import Optional
from sqlmodel import Field, create_engine, SQLModel


class PublicSubmissions(SQLModel, table=True):
    __table_args__ = {"extend_existing": True}
    # Changed: UUID -> str, uuid4 -> lambda: str(uuid4())
    id: str = Field(
        primary_key=True, default_factory=lambda: str(uuid4()), nullable=False
    )
    submitted_by: Optional[str] = Field(max_length=128, nullable=True)
    face_mesh: str = Field(nullable=False)  # JSON string of face mesh landmarks
    location: Optional[str] = Field(max_length=128, nullable=True)
    mobile: str = Field(max_length=10, nullable=False)
    email: Optional[str] = Field(max_length=64, nullable=True)
    status: str = Field(max_length=16, nullable=False)
    is_duplicate: bool = Field(default=False, nullable=False)
    duplicate_reason: str = Field(max_length=256, nullable=True, default=None)
    matched_case_status: str = Field(max_length=16, nullable=True, default=None)
    birth_marks: str = Field(max_length=512, nullable=True)
    # Changed: datetime.utcnow() -> datetime.utcnow (remove parentheses)
    submitted_on: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class RegisteredCases(SQLModel, table=True):
    __table_args__ = {"extend_existing": True}
    # Changed: UUID -> str, uuid4 -> lambda: str(uuid4())
    id: str = Field(
        primary_key=True, default_factory=lambda: str(uuid4()), nullable=False
    )
    submitted_by: Optional[str] = Field(max_length=64, nullable=False)
    name: str = Field(max_length=128, nullable=False)
    father_name: Optional[str] = Field(max_length=128, nullable=True)
    age: Optional[str] = Field(max_length=8, nullable=True)
    complainant_name: str = Field(max_length=128)
    complainant_mobile: Optional[str] = Field(max_length=10, nullable=True)
    complainant_email: Optional[str] = Field(max_length=128, nullable=True, default=None)
    adhaar_card: str = Field(max_length=12)
    last_seen: str = Field(max_length=64)
    address: str = Field(max_length=512)
    city: Optional[str] = Field(max_length=64, nullable=True, default=None)
    description: Optional[str] = Field(max_length=1024, nullable=True, default=None)
    face_mesh: str = Field(nullable=False)  # JSON string of face mesh landmarks
    # Changed: datetime.utcnow() -> datetime.utcnow (remove parentheses)
    submitted_on: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    status: str = Field(max_length=16, nullable=False)
    birth_marks: str = Field(max_length=512)
    matched_with: Optional[str] = Field(nullable=True)


if __name__ == "__main__":
    # Example runtime block removed so database connection details are not exposed here.
    pass
