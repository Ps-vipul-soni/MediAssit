import streamlit as st
import requests
import streamlit.components.v1 as components

st.set_page_config(page_title="Ask Questions", page_icon="💬", layout="wide")
st.title("Medical Knowledge Assistant")
st.markdown("Ask a medical question. The system will retrieve hybrid context (Vector + Graph) and generate a grounded answer.")

API_BASE_URL = "http://localhost:8000/api"

# Initialize chat history in session state for UI continuity
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        if message["role"] == "assistant":
            if "confidence_html" in message:
                st.markdown(message["confidence_html"])
            if "sources_html" in message:
                st.markdown(message["sources_html"])
                
            if message.get("graph_url"):
                with st.expander("▶ View Evidence Graph"):
                    iframe_url = f"http://localhost:8000{message['graph_url']}"
                    components.iframe(iframe_url, height=400, scrolling=True)
                    
            if message.get("metadata_text"):
                with st.expander("▶ View Technical Details"):
                    st.markdown(message["metadata_text"])

# Accept user input
if prompt := st.chat_input("E.g., What is the recommended dosage for Beyfortus?"):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Display assistant response
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown("*(Retrieving context and generating answer...)*")
        
        try:
            res = requests.post(f"{API_BASE_URL}/ask", json={"question": prompt})
            
            if res.status_code == 200:
                data = res.json()
                raw_answer = data.get("answer")
                confidence = data.get("confidence")
                graph_url = data.get("graph_url")
                vectors_used = data.get("vector_chunks_used", 0)
                paths_used = data.get("graph_paths_used", 0)
                
                # Format confidence badge
                color_map = {"HIGH": "green", "MEDIUM": "orange", "LOW": "red", "NONE": "gray"}
                conf_color = color_map.get(confidence, "gray")
                
                # Split answer and metadata to clean up UI
                parts = raw_answer.split("\n\n---\n**System Metadata & Citations**")
                actual_answer = parts[0]
                metadata_text = "**System Metadata & Citations**" + parts[1] if len(parts) > 1 else ""
                
                confidence_html = f"**Confidence:** :{conf_color}[**{confidence}**]"
                sources_html = f"**Sources/Citations:** {vectors_used} Vectors | {paths_used} Graph Paths"
                
                # Render Clean UI
                message_placeholder.markdown(actual_answer)
                st.markdown(confidence_html)
                st.markdown(sources_html)
                
                if graph_url:
                    with st.expander("▶ View Evidence Graph"):
                        iframe_url = f"http://localhost:8000{graph_url}"
                        components.iframe(iframe_url, height=400, scrolling=True)
                
                if metadata_text:
                    with st.expander("▶ View Technical Details"):
                        st.markdown(metadata_text)
                
                # Append to session state
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": actual_answer,
                    "confidence_html": confidence_html,
                    "sources_html": sources_html,
                    "graph_url": graph_url,
                    "metadata_text": metadata_text
                })
            else:
                message_placeholder.error(f"Error from backend: {res.text}")
        except Exception as e:
            message_placeholder.error(f"Failed to connect to backend: {e}")
