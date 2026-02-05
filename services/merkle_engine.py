from eth_utils import keccak, to_bytes
from eth_abi import encode

class MerkleEngine:
    def __init__(self, raw_hashes: list):
        self.leafs = self._prepare_leafs(raw_hashes)
        
        self.layers = [self.leafs]
        self._build_tree()

    def _prepare_leafs(self, raw_hashes: list):
        processed_leafs = []
        for h in raw_hashes:
            data_as_bytes = to_bytes(hexstr=h)
            encoded_data = encode(['bytes32'], [data_as_bytes])
            
            trimmed = encoded_data[-64:] if len(encoded_data) > 64 else encoded_data
            
            first_hash = keccak(trimmed)
            leaf = keccak(first_hash)
            processed_leafs.append(leaf)
        
        while len(processed_leafs) < 4:
            processed_leafs.append(to_bytes(hexstr="0x" + "0" * 64))
            
        return processed_leafs

    def _hash_pair(self, a, b):
        """Standard sorted pair hashing used by OpenZeppelin."""
        return keccak(a + b) if a < b else keccak(b + a)

    def _build_tree(self):
        current_layer = self.leafs
        while len(current_layer) > 1:
            next_layer = []
            for i in range(0, len(current_layer), 2):
                combined = self._hash_pair(current_layer[i], current_layer[i+1])
                next_layer.append(combined)
            self.layers.append(next_layer)
            current_layer = next_layer

    def get_root(self) -> str:
        """Returns the Merkle Root as a hex string."""
        root_bytes = self.layers[-1][0]
        return "0x" + root_bytes.hex()

    def get_proof(self, index: int) -> list:
        """Returns the sibling hashes for the leaf at 'index'."""
        proof = []
        for layer in self.layers[:-1]:
            sibling_index = index ^ 1 
            if sibling_index < len(layer):
                proof.append("0x" + layer[sibling_index].hex())
            index //= 2
        return proof