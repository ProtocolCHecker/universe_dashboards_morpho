# Morpho Vault & Market Analysis Dashboard

A comprehensive Streamlit dashboard for analyzing Morpho Protocol vaults, markets, and liquidity positions.

## 📁 Project Structure

```
morpho_streamlit_app/
├── app.py                          # Main Streamlit application
├── morpho_data_fetcher.py          # Base data fetcher (multicall optimized)
├── morpho_enhanced_fetcher.py      # Enhanced fetcher with additional API methods
├── requirements.txt                # Python dependencies
├── README.md                       # This file
│
├── utils/                          # Utility modules
│   ├── __init__.py
│   ├── graphql_queries.py          # Centralized GraphQL query definitions
│   └── buffer_calculator.py        # Liquidity buffer calculation logic
│
└── pages/                          # Additional Streamlit pages
    ├── __init__.py
    ├── market_deep_dive.py         # Comprehensive market analysis page
    └── liquidity_buffer.py         # Liquidity buffer analysis page
```

## 🎯 Features

### Core Pages (Original)
1. **🏠 Overview** - Protocol-level statistics and top markets/vaults
2. **📈 Markets** - Market-level analysis with filtering
3. **🏦 Vaults** - Vault analysis with curator information
4. **🎯 Concentration** - HHI concentration analysis
5. **💧 Liquidity** - Liquidity utilization analysis
6. **🔄 Public Allocators** - Public allocator configurations

### New Enhanced Pages
7. **🔬 Market Deep Dive** - Comprehensive single-market analysis with:
   - 📈 Historical Liquidity tracking
   - 📊 Historical Utilization rates
   - 💰 Historical APR (native + rewards)
   - 👥 Supply & Borrow positions (top 100)
   - ⚙️ Interest Rate Manager (IRM) analysis
   - 🔮 Oracle details with Chainlink feeds

8. **🛡️ Liquidity Buffer** - Withdrawal risk analysis with:
   - Withdraw queue position tracking
   - Buffer calculation per vault
   - Risk level classification
   - Detailed vault-by-vault breakdown

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Application

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

### 3. Initial Load

- First load takes 1-2 minutes to fetch all vault and market data
- Subsequent loads are instant (data cached for 1 hour)

## 📊 File Descriptions

### Core Application Files

#### `app.py`
- **Purpose**: Main Streamlit application entry point
- **What it does**:
  - Configures page layout and styling
  - Loads and caches Morpho data
  - Renders sidebar navigation
  - Routes to different analysis pages
- **Key functions**:
  - `load_morpho_data()`: Fetches all vault/market data with 1-hour cache
  - `get_enhanced_fetcher()`: Returns cached enhanced fetcher instance
  - `render_sidebar()`: Navigation and data refresh controls
  - `page_overview()`, `page_markets()`, etc.: Individual page renderers

#### `morpho_data_fetcher.py`
- **Purpose**: Base data fetcher using Multicall3 for efficient on-chain calls
- **What it does**:
  - Fetches market metadata from Morpho GraphQL API
  - Fetches vault metadata and queue information
  - Retrieves position data for vault-market pairs
  - Calculates concentration (HHI) and liquidity analyses
- **Key features**:
  - Batched multicall for performance (891 markets, 343 vaults in single batch)
  - Uses single RPC endpoint to avoid rate limiting
  - Processes ~1000 positions efficiently

#### `morpho_enhanced_fetcher.py`
- **Purpose**: Extended fetcher with additional GraphQL queries
- **What it does**:
  - Fetches vault curator and governance details
  - Retrieves historical market data (liquidity, utilization, APY)
  - Gets market positions (supply/borrow sides)
  - Fetches IRM curve data and oracle information
  - Calculates liquidity buffer analysis
- **Extends**: `MorphoDataFetcher` base class
- **Key methods**:
  - `fetch_vault_curator_details()`: Curator, owner, guardian info
  - `fetch_market_historical_state()`: Historical liquidity data
  - `fetch_market_historical_apy()`: Historical APY trends
  - `fetch_market_positions()`: Top 100 positions per market
  - `fetch_market_irm_curve()`: Interest rate curve (101 points)
  - `fetch_market_oracle_details()`: Oracle configuration
  - `calculate_liquidity_buffer()`: Buffer analysis across vaults

