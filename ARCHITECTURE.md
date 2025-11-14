# 🏗️ Architecture Overview

## 📊 Visual Project Structure

```
morpho_streamlit_app/
│
├── 🎯 app.py                           ← MAIN APP (Run this!)
│   │
│   ├─> Imports morpho_data_fetcher     (Base data)
│   ├─> Imports morpho_enhanced_fetcher (Enhanced features)
│   ├─> Imports pages/*                 (Additional pages)
│   └─> Streamlit UI rendering
│
├── 🔌 morpho_data_fetcher.py           ← BASE DATA FETCHER
│   │
│   ├─> GraphQL API calls (markets, vaults)
│   ├─> Multicall3 for on-chain data
│   ├─> Position tracking
│   ├─> Concentration (HHI) analysis
│   └─> Liquidity utilization analysis
│
├── ⚡ morpho_enhanced_fetcher.py       ← ENHANCED FETCHER
│   │                                     (Extends base fetcher)
│   ├─> Vault curator details
│   ├─> Historical market data
│   ├─> Market positions
│   ├─> IRM curve data
│   ├─> Oracle information
│   └─> Liquidity buffer calculation
│
├── 📁 utils/                           ← UTILITY MODULES
│   │
│   ├── graphql_queries.py              ← GraphQL query strings
│   │   ├─> VAULT_CURATOR_DETAILS_QUERY
│   │   ├─> MARKET_HISTORICAL_STATE_QUERY
│   │   ├─> MARKET_HISTORICAL_APY_QUERY
│   │   ├─> MARKET_POSITIONS_QUERY
│   │   ├─> MARKET_IRM_CURVE_QUERY
│   │   ├─> MARKET_ORACLE_DETAILS_QUERY
│   │   └─> BULK_VAULT_ALLOCATION_QUERY
│   │
│   └── buffer_calculator.py            ← Buffer calculation logic
│       ├─> calculate_vault_buffer()
│       ├─> analyze_liquidity_buffer()
│       ├─> get_buffer_summary()
│       └─> get_risk_level()
│
├── 📄 pages/                           ← STREAMLIT PAGES
│   │
│   ├── market_deep_dive.py             ← Market analysis page
│   │   ├─> Historical liquidity charts
│   │   ├─> Historical utilization
│   │   ├─> Historical APR
│   │   ├─> Position analysis
│   │   ├─> IRM curve visualization
│   │   └─> Oracle details
│   │
│   └── liquidity_buffer.py             ← Buffer analysis page
│       ├─> Market selector
│       ├─> Buffer calculation
│       ├─> Risk distribution
│       └─> Vault breakdown
│
├── 📦 requirements.txt                 ← Python dependencies
└── 📖 README.md                        ← Documentation
```

---

## 🔄 Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                         USER                                │
│                    (Streamlit UI)                           │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                       app.py                                │
│  ┌───────────────────────────────────────────────────────┐ │
│  │ Sidebar Navigation                                     │ │
│  │  - Overview                                            │ │
│  │  - Markets                                             │ │
│  │  - Vaults (+ Curator Info)                            │ │
│  │  - Concentration                                       │ │
│  │  - Liquidity                                           │ │
│  │  - Public Allocators                                   │ │
│  │  - 🔬 Market Deep Dive    ← NEW                       │ │
│  │  - 🛡️ Liquidity Buffer     ← NEW                       │ │
│  └───────────────────────────────────────────────────────┘ │
└───────────────────────────┬─────────────────────────────────┘
                            │
                            ├─────────────────┐
                            │                 │
                            ▼                 ▼
        ┌──────────────────────────┐   ┌─────────────────────┐
        │  morpho_data_fetcher     │   │ morpho_enhanced_    │
        │  (Base)                  │   │ fetcher (Extended)  │
        │                          │   │                     │
        │  - Markets metadata      │   │  - Curator details  │
        │  - Vaults metadata       │   │  - Historical data  │
        │  - Positions             │   │  - Market positions │
        │  - Concentration (HHI)   │   │  - IRM curves       │
        │  - Liquidity analysis    │   │  - Oracle info      │
        │  - Public allocators     │   │  - Buffer analysis  │
        └──────────┬───────────────┘   └──────────┬──────────┘
                   │                              │
                   │  Uses queries from:          │
                   └──────────┬───────────────────┘
                              │
                              ▼
                   ┌──────────────────────┐
                   │ utils/graphql_       │
                   │ queries.py           │
                   │                      │
                   │ All GraphQL query    │
                   │ strings              │
                   └──────────┬───────────┘
                              │
                              ▼
            ┌─────────────────────────────────────┐
            │     Morpho GraphQL API              │
            │  https://api.morpho.org/graphql     │
            │                                     │
            │  - Markets data                     │
            │  - Vaults data                      │
            │  - Historical states                │
            │  - Positions                        │
            │  - Oracle info                      │
            └─────────────────────────────────────┘
                              │
                              ▼
            ┌─────────────────────────────────────┐
            │        Data Processing              │
            │                                     │
            │  - Pandas DataFrames                │
            │  - Calculations (HHI, Buffer)       │
            │  - Risk classifications             │
            └─────────────────┬───────────────────┘
                              │
                              ▼
            ┌─────────────────────────────────────┐
            │        Visualization                │
            │                                     │
            │  - Plotly charts                    │
            │  - Streamlit components             │
            │  - Tables & metrics                 │
            └─────────────────────────────────────┘
