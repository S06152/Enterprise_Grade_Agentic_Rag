import streamlit as st


def show_main_page(
    backend_url: str,
    current_user: dict,
):

    st.title(
        "📚 Agentic RAG Knowledge Assistant "
        "with External Tool Integration"
    )

    with st.sidebar:

        st.header("Configuration")

        st.selectbox(
            "Select LLM Model",
            options=["openai/gpt-oss-20b"],
        )

        st.slider(
            "Temperature",
            min_value=0.0,
            max_value=1.0,
            value=0.2,
            step=0.1,
        )

        st.slider(
            "Max Tokens",
            min_value=128,
            max_value=4096,
            value=512,
            step=128,
        )

        st.divider()

        st.subheader("Documents")

        st.info(
            "Document upload will be enabled "
            "after secure ingestion is implemented."
        )

    st.info(
        "Authentication successful. "
        "The Agentic RAG application is ready "
        "for the next implementation phases."
    )

    st.chat_input(
        "Enter your question here...",
        disabled=True,
    )