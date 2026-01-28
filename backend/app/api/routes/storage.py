from typing import Any

from fastapi import APIRouter, Depends
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep, get_current_active_superuser
from app.models import (
    GlobalStorageUsage,
    GlobalStorageUsagePublic,
    StorageUsageReport,
    UserStorageUsage,
    UserStorageUsagePublic,
    UserStorageUsagesPublic,
)

router = APIRouter(prefix="/storage", tags=["storage"])


@router.get("/usage/me", response_model=UserStorageUsagePublic)
def get_my_usage(session: SessionDep, current_user: CurrentUser) -> Any:
    usage = session.get(UserStorageUsage, current_user.id)
    if not usage:
        usage = UserStorageUsage(user_id=current_user.id)
        session.add(usage)
        session.commit()
        session.refresh(usage)
    return usage


@router.get(
    "/usage",
    dependencies=[Depends(get_current_active_superuser)],
    response_model=StorageUsageReport,
)
def get_usage_report(session: SessionDep, skip: int = 0, limit: int = 100) -> Any:
    global_usage = session.get(GlobalStorageUsage, 1)
    if not global_usage:
        global_usage = GlobalStorageUsage(id=1)
        session.add(global_usage)
        session.commit()
        session.refresh(global_usage)

    count_statement = select(func.count()).select_from(UserStorageUsage)
    count = session.exec(count_statement).one()

    statement = (
        select(UserStorageUsage)
        .order_by(UserStorageUsage.bytes_stored.desc())
        .offset(skip)
        .limit(limit)
    )
    users = session.exec(statement).all()

    return StorageUsageReport(
        global_usage=GlobalStorageUsagePublic(
            bytes_stored=global_usage.bytes_stored,
            uploads_count=global_usage.uploads_count,
            r2_class_a_ops=global_usage.r2_class_a_ops,
            r2_class_b_ops=global_usage.r2_class_b_ops,
            updated_at=global_usage.updated_at,
        ),
        users=UserStorageUsagesPublic(
            data=[
                UserStorageUsagePublic(
                    user_id=u.user_id,
                    bytes_stored=u.bytes_stored,
                    uploads_count=u.uploads_count,
                    r2_class_a_ops=u.r2_class_a_ops,
                    r2_class_b_ops=u.r2_class_b_ops,
                    updated_at=u.updated_at,
                )
                for u in users
            ],
            count=count,
        ),
    )
