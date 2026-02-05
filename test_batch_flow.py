import requests
import os
import time
from services.blockchain_connector import BlockchainConnector

API_URL = "http://127.0.0.1:8000"

blockchain = BlockchainConnector()

def create_mock_pdf(name, content):
    file_path = f"{name}.pdf"
    with open(file_path, "wb") as f:
        f.write(b"%PDF-1.1\n")
        f.write(content.encode())
    return file_path

def run_test():
    pdf_files = []
    pdf_hashes = []
    
    for i in range(1, 5):
        path = create_mock_pdf(f"ebdn_vessel_{i+ 1}", f"Data for bunker delivery {i + 1}")
        pdf_files.append(path)

    try:
        for i, file_path in enumerate(pdf_files):
            with open(file_path, "rb") as f:
                response = requests.post(f"{API_URL}/ebdn/upload", files={"file": f})
                data = response.json()
                
                p_hash = data["pdf_hash"]
                pdf_hashes.append(p_hash)
                
                print(f"File: {file_path}")
                print(f"  Hash:  {p_hash}")
                print(f"Uploaded {file_path} | Index: {data['leaf_index']}")
                
        print("\n--- STEP 3: Verifying Final Batch Status ---")
        test_hash = pdf_hashes[0]
        status_response = requests.get(f"{API_URL}/ebdn/status/{test_hash}")
        status_data = status_response.json()

        batch_id = status_data['batch_id']
        db_root = status_data['merkle_root']

        print(f"File Hash: {status_data['pdf_hash']}")
        print(f"Batch ID:  {batch_id}")
        print(f"Occupancy: {status_data['occupancy']}")
        print(f"Status:    {status_data['batch_status']}")
        print(f"DB Root:   {db_root}")
        
        if status_data['batch_status'] == "anchored":
            print("\n--- STEP 4: Blockchain Cross-Verification ---")
            
            try:
                print("Waiting for blockchain state to settle...")
                time.sleep(2)
                on_chain_root = blockchain.get_root_for_batch(batch_id)
                print(f"On-Chain Root: {on_chain_root}")

                if on_chain_root.lower() == db_root.lower():
                    print(" VERIFICATION SUCCESS: DB Root matches Blockchain Root!")
                else:
                    print(" VERIFICATION FAILED: Mismatch between DB and Blockchain.")
            except Exception as e:
                print(f" Blockchain Error: {str(e)}")
                
            print("\n--- STEP 5: Cryptographic Integrity Validation ---")
            with open(pdf_files[0], "rb") as f:
                verify_response = requests.post(f"{API_URL}/ebdn/validate", files={"file": f})
                v_data = verify_response.json()
                
                if verify_response.status_code != 200:
                    print(f"Error calling API: {v_data.get('detail', 'Unknown error')}")
                else:
                    print("Validation Response from API:")
                    print(f"  Verified Status:   {v_data['verified']}")
                    print(f"  Merkle Root:       {v_data['details']['merkle_root']}")
                    print(f"  Proof Path:        {v_data['blockchain_evidence']['proof_path']}")
                    print(f"  Contract Addr:     {v_data['blockchain_evidence']['contract_address']}")
                    
                    print("-" * 30)
                    if v_data['verified']:
                        print(" FINAL SUCCESS: The document is cryptographically verified on-chain.")
                    else:
                        print(" FINAL FAILURE: The Merkle proof did not match the on-chain root.")
                    print("-" * 30)
                
            print("\n--- STEP 5: Calling Verify API ---")
            with open(pdf_files[0], "rb") as f:
                verify_response = requests.post(f"{API_URL}/ebdn/verify", files={"file": f})
                v_data = verify_response.json()
                
                print("Verification Response from API:")
                print(f"  Target PDF Hash:   {v_data['pdf_hash']}")
                print(f"  Assigned Batch:    {v_data['batch_id']}")
                print(f"  Leaf Position:     {v_data['leaf_index']}")
                print(f"  Expected Root:     {v_data['merkle_root']}")
                print(f"  Merkle Proof:      {v_data['proof']}")
                
                print("-" * 20)
                print(f"  On-Chain Status:   {v_data['status']}")
                print(f"  Transaction Hash:  {v_data['verification_tx']}")
                print("-" * 20)

                if v_data['status'] == "Verified on-chain":
                    print("\n FINAL SUCCESS: The document is cryptographically secured on the blockchain.")
                else:
                    print("\n FINAL FAILURE: On-chain verification failed.")
            
        else:
            print("FAILURE: Batch status is still pending.")
            
    

    finally:
        for f in pdf_files:
            if os.path.exists(f):
                os.remove(f)

if __name__ == "__main__":
    run_test()