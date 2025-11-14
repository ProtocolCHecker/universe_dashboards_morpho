"""
Enhanced Morpho Data Fetcher
Extends the base MorphoDataFetcher with additional API methods for:
- Vault curator details
- Market historical data
- Market positions
- IRM curve details
- Oracle information
- Liquidity buffer analysis
"""

import requests
from typing import List, Dict, Any, Optional
from morpho_data_fetcher import MorphoDataFetcher, GRAPHQL_ENDPOINT
from utils.graphql_queries import (
    VAULT_CURATOR_DETAILS_QUERY,
    MARKET_HISTORICAL_STATE_QUERY,
    MARKET_HISTORICAL_APY_QUERY,
    MARKET_POSITIONS_QUERY,
    MARKET_IRM_DETAILS_QUERY,
    MARKET_IRM_CURVE_QUERY,
    MARKET_ORACLE_DETAILS_QUERY,
    MARKET_FULL_DETAILS_QUERY,
    TOP_VAULTS_QUERY,
    BULK_VAULT_ALLOCATION_QUERY
)
from utils.buffer_calculator import analyze_liquidity_buffer, get_buffer_summary


class MorphoEnhancedFetcher(MorphoDataFetcher):
    """Extended fetcher with additional GraphQL queries"""

    def __init__(self):
        super().__init__()

    def _execute_graphql_query(self, query: str, variables: Dict[str, Any], timeout: int = 30) -> Optional[Dict]:
        """
        Execute a GraphQL query against Morpho API

        Args:
            query: GraphQL query string
            variables: Query variables
            timeout: Request timeout in seconds

        Returns:
            Response data or None if error
        """
        try:
            response = requests.post(
                GRAPHQL_ENDPOINT,
                json={"query": query, "variables": variables},
                headers={"Content-Type": "application/json"},
                timeout=timeout
            )
            response.raise_for_status()
            data = response.json()

            if "errors" in data:
                print(f"❌ GraphQL errors: {data['errors']}")
                print(f"   Query excerpt: {query[:200]}...")
                print(f"   Variables: {variables}")
                return None

            return data.get("data")

        except Exception as e:
            print(f"❌ Error executing GraphQL query: {e}")
            print(f"   Query excerpt: {query[:200]}...")
            print(f"   Variables: {variables}")
            return None

    # ========================================================================
    # VAULT CURATOR METHODS
    # ========================================================================

    def fetch_vault_curator_details(self, vault_address: str, chain_id: int = 1) -> Optional[Dict]:
        """
        Fetch vault curator and governance details

        Args:
            vault_address: Vault contract address
            chain_id: Chain ID (default: 1 for Ethereum)

        Returns:
            Dictionary with curator, owner, guardian, timelock, metadata
        """
        variables = {
            "address": vault_address,
            "chainId": chain_id
        }

        data = self._execute_graphql_query(VAULT_CURATOR_DETAILS_QUERY, variables)

        if data and "vaultByAddress" in data:
            return data["vaultByAddress"]

        return None

    def fetch_multiple_vault_curators(self, vault_addresses: List[str], chain_id: int = 1) -> Dict[str, Dict]:
        """
        Fetch curator details for multiple vaults

        Args:
            vault_addresses: List of vault addresses
            chain_id: Chain ID

        Returns:
            Dictionary mapping vault_address to curator details
        """
        result = {}

        # Process in batches to avoid overwhelming API
        batch_size = 10

        for i in range(0, len(vault_addresses), batch_size):
            batch = vault_addresses[i:i + batch_size]

            for vault_addr in batch:
                details = self.fetch_vault_curator_details(vault_addr, chain_id)
                if details:
                    result[vault_addr] = details

        return result

    # ========================================================================
    # MARKET HISTORICAL DATA METHODS
    # ========================================================================

    def fetch_market_historical_state(
        self,
        market_id: str,
        interval: str = "DAY",
        start_timestamp: Optional[int] = None,
        end_timestamp: Optional[int] = None,
        chain_id: int = 1
    ) -> Optional[Dict]:
        """
        Fetch historical liquidity data for a market

        Args:
            market_id: Market unique key
            interval: HOUR, DAY, WEEK, MONTH, QUARTER, YEAR
            start_timestamp: Start time (Unix timestamp)
            end_timestamp: End time (Unix timestamp)
            chain_id: Chain ID

        Returns:
            Dictionary with historical supply/borrow data
        """
        # Default to last 30 days if no timestamps provided
        if start_timestamp is None or end_timestamp is None:
            import time
            end_timestamp = int(time.time())
            start_timestamp = end_timestamp - (30 * 24 * 60 * 60)  # 30 days ago

        variables = {
            "marketId": market_id,
            "chainId": chain_id,
            "options": {
                "interval": interval,
                "startTimestamp": start_timestamp,
                "endTimestamp": end_timestamp
            }
        }

        data = self._execute_graphql_query(MARKET_HISTORICAL_STATE_QUERY, variables, timeout=60)

        if data and "marketByUniqueKey" in data:
            return data["marketByUniqueKey"]

        return None

    def fetch_market_historical_apy(
        self,
        market_id: str,
        interval: str = "DAY",
        start_timestamp: Optional[int] = None,
        end_timestamp: Optional[int] = None,
        chain_id: int = 1
    ) -> Optional[Dict]:
        """
        Fetch historical APY data for a market

        Args:
            market_id: Market unique key
            interval: HOUR, DAY, WEEK, MONTH, QUARTER, YEAR
            start_timestamp: Start time (Unix timestamp)
            end_timestamp: End time (Unix timestamp)
            chain_id: Chain ID

        Returns:
            Dictionary with historical APY data
        """
        # Default to last 30 days
        if start_timestamp is None or end_timestamp is None:
            import time
            end_timestamp = int(time.time())
            start_timestamp = end_timestamp - (30 * 24 * 60 * 60)

        variables = {
            "marketId": market_id,
            "chainId": chain_id,
            "options": {
                "interval": interval,
                "startTimestamp": start_timestamp,
                "endTimestamp": end_timestamp
            }
        }

        data = self._execute_graphql_query(MARKET_HISTORICAL_APY_QUERY, variables, timeout=60)

        if data and "marketByUniqueKey" in data:
            return data["marketByUniqueKey"]

        return None

    # ========================================================================
    # MARKET POSITIONS METHODS
    # ========================================================================

    def fetch_market_positions(
        self,
        market_id: str,
        first: int = 100,
        chain_id: int = 1
    ) -> Optional[List[Dict]]:
        """
        Fetch positions for a specific market (supply and borrow sides)

        Args:
            market_id: Market unique key
            first: Number of positions to fetch (default: 100)
            chain_id: Chain ID

        Returns:
            List of position data
        """
        variables = {
            "marketId": market_id,
            "chainId": chain_id,
            "first": first
        }

        data = self._execute_graphql_query(MARKET_POSITIONS_QUERY, variables)

        if data and "marketPositions" in data:
            return data["marketPositions"].get("items", [])

        return None

    # ========================================================================
    # IRM & ORACLE METHODS
    # ========================================================================

    def fetch_market_irm_details(self, market_id: str, chain_id: int = 1) -> Optional[Dict]:
        """
        Fetch Interest Rate Manager details for a market

        Args:
            market_id: Market unique key
            chain_id: Chain ID

        Returns:
            Dictionary with IRM address, LLTV, creation info
        """
        variables = {
            "marketId": market_id,
            "chainId": chain_id
        }

        data = self._execute_graphql_query(MARKET_IRM_DETAILS_QUERY, variables)

        if data and "marketByUniqueKey" in data:
            return data["marketByUniqueKey"]

        return None

    def fetch_market_irm_curve(self, market_id: str, chain_id: int = 1) -> Optional[Dict]:
        """
        Fetch IRM state data

        Args:
            market_id: Market unique key
            chain_id: Chain ID

        Returns:
            Dictionary with current IRM state
        """
        variables = {
            "marketId": market_id,
            "chainId": chain_id
        }

        data = self._execute_graphql_query(MARKET_IRM_CURVE_QUERY, variables)

        if data and "marketByUniqueKey" in data:
            return data["marketByUniqueKey"]

        return None

    def fetch_market_oracle_details(self, market_id: str, chain_id: int = 1) -> Optional[Dict]:
        """
        Fetch oracle details for a market

        Args:
            market_id: Market unique key
            chain_id: Chain ID

        Returns:
            Dictionary with oracle address, type, and feed details
        """
        variables = {
            "marketId": market_id,
            "chainId": chain_id
        }

        data = self._execute_graphql_query(MARKET_ORACLE_DETAILS_QUERY, variables)

        if data and "marketByUniqueKey" in data:
            return data["marketByUniqueKey"]

        return None

    def fetch_market_full_details(self, market_id: str, chain_id: int = 1) -> Optional[Dict]:
        """
        Fetch all market details in one query (for efficiency)

        Args:
            market_id: Market unique key
            chain_id: Chain ID

        Returns:
            Dictionary with complete market information
        """
        variables = {
            "marketId": market_id,
            "chainId": chain_id
        }

        data = self._execute_graphql_query(MARKET_FULL_DETAILS_QUERY, variables)

        if data and "marketByUniqueKey" in data:
            return data["marketByUniqueKey"]

        return None

    # ========================================================================
    # LIQUIDITY BUFFER METHODS
    # ========================================================================

    def fetch_vaults_for_buffer_analysis(
        self,
        vault_addresses: List[str],
        chain_id: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Fetch vault allocation data for liquidity buffer analysis

        Args:
            vault_addresses: List of vault addresses
            chain_id: Chain ID

        Returns:
            List of vault data with allocation details
        """
        all_vaults = []
        batch_size = 10  # Process in smaller batches to avoid timeouts

        for i in range(0, len(vault_addresses), batch_size):
            batch = vault_addresses[i:i + batch_size]

            variables = {
                "addresses": batch,
                "chainId": chain_id
            }

            data = self._execute_graphql_query(BULK_VAULT_ALLOCATION_QUERY, variables, timeout=60)

            if data and "vaults" in data:
                items = data["vaults"].get("items", [])
                # Filter out None items
                valid_items = [item for item in items if item is not None]
                all_vaults.extend(valid_items)
                print(f"  Fetched {min(i + batch_size, len(vault_addresses))}/{len(vault_addresses)} vaults for buffer analysis...")
            else:
                print(f"  ⚠️ Batch {i//batch_size + 1} failed to fetch data")

        print(f"✓ Retrieved {len(all_vaults)} valid vaults with allocation data")
        return all_vaults

    def calculate_liquidity_buffer(
        self,
        target_loan: str,
        target_collateral: str,
        vault_addresses: Optional[List[str]] = None,
        chain_id: int = 1
    ) -> Dict[str, Any]:
        """
        Calculate liquidity buffer for a target market across vaults

        Args:
            target_loan: Loan asset symbol (e.g., "USDC")
            target_collateral: Collateral asset symbol (e.g., "WETH")
            vault_addresses: Optional list of specific vaults (default: fetch top 100)
            chain_id: Chain ID

        Returns:
            Dictionary with buffer results and summary statistics
        """
        print(f"Analyzing liquidity buffer for {target_collateral}/{target_loan}...")

        # If no vault addresses provided, fetch top 100 by TVL using GraphQL
        if vault_addresses is None:
            print("Fetching top 100 vaults by TVL...")

            # Use the same query as TypeScript: ordered by TotalAssetsUsd descending
            variables = {"chainId": chain_id}
            data = self._execute_graphql_query(TOP_VAULTS_QUERY, variables)

            if data and "vaults" in data:
                items = data["vaults"].get("items", [])
                vault_addresses = [vault["address"] for vault in items]
                print(f"✓ Found {len(vault_addresses)} vaults (sorted by TVL)")
            else:
                print("❌ Failed to fetch top vaults, falling back to old method")
                vaults_metadata = self.fetch_vaults_metadata_from_api()
                vault_addresses = list(vaults_metadata.keys())[:100]

        # Fetch vault allocation data
        vaults_data = self.fetch_vaults_for_buffer_analysis(vault_addresses, chain_id)

        # Calculate buffer for each vault
        buffer_results = analyze_liquidity_buffer(vaults_data, target_loan, target_collateral)

        # Calculate summary statistics
        summary = get_buffer_summary(buffer_results)

        print(f"✓ Buffer analysis complete: {summary['total_vaults']} vaults analyzed")
        print(f"  Total Buffer: ${summary['total_buffer']:,.2f}")
        print(f"  Risk Distribution: {summary['critical_count']} critical, "
              f"{summary['low_count']} low, {summary['medium_count']} medium, "
              f"{summary['safe_count']} safe\n")

        return {
            "results": buffer_results,
            "summary": summary,
            "target_market": f"{target_collateral}/{target_loan}"
        }
