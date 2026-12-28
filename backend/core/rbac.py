from enum import Enum


class RoleName(str, Enum):
    """Supported application roles."""

    ADMIN = "Admin"
    EMPLOYEE = "Employee"


class DocumentPermission(str, Enum):
    """Supported document permissions."""

    UPLOAD = "document.upload"
    VIEW = "document.view"
    UPDATE = "document.update"
    DELETE = "document.delete"
    LIST = "document.list"
    SEARCH = "document.search"


PERMISSION_DESCRIPTIONS = {
    DocumentPermission.UPLOAD: "Upload a new document.",
    DocumentPermission.VIEW: "View or download documents.",
    DocumentPermission.UPDATE: "Update or replace documents.",
    DocumentPermission.DELETE: "Delete documents.",
    DocumentPermission.LIST: "List accessible documents.",
    DocumentPermission.SEARCH: "Search accessible documents.",
}