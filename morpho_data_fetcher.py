"""
Morpho Data Fetcher - Multicall Optimized Version
Uses Multicall3 for batched on-chain calls
Single RPC endpoint to avoid rate limiting complexity
"""

import json
import requests
import time
from web3 import Web3
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict

# ============================================================================
# CONFIGURATION
# ============================================================================

# Single RPC endpoint
RPC_URL = "https://lb.drpc.org/ogrpc?network=ethereum&dkey=AtiZvaKOcUmKq-AbTta3bRZYYOcQGAwR8J6pThukG97E"

MORPHO_ADDRESS = "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb"
MULTICALL3_ADDRESS = "0xcA11bde05977b3631167028862bE2a173976CA11"  # Same on all chains
GRAPHQL_ENDPOINT = "https://api.morpho.org/graphql"

# Multicall batch sizes - optimized for speed while respecting rate limits
# Multicall3 can typically handle 1000+ calls, pushing limits for max speed
MARKET_BATCH_SIZE = 891  # Fetch ALL markets in 1 batch!
VAULT_BATCH_SIZE = 343  # Fetch ALL vaults in 1 batch!
POSITION_BATCH_SIZE = 800
VAULT_QUEUE_BATCH_SIZE = 1500  # Max calls per batch for vault queues

# ============================================================================
# WEB3 SETUP
# ============================================================================

w3 = Web3(Web3.HTTPProvider(RPC_URL))
print(f"Web3 Connected: {w3.is_connected()}")
if w3.is_connected():
    print(f"Chain ID: {w3.eth.chain_id}")
    print(f"Latest Block: {w3.eth.block_number}")
print()

# ============================================================================
# CONTRACT ABIs
# ============================================================================

# Minimal Morpho ABI for the functions we need
MORPHO_ABI = [
    {
        "inputs": [{"internalType": "bytes32", "name": "", "type": "bytes32"}],
        "name": "market",
        "outputs": [
            {"internalType": "uint128", "name": "totalSupplyAssets", "type": "uint128"},
            {"internalType": "uint128", "name": "totalSupplyShares", "type": "uint128"},
            {"internalType": "uint128", "name": "totalBorrowAssets", "type": "uint128"},
            {"internalType": "uint128", "name": "totalBorrowShares", "type": "uint128"},
            {"internalType": "uint128", "name": "lastUpdate", "type": "uint128"},
            {"internalType": "uint128", "name": "fee", "type": "uint128"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "bytes32", "name": "", "type": "bytes32"},
            {"internalType": "address", "name": "", "type": "address"}
        ],
        "name": "position",
        "outputs": [
            {"internalType": "uint256", "name": "supplyShares", "type": "uint256"},
            {"internalType": "uint128", "name": "borrowShares", "type": "uint128"},
            {"internalType": "uint128", "name": "collateral", "type": "uint128"}
        ],
        "stateMutability": "view",
        "type": "function"
    }
]

