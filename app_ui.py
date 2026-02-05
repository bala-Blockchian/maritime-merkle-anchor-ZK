import streamlit as st
import requests
import json

# streamlit run app_ui.py
API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="ZeroNorth eBDN Registry", layout="centered")

st.title("⚓ ZeroNorth eBDN Engine")
st.write("Secure bunker delivery notes using Merkle Trees and Blockchain.")

tab1, tab2, tab3 = st.tabs([" Upload eBDN", " Check Status", " Verify Authenticity"])

with tab1:
    st.header("Upload New Document")
    uploaded_file = st.file_uploader("Choose an eBDN PDF", type="pdf")
    
    if st.button("Submit to Registry"):
        if uploaded_file:
            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
            response = requests.post(f"{API_URL}/ebdn/upload", files=files)
            
            if response.status_code == 200:
                data = response.json()
                st.success(f"File Processed! Status: {data['status']}")
                st.json(data)
            else:
                st.error("Upload failed.")

with tab2:
    st.header("Document Status Lookup")
    pdf_hash_input = st.text_input("Enter PDF Hash (0x...)")
    
    if st.button("Fetch Status"):
        if pdf_hash_input:
            response = requests.get(f"{API_URL}/ebdn/status/{pdf_hash_input}")
            if response.status_code == 200:
                st.write("### Batch Information")
                st.table([response.json()])
            else:
                st.error("Hash not found in database.")

with tab3:
    st.header("On-Chain Verification")
    st.write("Upload a file to prove it belongs to an anchored batch.")
    verify_file = st.file_uploader("Upload PDF to Verify", type="pdf", key="verify")
    
    if st.button("Verify On-Chain"):
        if verify_file:
            files = {"file": (verify_file.name, verify_file.getvalue(), "application/pdf")}
            with st.spinner("Reconstructing Merkle Proof and checking Ledger..."):
                response = requests.post(f"{API_URL}/ebdn/validate", files=files)
            
            if response.status_code == 200:
                res = response.json()
                if res.get("status") == "Verified on-chain":
                    st.balloons()
                    st.success("✅ Document Verified on Blockchain!")
                else:
                    st.warning(f"Verification issue: {res.get('reason', 'Unknown')}")
                
                st.write("#### Technical Audit Trail")
                st.code(f"Transaction Hash: {res.get('verification_tx')}")
                st.json(res)
            else:
                st.error("Verification failed. Is the file registered?")