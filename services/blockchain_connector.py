import json
import os
from web3 import Web3
from eth_utils import to_bytes
from eth_utils import keccak, to_bytes
from eth_abi import encode

class BlockchainConnector:
    def __init__(self):
        self.rpc_url = "http://127.0.0.1:8545"
        self.contract_address = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
        self.private_key = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80" #anvil key - 0
        
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        self.account = self.w3.eth.account.from_key(self.private_key)

        self.abi = self._load_abi()
        self.contract = self.w3.eth.contract(address=self.contract_address, abi=self.abi)

    def _load_abi(self):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        abi_path = os.path.join(current_dir, "abi.json")
        
        if not os.path.exists(abi_path):
            raise FileNotFoundError(f"Critical Error: abi.json not found at {abi_path}. "
                                    "Did you forget to copy it from your Foundry out/ folder?")
        
        with open(abi_path, "r") as f:
            return json.load(f)

    def anchor_batch(self, batch_id_str: str, merkle_root_hex: str):
        clean_uuid = batch_id_str.replace("-", "")
        batch_id_bytes32 = to_bytes(hexstr=clean_uuid).ljust(32, b'\x00')
        
        root_bytes = to_bytes(hexstr=merkle_root_hex)
        print(f"DEBUG: Anchoring ID {batch_id_str} as Bytes32: {batch_id_bytes32.hex()}")
        
        nonce = self.w3.eth.get_transaction_count(self.account.address)
        
        
        txn = self.contract.functions.anchorBatch(
            batch_id_bytes32, 
            root_bytes
        ).build_transaction({
            'from': self.account.address,
            'nonce': nonce,
            'gas': 200000,
            'gasPrice': self.w3.to_wei('50', 'gwei')
        })

        signed_txn = self.w3.eth.account.sign_transaction(txn, private_key=self.private_key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        return receipt.transactionHash.hex()

    def get_root_for_batch(self, batch_id_str: str) -> str:
        clean_uuid = batch_id_str.replace("-", "")
        batch_id_bytes = to_bytes(hexstr=clean_uuid)
        batch_id_bytes32 = batch_id_bytes.ljust(32, b'\x00')

        root_bytes = self.contract.functions.getRootForBatch(batch_id_bytes32).call()
        return "0x" + root_bytes.hex()

    def verify_on_chain(self, batch_id_str: str, pdf_hash_hex: str, proof_hex_list: list):
    
        clean_uuid = batch_id_str.replace("-", "")
        batch_id_bytes32 = to_bytes(hexstr=clean_uuid).ljust(32, b'\x00')
        
        pdf_hash_bytes32 = to_bytes(hexstr=pdf_hash_hex)
        proof_bytes32 = [to_bytes(hexstr=p) for p in proof_hex_list]

        nonce = self.w3.eth.get_transaction_count(self.account.address)
        txn = self.contract.functions.verifyByBatch(
            batch_id_bytes32,
            pdf_hash_bytes32,
            proof_bytes32
        ).build_transaction({
            'from': self.account.address,
            'nonce': nonce,
            'gas': 300000,
            'gasPrice': self.w3.to_wei('50', 'gwei')
        })

        signed_txn = self.w3.eth.account.sign_transaction(txn, private_key=self.private_key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        return receipt.transactionHash.hex()


    def check_verify_by_leaf(self, batch_id_str: str, pdf_hash_hex: str, proof_hex_list: list) -> bool:
        clean_uuid = batch_id_str.replace("-", "")
        batch_id_bytes32 = to_bytes(hexstr=clean_uuid).ljust(32, b'\x00')
        
        data_as_bytes = to_bytes(hexstr=pdf_hash_hex)
        encoded_data = encode(['bytes32'], [data_as_bytes])
        
        trimmed = encoded_data[-32:]
        first_hash = keccak(trimmed)
        leaf_bytes32 = keccak(first_hash)

        proof_bytes32_list = [to_bytes(hexstr=p if p.startswith("0x") else "0x" + p) for p in proof_hex_list]

        try:
            is_valid = self.contract.functions.checkVerifyByLeaf(
                batch_id_bytes32,
                leaf_bytes32,
                proof_bytes32_list
            ).call({'from': self.account.address})
            
            return is_valid
        except Exception as e:
            print(f"On-chain verification check failed or reverted: {e}")
            return False