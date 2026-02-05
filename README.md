# Maritime eBDN Integrity Portal

A cryptographic verification system for Bunker Delivery Notes (eBDN) using Merkle Trees and Blockchain anchoring. This system ensures document integrity and provides a transparent audit trail for maritime logistics.

## Core Features

* **Cryptographic Hashing**: Every PDF is indexed using Keccak-256 fingerprints.
* **Batching Engine**: Efficient Merkle Tree construction to aggregate multiple documents into a single blockchain anchor.
* **On-Chain Verification**: Independent verification of document authenticity via Smart Contracts.
* **RESTful API**: Built with FastAPI for high-performance integration.

## Smart Contract Source
The Solidity source code and Foundry environment for the registry can be found at:
[zero-north-ebdn-anchor](https://github.com/bala-Blockchian/zero-north-ebdn-anchor)

## Smart Contract Deployment

This project uses Foundry for smart contract development and deployment.

### 1. Local Node Setup
Start a local Ethereum node and dump the state for persistence:
```bash
anvil --dump-state state.json

```

### 2. Deploy Contract

Execute the deployment script to the local RPC:

```bash
forge script script/DeployEBDN.s.sol --rpc-url [http://127.0.0.1:8545](http://127.0.0.1:8545) --broadcast

```

**Expected Output:**

```text
== Logs ==
EBDNAnchorRegistry deployed at: 0x5FbDB2315678afecb367f032d93F642f64180aa3

```

### 3. Verify Deployment

Load the state and verify the contract owner via `cast`:

```bash
anvil --load-state state.json
cast call 0x5FbDB2315678afecb367f032d93F642f64180aa3 "owner()" --rpc-url [http://127.0.0.1:8545](http://127.0.0.1:8545)

```

## Quick Start

### 1. Environment Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

```

### 2. Configuration

Ensure the deployed contract address (`0x5FbDB2315678afecb367f032d93F642f64180aa3`) is updated in `services/blockchain_connector.py`.

### 3. Start Services

Run the API server:

```bash
uvicorn app.main:app --reload

```

Run the Interactive Portal:

```bash
streamlit run app/frontend.py

```

## API Documentation

Access the interactive documentation at `http://127.0.0.1:8000/docs`.

## Verification Logic

The system generates a Merkle Proof for each document. Verification is successful only if:

1. The document hash exists within a registered batch.
2. The Merkle Proof mathematically resolves to the root stored on the blockchain.
