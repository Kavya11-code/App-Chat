import os
import requests
import streamlit as st

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")
THREADS_ENDPOINT = f"{BACKEND_URL}/threads"
CHAT_ENDPOINT = f"{BACKEND_URL}/chat"
MEMORY_ENDPOINT = f"{BACKEND_URL}/memory"
SEARCH_ENDPOINT = f"{BACKEND_URL}/search"


def fetch_threads():
    response = requests.get(THREADS_ENDPOINT, timeout=10)
    response.raise_for_status()
    return response.json()


def create_thread(title: str):
    response = requests.post(THREADS_ENDPOINT, json={"title": title}, timeout=10)
    response.raise_for_status()
    return response.json()


def fetch_messages(thread_id: int):
    response = requests.get(f"{THREADS_ENDPOINT}/{thread_id}/messages", timeout=10)
    response.raise_for_status()
    return response.json()


def send_chat(thread_id: int, message: str):
    payload = {"thread_id": thread_id, "message": message}
    response = requests.post(CHAT_ENDPOINT, json=payload, timeout=30)
    response.raise_for_status()
    return response.json()


def fetch_memory():
    response = requests.get(MEMORY_ENDPOINT, timeout=10)
    response.raise_for_status()
    return response.json()


def search_across_threads(query: str):
    response = requests.get(SEARCH_ENDPOINT, params={"query": query}, timeout=10)
    response.raise_for_status()
    return response.json()


def main():
    st.set_page_config(page_title="AI Chat Application", layout="wide")
    st.title("AI Chat Application")

    if "thread_id" not in st.session_state:
        st.session_state.thread_id = None
        st.session_state.threads = []
        st.session_state.messages = []

    try:
        threads = fetch_threads()
        st.session_state.threads = threads
    except Exception as exc:
        st.error(f"Unable to load threads: {exc}")
        threads = []

    with st.sidebar:
        st.header("Threads")
        new_title = st.text_input("New chat title", key="new_thread_title")
        if st.button("New Chat"):
            if new_title.strip():
                try:
                    created = create_thread(new_title.strip())
                    st.session_state.thread_id = created["id"]
                    st.experimental_rerun()
                except Exception as exc:
                    st.error(f"Could not create thread: {exc}")
            else:
                st.warning("Enter a thread title before creating a new chat.")

        if threads:
            for thread in threads:
                button_key = f"thread_{thread['id']}"
                selected = st.session_state.thread_id == thread["id"]
                if st.button(thread["title"], key=button_key):
                    st.session_state.thread_id = thread["id"]
                    st.experimental_rerun()

        if not st.session_state.thread_id and threads:
            st.session_state.thread_id = threads[0]["id"]

        st.markdown("---")
        st.subheader("Universal Memory")
        try:
            memory_items = fetch_memory()
            for item in memory_items[:10]:
                st.write(f"**{item['source']}**: {item['content']}")
        except Exception:
            st.write("Unable to load memory.")

        st.markdown("---")
        search_query = st.text_input("Search all threads", key="search_input")
        if st.button("Search") and search_query.strip():
            try:
                results = search_across_threads(search_query.strip())
                if results["results"]:
                    for item in results["results"]:
                        st.write(f"**{item['thread_title']}** ({item['role']}): {item['content']}")
                else:
                    st.info("No results found.")
            except Exception as exc:
                st.error(f"Search failed: {exc}")

    if not st.session_state.thread_id:
        st.info("Create a new chat thread to start.")
        return

    st.subheader("Current Chat")
    thread_title = next((thread["title"] for thread in threads if thread["id"] == st.session_state.thread_id), "Untitled")
    st.write(f"**{thread_title}**")

    try:
        messages = fetch_messages(st.session_state.thread_id)
    except Exception as exc:
        st.error(f"Unable to load messages: {exc}")
        messages = []

    for message in messages:
        role = "You" if message["role"] == "user" else "Assistant"
        if message["role"] == "user":
            st.markdown(f"**{role}:** {message['content']}")
        else:
            st.markdown(f"**{role}:** {message['content']}")

    message_text = st.text_area("Write a message", key="message_input", height=150)
    if st.button("Send") and message_text.strip():
        try:
            result = send_chat(st.session_state.thread_id, message_text.strip())
            st.success("Message sent.")
            st.session_state.message_input = ""
            st.experimental_rerun()
        except Exception as exc:
            st.error(f"Failed to send message: {exc}")

    st.markdown("---")
    st.caption(f"Backend: {BACKEND_URL}")


if __name__ == "__main__":
    main()
