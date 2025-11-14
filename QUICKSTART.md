# ⚡ QUICKSTART - Morpho Streamlit Dashboard

## 🚀 Get Started in 3 Steps

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Run the App

```bash
streamlit run app.py
```

### Step 3: Open in Browser

The app will automatically open at: **http://localhost:8501**

---

## 📂 What's in This Folder?

```
morpho_streamlit_app/
│
├── app.py                      ← RUN THIS FILE!
├── morpho_data_fetcher.py      ← Fetches base data
├── morpho_enhanced_fetcher.py  ← Fetches enhanced features
│
├── utils/
│   ├── graphql_queries.py      ← GraphQL query strings
│   └── buffer_calculator.py    ← Buffer calculation logic
│
├── pages/
│   ├── market_deep_dive.py     ← Market analysis page
│   └── liquidity_buffer.py     ← Buffer analysis page
│
├── requirements.txt            ← Dependencies
├── README.md                   ← Full documentation
└── ARCHITECTURE.md             ← Technical architecture
```

---

## 🎯 What You Can Do

### 8 Analysis Pages:

1. **🏠 Overview** - Protocol stats
2. **📈 Markets** - Market analysis
3. **🏦 Vaults** - Vault details + curator info
4. **🎯 Concentration** - HHI analysis
5. **💧 Liquidity** - Utilization tracking
6. **🔄 Public Allocators** - Flow caps
7. **🔬 Market Deep Dive** - Historical analysis (NEW!)
8. **🛡️ Liquidity Buffer** - Withdrawal risk (NEW!)

### New Features Added:

✅ **Vault Curator Information**
- See who manages each vault
- Governance details (owner, guardian, timelock)
- Vault metadata and descriptions

✅ **Market Deep Dive**
- Historical liquidity charts
- Historical utilization rates
- Historical APR tracking
- Top 100 suppliers & borrowers
- Interest rate curve visualization
- Oracle feed details

✅ **Liquidity Buffer Analysis**
- Calculate withdrawal protection per market
- Risk level classification
- Vault-by-vault breakdown
- Waterfall charts

---

## 💡 Quick Tips

### First Load
- Takes 1-2 minutes (fetches 891 markets, 343 vaults)
- Data is cached for 1 hour
- Subsequent loads are instant!

### Refresh Data
- Click "🔄 Refresh Data" in sidebar
- Clears cache and fetches fresh data

### Best Markets to Try
- **WETH/USDC** - High liquidity, good data
- **WSTETH/USDC** - Popular LST market
- **WBTC/USDC** - BTC exposure

### Buffer Analysis
- Try: Loan=USDC, Collateral=WETH
- Shows which vaults are at risk
- Red = Critical (no buffer)
- Green = Safe (>$10M buffer)

---

## 📖 Documentation

- **README.md** - Full documentation with use cases
- **ARCHITECTURE.md** - Technical deep dive
- **This file** - Quick start guide

---

## 🐛 Troubleshooting

### App won't start
```bash
# Make sure you're in the right folder
cd morpho_streamlit_app

# Install dependencies
pip install -r requirements.txt

# Run app
streamlit run app.py
```

### Slow loading
- First load takes time (normal)
- Check internet connection
- Wait for cache to build

### No data showing
- Click "🔄 Refresh Data"
- Check console for errors
- Verify RPC endpoint is working

---

## 🎉 You're Ready!

Just run:
```bash
streamlit run app.py
```

And start exploring Morpho Protocol data! 📊

---

**Questions?** Check README.md for full documentation.