```

---

## 🔑 Key Components Explained

### 1. **app.py** - The Orchestrator

**Role**: Main entry point that coordinates everything

**Key Responsibilities**:
- Load and cache base data (1-hour TTL)
- Render sidebar navigation
- Route to correct page based on user selection
- Pass data to page renderers

**Key Functions**:
```python
load_morpho_data()          # Fetches all base data, cached
get_enhanced_fetcher()      # Returns enhanced fetcher instance
render_sidebar(data)        # Sidebar UI
page_overview(data)         # Original pages
page_markets(data)
page_vaults(data, fetcher)  # Enhanced with curator
render_market_deep_dive()   # New pages
render_liquidity_buffer()
```

---

### 2. **morpho_data_fetcher.py** - Base Data Engine

**Role**: Efficiently fetch core protocol data

**Key Features**:
- **Multicall3**: Batches 891 markets in 1 call!
- **GraphQL**: Fetches metadata (token symbols, addresses)
- **On-chain**: Gets real-time supply/borrow amounts
- **Analysis**: Calculates HHI concentration & liquidity utilization

**Data Output**:
```python
{
    'markets_data': List[MarketData],      # ~891 markets
    'vaults_data': List[VaultData],        # ~343 vaults
    'positions_data': List[PositionData],  # ~1000 positions
    'concentration_analysis': List[...],   # HHI per vault
    'liquidity_analysis': List[...],       # Utilization ratios
    'public_allocators': Dict[...]         # Flow caps
}
```

---

### 3. **morpho_enhanced_fetcher.py** - Feature Engine

**Role**: Provide enhanced features via GraphQL

**Extends**: `MorphoDataFetcher` (inherits all base methods)

**New Methods**:
```python
# Vault Features
fetch_vault_curator_details(vault_addr)
  → Returns: curator, owner, guardian, timelock, metadata

# Market Historical Data
fetch_market_historical_state(market_id, interval, start, end)
  → Returns: supply/borrow timeseries

fetch_market_historical_apy(market_id, interval, start, end)
  → Returns: APY timeseries + rewards

# Market Positions
fetch_market_positions(market_id, first=100)
  → Returns: Top suppliers & borrowers

# IRM & Oracle
fetch_market_irm_curve(market_id)
  → Returns: 101 points of utilization vs APY

fetch_market_oracle_details(market_id)
  → Returns: Oracle type, Chainlink feeds

# Liquidity Buffer
calculate_liquidity_buffer(loan, collateral, vaults)
  → Returns: Buffer analysis across vaults
