import streamlit as st
import requests
import streamlit.components.v1 as components

st.set_page_config(page_title="History", page_icon="🕒", layout="wide")
st.title("Interaction History")
st.markdown("Review past questions and answers from this session.")

API_BASE_URL = "http://localhost:8000/api"

try:
    res = requests.get(f"{API_BASE_URL}/history")
    if res.status_code == 200:
        history_items = res.json()
        
        if not history_items:
            st.info("No history found.")
        else:
            # Display newest first
            for item in reversed(history_items):
                timestamp_str = item.get('timestamp', '')[:19] # Cut off ms
                with st.expander(f"Q: {item['question']} ({timestamp_str})"):
                    
                    color_map = {"HIGH": "green", "MEDIUM": "orange", "LOW": "red", "NONE": "gray"}
                    conf_color = color_map.get(item['confidence'], "gray")
                    
                    raw_answer = item['answer']
                    parts = raw_answer.split("\n\n---\n**System Metadata & Citations**")
                    actual_answer = parts[0]
                    metadata_text = "**System Metadata & Citations**" + parts[1] if len(parts) > 1 else ""
                    
                    st.markdown(actual_answer)
                    st.markdown(f"**Confidence:** :{conf_color}[**{item['confidence']}**]")
                    
                    if item.get('graph_url'):
                        with st.expander("▶ View Evidence Graph"):
                            iframe_url = f"http://localhost:8000{item['graph_url']}"
                            components.iframe(iframe_url, height=400, scrolling=True)
                            
                    if metadata_text:
                        with st.expander("▶ View Technical Details"):
                            st.markdown(metadata_text)
                        
    else:
        st.error(f"Failed to fetch history: {res.text}")
except Exception as e:
    st.error(f"Failed to connect to backend: {e}")
