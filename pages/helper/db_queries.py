import os
import sqlite3
from sqlmodel import SQLModel, create_engine, Session, select

from pages.helper.data_models import RegisteredCases, PublicSubmissions
from pages.helper.runtime_paths import DATABASE_PATH

DATABASE_URL = os.environ.get("DATABASE_URL")
if DATABASE_URL:
    # Normalize Heroku/Railway style Postgres URLs if needed.
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
else:
    DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"

engine_kwargs = {"echo": False}
if DATABASE_URL.startswith("sqlite:///"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)


def create_db():
    SQLModel.metadata.create_all(engine)
    # Add new columns to existing local SQLite tables without dropping data.
    if engine.url.get_backend_name() == "sqlite":
        _migrate_db()


def _migrate_db():
    """Add any new columns to existing tables without dropping data."""
    new_columns = [
        ("registeredcases", "complainant_email", "TEXT"),
        ("registeredcases", "city", "TEXT"),
        ("registeredcases", "description", "TEXT"),
        ("publicsubmissions", "is_duplicate", "INTEGER DEFAULT 0"),
        ("publicsubmissions", "duplicate_reason", "TEXT"),
        ("publicsubmissions", "matched_case_status", "TEXT"),
    ]
    try:
        con = sqlite3.connect(DATABASE_PATH)
        cursor = con.cursor()
        for table, column, col_type in new_columns:
            try:
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")
            except sqlite3.OperationalError:
                pass  # Column already exists
        con.commit()
        con.close()
    except Exception:
        pass


def register_new_case(case_details: RegisteredCases):
    with Session(engine) as session:
        session.add(case_details)
        session.commit()


def fetch_registered_cases(submitted_by: str, status: str):
    print(f"submitted_by: {submitted_by}")
    if status == "All":
        status = ["F", "NF"]
    elif status == "Found":
        status = ["F"]
    elif status == "Not Found":
        status = ["NF"]

    with Session(engine) as session:
        result = session.exec(
            select(
                RegisteredCases.id,
                RegisteredCases.name,
                RegisteredCases.age,
                RegisteredCases.status,
                RegisteredCases.last_seen,
                RegisteredCases.matched_with,
            )
            .where(RegisteredCases.submitted_by == submitted_by)
            .where(RegisteredCases.status.in_(status))
        ).all()
        return result

def fetch_public_cases(train_data: bool, status: str, exclude_duplicates: bool = False):
    if train_data:
        with Session(engine) as session:
            q = select(PublicSubmissions.id, PublicSubmissions.face_mesh)
            if status and status != "All":
                q = q.where(PublicSubmissions.status == status)
            if exclude_duplicates:
                q = q.where(PublicSubmissions.is_duplicate == False)
            return session.exec(q).all()

    with Session(engine) as session:
        if status == "Duplicates":
            result = session.exec(
                select(
                    PublicSubmissions.id,
                    PublicSubmissions.status,
                    PublicSubmissions.location,
                    PublicSubmissions.mobile,
                    PublicSubmissions.birth_marks,
                    PublicSubmissions.submitted_on,
                    PublicSubmissions.submitted_by,
                    PublicSubmissions.is_duplicate,
                    PublicSubmissions.duplicate_reason,
                    PublicSubmissions.matched_case_status,
                ).where(PublicSubmissions.is_duplicate == True)
            ).all()
            return result

        if status == "Public Cases":
            q = select(
                PublicSubmissions.id,
                PublicSubmissions.status,
                PublicSubmissions.location,
                PublicSubmissions.mobile,
                PublicSubmissions.birth_marks,
                PublicSubmissions.submitted_on,
                PublicSubmissions.submitted_by,
                PublicSubmissions.is_duplicate,
                PublicSubmissions.duplicate_reason,
                PublicSubmissions.matched_case_status,
            )
        else:
            q = select(
                PublicSubmissions.id,
                PublicSubmissions.status,
                PublicSubmissions.location,
                PublicSubmissions.mobile,
                PublicSubmissions.birth_marks,
                PublicSubmissions.submitted_on,
                PublicSubmissions.submitted_by,
                PublicSubmissions.is_duplicate,
                PublicSubmissions.duplicate_reason,
                PublicSubmissions.matched_case_status,
            )
            if status == "Found":
                q = q.where(PublicSubmissions.status == "F")
            elif status == "Not Found":
                q = q.where(PublicSubmissions.status == "NF")

        return session.exec(q).all()