```

---

### 4. **utils/graphql_queries.py** - Query Library

**Role**: Centralized GraphQL query strings

**Why Separate File?**
- ✅ Easier to maintain
- ✅ Reusable across modules
- ✅ Clear documentation
- ✅ Easy to test

**Example Query**:
```graphql
MARKET_HISTORICAL_STATE_QUERY = """
query MarketHistory($marketId: String!, ...) {
  marketByUniqueKey(uniqueKey: $marketId, chainId: $chainId) {
    historicalState {
      supplyAssetsUsd(...) { x y }
      borrowAssetsUsd(...) { x y }
    }
  }
}
"""
```

---

### 5. **utils/buffer_calculator.py** - Buffer Logic

**Role**: Calculate liquidity buffer protection

**How It Works**:
1. Get vault's withdraw queue (ordered list of markets)
2. Find target market position in queue
3. Sum all markets BEFORE target = buffer
4. Classify risk based on buffer amount

**Example**:
```python
Vault XYZ withdraw queue:
[0] USDC/WETH:   $2M  ← Buffer
[1] DAI/WSTETH:  $3M  ← Buffer
[2] USDC/WBTC:   $1M  ← TARGET MARKET
[3] ETH/USDC:    $4M

Buffer = $2M + $3M = $5M
Risk = Medium (between $1M-$10M)
```

**Risk Levels**:
- 🔴 Critical: $0 (position 0 in queue)
- 🟠 Low: < $1M
- 🟡 Medium: $1M - $10M
- 🟢 Safe: > $10M

---

### 6. **pages/market_deep_dive.py** - Market Analysis Page

**Role**: Comprehensive single-market analysis

**UI Structure**:
```
Market Selector
    ↓
Current Stats (Supply, Borrow, Utilization, Available)
    ↓
6 Tabs:
  ├─ 📈 Historical Liquidity (line charts)
  ├─ 📊 Historical Utilization (area chart with zones)
  ├─ 💰 Historical APR (dual line: supply/borrow)
  ├─ 👥 Positions (tables: top suppliers/borrowers)
  ├─ ⚙️ IRM Analysis (curve chart + current position)
  └─ 🔮 Oracle Details (feed configurations)
```

**Data Sources**:
- Uses `morpho_enhanced_fetcher` methods
- Fetches on-demand when user selects market
- Caches results within session

---

### 7. **pages/liquidity_buffer.py** - Buffer Analysis Page

**Role**: Withdrawal risk analysis

**UI Structure**:
```
Market Selector (Loan + Collateral dropdowns)
    ↓
"Run Buffer Analysis" Button
    ↓
Results:
  ├─ Summary Stats (Total buffer, vaults, avg %)
  ├─ Risk Distribution (pie chart)
  ├─ Top 10 Vaults (bar chart)
  ├─ Detailed Table (all vaults with buffer data)
  └─ Vault Explorer (select vault → waterfall chart)
```

**Calculation Flow**:
```python
1. User selects USDC (loan) + WETH (collateral)
2. Fetch top 100 vaults via BULK_VAULT_ALLOCATION_QUERY
3. For each vault:
   - Find WETH/USDC position in withdraw queue
   - Sum all positions before it = buffer
   - Classify risk level
4. Display results sorted by buffer amount
```

---

## 🎯 Function Call Chain Examples

### Example 1: Loading Overview Page

```python
User clicks "🏠 Overview"
    ↓
app.py: main()
    ↓
app.py: load_morpho_data()
    ↓
morpho_data_fetcher.py: MorphoDataFetcher.fetch_all_data()
    ├─> fetch_markets_metadata_from_api()
    ├─> fetch_vaults_metadata_from_api()
    ├─> fetch_markets_multicall()
    ├─> fetch_vault_queues_batch_multicall()
    ├─> fetch_positions_multicall()
    ├─> analyze_concentration()
    └─> analyze_liquidity()
    ↓
app.py: page_overview(data)
    ↓
Streamlit renders charts & metrics
```

---

### Example 2: Viewing Market Deep Dive

```python
User clicks "🔬 Market Deep Dive"
    ↓
app.py: render_market_deep_dive(data, enhanced_fetcher)
    ↓
pages/market_deep_dive.py: render_market_deep_dive()
    ↓
User selects "WETH/USDC" market
    ↓
User clicks "📈 Historical Liquidity" tab
    ↓
pages/market_deep_dive.py:
    enhanced_fetcher.fetch_market_historical_state(
        market_id='0x...',
        interval='DAY',
        start_timestamp=...,
        end_timestamp=...
    )
    ↓
