import os

import requests
import streamlit as st

from auth_page import show_auth_page
from main_page import show_main_page


# ==================================================
# Streamlit Page Configuration
# ==================================================

st.set_page_config(
    page_title="Agentic RAG Platform",
    page_icon="📚",
    layout="wide",
)


# ==================================================
# Backend Configuration
# ==================================================

def get_backend_url() -> str:
    """Retrieve the FastAPI backend URL."""

    configured_url = st.secrets.get(
        "BACKEND_URL",
        os.getenv("BACKEND_URL", ""),
    )

    return str(configured_url).rstrip("/")


# ==================================================
# Backend Health Check
# ==================================================

def check_backend_health() -> dict:
    """Check FastAPI backend connectivity."""

    backend_url = get_backend_url()

    if not backend_url:
        return {
            "status": "not_configured",
            "message": "BACKEND_URL is not configured.",
        }

    try:
        response = requests.get(
            f"{backend_url}/health",
            timeout=90,
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.Timeout:
        return {
            "status": "error",
            "message": (
                "Backend request timed out. "
                "Render may still be starting."
            ),
        }

    except requests.exceptions.HTTPError as exc:
        return {
            "status": "error",
            "message": (
                f"Backend returned HTTP "
                f"{exc.response.status_code}."
            ),
        }

    except requests.exceptions.ConnectionError:
        return {
            "status": "error",
            "message": (
                "Unable to connect to FastAPI. "
                "Check Render deployment status."
            ),
        }

    except requests.exceptions.RequestException:
        return {
            "status": "error",
            "message": "Backend request failed.",
        }

    except ValueError:
        return {
            "status": "error",
            "message": "Backend returned invalid JSON.",
        }


# ==================================================
# Database Health Check
# ==================================================

def check_database_health() -> dict:
    """Check PostgreSQL connectivity through FastAPI."""

    backend_url = get_backend_url()

    if not backend_url:
        return {
            "status": "not_configured",
            "message": "BACKEND_URL is not configured.",
        }

    try:
        response = requests.get(
            f"{backend_url}/api/v1/database/health",
            timeout=90,
        )

        response.raise_for_status()

        return response.json()

    except requests.exceptions.Timeout:
        return {
            "status": "error",
            "message": (
                "Database health request timed out. "
                "Check Render and PostgreSQL availability."
            ),
        }

    except requests.exceptions.HTTPError as exc:
        status_code = exc.response.status_code

        if status_code == 503:
            message = (
                "PostgreSQL is unavailable. "
                "Check DATABASE_URL and database connectivity."
            )

        elif status_code == 404:
            message = (
                "Database health endpoint was not found. "
                "Verify the database router is registered."
            )

        else:
            message = (
                f"Database health API returned HTTP "
                f"{status_code}."
            )

        return {
            "status": "error",
            "message": message,
        }

    except requests.exceptions.ConnectionError:
        return {
            "status": "error",
            "message": (
                "Unable to connect to the FastAPI backend."
            ),
        }

    except requests.exceptions.RequestException:
        return {
            "status": "error",
            "message": "Database health request failed.",
        }

    except ValueError:
        return {
            "status": "error",
            "message": "Database health API returned invalid JSON.",
        }


# ==================================================
# Application Initialization
# ==================================================

backend_url = get_backend_url()

if not backend_url:
    st.error(
        "BACKEND_URL is not configured in Streamlit Secrets."
    )
    st.stop()


# ==================================================
# Authentication Check
# ==================================================

access_token = st.session_state.get("access_token")

if not access_token:
    show_auth_page(backend_url)
    st.stop()


# ==================================================
# Validate Authenticated Session
# ==================================================

try:
    response = requests.get(
        f"{backend_url}/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
        timeout=90,
    )

    if response.status_code == 401:

        st.session_state.pop(
            "access_token",
            None,
        )

        st.rerun()

    if response.status_code != 200:

        st.error(
            "Unable to verify your session. "
            f"Backend returned HTTP {response.status_code}."
        )

        st.stop()

    current_user = response.json()

except requests.exceptions.Timeout:

    st.error(
        "Session verification timed out. "
        "Render may still be starting."
    )

    st.stop()

except requests.exceptions.RequestException:

    st.error(
        "Unable to communicate with the authentication service."
    )

    st.stop()

except ValueError:

    st.error(
        "Authentication service returned invalid JSON."
    )

    st.stop()


# ==================================================
# Authenticated Sidebar
# ==================================================

with st.sidebar:

    st.write(
        f"Signed in: {current_user.get('email', 'Unknown')}"
    )

    st.write(
        f"Role: {current_user.get('role', 'Unknown')}"
    )

    # ==================================================
    # Normal Logout
    # ==================================================

    if st.button("Logout"):

        token = st.session_state.get("access_token")

        if token:

            try:
                with st.spinner("Logging out..."):

                    response = requests.post(
                        f"{backend_url}/api/v1/auth/logout",
                        headers={
                            "Authorization": f"Bearer {token}",
                        },
                        timeout=30,
                    )

                if response.status_code not in (
                    200,
                    204,
                    401,
                ):

                    st.error(
                        "Backend logout could not be confirmed. "
                        f"HTTP {response.status_code}."
                    )

                    st.stop()

            except requests.exceptions.Timeout:

                st.error(
                    "Logout request timed out. Please retry."
                )

                st.stop()

            except requests.exceptions.RequestException:

                st.error(
                    "Unable to reach the logout service. "
                    "Please retry."
                )

                st.stop()

        st.session_state.pop(
            "access_token",
            None,
        )

        st.rerun()

# ==================================================
# Main Agentic RAG Application
# ==================================================

show_main_page(
    backend_url=backend_url,
    current_user=current_user,
)


# ==================================================
# Application Health
# ==================================================

st.divider()

with st.expander("System Health"):

    if st.button("Check Backend Connection"):

        with st.spinner("Checking FastAPI backend..."):
            result = check_backend_health()

        if result.get("status") == "healthy":

            st.success(
                "FastAPI backend is connected."
            )

            st.json(result)

        elif result.get("status") == "not_configured":

            st.warning(result["message"])

        else:

            st.error(
                result.get(
                    "message",
                    "Backend connection failed.",
                )
            )

    if st.button("Check Database Connection"):

        with st.spinner("Checking PostgreSQL connection..."):
            result = check_database_health()

        if result.get("connected") is True:

            st.success(
                "PostgreSQL database is connected."
            )

            st.json(result)

        elif result.get("status") == "not_configured":

            st.warning(result["message"])

        else:

            st.error(
                result.get(
                    "message",
                    "Database connection failed.",
                )
            )
    # ==================================================
    # Temporary Phase 2.7 Admin RBAC Verification
    # ==================================================

    if st.button("Verify Admin RBAC"):

        token = st.session_state.get("access_token")

        if not token:
            st.error("No active JWT found.")
            st.stop()

        try:
            with st.spinner("Checking Admin authorization..."):

                response = requests.get(
                    f"{backend_url}/api/v1/admin/users",
                    headers={
                        "Authorization": f"Bearer {token}",
                    },
                    timeout=90,
                )

            st.write(
                f"Admin API HTTP Status: {response.status_code}"
            )

            if current_user.get("role") == "Admin":

                if response.status_code == 200:
                    st.success(
                        "PASS: Admin can access user management."
                    )
                else:
                    st.error(
                        "FAIL: Admin access was rejected."
                    )

            else:

                if response.status_code == 403:
                    st.success(
                        "PASS: Employee access correctly denied."
                    )
                else:
                    st.error(
                        "FAIL: Employee authorization check failed."
                    )

        except requests.exceptions.RequestException:

            st.error(
                "Unable to reach the Admin API."
            )

    # ==================================================
    # Temporary Admin Role Management Verification
    # ==================================================

    if current_user.get("role") == "Admin":

        st.subheader("Role Management Verification")

        if st.button("Promote Test Employee to Admin"):

            token = st.session_state.get("access_token")

            if not token:
                st.error("Authentication token is missing.")
                st.stop()

            headers = {
                "Authorization": f"Bearer {token}",
            }

            try:
                # Retrieve registered users
                users_response = requests.get(
                    f"{backend_url}/api/v1/admin/users",
                    headers=headers,
                    timeout=90,
                )

                if users_response.status_code != 200:
                    st.error(
                        "Unable to retrieve registered users. "
                        f"HTTP {users_response.status_code}"
                    )
                    st.stop()

                users = users_response.json()

                # Find the designated test Employee
                target_user = next(
                    (
                        user
                        for user in users
                        if user["email"].lower()
                        == "sanjeevkumar06152@gmail.com"
                    ),
                    None,
                )

                if target_user is None:
                    st.error("Test Employee account not found.")
                    st.stop()

                # Promote Employee to Admin
                response = requests.patch(
                    (
                        f"{backend_url}/api/v1/admin/users/"
                        f"{target_user['id']}/role"
                    ),
                    headers=headers,
                    json={
                        "role": "Admin",
                    },
                    timeout=90,
                )

                st.write(
                    f"Role Update HTTP Status: "
                    f"{response.status_code}"
                )

                if response.status_code == 200:

                    result = response.json()

                    if result.get("new_role") == "Admin":

                        st.success(
                            "PASS: Employee promoted to Admin."
                        )

                    else:

                        st.error(
                            "FAIL: Unexpected role-update response."
                        )

                else:

                    st.error(
                        f"Role promotion failed: "
                        f"HTTP {response.status_code}"
                    )

            except requests.exceptions.RequestException:

                st.error(
                    "Unable to communicate with the Admin API."
                )

            except (ValueError, KeyError, TypeError):

                st.error(
                    "Admin API returned an unexpected response."
                )

if st.button("Demote Test Admin to Employee"):

    token = st.session_state.get("access_token")

    if not token:
        st.error("Authentication token is missing.")
        st.stop()

    headers = {
        "Authorization": f"Bearer {token}",
    }

    try:
        users_response = requests.get(
            f"{backend_url}/api/v1/admin/users",
            headers=headers,
            timeout=90,
        )

        if users_response.status_code != 200:
            st.error(
                f"Unable to retrieve users: "
                f"HTTP {users_response.status_code}"
            )
            st.stop()

        users = users_response.json()

        target_user = next(
            (
                user
                for user in users
                if user["email"].lower()
                == "sanjeevkumar06152@gmail.com"
            ),
            None,
        )

        if target_user is None:
            st.error("Test account not found.")
            st.stop()

        response = requests.patch(
            (
                f"{backend_url}/api/v1/admin/users/"
                f"{target_user['id']}/role"
            ),
            headers=headers,
            json={
                "role": "Employee",
            },
            timeout=90,
        )

        st.write(
            f"Role Update HTTP Status: {response.status_code}"
        )

        if (
            response.status_code == 200
            and response.json().get("new_role") == "Employee"
        ):
            st.success(
                "PASS: Test Admin demoted to Employee."
            )
        else:
            st.error(
                "FAIL: Admin-to-Employee demotion failed."
            )

    except requests.exceptions.RequestException:
        st.error(
            "Unable to communicate with the Admin API."
        )

    except (ValueError, KeyError, TypeError):
        st.error(
            "Unexpected response from the Admin API."
        )

if current_user.get("role") == "Admin":

    if st.button("Verify Final Admin Protection"):

        token = st.session_state.get("access_token")

        if not token:
            st.error("Authentication token is missing.")
            st.stop()

        headers = {
            "Authorization": f"Bearer {token}",
        }

        try:
            # Attempt to demote the currently logged-in Admin
            response = requests.patch(
                (
                    f"{backend_url}/api/v1/admin/users/"
                    f"{current_user['id']}/role"
                ),
                headers=headers,
                json={
                    "role": "Employee",
                },
                timeout=90,
            )

            st.write(
                f"Final Admin Protection HTTP Status: "
                f"{response.status_code}"
            )

            if (
                response.status_code == 409
                and response.json().get("detail")
                == "Cannot demote the final active Admin."
            ):
                st.success(
                    "PASS: Final Admin demotion prevented."
                )
            else:
                st.error(
                    "FAIL: Final Admin protection did not "
                    "return the expected response."
                )

        except requests.exceptions.RequestException:
            st.error(
                "Unable to communicate with the Admin API."
            )

        except (ValueError, KeyError, TypeError):
            st.error(
                "Unexpected response from the Admin API."
            )

if current_user.get("role") == "Admin":

    if st.button("Verify Invalid Role Rejection"):

        token = st.session_state.get("access_token")

        if not token:
            st.error("Authentication token is missing.")
            st.stop()

        headers = {
            "Authorization": f"Bearer {token}",
        }

        try:
            # Send an intentionally invalid role
            response = requests.patch(
                (
                    f"{backend_url}/api/v1/admin/users/"
                    f"{current_user['id']}/role"
                ),
                headers=headers,
                json={
                    "role": "SuperAdmin",
                },
                timeout=90,
            )

            st.write(
                f"Invalid Role HTTP Status: "
                f"{response.status_code}"
            )

            if response.status_code == 422:
                st.success(
                    "PASS: Invalid role correctly rejected."
                )
            else:
                st.error(
                    "FAIL: Invalid role was not rejected."
                )

        except requests.exceptions.RequestException:
            st.error(
                "Unable to communicate with the Admin API."
            )

    # ==================================================
    # Temporary Phase 2.7 Document Ownership Verification
    # ==================================================

    if st.button("Verify Document Ownership RBAC"):

        token = st.session_state.get("access_token")

        if not token:
            st.error("Authentication token is missing.")
            st.stop()

        headers = {
            "Authorization": f"Bearer {token}",
        }

        try:
            with st.spinner("Verifying document ownership..."):

                # Step 1: List authorized documents
                list_response = requests.get(
                    f"{backend_url}/api/v1/documents",
                    headers=headers,
                    timeout=90,
                )

                st.write(
                    f"Document List HTTP Status: "
                    f"{list_response.status_code}"
                )

                if list_response.status_code != 200:
                    st.error(
                        "FAIL: Document listing request failed."
                    )
                    st.stop()

                documents = list_response.json()

                filenames = {
                    doc["filename"]
                    for doc in documents
                }

                role = current_user.get("role")

                # Step 2: Verify list visibility
                if role == "Admin":

                    if {
                        "rbac_admin_test.pdf",
                        "rbac_employee_test.pdf",
                    }.issubset(filenames):

                        st.success(
                            "PASS: Admin can list both documents."
                        )

                    else:

                        st.error(
                            "FAIL: Admin cannot see all test documents."
                        )

                elif role == "Employee":

                    if (
                        "rbac_employee_test.pdf" in filenames
                        and "rbac_admin_test.pdf" not in filenames
                    ):

                        st.success(
                            "PASS: Employee sees only owned document."
                        )

                    else:

                        st.error(
                            "FAIL: Employee document isolation failed."
                        )

                # Step 3: Get test document IDs from known records
                test_documents = {
                    doc["filename"]: doc["id"]
                    for doc in documents
                }

                # Step 4: Verify document access
                if role == "Admin":

                    employee_document_id = test_documents.get(
                        "rbac_employee_test.pdf"
                    )

                    if employee_document_id:

                        view_response = requests.get(
                            (
                                f"{backend_url}/api/v1/documents/"
                                f"{employee_document_id}"
                            ),
                            headers=headers,
                            timeout=90,
                        )

                        if view_response.status_code == 200:

                            st.success(
                                "PASS: Admin can view Employee document."
                            )

                        else:

                            st.error(
                                "FAIL: Admin document access failed."
                            )

                elif role == "Employee":

                    # Admin-owned document ID from Neon
                    admin_document_id = (
                        "12c0dc06-7011-4e65-8625-"
                        "cd7a6c26d723"
                    )

                    view_response = requests.get(
                        (
                            f"{backend_url}/api/v1/documents/"
                            f"{admin_document_id}"
                        ),
                        headers=headers,
                        timeout=90,
                    )

                    if view_response.status_code == 404:

                        st.success(
                            "PASS: Employee denied access "
                            "to Admin document."
                        )

                    else:

                        st.error(
                            "FAIL: Employee accessed unauthorized document."
                        )

        except requests.exceptions.RequestException:

            st.error(
                "Unable to complete document RBAC verification."
            )

        except (ValueError, KeyError, TypeError):

            st.error(
                "Unexpected document API response."
            )