def get_not_confirmed_registered_cases(submitted_by: str):
    with Session(engine) as session:
        result = session.exec(
            select(RegisteredCases)
            .where(RegisteredCases.submitted_by == submitted_by)
            .where(RegisteredCases.status == "NF")
        ).all()
        return result


def get_training_data(submitted_by: str):
    with Session(engine) as session:
        result = session.exec(
            select(RegisteredCases.id, RegisteredCases.face_mesh)
            .where(RegisteredCases.submitted_by == submitted_by)
            .where(RegisteredCases.status == "NF")
        ).all()
        return result


def new_public_case(public_case_details: PublicSubmissions):
    with Session(engine) as session:
        session.add(public_case_details)
        session.commit()


def get_public_case_detail(case_id: str):
    with Session(engine) as session:
        result = session.exec(
            select(
                PublicSubmissions.location,
                PublicSubmissions.submitted_by,
                PublicSubmissions.mobile,
                PublicSubmissions.birth_marks,
            ).where(PublicSubmissions.id == case_id)
        ).all()
        return result


def get_registered_case_detail(case_id: str):
    with Session(engine) as session:
        result = session.exec(
            select(
                RegisteredCases.name,
                RegisteredCases.complainant_mobile,
                RegisteredCases.complainant_email,
                RegisteredCases.age,
                RegisteredCases.last_seen,
                RegisteredCases.birth_marks,
            ).where(RegisteredCases.id == case_id)
        ).all()
        return result


def list_public_cases():
    with Session(engine) as session:
        result = session.exec(select(PublicSubmissions)).all()
        return result


def update_found_status(register_case_id: str, public_case_id: str):
    with Session(engine) as session:
        registered_case_details = session.exec(
            select(RegisteredCases).where(RegisteredCases.id == str(register_case_id))
        ).one()
        registered_case_details.status = "F"
        registered_case_details.matched_with = str(public_case_id)

        public_case_details = session.exec(
            select(PublicSubmissions).where(PublicSubmissions.id == str(public_case_id))
        ).one()
        public_case_details.status = "F"

        session.add(registered_case_details)
        session.add(public_case_details)
        session.commit()


def get_registered_cases_count(submitted_by: str, status: str):
    with Session(engine) as session:
        result = session.exec(
            select(RegisteredCases)
            .where(RegisteredCases.submitted_by == submitted_by)
            .where(RegisteredCases.status == status)
        ).all()
        return result


def get_case_counts_by_city():
    """Return a dict mapping city -> {found: int, not_found: int}."""
    with Session(engine) as session:
        result = session.exec(
            select(RegisteredCases.city, RegisteredCases.status)
        ).all()
    counts = {}
    for city, status in result:
        if not city:
            city = "Unknown"
        if city not in counts:
            counts[city] = {"found": 0, "not_found": 0}
        if status == "F":
            counts[city]["found"] += 1
        else:
            counts[city]["not_found"] += 1
    return counts


def delete_registered_case(case_id: str):
    with Session(engine) as session:
        case = session.exec(
            select(RegisteredCases).where(RegisteredCases.id == case_id)
        ).one()
        session.delete(case)
        session.commit()
    # Remove image from disk
    image_path = f"./resources/{case_id}.jpg"
    if os.path.exists(image_path):
        os.remove(image_path)


def update_registered_case(case_id: str, fields: dict):
    with Session(engine) as session:
        case = session.exec(
            select(RegisteredCases).where(RegisteredCases.id == case_id)
        ).one()
        for key, value in fields.items():
            setattr(case, key, value)
        session.add(case)
        session.commit()

def mark_public_case_duplicate(public_case_id: str, reason: str, matched_case_status: str):
    with Session(engine) as session:
        public_case = session.exec(
            select(PublicSubmissions).where(PublicSubmissions.id == str(public_case_id))
        ).one()
        public_case.is_duplicate = True
        public_case.duplicate_reason = reason
        public_case.matched_case_status = matched_case_status
        session.add(public_case)
        session.commit()

if __name__ == "__main__":
    r = fetch_public_cases("NF")
    print(r)