morpho_enhanced_fetcher.py: fetch_market_historical_state()
    ↓
    _execute_graphql_query(
        query=MARKET_HISTORICAL_STATE_QUERY,
        variables={...}
    )
    ↓
POST https://api.morpho.org/graphql
    ↓
Response: { supplyAssetsUsd: [...], borrowAssetsUsd: [...] }
    ↓
Convert to Pandas DataFrame
    ↓
Plotly chart (line chart)
    ↓
Streamlit displays chart
```

---

### Example 3: Running Buffer Analysis

```python
User clicks "🛡️ Liquidity Buffer"
    ↓
pages/liquidity_buffer.py: render_liquidity_buffer()
    ↓
User selects: USDC (loan), WETH (collateral)
    ↓
User clicks "Run Buffer Analysis"
    ↓
enhanced_fetcher.calculate_liquidity_buffer(
    target_loan='USDC',
    target_collateral='WETH',
    vault_addresses=top_100_vaults
)
    ↓
morpho_enhanced_fetcher.py: calculate_liquidity_buffer()
    ├─> fetch_vaults_for_buffer_analysis() (batched GraphQL)
    │   └─> BULK_VAULT_ALLOCATION_QUERY
    ↓
utils/buffer_calculator.py: analyze_liquidity_buffer()
    ├─> For each vault:
    │   └─> calculate_vault_buffer()
    │       ├─> Find WETH/USDC in withdraw queue
    │       ├─> Sum markets before it = buffer
    │       └─> get_risk_level(buffer_usd)
    ↓
    get_buffer_summary() (aggregate stats)
    ↓
Return: { results: [...], summary: {...} }
    ↓
pages/liquidity_buffer.py:
    ├─> Display summary metrics
    ├─> Plotly pie chart (risk distribution)
    ├─> Plotly bar chart (top 10 vaults)
    ├─> Streamlit table (detailed results)
    └─> Waterfall chart (selected vault)
```

---

## 📦 Dependencies Map

```
streamlit          → UI framework
    ↓
pandas             → Data manipulation
    ↓
plotly             → Interactive charts
    ↓
web3               → Blockchain interactions (Multicall3)
    ↓
requests           → HTTP calls to GraphQL API
```

---

## 🔒 Security & Performance

### Caching Strategy
- **Base Data**: 1 hour TTL (`@st.cache_data`)
- **Enhanced Fetcher**: Resource cache (`@st.cache_resource`)
- **Historical Data**: Session-based (fetched on-demand)

### Performance Optimizations
- **Multicall3**: Batch 891 markets in 1 RPC call
- **GraphQL Batching**: 25-50 vaults per query
- **Lazy Loading**: Historical data only when user requests
- **Session State**: Store buffer results to avoid re-calculation

### Rate Limiting
- Morpho API may rate-limit heavy usage
- Mitigated by aggressive caching
- Historical queries spread across user interactions

---

## 📊 Data Volume

**Typical Load**:
- Markets: ~891
- Vaults: ~343 active
- Positions: ~1,000
- Historical Points: 30-365 per market
- Buffer Analysis: 100 vaults × ~10 allocations = 1,000 data points

**Total Data Fetched on First Load**: ~50 MB
**Cached**: Yes (1 hour)
**Subsequent Loads**: < 1 MB (UI updates only)

---

## 🎓 Development Tips

### Adding a New Page
1. Create `pages/my_new_page.py`
2. Define `render_my_page(data, enhanced_fetcher)` function
3. Import in `app.py`: `from pages.my_new_page import render_my_page`
4. Add to sidebar navigation list
5. Add routing in `main()`: `elif page == "My Page": render_my_page(...)`

### Adding a New GraphQL Query
1. Add query string to `utils/graphql_queries.py`
2. Add fetcher method in `morpho_enhanced_fetcher.py`
3. Call from page renderer
4. Cache if appropriate

### Debugging
- Use `st.write(data)` to inspect data structures
- Check browser console for JavaScript errors
- Use `st.spinner()` to show loading states
- Add try/except blocks with user-friendly error messages

---

**This architecture enables**:
✅ Clean separation of concerns
✅ Easy maintenance and testing
✅ Efficient data fetching
✅ Scalable to new features
✅ Clear data flow