### Utility Modules

#### `utils/graphql_queries.py`
- **Purpose**: Centralized GraphQL query definitions
- **What it contains**:
  - `VAULT_CURATOR_DETAILS_QUERY`: Vault governance info
  - `MARKET_HISTORICAL_STATE_QUERY`: Historical supply/borrow data
  - `MARKET_HISTORICAL_APY_QUERY`: Historical APY trends
  - `MARKET_POSITIONS_QUERY`: Position-level data
  - `MARKET_IRM_DETAILS_QUERY`: IRM configuration
  - `MARKET_IRM_CURVE_QUERY`: Interest rate curve
  - `MARKET_ORACLE_DETAILS_QUERY`: Oracle feeds
  - `BULK_VAULT_ALLOCATION_QUERY`: Vault allocations for buffer analysis

#### `utils/buffer_calculator.py`
- **Purpose**: Liquidity buffer calculation logic
- **What it does**:
  - Calculates how much can be withdrawn before a market is affected
  - Analyzes withdraw queue positions
  - Classifies risk levels (Critical/Low/Medium/Safe)
  - Generates summary statistics
- **Key functions**:
  - `calculate_vault_buffer()`: Buffer for single vault
  - `analyze_liquidity_buffer()`: Buffer across all vaults
  - `get_buffer_summary()`: Aggregate statistics
  - `get_risk_level()`: Risk classification ($0=critical, <$1M=low, <$10M=medium, >$10M=safe)

### Page Modules

#### `pages/market_deep_dive.py`
- **Purpose**: Comprehensive single-market analysis
- **What it renders**:
  - Market selector with current stats
  - 6 tabs for different analyses:
    1. **Historical Liquidity**: Supply/borrow/available over time
    2. **Historical Utilization**: Utilization rate with risk zones
    3. **Historical APR**: Native APY + reward APR breakdown
    4. **Positions**: Top 100 suppliers and borrowers
    5. **IRM Analysis**: Rate curve visualization
    6. **Oracle Details**: Oracle type and Chainlink feeds
- **Interactivity**:
  - Time range selector (7D, 30D, 90D, 1Y, All Time)
  - Automatic interval selection based on range
  - On-demand data fetching per market

#### `pages/liquidity_buffer.py`
- **Purpose**: Liquidity buffer and withdrawal risk analysis
- **What it renders**:
  - Market selector (loan + collateral dropdowns)
  - Buffer analysis trigger button
  - Summary statistics dashboard
  - Risk distribution visualizations
  - Detailed vault table with buffer breakdown
  - Individual vault explorer with waterfall charts
- **Risk Levels**:
  - 🔴 Critical: $0 buffer (first in withdraw queue)
  - 🟠 Low: < $1M buffer
  - 🟡 Medium: $1M - $10M buffer
  - 🟢 Safe: > $10M buffer
- **CSV Export**: Download full results

## 🔧 Configuration

### RPC Endpoint
Located in `morpho_data_fetcher.py`:
```python
RPC_URL = "https://lb.drpc.org/ogrpc?network=ethereum&dkey=..."
```

### GraphQL Endpoint
```python
GRAPHQL_ENDPOINT = "https://api.morpho.org/graphql"
```

### Batch Sizes (Performance Tuning)
In `morpho_data_fetcher.py`:
```python
MARKET_BATCH_SIZE = 891      # Markets per multicall
VAULT_BATCH_SIZE = 343       # Vaults per multicall
POSITION_BATCH_SIZE = 800    # Positions per multicall
VAULT_QUEUE_BATCH_SIZE = 1500 # Queue items per multicall
```

### Cache TTL
In `app.py`:
```python
@st.cache_data(ttl=3600)  # 1 hour cache
```

## 📖 How Data Flows

```
User Input (Streamlit UI)
    ↓
Enhanced Fetcher Methods
    ↓
GraphQL Queries (utils/graphql_queries.py)
    ↓
Morpho API (https://api.morpho.org/graphql)
    ↓
Data Processing (Pandas DataFrames)
    ↓
Visualization (Plotly Charts)
    ↓
Display (Streamlit Components)
```

