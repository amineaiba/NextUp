import asyncio

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.exceptions import EmailTaken
from app.models import Account, Business
from app.models.enums import AccountRole
from app.services import session_service


async def sign_up(
    db: AsyncSession, business_name: str, name: str, email: str, password: str
) -> tuple[Account, str]:
    """Create a business, its owner and a session. Return the account and token."""
    password_hash = await asyncio.to_thread(security.hash_password, password)

    business = Business(name=business_name)
    db.add(business)
    await db.flush()

    account = Account(
        business_id=business.id,
        name=name,
        email=email.lower(),
        password_hash=password_hash,
        role=AccountRole.OWNER,
    )
    db.add(account)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise EmailTaken from exc

    token = session_service.start_session(db, account.id)
    await db.commit()
    return account, token
