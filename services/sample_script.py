from eth_utils import keccak, to_bytes
from eth_abi import encode

def ltrim64(data_bytes):
    return data_bytes[-64:] if len(data_bytes) > 64 else data_bytes

def get_keccak(data):
    return keccak(data)

raw_hashes = [
    "0x7e656e210b93f28e7663dc29ecdbcb2bbab4f08782c9df6bf6dfab04ba59d15e",
    "0xe8c2b898ed24f3cc5fa571a80c2daea934b03d0d8bf7ae15da76f1d20d915fc9",
    "0x9c02fc53c8d235041beb0a9b27325e2e1bbcb0c1f17fc9e1538b2e54083c799d",
    "0x3411b597fedbf51facdb4810f34f9c13cfc55e0b9f8e670217193cf34a6c60dc"
]

leafs = []
for h in raw_hashes:
    data_as_bytes = to_bytes(hexstr=h)
    encoded_data = encode(['bytes32'], [data_as_bytes])
    first_hash = get_keccak(ltrim64(encoded_data))
    
    leaf = get_keccak(first_hash)
    leafs.append(leaf)

def hash_pair(a, b):
    return get_keccak(a + b) if a < b else get_keccak(b + a)

node_0_1 = hash_pair(leafs[0], leafs[1])
node_2_3 = hash_pair(leafs[2], leafs[3])

root = hash_pair(node_0_1, node_2_3)

proof_0 = [leafs[1].hex(), node_2_3.hex()]

print("--- Merkle Details ---")
print(f"Root:  0x{root.hex()}")
print("\n--- Leafs ---")
for i, l in enumerate(leafs):
    print(f"Leaf {i}: 0x{l.hex()}")

print("\n--- Proof for Leaf 0 ---")
print(proof_0)