## 🎨 Key Data Structures

### Market Data
```python
{
    'market_id': str,           # Unique market identifier
    'market_name': str,         # "COLLATERAL/LOAN" format
    'total_supply_assets': float,
    'total_borrow_assets': float,
    'loan_token_symbol': str,
    'collateral_token_symbol': str,
    ...
}
```

### Vault Data
```python
{
    'address': str,
    'name': str,
    'symbol': str,
    'supply_queue': List[str],      # Market IDs in supply order
    'withdraw_queue': List[str],    # Market IDs in withdraw order
    'supply_queue_length': int,
    'withdraw_queue_length': int,
    ...
}
```

### Buffer Result
```python
{
    'vault_name': str,
    'vault_address': str,
    'target_position': int,         # Position in withdraw queue
    'buffer_usd': float,            # Total buffer amount
    'buffer_percentage': float,     # Buffer as % of vault assets
    'risk_level': str,              # critical/low/medium/safe
    'markets_before': List[Dict],   # Markets providing buffer
    ...
}
```

## 💡 Common Use Cases

### 1. Evaluating Market Health
```
Navigate to: Market Deep Dive
Select: Your target market
Review:
  - Historical utilization (sustained high = potential risk)
  - Position concentration (top 5 suppliers %)
  - Oracle configuration (verify feeds)
```

### 2. Assessing Withdrawal Risk
```
Navigate to: Liquidity Buffer
Select: Market loan + collateral assets
Click: Run Buffer Analysis
Look for: Vaults with critical risk (red = position 0)
```

### 3. Vault Due Diligence
```
Navigate to: Vaults
Scroll to: Curator & Governance Details
Select: Target vault
Review:
  - Curator address (known entity?)
  - Timelock (delay for security)
  - Description and metadata
```

### 4. Rate Opportunity Hunting
```
Navigate to: Market Deep Dive
Select: Multiple markets to compare
Tab: Historical APR
Look for: Current APY > 30-day average
Check: Reward incentives active?
```

## 🐛 Troubleshooting

### "No historical data available"
- Market may be too new (< 7 days old)
- Try a high-liquidity market like WETH/USDC

### Slow performance
- First load takes 1-2 minutes (normal)
- Clear cache if stale: Click "🔄 Refresh Data"
- Reduce historical time range if queries are slow

### Buffer analysis returns 0 vaults
- Selected market not in any vault's withdraw queue
- Try popular markets: WETH/USDC, WETH/DAI, WSTETH/USDC

## 📚 External References

- **Morpho Docs**: https://docs.morpho.org/
- **Morpho API**: https://docs.morpho.org/tools/offchain/api/
- **GraphQL Playground**: https://api.morpho.org/graphql
- **Morpho App**: https://app.morpho.org/

## 🔒 Security Notes

- All API calls are read-only
- No private keys or sensitive data stored
- RPC endpoint should be kept secure (consider environment variables)

## ⚡ Performance

- **Initial Load**: ~90 seconds (fetches 891 markets, 343 vaults, ~1000 positions)
- **Cached Loads**: < 1 second
- **Historical Queries**: 5-20 seconds per market
- **Buffer Analysis**: 30-60 seconds for 100 vaults

## 🎓 Terminology

- **HHI**: Herfindahl-Hirschman Index (concentration measure, 0-1)
- **LLTV**: Liquidation Loan-to-Value ratio
- **IRM**: Interest Rate Manager (determines APY curves)
- **Utilization**: Total Borrow / Total Supply
- **Buffer**: Liquidity before target market in withdraw queue
- **Curator**: Vault risk manager who sets parameters

## 📄 License

This project is for internal use at Avantgarde Finance.

## 🙋 Support

For questions or issues:
1. Check this README
2. Review IMPLEMENTATION_SUMMARY.md (if available)
3. Check Morpho API documentation
4. Verify Python dependencies are installed

---

**Last Updated**: 2025-11-13
**Version**: 2.0 (Enhanced with Deep Dive & Buffer Analysis)
