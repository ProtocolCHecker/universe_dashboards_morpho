"""
Centralized GraphQL query definitions for Morpho API
"""

# ============================================================================
# VAULT QUERIES
# ============================================================================

VAULT_CURATOR_DETAILS_QUERY = """
query VaultDetails($address: String!, $chainId: Int!) {
  vaultByAddress(address: $address, chainId: $chainId) {
    address
    name
    symbol
    metadata {
      description
      forumLink
      image
    }
    state {
      owner
      curator
      guardian
      timelock
    }
  }
}
"""

# ============================================================================
# MARKET HISTORICAL QUERIES
# ============================================================================

MARKET_HISTORICAL_STATE_QUERY = """
query MarketHistory($marketId: String!, $chainId: Int!, $options: TimeseriesOptions) {
  marketByUniqueKey(uniqueKey: $marketId, chainId: $chainId) {
    uniqueKey
    loanAsset {
      symbol
    }
    collateralAsset {
      symbol
    }
    historicalState {
      supplyAssetsUsd(options: $options) {
        x
        y
      }
      borrowAssetsUsd(options: $options) {
        x
        y
      }
    }
  }
}
"""

MARKET_HISTORICAL_APY_QUERY = """
query MarketAPY($marketId: String!, $chainId: Int!, $options: TimeseriesOptions) {
  marketByUniqueKey(uniqueKey: $marketId, chainId: $chainId) {
    uniqueKey
    state {
      supplyApy
      borrowApy
      rewards {
        yearlySupplyTokens
        supplyApr
        borrowApr
        asset {
          symbol
          address
        }
      }
    }
    historicalState {
      supplyApy(options: $options) {
        x
        y
      }
      borrowApy(options: $options) {
        x
        y
      }
    }
  }
}
"""

# ============================================================================
# MARKET POSITIONS QUERIES
# ============================================================================

MARKET_POSITIONS_QUERY = """
query MarketPositions($marketId: String!, $chainId: Int!, $first: Int!) {
  marketPositions(
    first: $first
    where: { marketUniqueKey_in: [$marketId], chainId_in: [$chainId] }
    orderBy: SupplyShares
    orderDirection: Desc
  ) {
    items {
      user {
        address
      }
      state {
        supplyAssets
        supplyAssetsUsd
        borrowAssets
        borrowAssetsUsd
        collateral
        collateralUsd
      }
    }
  }
}
"""

# ============================================================================
# IRM & ORACLE QUERIES
# ============================================================================

MARKET_IRM_DETAILS_QUERY = """
query MarketIRM($marketId: String!, $chainId: Int!) {
  marketByUniqueKey(uniqueKey: $marketId, chainId: $chainId) {
    uniqueKey
    irmAddress
    lltv
    creationBlockNumber
    creationTimestamp
    oracleAddress
    state {
      rateAtUTarget
      supplyApy
      borrowApy
    }
  }
}
"""

MARKET_IRM_CURVE_QUERY = """
query MarketIRMCurve($marketId: String!, $chainId: Int!) {
  marketByUniqueKey(uniqueKey: $marketId, chainId: $chainId) {
    uniqueKey
    lltv
    state {
      utilization
      supplyApy
      borrowApy
      rateAtUTarget
    }
  }
}
"""

MARKET_ORACLE_DETAILS_QUERY = """
query MarketOracle($marketId: String!, $chainId: Int!) {
  marketByUniqueKey(uniqueKey: $marketId, chainId: $chainId) {
    uniqueKey
    oracleAddress
    oracle {
      address
      type
      creationEvent {
        txHash
        timestamp
        blockNumber
      }
      data {
        ... on MorphoChainlinkOracleV2Data {
          baseFeedOne {
            address
            description
            vendor
            pair
          }
          baseFeedTwo {
            address
          }
          quoteFeedOne {
            address
          }
          quoteFeedTwo {
            address
          }
        }
        ... on MorphoChainlinkOracleData {
          baseFeedOne {
            address
            description
            vendor
            pair
          }
          baseOracleVault {
            address
          }
        }
      }
    }
  }
}
"""

# ============================================================================
# MARKET FULL DETAILS (COMBINED)
# ============================================================================

MARKET_FULL_DETAILS_QUERY = """
query MarketFullDetails($marketId: String!, $chainId: Int!) {
  marketByUniqueKey(uniqueKey: $marketId, chainId: $chainId) {
    uniqueKey
    loanAsset {
      address
      symbol
      decimals
      priceUsd
    }
    collateralAsset {
      address
      symbol
      decimals
      priceUsd
    }
    irmAddress
    oracleAddress
    lltv
    creationBlockNumber
    creationTimestamp
    state {
      supplyAssets
      supplyAssetsUsd
      borrowAssets
      borrowAssetsUsd
      supplyApy
      borrowApy
      utilization
      fee
      rateAtUTarget
      rewards {
        yearlySupplyTokens
        supplyApr
        borrowApr
        asset {
          symbol
          address
        }
      }
    }
    oracleInfo {
      type
    }
  }
}
"""

# ============================================================================
# BULK VAULT DETAILS (for Liquidity Buffer)
# ============================================================================

TOP_VAULTS_QUERY = """
query TopVaults($chainId: Int!) {
  vaults(
    first: 100,
    where: { chainId_in: [$chainId] },
    orderBy: TotalAssetsUsd,
    orderDirection: Desc
  ) {
    items {
      address
      name
      symbol
    }
  }
}
"""

BULK_VAULT_ALLOCATION_QUERY = """
query BulkVaultDetails($addresses: [String!]!, $chainId: Int!) {
  vaults(where: { address_in: $addresses, chainId_in: [$chainId] }) {
    items {
      address
      name
      symbol
      state {
        totalAssetsUsd
        allocation {
          supplyQueueIndex
          withdrawQueueIndex
          supplyAssetsUsd
          market {
            uniqueKey
            loanAsset {
              symbol
            }
            collateralAsset {
              symbol
            }
          }
        }
      }
    }
  }
}
"""
