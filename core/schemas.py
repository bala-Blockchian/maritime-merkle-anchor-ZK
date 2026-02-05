from pydantic import BaseModel
from typing import Dict, Optional

class EBDNStatusResponse(BaseModel):
    pdf_hash: str
    filename: str
    batch_id: str
    leaf_index: int
    batch_status: str
    occupancy: str
    merkle_root: Optional[str] = None

    class Config:
        from_attributes = True
        

class EBDNUploadResponse(BaseModel):
    status: str
    filename: str
    pdf_hash: str
    batch_id: str
    leaf_index: int
    storage_path: str
    tx_hash: Optional[str] = None

    class Config:
        from_attributes = True 

class EBDNValidateResponse(BaseModel):
    verified: bool
    details: Dict[str, str]
    blockchain_evidence: Dict[str, object]

    class Config:
        from_attributes = True