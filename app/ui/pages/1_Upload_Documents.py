import streamlit as st
import requests
import time

st.set_page_config(page_title="Upload Documents", page_icon="📄")
st.title("Upload Medical Documents")
st.markdown("Upload a PDF manual, textbook, or guideline. The background worker will automatically extract, chunk, embed, and map the document into both the Vector Store and the Neo4j Knowledge Graph.")

API_BASE_URL = "http://localhost:8000/api"

uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")

if uploaded_file is not None:
    if st.button("Process Document"):
        with st.spinner("Uploading and checking for duplicates..."):
            # Send to /api/upload
            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
            try:
                upload_res = requests.post(f"{API_BASE_URL}/upload", files=files)
                upload_data = upload_res.json()
            except Exception as e:
                st.error(f"Failed to connect to FastAPI backend: {e}")
                st.stop()
                
        # Handle the responses outside the spinner so it doesn't freeze the UI
        if upload_res.status_code == 409:
            st.warning(upload_data.get("detail", "Document already exists or is processing."))
            st.stop()
            
        if upload_data.get("status") == "COMPLETED":
            st.success(upload_data.get("message"))
            st.stop()
            
        job_id = upload_data.get("job_id")
        doc_id = upload_data.get("doc_id")
            
        st.info(f"File uploaded (Job ID: `{job_id}`). Starting background processing...")
        
        # Trigger /api/process
        try:
            process_res = requests.post(f"{API_BASE_URL}/process", json={"job_id": job_id})
            if process_res.status_code not in [200, 409]:
                st.error(f"Failed to start processing: {process_res.text}")
                st.stop()
        except Exception as e:
            st.error(f"Failed to start processing: {e}")
            st.stop()
            
        # Poll /api/status/{job_id}
        status_placeholder = st.empty()
        
        while True:
            try:
                status_res = requests.get(f"{API_BASE_URL}/status/{job_id}")
                status_data = status_res.json()
                current_status = status_data.get("status")
                
                if current_status == "COMPLETED":
                    status_placeholder.success(f"Processing Complete for doc `{doc_id}`! The document is now active in the knowledge base.")
                    break
                elif current_status == "INCOMPLETE":
                    error_msg = status_data.get("error_message", "Unknown error")
                    status_placeholder.error(f"Processing Failed (INCOMPLETE). Error: {error_msg}")
                    break
                else:
                    status_placeholder.warning(f"Processing... (Status: {current_status}) - Please wait, this may take several minutes for large PDFs.")
                    
            except Exception as e:
                status_placeholder.error(f"Lost connection to backend while polling: {e}")
                break
                
            time.sleep(3)
