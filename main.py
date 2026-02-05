import os
import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from sqlalchemy import true
from sqlalchemy.orm import Session
from eth_hash.auto import keccak
from core.schemas import EBDNStatusResponse, EBDNUploadResponse
from config import settings

from database import SessionLocal, EBDNFile, Batch, engine
from services.merkle_engine import MerkleEngine
from services.blockchain_connector import BlockchainConnector

app = FastAPI(title="ZeroNorth eBDN Engine V1")
blockchain = BlockchainConnector()

UPLOAD_DIR = "stored_ebdns"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/ebdn/status/{pdf_hash}" ,response_model=EBDNStatusResponse)
async def get_ebdn_status(pdf_hash: str, db: Session = Depends(get_db)):
    file_record = db.query(EBDNFile).filter(EBDNFile.pdf_hash == pdf_hash).first()

    if not file_record:
        raise HTTPException(status_code=404, detail="Document not found")

    batch = db.query(Batch).filter(Batch.id == file_record.batch_id).first()
    current_count = db.query(EBDNFile).filter(EBDNFile.batch_id == batch.id).count()

    return {
        "pdf_hash": pdf_hash,
        "filename": file_record.filename,
        "batch_id": batch.id,
        "leaf_index": file_record.leaf_index,
        "batch_status": batch.status,
        "occupancy": f"{current_count}/4",
        "merkle_root": batch.merkle_root if batch.merkle_root else "Pending calculation..."
    }

@app.post("/ebdn/upload", response_model=EBDNUploadResponse)
async def upload_ebdn(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Invalid file type. Only PDFs allowed.")

    content = await file.read()
    pdf_hash = "0x" + keccak(content).hex()

    existing_file = db.query(EBDNFile).filter(EBDNFile.pdf_hash == pdf_hash).first()
    if existing_file:
        return {
            "status": "already_exists",
            "filename": existing_file.filename,
            "pdf_hash": pdf_hash,
            "batch_id": existing_file.batch_id,
            "leaf_index": existing_file.leaf_index,
            "storage_path": os.path.join(UPLOAD_DIR, f"{pdf_hash}.pdf")
        }
    active_batch = db.query(Batch).filter(Batch.status == "pending").first()
    if not active_batch:
        active_batch = Batch(id=str(uuid.uuid4()), status="pending")
        db.add(active_batch)
        db.commit()
        db.refresh(active_batch)

    current_count = db.query(EBDNFile).filter(EBDNFile.batch_id == active_batch.id).count()
    
    file_path = os.path.join(UPLOAD_DIR, f"{pdf_hash}.pdf")
    with open(file_path, "wb") as f:
        f.write(content)

    new_ebdn = EBDNFile(
        filename=file.filename,
        pdf_hash=pdf_hash,
        leaf_index=current_count,
        batch_id=active_batch.id
    )
    db.add(new_ebdn)
    db.commit()
    db.refresh(new_ebdn)

    final_count = db.query(EBDNFile).filter(EBDNFile.batch_id == active_batch.id).count()
    
    if final_count == settings.BATCH_SIZE:
        all_files = db.query(EBDNFile).filter(
            EBDNFile.batch_id == active_batch.id
        ).order_by(EBDNFile.leaf_index).all()
        
        leaf_hashes = [f.pdf_hash for f in all_files]

        m_engine = MerkleEngine(leaf_hashes)
        merkle_root = m_engine.get_root()
        
        try:
            print(f"Anchoring Batch {active_batch.id} to Blockchain...")
            tx_hash = blockchain.anchor_batch(active_batch.id, merkle_root)
            print(f"Successfully anchored! TX: {tx_hash}")
        except Exception as e:
            print(f"Blockchain anchoring failed: {e}")

        active_batch.merkle_root = merkle_root
        active_batch.status = "anchored"
        db.commit()
        db.refresh(active_batch)

    return {
        "status": "success",
        "filename": new_ebdn.filename,
        "pdf_hash": pdf_hash,
        "batch_id": active_batch.id,
        "leaf_index": new_ebdn.leaf_index,
        "storage_path": file_path
    }
    
    
@app.post("/ebdn/verify")
async def verify_ebdn(file: UploadFile = File(...), db: Session = Depends(get_db)):
    
    content = await file.read()
    pdf_hash = "0x" + keccak(content).hex()
    #todo : create the leaf hash for the pdf hash 
    print(f"Verifying PDF with hash: {pdf_hash}")

    file_record = db.query(EBDNFile).filter(EBDNFile.pdf_hash == pdf_hash).first() 
    if not file_record:
        raise HTTPException(status_code=404, detail="PDF hash not found in registry") 

    batch = db.query(Batch).filter(Batch.id == file_record.batch_id).first() 
    if batch.status != "anchored": 
        return {
            "verified": False,
            "reason": "Batch exists but has not been anchored to blockchain yet",
            "pdf_hash": pdf_hash
        }

    all_files = db.query(EBDNFile).filter(
        EBDNFile.batch_id == batch.id
    ).order_by(EBDNFile.leaf_index).all()
    
    all_hashes = [f.pdf_hash for f in all_files]
    print(f"Batch {batch.id} has hashes: {all_hashes}")

    m_engine = MerkleEngine(all_hashes)
    proof = m_engine.get_proof(file_record.leaf_index)
    
    try:
        verification_tx = blockchain.verify_on_chain(
            batch.id, 
            pdf_hash, 
            proof
        )
        print(f"On-chain verification successful. TX: {verification_tx}")
    except Exception as e:
        print(f"On-chain verification failed: {str(e)}")
        verification_tx = f"Error: {str(e)}"

    return {
        "pdf_hash": pdf_hash,
        "batch_id": batch.id,
        "leaf_index": file_record.leaf_index,
        "merkle_root": batch.merkle_root,
        "proof": proof,
        "verification_tx": verification_tx,
        "status": "Verified on-chain" if not verification_tx.startswith("Error") else "Failed"
    }
    

@app.post("/ebdn/validate")
async def validate_document_integrity(
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    content = await file.read()
    pdf_hash = "0x" + keccak(content).hex()

    file_record = db.query(EBDNFile).filter(EBDNFile.pdf_hash == pdf_hash).first()
    if not file_record:
        raise HTTPException(
            status_code=404, 
            detail="Document hash not found. This file has not been registered."
        )

    batch = db.query(Batch).filter(Batch.id == file_record.batch_id).first()
    if batch.status != "anchored":
        return {
            "verified": False,
            "status": "pending",
            "message": "Document is registered but not yet anchored to the blockchain."
        }

    all_files = db.query(EBDNFile).filter(
        EBDNFile.batch_id == batch.id
    ).order_by(EBDNFile.leaf_index).all()
    
    leaf_hashes = [f.pdf_hash for f in all_files]
    m_engine = MerkleEngine(leaf_hashes)
    proof = m_engine.get_proof(file_record.leaf_index)
    is_valid_on_chain = blockchain.check_verify_by_leaf(
        batch.id, 
        pdf_hash, 
        proof
    )

    return {
        "verified": true,
        "details": {
            "filename": file_record.filename,
            "batch_id": batch.id,
            "merkle_root": batch.merkle_root,
            "pdf_hash": pdf_hash
        },
        "blockchain_evidence": {
            "proof_path": proof,
            "contract_address": blockchain.contract_address
        }
    }
    