# Minimal Vault ABI
VAULT_ABI = [
    {
        "inputs": [],
        "name": "supplyQueueLength",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "name": "supplyQueue",
        "outputs": [{"internalType": "bytes32", "name": "", "type": "bytes32"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "withdrawQueueLength",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "name": "withdrawQueue",
        "outputs": [{"internalType": "bytes32", "name": "", "type": "bytes32"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"internalType": "bytes32", "name": "", "type": "bytes32"}],
        "name": "pendingCap",
        "outputs": [
            {"internalType": "uint192", "name": "value", "type": "uint192"},
            {"internalType": "uint64", "name": "validAt", "type": "uint64"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"internalType": "uint256", "name": "shares", "type": "uint256"}],
        "name": "convertToAssets",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    }
]

# Multicall3 ABI
MULTICALL3_ABI = [
    {
        "inputs": [
            {
                "components": [
                    {"internalType": "address", "name": "target", "type": "address"},
                    {"internalType": "bytes", "name": "callData", "type": "bytes"}
                ],
                "internalType": "struct Multicall3.Call[]",
                "name": "calls",
                "type": "tuple[]"
            }
        ],
        "name": "aggregate",
        "outputs": [
            {"internalType": "uint256", "name": "blockNumber", "type": "uint256"},
            {"internalType": "bytes[]", "name": "returnData", "type": "bytes[]"}
        ],
        "stateMutability": "payable",
        "type": "function"
    }
]

# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class MarketMetadata:
    unique_key: str
    loan_token_address: str
    loan_token_symbol: str
    loan_token_decimals: int
    collateral_token_address: str
    collateral_token_symbol: str
    collateral_token_decimals: int
    oracle_address: str
    irm_address: str
    lltv: str

@dataclass
class MarketData:
    market_id: str
    market_name: str
    total_supply_assets: float
    total_supply_assets_raw: int
    total_supply_shares: int
    total_borrow_assets: float
    total_borrow_assets_raw: int
    total_borrow_shares: int
    last_update: int
    fee: int
    loan_token_symbol: str
    collateral_token_symbol: str
    loan_token_decimals: int

@dataclass
class PositionData:
    market_id: str
    market_name: str
    vault_address: str
    vault_name: str
    supply_shares: int
    supply_assets: float
    supply_assets_raw: int
    borrow_shares: int
    borrow_assets: float
    borrow_assets_raw: int
    collateral: int
    collateral_normalized: float
    loan_token_symbol: str
    collateral_token_symbol: str

@dataclass
class VaultData:
    address: str
    name: str
    symbol: str
    supply_queue: List[str]
    supply_queue_length: int
    withdraw_queue: List[str]
    withdraw_queue_length: int
    pending_caps: List[Dict[str, Any]]
    convert_to_assets_sample: int

@dataclass
class PublicAllocatorConfig:
    vault_address: str
    fee: int
    flow_caps: List[Dict[str, Any]]  # List of {market_id, maxIn, maxOut}

@dataclass
class VaultAllocation:
    vault_address: str
    vault_name: str
    market_id: str
    market_name: str
    allocation_assets: float
    allocation_assets_raw: int
    supply_shares: int
    loan_token_symbol: str

@dataclass
class ConcentrationAnalysis:
    vault_address: str
    vault_name: str
    num_markets: int
    hhi: float
    effective_num_positions: float
    allocations: List[VaultAllocation]

@dataclass
class LiquidityAnalysis:
    vault_address: str
    vault_name: str
    market_id: str
    market_name: str
    vault_allocation: float
    available_liquidity: float
    utilization_ratio: float  # vault_allocation / available_liquidity
    loan_token_symbol: str

# ============================================================================
# MAIN FETCHER CLASS
# ============================================================================

class MorphoDataFetcher:
    def __init__(self):
        self.morpho_contract = w3.eth.contract(
            address=Web3.to_checksum_address(MORPHO_ADDRESS),
            abi=MORPHO_ABI
        )
        self.multicall_contract = w3.eth.contract(
            address=Web3.to_checksum_address(MULTICALL3_ADDRESS),
            abi=MULTICALL3_ABI
        )
        
    def fetch_markets_metadata_from_api(self) -> Dict[str, MarketMetadata]:
        """Fetch all markets with metadata from Morpho GraphQL API"""
        
        all_markets = []
        has_more = True
        skip = 0
        batch_size = 1000
        
        print("Fetching markets from API...")
        
        while has_more:
            query = f"""
            query {{
                markets(first: {batch_size}, skip: {skip}, where: {{ chainId_in: [1] }}) {{
                    items {{
                        uniqueKey
                        loanAsset {{
                            address
                            symbol
                            decimals
                        }}
                        collateralAsset {{
                            address
                            symbol
                            decimals
                        }}
                        oracleAddress
                        irmAddress
                        lltv
                    }}
                }}
            }}
            """
            
            try:
                response = requests.post(
                    GRAPHQL_ENDPOINT,
                    json={"query": query},
                    headers={"Content-Type": "application/json"},
                    timeout=30
                )
                response.raise_for_status()
                data = response.json()
                
                if "errors" in data:
                    print(f"✗ GraphQL errors: {data['errors']}")
                    break
                
                markets_data = data.get("data")
                if not markets_data:
                    break
                    
                markets_obj = markets_data.get("markets")
                if not markets_obj:
                    break
                
                items = markets_obj.get("items", [])
                
                if not items:
                    has_more = False
                    break
                
                all_markets.extend(items)
                skip += batch_size
                
                if len(items) < batch_size:
                    has_more = False
                    
            except Exception as e:
                print(f"✗ Error: {e}")
                break
        
        # Process markets into metadata
        metadata_dict = {}
        for market in all_markets:
            try:
                loan_asset = market.get("loanAsset", {})
                collateral_asset = market.get("collateralAsset", {})
                
                if not loan_asset or not collateral_asset:
                    continue
                
                metadata = MarketMetadata(
                    unique_key=market.get("uniqueKey", ""),
                    loan_token_address=loan_asset.get("address", ""),
                    loan_token_symbol=loan_asset.get("symbol", "UNKNOWN"),
                    loan_token_decimals=loan_asset.get("decimals", 18),
                    collateral_token_address=collateral_asset.get("address", ""),
                    collateral_token_symbol=collateral_asset.get("symbol", "UNKNOWN"),
                    collateral_token_decimals=collateral_asset.get("decimals", 18),
                    oracle_address=market.get("oracleAddress", ""),
                    irm_address=market.get("irmAddress", ""),
                    lltv=market.get("lltv", "0")
                )
                
                if metadata.unique_key:
                    metadata_dict[metadata.unique_key] = metadata
                    
            except Exception as e:
                continue
        
        print(f"✓ Fetched {len(metadata_dict)} markets from API\n")
        return metadata_dict
    
    def fetch_vaults_metadata_from_api(self) -> Dict[str, Dict[str, str]]:
        """Fetch all vaults with metadata from Morpho GraphQL API"""
        
        all_vaults = []
        has_more = True
        skip = 0
        batch_size = 1000
        
        print("Fetching vaults from API...")
        
        while has_more:
            query = f"""
            query {{
                vaults(first: {batch_size}, skip: {skip}, where: {{ chainId_in: [1] }}) {{
                    items {{
                        address
                        name
                        symbol
                    }}
                }}
            }}
            """
            
            try:
                response = requests.post(
                    GRAPHQL_ENDPOINT,
                    json={"query": query},
                    headers={"Content-Type": "application/json"},
                    timeout=30
                )
                response.raise_for_status()
                data = response.json()
                
                if "errors" in data:
                    print(f"✗ GraphQL errors: {data['errors']}")
                    break
                
                vaults_data = data.get("data")
                if not vaults_data:
                    break
                
                vaults_obj = vaults_data.get("vaults")
                if not vaults_obj:
                    break
                
                items = vaults_obj.get("items", [])
                
                if not items:
                    has_more = False
                    break
                
                all_vaults.extend(items)
                skip += batch_size
                
                if len(items) < batch_size:
                    has_more = False
                    
            except Exception as e:
                print(f"✗ Error: {e}")
                break
        
        # Process vaults into metadata
        metadata_dict = {}
        for vault in all_vaults:
            try:
                address = vault.get("address")
                if address:
                    metadata_dict[address] = {
                        "name": vault.get("name", "Unknown Vault"),
                        "symbol": vault.get("symbol", "UNKNOWN")
                    }
            except Exception as e:
                continue
        
        print(f"✓ Fetched {len(metadata_dict)} vaults from API\n")
        return metadata_dict

    def fetch_public_allocators(self, vault_addresses: List[str]) -> Dict[str, PublicAllocatorConfig]:
        """Fetch public allocator config for vaults from Morpho GraphQL API using batched queries"""

        print(f"Fetching public allocator configs for {len(vault_addresses)} vaults...")

        allocator_configs = {}
        batch_size = 50  # Fetch 50 vaults per API call

        # Process in batches
        for batch_start in range(0, len(vault_addresses), batch_size):
            batch_end = min(batch_start + batch_size, len(vault_addresses))
            batch = vault_addresses[batch_start:batch_end]

            # Build batched query using aliases
            query_parts = []
            for idx, vault_addr in enumerate(batch):
                alias = f"vault{idx}"
                query_parts.append(f"""
                {alias}: vaultByAddress(
                    address: "{vault_addr}"
                    chainId: 1
                ) {{
                    address
                    publicAllocatorConfig {{
                        fee
                        flowCaps {{
                            market {{
                                uniqueKey
                            }}
                            maxIn
                            maxOut
                        }}
                    }}
                }}
                """)

            # Combine into single query
            batched_query = "query {" + "\n".join(query_parts) + "}"

            try:
                response = requests.post(
                    GRAPHQL_ENDPOINT,
                    json={"query": batched_query},
                    headers={"Content-Type": "application/json"},
                    timeout=60  # Longer timeout for batched query
                )
                response.raise_for_status()
                data = response.json()

                if "errors" in data:
                    print(f"  ⚠️  GraphQL errors in batch {batch_start}-{batch_end}")
                    continue

                query_data = data.get("data", {})
                if not query_data:
                    continue

                # Parse results for each vault in batch
                for idx, vault_addr in enumerate(batch):
                    alias = f"vault{idx}"
                    vault_data = query_data.get(alias)

                    if not vault_data:
                        continue

                    public_allocator = vault_data.get("publicAllocatorConfig")
                    if not public_allocator:
                        continue

                    # Parse flow caps
                    flow_caps = []
                    for cap in public_allocator.get("flowCaps", []):
                        market = cap.get("market", {})
                        market_id = market.get("uniqueKey")
                        if market_id:
                            flow_caps.append({
                                "market_id": market_id,
                                "maxIn": int(cap.get("maxIn", 0)),
                                "maxOut": int(cap.get("maxOut", 0))
                            })

                    config = PublicAllocatorConfig(
                        vault_address=vault_addr,
                        fee=int(public_allocator.get("fee", 0)),
                        flow_caps=flow_caps
                    )

                    allocator_configs[vault_addr] = config

                print(f"  Processed {batch_end}/{len(vault_addresses)} vaults...")

            except Exception as e:
                print(f"  ✗ Batch {batch_start}-{batch_end} failed: {e}")
                continue

        print(f"✓ Fetched {len(allocator_configs)} public allocator configs\n")
        return allocator_configs

    def fetch_markets_multicall(self, market_ids: List[str], 
                                market_metadata: Dict[str, MarketMetadata]) -> List[MarketData]:
        """Fetch all market data using multicall"""
        
        print(f"Fetching {len(market_ids)} markets using multicall...")
        
        all_markets_data = []
        
        # Process in batches
        for i in range(0, len(market_ids), MARKET_BATCH_SIZE):
            batch = market_ids[i:i + MARKET_BATCH_SIZE]
            
            # Prepare multicall
            calls = []
            for market_id in batch:
                if market_id.startswith('0x'):
                    market_id_bytes = bytes.fromhex(market_id[2:])
                else:
                    market_id_bytes = bytes.fromhex(market_id)
                
                # Encode the function call
                encoded_fn = self.morpho_contract.functions.market(market_id_bytes)
                call_data = encoded_fn._encode_transaction_data()
                
                calls.append({
                    'target': MORPHO_ADDRESS,
                    'callData': call_data
                })
            
            # Execute multicall
            try:
                block_number, return_data = self.multicall_contract.functions.aggregate(calls).call()
                
                # Decode results
                for j, data in enumerate(return_data):
                    market_id = batch[j]
                    
                    try:
                        # Decode the return data
                        decoded = w3.codec.decode(
                            ['uint128', 'uint128', 'uint128', 'uint128', 'uint128', 'uint128'],
                            data
                        )
                        
                        metadata = market_metadata.get(market_id)
                        if not metadata:
                            continue
                        
                        # Normalize with decimals
                        decimals = metadata.loan_token_decimals
                        total_supply_normalized = decoded[0] / (10 ** decimals)
                        total_borrow_normalized = decoded[2] / (10 ** decimals)
                        
                        market_name = f"{metadata.collateral_token_symbol}/{metadata.loan_token_symbol}"
                        
                        market_data = MarketData(
                            market_id=market_id,
                            market_name=market_name,
                            total_supply_assets=total_supply_normalized,
                            total_supply_assets_raw=decoded[0],
                            total_supply_shares=decoded[1],
                            total_borrow_assets=total_borrow_normalized,
                            total_borrow_assets_raw=decoded[2],
                            total_borrow_shares=decoded[3],
                            last_update=decoded[4],
                            fee=decoded[5],
                            loan_token_symbol=metadata.loan_token_symbol,
                            collateral_token_symbol=metadata.collateral_token_symbol,
                            loan_token_decimals=decimals
                        )
                        
                        all_markets_data.append(market_data)
                        
                    except Exception as e:
                        continue
                
                print(f"  Processed {min(i + MARKET_BATCH_SIZE, len(market_ids))}/{len(market_ids)} markets...")
                
            except Exception as e:
                print(f"  ✗ Batch failed: {e}")
                continue
        
        print(f"✓ Fetched {len(all_markets_data)} markets successfully\n")
        return all_markets_data
    
    def fetch_vaults_basic_info_multicall(self, vault_addresses: List[str]) -> Dict[str, Dict]:
        """Fetch basic vault info (queue lengths) using multicall"""
        
        print(f"Fetching basic info for {len(vault_addresses)} vaults using multicall...")
        
        vault_info = {}
        
        # Process in batches
        for i in range(0, len(vault_addresses), VAULT_BATCH_SIZE):
            batch = vault_addresses[i:i + VAULT_BATCH_SIZE]
            
            # Prepare multicall for queue lengths (2 calls per vault)
            calls = []
            for vault_addr in batch:
                vault_contract = w3.eth.contract(
                    address=Web3.to_checksum_address(vault_addr),
                    abi=VAULT_ABI
                )
                
                # supplyQueueLength call
                encoded_fn = vault_contract.functions.supplyQueueLength()
                calls.append({
                    'target': vault_addr,
                    'callData': encoded_fn._encode_transaction_data()
                })
                
                # withdrawQueueLength call
                encoded_fn = vault_contract.functions.withdrawQueueLength()
                calls.append({
                    'target': vault_addr,
                    'callData': encoded_fn._encode_transaction_data()
                })
            
            # Execute multicall
            try:
                block_number, return_data = self.multicall_contract.functions.aggregate(calls).call()
                
                # Decode results (2 results per vault)
                for j in range(0, len(return_data), 2):
                    vault_idx = j // 2
                    if vault_idx >= len(batch):
                        break
                    
                    vault_addr = batch[vault_idx]
                    
                    try:
                        supply_queue_length = w3.codec.decode(['uint256'], return_data[j])[0]
                        withdraw_queue_length = w3.codec.decode(['uint256'], return_data[j + 1])[0]
                        
                        vault_info[vault_addr] = {
                            'supply_queue_length': supply_queue_length,
                            'withdraw_queue_length': withdraw_queue_length
                        }
                        
                    except Exception as e:
                        continue
                
                print(f"  Processed {min(i + VAULT_BATCH_SIZE, len(vault_addresses))}/{len(vault_addresses)} vaults...")
                
            except Exception as e:
                print(f"  ✗ Batch failed: {e}")
                continue
        
        print(f"✓ Fetched basic info for {len(vault_info)} vaults\n")
        return vault_info
    
    def fetch_vault_queues_batch_multicall(self, vault_infos: List[tuple]) -> Dict[str, Dict[str, List[str]]]:
        """Fetch queues for multiple vaults in batched multicalls

        Args:
            vault_infos: List of (vault_address, supply_length, withdraw_length) tuples

        Returns:
            Dict mapping vault_address to {'supply_queue': [...], 'withdraw_queue': [...]}
        """

        all_vault_queues = {}

        # Build all calls with tracking info
        call_tracker = []  # Track which vault each call belongs to
        calls = []

        for vault_addr, supply_len, withdraw_len in vault_infos:
            vault_contract = w3.eth.contract(
                address=Web3.to_checksum_address(vault_addr),
                abi=VAULT_ABI
            )

            # Supply queue calls
            for i in range(supply_len):
                encoded_fn = vault_contract.functions.supplyQueue(i)
                calls.append({
                    'target': vault_addr,
                    'callData': encoded_fn._encode_transaction_data()
                })
                call_tracker.append((vault_addr, 'supply', i))

            # Withdraw queue calls
            for i in range(withdraw_len):
                encoded_fn = vault_contract.functions.withdrawQueue(i)
                calls.append({
                    'target': vault_addr,
                    'callData': encoded_fn._encode_transaction_data()
                })
                call_tracker.append((vault_addr, 'withdraw', i))

        # Process in batches
        total_calls = len(calls)
        for batch_start in range(0, len(calls), VAULT_QUEUE_BATCH_SIZE):
            batch_end = min(batch_start + VAULT_QUEUE_BATCH_SIZE, len(calls))
            batch_calls = calls[batch_start:batch_end]
            batch_tracker = call_tracker[batch_start:batch_end]

            try:
                block_number, return_data = self.multicall_contract.functions.aggregate(batch_calls).call()

                # Decode and organize results
                for idx, data in enumerate(return_data):
                    vault_addr, queue_type, position = batch_tracker[idx]

                    if vault_addr not in all_vault_queues:
                        all_vault_queues[vault_addr] = {
                            'supply_queue': {},
                            'withdraw_queue': {}
                        }

                    market_id = w3.codec.decode(['bytes32'], data)[0]
                    market_id_hex = '0x' + market_id.hex()

                    if queue_type == 'supply':
                        all_vault_queues[vault_addr]['supply_queue'][position] = market_id_hex
                    else:
                        all_vault_queues[vault_addr]['withdraw_queue'][position] = market_id_hex

                print(f"  Processed {min(batch_end, total_calls)}/{total_calls} queue items...")

            except Exception as e:
                print(f"  ✗ Batch {batch_start}-{batch_end} failed: {e}")
                continue

        # Convert position dicts to sorted lists
        result = {}
        for vault_addr, queues in all_vault_queues.items():
            supply_list = [queues['supply_queue'][i] for i in sorted(queues['supply_queue'].keys())]
            withdraw_list = [queues['withdraw_queue'][i] for i in sorted(queues['withdraw_queue'].keys())]
            result[vault_addr] = {
                'supply_queue': supply_list,
                'withdraw_queue': withdraw_list
            }

        return result
    
    def fetch_positions_multicall(self, vault_market_pairs: List[tuple],
                                  market_metadata: Dict[str, MarketMetadata],
                                  vault_metadata: Dict[str, Dict[str, str]]) -> List[PositionData]:
        """Fetch positions using multicall"""
        
        print(f"Fetching {len(vault_market_pairs)} positions using multicall...")
        
        all_positions = []
        
        # Process in batches
        for i in range(0, len(vault_market_pairs), POSITION_BATCH_SIZE):
            batch = vault_market_pairs[i:i + POSITION_BATCH_SIZE]
            
            # Prepare multicall
            calls = []
            for market_id, vault_addr, vault_name in batch:
                if market_id.startswith('0x'):
                    market_id_bytes = bytes.fromhex(market_id[2:])
                else:
                    market_id_bytes = bytes.fromhex(market_id)
                
                # Encode position call
                encoded_fn = self.morpho_contract.functions.position(
                    market_id_bytes, Web3.to_checksum_address(vault_addr)
                )
                call_data = encoded_fn._encode_transaction_data()
                
                calls.append({
                    'target': MORPHO_ADDRESS,
                    'callData': call_data
                })
            
            # Execute multicall
            try:
                block_number, return_data = self.multicall_contract.functions.aggregate(calls).call()
                
                # We also need market data for share conversion
                # Prepare second multicall for market data
                market_calls = []
                for market_id, _, _ in batch:
                    if market_id.startswith('0x'):
                        market_id_bytes = bytes.fromhex(market_id[2:])
                    else:
                        market_id_bytes = bytes.fromhex(market_id)
                    
                    encoded_fn = self.morpho_contract.functions.market(market_id_bytes)
                    call_data = encoded_fn._encode_transaction_data()
                    
                    market_calls.append({
                        'target': MORPHO_ADDRESS,
                        'callData': call_data
                    })
                
                _, market_return_data = self.multicall_contract.functions.aggregate(market_calls).call()
                
                # Decode and process results
                for j, (pos_data, mkt_data) in enumerate(zip(return_data, market_return_data)):
                    market_id, vault_addr, vault_name = batch[j]
                    
                    try:
                        # Decode position
                        supply_shares, borrow_shares, collateral_raw = w3.codec.decode(
                            ['uint256', 'uint128', 'uint128'],
                            pos_data
                        )
                        
                        # Skip if no position
                        if supply_shares == 0 and borrow_shares == 0 and collateral_raw == 0:
                            continue
                        
                        # Decode market data
                        market_decoded = w3.codec.decode(
                            ['uint128', 'uint128', 'uint128', 'uint128', 'uint128', 'uint128'],
                            mkt_data
                        )
                        
                        # Calculate assets from shares
                        supply_assets_raw = 0
                        if market_decoded[1] > 0:  # totalSupplyShares
                            supply_assets_raw = (supply_shares * market_decoded[0]) // market_decoded[1]
                        
                        borrow_assets_raw = 0
                        if market_decoded[3] > 0:  # totalBorrowShares
                            borrow_assets_raw = (borrow_shares * market_decoded[2]) // market_decoded[3]
                        
                        # Get metadata
                        metadata = market_metadata.get(market_id)
                        if not metadata:
                            continue
                        
                        # Normalize
                        loan_decimals = metadata.loan_token_decimals
                        collateral_decimals = metadata.collateral_token_decimals
                        
                        supply_assets_normalized = supply_assets_raw / (10 ** loan_decimals)
                        borrow_assets_normalized = borrow_assets_raw / (10 ** loan_decimals)
                        collateral_normalized = collateral_raw / (10 ** collateral_decimals)
                        
                        market_name = f"{metadata.collateral_token_symbol}/{metadata.loan_token_symbol}"
                        
                        position = PositionData(
                            market_id=market_id,
                            market_name=market_name,
                            vault_address=vault_addr,
                            vault_name=vault_name,
                            supply_shares=supply_shares,
                            supply_assets=supply_assets_normalized,
                            supply_assets_raw=supply_assets_raw,
                            borrow_shares=borrow_shares,
                            borrow_assets=borrow_assets_normalized,
                            borrow_assets_raw=borrow_assets_raw,
                            collateral=collateral_raw,
                            collateral_normalized=collateral_normalized,
                            loan_token_symbol=metadata.loan_token_symbol,
                            collateral_token_symbol=metadata.collateral_token_symbol
                        )
                        
                        all_positions.append(position)
                        
                    except Exception as e:
                        continue
                
                print(f"  Processed {min(i + POSITION_BATCH_SIZE, len(vault_market_pairs))}/{len(vault_market_pairs)} positions...")
                
            except Exception as e:
                print(f"  ✗ Batch failed: {e}")
                continue
        
        print(f"✓ Found {len(all_positions)} active positions\n")
        return all_positions

    def calculate_vault_allocations(self,
                                     positions_data: List[PositionData],
                                     market_metadata: Dict[str, MarketMetadata],
                                     vault_metadata: Dict[str, Dict[str, str]]) -> Dict[str, List[VaultAllocation]]:
        """Calculate vault allocations in $ for each market position

        Returns:
            Dict mapping vault_address to list of VaultAllocation objects
        """

        print("Calculating vault allocations...")

        vault_allocations = {}

        for position in positions_data:
            if position.supply_assets_raw == 0:
                continue

            metadata = market_metadata.get(position.market_id)
            if not metadata:
                continue

            allocation = VaultAllocation(
                vault_address=position.vault_address,
                vault_name=position.vault_name,
                market_id=position.market_id,
                market_name=position.market_name,
                allocation_assets=position.supply_assets,
                allocation_assets_raw=position.supply_assets_raw,
                supply_shares=position.supply_shares,
                loan_token_symbol=position.loan_token_symbol
            )

            if position.vault_address not in vault_allocations:
                vault_allocations[position.vault_address] = []

            vault_allocations[position.vault_address].append(allocation)

        print(f"✓ Calculated allocations for {len(vault_allocations)} vaults\n")
        return vault_allocations

    def analyze_concentration(self,
                             vault_allocations: Dict[str, List[VaultAllocation]],
                             vault_metadata: Dict[str, Dict[str, str]]) -> List[ConcentrationAnalysis]:
        """Analyze concentration for each vault using HHI

        HHI = Σ(market_share_i)²
        Effective N = 1 / HHI
        """

        print("Analyzing concentration (HHI)...")

        concentration_results = []

        for vault_addr, allocations in vault_allocations.items():
            if not allocations:
                continue

            # Calculate total allocation
            total_allocation = sum(a.allocation_assets for a in allocations)

            if total_allocation == 0:
                continue

            # Calculate market shares and HHI
            hhi = 0.0
            for allocation in allocations:
                market_share = allocation.allocation_assets / total_allocation
                hhi += market_share ** 2

            # Effective number of positions
            effective_n = 1 / hhi if hhi > 0 else 0

            vault_meta = vault_metadata.get(vault_addr, {})

            analysis = ConcentrationAnalysis(
                vault_address=vault_addr,
                vault_name=vault_meta.get("name", "Unknown"),
                num_markets=len(allocations),
                hhi=hhi,
                effective_num_positions=effective_n,
                allocations=allocations
            )

            concentration_results.append(analysis)

        print(f"✓ Analyzed concentration for {len(concentration_results)} vaults\n")
        return concentration_results

    def analyze_liquidity(self,
                         vault_allocations: Dict[str, List[VaultAllocation]],
                         markets_data: List[MarketData],
                         vault_metadata: Dict[str, Dict[str, str]]) -> List[LiquidityAnalysis]:
        """Analyze liquidity: compare vault allocation vs available market liquidity"""

        print("Analyzing liquidity...")

        # Build market lookup
        market_lookup = {m.market_id: m for m in markets_data}

        liquidity_results = []

        for vault_addr, allocations in vault_allocations.items():
            vault_meta = vault_metadata.get(vault_addr, {})

            for allocation in allocations:
                market = market_lookup.get(allocation.market_id)
                if not market:
                    continue

                # Available liquidity = total supply - total borrow
                available_liquidity = market.total_supply_assets - market.total_borrow_assets

                # Utilization ratio
                utilization_ratio = 0.0
                if available_liquidity > 0:
                    utilization_ratio = allocation.allocation_assets / available_liquidity

                analysis = LiquidityAnalysis(
                    vault_address=vault_addr,
                    vault_name=vault_meta.get("name", "Unknown"),
                    market_id=allocation.market_id,
                    market_name=allocation.market_name,
                    vault_allocation=allocation.allocation_assets,
                    available_liquidity=available_liquidity,
                    utilization_ratio=utilization_ratio,
                    loan_token_symbol=allocation.loan_token_symbol
                )

                liquidity_results.append(analysis)

        print(f"✓ Analyzed liquidity for {len(liquidity_results)} vault-market pairs\n")
        return liquidity_results

    def fetch_all_data(self):
        """Main function to fetch all data using multicall"""
        print("=" * 80)
        print("MORPHO DATA FETCHER - MULTICALL VERSION")
        print("=" * 80)
        print()
        
        start_time = time.time()
        
        # Step 1: Fetch metadata from API
        print("STEP 1: Fetching Metadata from API")
        print("-" * 80)
        market_metadata = self.fetch_markets_metadata_from_api()
        vault_metadata = self.fetch_vaults_metadata_from_api()
        
        market_ids = list(market_metadata.keys())
        vault_addresses = list(vault_metadata.keys())
        
        api_time = time.time() - start_time
        print(f"API fetch completed in {api_time:.2f} seconds\n")
        
        # Step 2: Fetch ALL market data using multicall
        print("STEP 2: Fetching Market Data (Multicall)")
        print("-" * 80)
        markets_data = self.fetch_markets_multicall(market_ids, market_metadata)
        
        market_time = time.time() - start_time - api_time
        print(f"Market fetch completed in {market_time:.2f} seconds\n")
        
        # Step 3: Fetch vault basic info using multicall
        print("STEP 3: Fetching Vault Basic Info (Multicall)")
        print("-" * 80)
        vault_basic_info = self.fetch_vaults_basic_info_multicall(vault_addresses)
        
        vault_basic_time = time.time() - start_time - api_time - market_time
        print(f"Vault basic info completed in {vault_basic_time:.2f} seconds\n")
        
        # Step 4: Fetch vault queues for vaults with non-zero queues
        print("STEP 4: Fetching Vault Queues (Multicall)")
        print("-" * 80)

        # Prepare list of vaults to fetch
        vault_infos = []
        for vault_addr, info in vault_basic_info.items():
            supply_len = info['supply_queue_length']
            withdraw_len = info['withdraw_queue_length']

            if supply_len == 0 and withdraw_len == 0:
                continue

            vault_infos.append((vault_addr, supply_len, withdraw_len))

        print(f"Fetching queues for {len(vault_infos)} active vaults...")

        # Fetch all vault queues in batched multicalls
        all_queues = self.fetch_vault_queues_batch_multicall(vault_infos)

        # Build vault data objects
        vaults_data = []
        for vault_addr, supply_len, withdraw_len in vault_infos:
            queues = all_queues.get(vault_addr, {'supply_queue': [], 'withdraw_queue': []})
            vault_meta = vault_metadata.get(vault_addr, {})

            vault_data = VaultData(
                address=vault_addr,
                name=vault_meta.get('name', 'Unknown'),
                symbol=vault_meta.get('symbol', 'UNKNOWN'),
                supply_queue=queues['supply_queue'],
                supply_queue_length=supply_len,
                withdraw_queue=queues['withdraw_queue'],
                withdraw_queue_length=withdraw_len,
                pending_caps=[],
                convert_to_assets_sample=0
            )

            vaults_data.append(vault_data)

        vault_queue_time = time.time() - start_time - api_time - market_time - vault_basic_time
        print(f"✓ Fetched queues for {len(vaults_data)} active vaults")
        print(f"Vault queues completed in {vault_queue_time:.2f} seconds\n")
        
        # Step 5: Fetch positions using multicall
        print("STEP 5: Fetching Position Data (Multicall)")
        print("-" * 80)
        
        # Build list of vault-market pairs to check
        vault_market_pairs = []
        for vault in vaults_data:
            for market_id in set(vault.supply_queue + vault.withdraw_queue):
                if market_id in market_metadata:
                    vault_market_pairs.append((market_id, vault.address, vault.name))
        
        positions_data = self.fetch_positions_multicall(
            vault_market_pairs,
            market_metadata,
            vault_metadata
        )
        
        position_time = time.time() - start_time - api_time - market_time - vault_basic_time - vault_queue_time
        print(f"Position fetch completed in {position_time:.2f} seconds\n")

        # Step 6: Fetch public allocator configs
        print("STEP 6: Fetching Public Allocator Configs (API)")
        print("-" * 80)

        # Only fetch for vaults that have allocations
        active_vault_addresses = list(set(p.vault_address for p in positions_data))
        public_allocators = self.fetch_public_allocators(active_vault_addresses)

        allocator_time = time.time() - start_time - api_time - market_time - vault_basic_time - vault_queue_time - position_time
        print(f"Public allocator fetch completed in {allocator_time:.2f} seconds\n")

        # Step 7: Calculate vault allocations
        print("STEP 7: Calculating Vault Allocations")
        print("-" * 80)

        vault_allocations = self.calculate_vault_allocations(
            positions_data,
            market_metadata,
            vault_metadata
        )

        allocation_calc_time = time.time() - start_time - api_time - market_time - vault_basic_time - vault_queue_time - position_time - allocator_time
        print(f"Allocation calculation completed in {allocation_calc_time:.2f} seconds\n")

        # Step 8: Analyze concentration (HHI)
        print("STEP 8: Analyzing Concentration (HHI)")
        print("-" * 80)

        concentration_analysis = self.analyze_concentration(vault_allocations, vault_metadata)

        concentration_time = time.time() - start_time - api_time - market_time - vault_basic_time - vault_queue_time - position_time - allocator_time - allocation_calc_time
        print(f"Concentration analysis completed in {concentration_time:.2f} seconds\n")

        # Step 9: Analyze liquidity
        print("STEP 9: Analyzing Liquidity")
        print("-" * 80)

        liquidity_analysis = self.analyze_liquidity(vault_allocations, markets_data, vault_metadata)

        liquidity_time = time.time() - start_time - api_time - market_time - vault_basic_time - vault_queue_time - position_time - allocator_time - allocation_calc_time - concentration_time
        print(f"Liquidity analysis completed in {liquidity_time:.2f} seconds\n")

        # Display Results
        total_time = time.time() - start_time
        self._display_results(
            market_ids, vault_addresses, markets_data, vaults_data, positions_data,
            public_allocators, concentration_analysis, liquidity_analysis, total_time
        )

        return {
            "market_ids": market_ids,
            "vault_addresses": vault_addresses,
            "markets_data": [asdict(m) for m in markets_data],
            "vaults_data": [asdict(v) for v in vaults_data],
            "positions_data": [asdict(p) for p in positions_data],
            "public_allocators": {k: asdict(v) for k, v in public_allocators.items()},
            "concentration_analysis": [asdict(c) for c in concentration_analysis],
            "liquidity_analysis": [asdict(l) for l in liquidity_analysis],
            "execution_time_seconds": total_time
        }
    
    def _display_results(self, market_ids, vault_addresses, markets_data, vaults_data, positions_data,
                        public_allocators, concentration_analysis, liquidity_analysis, total_time):
        """Display results"""
        print("=" * 80)
        print("RESULTS")
        print("=" * 80)
        print()

        print(f"📊 SUMMARY")
        print(f"   Markets Found: {len(market_ids)}")
        print(f"   Vaults Found: {len(vault_addresses)}")
        print(f"   Markets Data Fetched: {len(markets_data)}")
        print(f"   Vaults Data Fetched: {len(vaults_data)}")
        print(f"   Positions Data Fetched: {len(positions_data)}")
        print(f"   Public Allocators Found: {len(public_allocators)}")
        print(f"   Concentration Analyses: {len(concentration_analysis)}")
        print(f"   Liquidity Analyses: {len(liquidity_analysis)}")
        print(f"   Total Execution Time: {total_time:.2f} seconds ({total_time/60:.2f} minutes)")
        print()

        # Print sample market data
        if markets_data:
            active_markets = [m for m in markets_data if m.total_supply_assets > 0][:3]
            print(f"📈 SAMPLE MARKET DATA (First 3 active markets)")
            print("-" * 80)
            for market in active_markets:
                print(f"Market: {market.market_name}")
                print(f"  Market ID: {market.market_id[:16]}...")
                print(f"  Total Supply: {market.total_supply_assets:,.2f} {market.loan_token_symbol}")
                print(f"  Total Borrow: {market.total_borrow_assets:,.2f} {market.loan_token_symbol}")
                if market.total_supply_assets > 0:
                    util = (market.total_borrow_assets / market.total_supply_assets * 100)
                    print(f"  Utilization: {util:.2f}%")
                print()

        # Print sample position data
        if positions_data:
            sorted_positions = sorted(positions_data, key=lambda p: p.supply_assets, reverse=True)[:5]
            print(f"💼 TOP 5 POSITIONS BY SUPPLY")
            print("-" * 80)
            for position in sorted_positions:
                print(f"Vault: {position.vault_name}")
                print(f"  Market: {position.market_name}")
                print(f"  Supply: {position.supply_assets:,.2f} {position.loan_token_symbol}")
                if position.borrow_assets > 0:
                    print(f"  Borrow: {position.borrow_assets:,.2f} {position.loan_token_symbol}")
                if position.collateral_normalized > 0:
                    print(f"  Collateral: {position.collateral_normalized:,.2f} {position.collateral_token_symbol}")
                print()

        # Print concentration analysis
        if concentration_analysis:
            # Sort by HHI (most concentrated first)
            sorted_concentration = sorted(concentration_analysis, key=lambda c: c.hhi, reverse=True)[:5]
            print(f"🎯 TOP 5 MOST CONCENTRATED VAULTS (by HHI)")
            print("-" * 80)
            for analysis in sorted_concentration:
                print(f"Vault: {analysis.vault_name}")
                print(f"  Address: {analysis.vault_address[:16]}...")
                print(f"  Number of Markets: {analysis.num_markets}")
                print(f"  HHI: {analysis.hhi:.4f}")
                print(f"  Effective # of Positions: {analysis.effective_num_positions:.2f}")
                print(f"  Interpretation: ", end="")
                if analysis.hhi > 0.5:
                    print("Highly concentrated (1-2 dominant positions)")
                elif analysis.hhi > 0.25:
                    print("Moderately concentrated")
                else:
                    print("Well diversified")
                print()

        # Print liquidity analysis - show positions using highest % of available liquidity
        if liquidity_analysis:
            sorted_liquidity = sorted(liquidity_analysis, key=lambda l: l.utilization_ratio, reverse=True)[:5]
            print(f"💧 TOP 5 HIGHEST LIQUIDITY UTILIZATION (Vault allocation / Available liquidity)")
            print("-" * 80)
            for analysis in sorted_liquidity:
                print(f"Vault: {analysis.vault_name}")
                print(f"  Market: {analysis.market_name}")
                print(f"  Vault Allocation: {analysis.vault_allocation:,.2f} {analysis.loan_token_symbol}")
                print(f"  Available Liquidity: {analysis.available_liquidity:,.2f} {analysis.loan_token_symbol}")
                print(f"  Utilization Ratio: {analysis.utilization_ratio:.2%}")
                if analysis.utilization_ratio > 0.5:
                    print(f"  ⚠️  Warning: Vault uses >50% of available liquidity")
                print()

        # Print public allocator sample
        if public_allocators:
            sample_allocators = list(public_allocators.items())[:3]
            print(f"🔄 SAMPLE PUBLIC ALLOCATOR CONFIGS (First 3)")
            print("-" * 80)
            for vault_addr, config in sample_allocators:
                print(f"Vault: {vault_addr[:16]}...")
                print(f"  Fee: {config.fee}")
                print(f"  Flow Caps Count: {len(config.flow_caps)}")
                if config.flow_caps:
                    print(f"  Sample Flow Cap:")
                    cap = config.flow_caps[0]
                    print(f"    Market: {cap['market_id'][:16]}...")
                    print(f"    Max In: {cap['maxIn']}")
                    print(f"    Max Out: {cap['maxOut']}")
                print()

# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    fetcher = MorphoDataFetcher()
    data = fetcher.fetch_all_data()
