from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    status,
)

from sqlalchemy.orm import Session

from backend.core.database import get_db

from backend.core.auth_dependencies import (
    get_current_user,
)

from backend.core.rbac import (
    DocumentPermission,
)

from backend.models import User

from backend.schemas.document import (
    DocumentResponse,
)

from backend.services.document_access import (
    get_authorized_document,
    get_authorized_documents_query,
)


# ==================================================
# Document Router
# ==================================================

router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Documents"],
)


# ==================================================
# List Authorized Documents
# ==================================================

@router.get(
    "",
    response_model=list[DocumentResponse],
    status_code=status.HTTP_200_OK,
)
def list_documents(
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
):
    """
    List documents accessible to the authenticated user.

    Admin:
        Can list all authorized documents.

    Employee:
        Can list only documents owned by the user.
    """

    stmt = get_authorized_documents_query(
        db=db,
        user_id=current_user.id,
        permission_name=DocumentPermission.LIST.value,
    )

    documents = db.scalars(stmt).all()

    return documents


# ==================================================
# View Authorized Document Metadata
# ==================================================

@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_200_OK,
)
def get_document(
    document_id: str,
    current_user: Annotated[
        User,
        Depends(get_current_user),
    ],
    db: Annotated[
        Session,
        Depends(get_db),
    ],
):
    """
    Retrieve document metadata if authorized.

    Admin:
        Can view any authorized document.

    Employee:
        Can view only documents owned by the user.

    Unauthorized document access returns HTTP 404.
    """

    document = get_authorized_document(
        db=db,
        user_id=current_user.id,
        document_id=document_id,
        permission_name=DocumentPermission.VIEW.value,
    )

    return document