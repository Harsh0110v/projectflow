from contextlib import contextmanager

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session


@contextmanager
def database_transaction(
    db: Session,
    error_message: str,
    conflict_message: str | None = None,
):
    try:
        yield
        db.commit()

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        if conflict_message:
            raise HTTPException(409, conflict_message)

        raise HTTPException(500, error_message)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(500, error_message)

    except Exception:
        db.rollback()
        raise