"""
Liquidity Buffer Calculator
Calculates how much liquidity can be withdrawn before a target market is affected
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class BufferResult:
    """Result of liquidity buffer calculation for a single vault"""
    vault_name: str
    vault_symbol: str
    vault_address: str
    total_assets_usd: float
    target_position: int  # Position in withdraw queue
    target_market_supply: float  # USD value supplied to target market
    buffer_usd: float  # Sum of all positions before target
    buffer_percentage: float  # Buffer as % of total vault assets
    risk_level: str  # critical, low, medium, safe
    markets_before: List[Dict[str, Any]]  # Details of markets providing buffer


def get_risk_level(buffer_usd: float) -> str:
    """
    Classify buffer risk level based on USD amount.

    Args:
        buffer_usd: Buffer amount in USD

    Returns:
        Risk level: "critical", "low", "medium", or "safe"
    """
    if buffer_usd == 0:
        return "critical"  # No protection
    elif buffer_usd < 1_000_000:
        return "low"  # < $1M protection
    elif buffer_usd < 10_000_000:
        return "medium"  # $1M-$10M protection
    else:
        return "safe"  # > $10M protection


def calculate_vault_buffer(
    vault_data: Dict[str, Any],
    target_loan: str,
    target_collateral: str
) -> Optional[BufferResult]:
    """
    Calculate liquidity buffer for a target market in a vault.

    Args:
        vault_data: Vault data from GraphQL (includes state.allocation)
        target_loan: Target market loan asset symbol (e.g., "USDC")
        target_collateral: Target market collateral asset symbol (e.g., "WETH")

    Returns:
        BufferResult if target market found, None otherwise
    """
    # Handle None or invalid vault data
    if vault_data is None:
        return None

    if not isinstance(vault_data, dict):
        return None

    state = vault_data.get("state")
    if state is None:
        return None

    allocations = state.get("allocation", [])
    if allocations is None:
        return None

    # Filter and sort by withdraw queue position
    withdraw_queue = [
        alloc for alloc in allocations
        if alloc is not None and alloc.get("withdrawQueueIndex") is not None
    ]
    withdraw_queue.sort(key=lambda x: x["withdrawQueueIndex"])

    if not withdraw_queue:
        return None

    # Find target market position
    target_position = None
    target_market_supply = 0

    for alloc in withdraw_queue:
        market = alloc.get("market")

        # Skip if market is None or invalid (e.g., Idle positions)
        if market is None:
            continue

        loan_asset = market.get("loanAsset")
        collateral_asset = market.get("collateralAsset")

        # Get symbols (empty string if not available)
        loan = loan_asset.get("symbol", "") if loan_asset else ""
        collateral = collateral_asset.get("symbol", "") if collateral_asset else ""

        # Skip if either symbol is empty (Idle or invalid positions)
        # They will never match a real market like "cbBTC/USDC"
        if not loan or not collateral:
            continue

        if loan == target_loan and collateral == target_collateral:
            target_position = alloc["withdrawQueueIndex"]
            target_market_supply = float(alloc.get("supplyAssetsUsd", 0))
            break

    # If target market not in this vault, skip it
    if target_position is None:
        return None

    # Calculate buffer: sum all markets BEFORE target market
    buffer_usd = 0
    markets_before = []

    for alloc in withdraw_queue:
        position = alloc["withdrawQueueIndex"]
        if position < target_position:
            supply_usd = float(alloc.get("supplyAssetsUsd", 0))

            market = alloc.get("market")

            # Extract market information for display
            if market is None:
                market_label = "Idle"
            else:
                loan_asset = market.get("loanAsset")
                collateral_asset = market.get("collateralAsset")

                loan = loan_asset.get("symbol", "") if loan_asset else ""
                collateral = collateral_asset.get("symbol", "") if collateral_asset else ""

                # If symbols are empty, label as Idle
                if not loan or not collateral:
                    market_label = "Idle"
                else:
                    market_label = f"{collateral}/{loan}"

            buffer_usd += supply_usd
            markets_before.append({
                "position": position,
                "market": market_label,
                "supply_usd": supply_usd
            })

    # Calculate metrics
    total_assets_usd = float(vault_data.get("state", {}).get("totalAssetsUsd", 0))
    buffer_percentage = (buffer_usd / total_assets_usd * 100) if total_assets_usd > 0 else 0

    return BufferResult(
        vault_name=vault_data.get("name", "Unknown"),
        vault_symbol=vault_data.get("symbol", "UNKNOWN"),
        vault_address=vault_data.get("address", ""),
        total_assets_usd=total_assets_usd,
        target_position=target_position,
        target_market_supply=target_market_supply,
        buffer_usd=buffer_usd,
        buffer_percentage=buffer_percentage,
        risk_level=get_risk_level(buffer_usd),
        markets_before=markets_before
    )


def analyze_liquidity_buffer(
    vaults_data: List[Dict[str, Any]],
    target_loan: str,
    target_collateral: str
) -> List[BufferResult]:
    """
    Complete liquidity buffer analysis for a target market across multiple vaults.

    Args:
        vaults_data: List of vault data from GraphQL (with allocation info)
        target_loan: Loan asset symbol (e.g., "USDC")
        target_collateral: Collateral asset symbol (e.g., "WETH")

    Returns:
        List of BufferResult objects, sorted by buffer_usd descending
    """
    results = []

    print(f"\n🔍 Analyzing {len(vaults_data)} vaults for {target_collateral}/{target_loan}...")

    for vault in vaults_data:
        analysis = calculate_vault_buffer(vault, target_loan, target_collateral)
        if analysis:  # Only include vaults that have the target market
            results.append(analysis)

    print(f"✓ Found {len(results)} vaults with target market")

    # Sort by buffer amount (descending)
    results.sort(key=lambda x: x.buffer_usd, reverse=True)

    return results


def get_buffer_summary(results: List[BufferResult]) -> Dict[str, Any]:
    """
    Calculate aggregate statistics for buffer analysis results.

    Args:
        results: List of BufferResult objects

    Returns:
        Dictionary with summary statistics
    """
    if not results:
        return {
            "total_vaults": 0,
            "total_buffer": 0,
            "total_target_supply": 0,
            "avg_buffer_pct": 0,
            "critical_count": 0,
            "low_count": 0,
            "medium_count": 0,
            "safe_count": 0
        }

    total_buffer = sum(r.buffer_usd for r in results)
    total_target_supply = sum(r.target_market_supply for r in results)
    avg_buffer_pct = sum(r.buffer_percentage for r in results) / len(results)

    risk_counts = {
        "critical": 0,
        "low": 0,
        "medium": 0,
        "safe": 0
    }

    for result in results:
        risk_counts[result.risk_level] += 1

    return {
        "total_vaults": len(results),
        "total_buffer": total_buffer,
        "total_target_supply": total_target_supply,
        "avg_buffer_pct": avg_buffer_pct,
        "critical_count": risk_counts["critical"],
        "low_count": risk_counts["low"],
        "medium_count": risk_counts["medium"],
        "safe_count": risk_counts["safe"]
    }
