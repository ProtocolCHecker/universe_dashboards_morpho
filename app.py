"""
Morpho Vault Analysis Dashboard
Best-in-class Streamlit app for comprehensive vault and market analysis
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
from datetime import datetime
from morpho_data_fetcher import MorphoDataFetcher
from morpho_enhanced_fetcher import MorphoEnhancedFetcher
from pages.market_deep_dive import render_market_deep_dive
from pages.liquidity_buffer import render_liquidity_buffer
import time

# ============================================================================
# PAGE CONFIG
# ============================================================================

st.set_page_config(
    page_title="Morpho Vault Analysis",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# CUSTOM CSS
# ============================================================================

st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .warning-box {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ffc107;
    }
    .success-box {
        background-color: #d4edda;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #28a745;
    }
    .danger-box {
        background-color: #f8d7da;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #dc3545;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# DATA LOADING & CACHING
# ============================================================================

@st.cache_data(ttl=3600, show_spinner=True)
def load_morpho_data():
    """Load all Morpho data with caching (1 hour TTL)"""
    fetcher = MorphoDataFetcher()
    data = fetcher.fetch_all_data()

    # Convert to DataFrames for easier manipulation
    data_frames = {
        'markets': pd.DataFrame(data['markets_data']) if data['markets_data'] else pd.DataFrame(),
        'vaults': pd.DataFrame(data['vaults_data']) if data['vaults_data'] else pd.DataFrame(),
        'positions': pd.DataFrame(data['positions_data']) if data['positions_data'] else pd.DataFrame(),
        'concentration': pd.DataFrame(data['concentration_analysis']) if data['concentration_analysis'] else pd.DataFrame(),
        'liquidity': pd.DataFrame(data['liquidity_analysis']) if data['liquidity_analysis'] else pd.DataFrame(),
        'public_allocators': data['public_allocators'],
        'raw_data': data
    }

    return data_frames


@st.cache_resource
def get_enhanced_fetcher():
    """Get cached enhanced fetcher instance"""
    return MorphoEnhancedFetcher()

# ============================================================================
# SIDEBAR
# ============================================================================

def render_sidebar(data):
    """Render sidebar with navigation and data refresh"""

    with st.sidebar:
        st.image("https://app.morpho.org/logo.svg", width=100)
        st.title("Morpho Analytics")

        st.markdown("---")

        # Navigation
        page = st.radio(
            "Navigation",
            ["🏠 Overview", "📈 Markets", "🏦 Vaults", "🎯 Concentration", "💧 Liquidity",
             "🔄 Public Allocators", "🔬 Market Deep Dive", "🛡️ Liquidity Buffer"],
            label_visibility="collapsed"
        )

        st.markdown("---")

        # Data refresh
        st.subheader("Data Management")

        if data and 'raw_data' in data:
            exec_time = data['raw_data'].get('execution_time_seconds', 0)
            st.metric("Last Fetch Duration", f"{exec_time:.1f}s")

        if st.button("🔄 Refresh Data", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

        st.markdown("---")

        # Quick stats
        if data and not data['markets'].empty:
            st.subheader("Quick Stats")
            st.metric("Markets", len(data['markets']))
            st.metric("Vaults", len(data['vaults']))
            st.metric("Active Positions", len(data['positions']))

            if not data['concentration'].empty:
                avg_hhi = data['concentration']['hhi'].mean()
                st.metric("Avg HHI", f"{avg_hhi:.3f}")

        st.markdown("---")
        st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    return page

# ============================================================================
# PAGE: OVERVIEW
# ============================================================================

def page_overview(data):
    """Overview dashboard with key metrics"""

    st.markdown('<p class="main-header">📊 Morpho Protocol Overview</p>', unsafe_allow_html=True)

    if data['markets'].empty:
        st.warning("No data available. Please refresh.")
        return

    # Top metrics
    col1, col2, col3, col4, col5 = st.columns(5)

    markets_df = data['markets']
    positions_df = data['positions']

    with col1:
        st.metric("Total Markets", len(markets_df))

    with col2:
        total_supply = markets_df['total_supply_assets'].sum()
        st.metric("Total Supply", f"${total_supply:,.0f}")

    with col3:
        total_borrow = markets_df['total_borrow_assets'].sum()
        st.metric("Total Borrow", f"${total_borrow:,.0f}")

    with col4:
        avg_util = (total_borrow / total_supply * 100) if total_supply > 0 else 0
        st.metric("Avg Utilization", f"{avg_util:.1f}%")

    with col5:
        st.metric("Active Vaults", len(data['vaults']))

    st.markdown("---")

    # Charts row 1
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📊 Top 10 Markets by Supply")
        top_markets = markets_df.nlargest(10, 'total_supply_assets')
        fig = px.bar(
            top_markets,
            x='market_name',
            y='total_supply_assets',
            color='loan_token_symbol',
            title="Top Markets by Total Supply",
            labels={'total_supply_assets': 'Total Supply ($)', 'market_name': 'Market'}
        )
        fig.update_layout(xaxis_tickangle=-45, height=400)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("💰 Supply vs Borrow Distribution")
        token_stats = markets_df.groupby('loan_token_symbol').agg({
            'total_supply_assets': 'sum',
            'total_borrow_assets': 'sum'
        }).reset_index()
        token_stats = token_stats.nlargest(10, 'total_supply_assets')

        fig = go.Figure()
        fig.add_trace(go.Bar(name='Supply', x=token_stats['loan_token_symbol'],
                            y=token_stats['total_supply_assets']))
        fig.add_trace(go.Bar(name='Borrow', x=token_stats['loan_token_symbol'],
                            y=token_stats['total_borrow_assets']))
        fig.update_layout(barmode='group', title="Supply vs Borrow by Token", height=400)
        st.plotly_chart(fig, use_container_width=True)

    # Charts row 2
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🎯 Market Utilization Distribution")
        markets_df['utilization'] = (markets_df['total_borrow_assets'] /
                                     markets_df['total_supply_assets'] * 100).fillna(0)
        fig = px.histogram(
            markets_df,
            x='utilization',
            nbins=30,
            title="Market Utilization Distribution",
            labels={'utilization': 'Utilization (%)', 'count': 'Number of Markets'}
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("🏦 Top 10 Vault Positions by Supply")
        if not positions_df.empty:
            top_positions = positions_df.nlargest(10, 'supply_assets')
            fig = px.bar(
                top_positions,
                x='vault_name',
                y='supply_assets',
                color='market_name',
                title="Largest Vault Positions",
                labels={'supply_assets': 'Supply ($)', 'vault_name': 'Vault'}
            )
            fig.update_layout(xaxis_tickangle=-45, height=400)
            st.plotly_chart(fig, use_container_width=True)

# ============================================================================
# PAGE: MARKETS
# ============================================================================

def page_markets(data):
    """Markets analysis page"""

    st.markdown('<p class="main-header">📈 Markets Analysis</p>', unsafe_allow_html=True)

    if data['markets'].empty:
        st.warning("No market data available.")
        return

    markets_df = data['markets'].copy()
    markets_df['utilization'] = (markets_df['total_borrow_assets'] /
                                 markets_df['total_supply_assets'] * 100).fillna(0)
    markets_df['available_liquidity'] = markets_df['total_supply_assets'] - markets_df['total_borrow_assets']

    # Filters
    st.subheader("🔍 Filters")
    col1, col2, col3 = st.columns(3)

    with col1:
        loan_tokens = ['All'] + sorted(markets_df['loan_token_symbol'].unique().tolist())
        selected_loan_token = st.selectbox("Loan Token", loan_tokens)

    with col2:
        collateral_tokens = ['All'] + sorted(markets_df['collateral_token_symbol'].unique().tolist())
        selected_collateral_token = st.selectbox("Collateral Token", collateral_tokens)

    with col3:
        min_supply = st.number_input("Min Total Supply ($)", min_value=0.0, value=0.0, step=10000.0)

    # Apply filters
    filtered_df = markets_df.copy()
    if selected_loan_token != 'All':
        filtered_df = filtered_df[filtered_df['loan_token_symbol'] == selected_loan_token]
    if selected_collateral_token != 'All':
        filtered_df = filtered_df[filtered_df['collateral_token_symbol'] == selected_collateral_token]
    filtered_df = filtered_df[filtered_df['total_supply_assets'] >= min_supply]

    st.markdown(f"**Showing {len(filtered_df)} markets**")

    st.markdown("---")

    # Key metrics for filtered data
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Markets", len(filtered_df))

    with col2:
        total_supply = filtered_df['total_supply_assets'].sum()
        st.metric("Total Supply", f"${total_supply:,.0f}")

    with col3:
        total_borrow = filtered_df['total_borrow_assets'].sum()
        st.metric("Total Borrow", f"${total_borrow:,.0f}")

    with col4:
        avg_util = (total_borrow / total_supply * 100) if total_supply > 0 else 0
        st.metric("Avg Utilization", f"{avg_util:.1f}%")

    st.markdown("---")

    # Visualizations
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Supply vs Borrow")
        fig = px.scatter(
            filtered_df,
            x='total_supply_assets',
            y='total_borrow_assets',
            color='utilization',
            hover_data=['market_name', 'loan_token_symbol'],
            title="Supply vs Borrow Relationship",
            labels={'total_supply_assets': 'Total Supply ($)', 'total_borrow_assets': 'Total Borrow ($)'}
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Utilization by Market")
        top_util = filtered_df.nlargest(15, 'utilization')
        fig = px.bar(
            top_util,
            x='market_name',
            y='utilization',
            color='utilization',
            title="Top 15 Markets by Utilization",
            labels={'utilization': 'Utilization (%)', 'market_name': 'Market'}
        )
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

    # Data table
    st.subheader("📋 Market Details")

    display_df = filtered_df[[
        'market_name', 'loan_token_symbol', 'collateral_token_symbol',
        'total_supply_assets', 'total_borrow_assets', 'utilization', 'available_liquidity'
    ]].copy()

    display_df.columns = ['Market', 'Loan Token', 'Collateral', 'Total Supply',
                          'Total Borrow', 'Utilization %', 'Available Liquidity']

    # Format numbers
    display_df['Total Supply'] = display_df['Total Supply'].apply(lambda x: f"${x:,.2f}")
    display_df['Total Borrow'] = display_df['Total Borrow'].apply(lambda x: f"${x:,.2f}")
    display_df['Utilization %'] = display_df['Utilization %'].apply(lambda x: f"{x:.2f}%")
    display_df['Available Liquidity'] = display_df['Available Liquidity'].apply(lambda x: f"${x:,.2f}")

    st.dataframe(display_df, use_container_width=True, height=400)

    # Download button
    csv = filtered_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Market Data (CSV)",
        data=csv,
        file_name=f"morpho_markets_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv"
    )

# ============================================================================
# PAGE: VAULTS
# ============================================================================

def page_vaults(data, enhanced_fetcher):
    """Vaults analysis page with curator information"""

    st.markdown('<p class="main-header">🏦 Vaults Analysis</p>', unsafe_allow_html=True)

    if data['vaults'].empty:
        st.warning("No vault data available.")
        return

    vaults_df = data['vaults'].copy()
    positions_df = data['positions'].copy()

    # Rename 'address' to 'vault_address' to match positions_df
    vaults_df = vaults_df.rename(columns={'address': 'vault_address'})

    # Aggregate position data per vault
    vault_stats = positions_df.groupby('vault_address').agg({
        'supply_assets': 'sum',
        'borrow_assets': 'sum',
        'vault_name': 'first'
    }).reset_index()

    # Merge with vaults
    vaults_df = vaults_df.merge(vault_stats, on='vault_address', how='left')
    vaults_df['supply_assets'] = vaults_df['supply_assets'].fillna(0)
    vaults_df['borrow_assets'] = vaults_df['borrow_assets'].fillna(0)

    # Filters
    st.subheader("🔍 Filters")
    col1, col2, col3 = st.columns(3)

    with col1:
        min_supply = st.number_input("Min Total Supply ($)", min_value=0.0, value=0.0, step=10000.0, key='vault_min_supply')

    with col2:
        min_markets = st.number_input("Min # of Markets", min_value=0, value=0, step=1)

    with col3:
        vault_names = ['All'] + sorted([v for v in vaults_df['vault_name'].unique() if pd.notna(v)])
        selected_vault = st.selectbox("Vault Name", vault_names)

    # Apply filters
    filtered_df = vaults_df.copy()
    filtered_df = filtered_df[filtered_df['supply_assets'] >= min_supply]
    filtered_df = filtered_df[(filtered_df['supply_queue_length'] + filtered_df['withdraw_queue_length']) >= min_markets]
    if selected_vault != 'All':
        filtered_df = filtered_df[filtered_df['vault_name'] == selected_vault]

    st.markdown(f"**Showing {len(filtered_df)} vaults**")

    st.markdown("---")

    # Key metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Active Vaults", len(filtered_df))

    with col2:
        total_supply = filtered_df['supply_assets'].sum()
        st.metric("Total Supply", f"${total_supply:,.0f}")

    with col3:
        avg_markets = filtered_df['supply_queue_length'].mean()
        st.metric("Avg Markets/Vault", f"{avg_markets:.1f}")

    with col4:
        total_positions = len(positions_df)
        st.metric("Total Positions", total_positions)

    st.markdown("---")

    # Visualizations
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Top 15 Vaults by Supply")
        top_vaults = filtered_df.nlargest(15, 'supply_assets')
        fig = px.bar(
            top_vaults,
            x='name',
            y='supply_assets',
            title="Largest Vaults by Total Supply",
            labels={'supply_assets': 'Total Supply ($)', 'name': 'Vault'}
        )
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Market Allocation Distribution")
        fig = px.histogram(
            filtered_df,
            x='supply_queue_length',
            nbins=20,
            title="Number of Markets per Vault",
            labels={'supply_queue_length': 'Number of Markets', 'count': 'Number of Vaults'}
        )
        st.plotly_chart(fig, use_container_width=True)

    # Vault details table
    st.subheader("📋 Vault Details")

    display_df = filtered_df[[
        'name', 'symbol', 'supply_queue_length', 'withdraw_queue_length',
        'supply_assets', 'borrow_assets'
    ]].copy()

    display_df.columns = ['Vault Name', 'Symbol', 'Supply Queue', 'Withdraw Queue',
                          'Total Supply', 'Total Borrow']

    # Format numbers
    display_df['Total Supply'] = display_df['Total Supply'].apply(lambda x: f"${x:,.2f}")
    display_df['Total Borrow'] = display_df['Total Borrow'].apply(lambda x: f"${x:,.2f}")

    st.dataframe(display_df, use_container_width=True, height=400)

    # Curator Details Section
    st.markdown("---")
    st.subheader("👤 Vault Curator & Governance Details")

    vault_options = filtered_df['name'].tolist()
    if vault_options:
        selected_vault_name = st.selectbox("Select a vault to view curator details", vault_options, key='curator_vault_select')

        if selected_vault_name:
            vault_row = filtered_df[filtered_df['name'] == selected_vault_name].iloc[0]
            vault_address = vault_row['vault_address']

            with st.spinner(f"Fetching curator details for {selected_vault_name}..."):
                curator_details = enhanced_fetcher.fetch_vault_curator_details(vault_address)

            if curator_details:
                state = curator_details.get('state', {})
                metadata = curator_details.get('metadata', {})

                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("#### Governance")
                    curator = state.get('curator', 'N/A')
                    owner = state.get('owner', 'N/A')
                    guardian = state.get('guardian', 'N/A')
                    timelock = state.get('timelock', 'N/A')

                    st.markdown(f"**Curator:**")
                    st.code(curator, language=None)
                    st.markdown(f"**Owner:**")
                    st.code(owner, language=None)
                    if guardian and guardian != '0x0000000000000000000000000000000000000000':
                        st.markdown(f"**Guardian:**")
                        st.code(guardian, language=None)
                    if timelock:
                        st.markdown(f"**Timelock:** {timelock} seconds")

                with col2:
                    st.markdown("#### Metadata")
                    description = metadata.get('description', 'No description available')
                    forum_link = metadata.get('forumLink', '')
                    image = metadata.get('image', '')

                    if image:
                        try:
                            st.image(image, width=100)
                        except:
                            pass

                    st.markdown(f"**Description:**")
                    st.markdown(description)

                    if forum_link:
                        st.markdown(f"**Forum:** [{forum_link}]({forum_link})")

            else:
                st.info("Curator details not available for this vault.")

# ============================================================================
# PAGE: CONCENTRATION ANALYSIS
# ============================================================================

def page_concentration(data):
    """Concentration analysis (HHI) page"""

    st.markdown('<p class="main-header">🎯 Concentration Analysis (HHI)</p>', unsafe_allow_html=True)

    if data['concentration'].empty:
        st.warning("No concentration data available.")
        return

    conc_df = data['concentration'].copy()

    # HHI explanation
    with st.expander("ℹ️ What is HHI?"):
        st.markdown("""
        **Herfindahl-Hirschman Index (HHI)** measures concentration/diversification:

        - **Formula**: HHI = Σ(market_share_i)²
        - **Range**: 0 (perfectly diversified) to 1 (100% in one market)
        - **Effective N = 1 / HHI**: Equivalent number of equal-sized positions

        **Interpretation:**
        - HHI > 0.5: 🔴 Highly concentrated (1-2 dominant positions)
        - HHI 0.25-0.5: 🟡 Moderately concentrated
        - HHI < 0.25: 🟢 Well diversified
        """)

    st.markdown("---")

    # Filters
    st.subheader("🔍 Filters")
    col1, col2, col3 = st.columns(3)

    with col1:
        hhi_range = st.slider("HHI Range", 0.0, 1.0, (0.0, 1.0), 0.01)

    with col2:
        min_markets = st.number_input("Min # of Markets", min_value=1, value=1, step=1, key='conc_min_markets')

    with col3:
        vault_names = ['All'] + sorted(conc_df['vault_name'].unique().tolist())
        selected_vault = st.selectbox("Vault Name", vault_names, key='conc_vault_select')

    # Apply filters
    filtered_df = conc_df.copy()
    filtered_df = filtered_df[
        (filtered_df['hhi'] >= hhi_range[0]) &
        (filtered_df['hhi'] <= hhi_range[1]) &
        (filtered_df['num_markets'] >= min_markets)
    ]
    if selected_vault != 'All':
        filtered_df = filtered_df[filtered_df['vault_name'] == selected_vault]

    st.markdown(f"**Showing {len(filtered_df)} vaults**")

    st.markdown("---")

    # Key metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        avg_hhi = filtered_df['hhi'].mean()
        st.metric("Average HHI", f"{avg_hhi:.4f}")

    with col2:
        avg_effective_n = filtered_df['effective_num_positions'].mean()
        st.metric("Avg Effective N", f"{avg_effective_n:.2f}")

    with col3:
        highly_concentrated = len(filtered_df[filtered_df['hhi'] > 0.5])
        st.metric("Highly Concentrated", highly_concentrated)

    with col4:
        well_diversified = len(filtered_df[filtered_df['hhi'] < 0.25])
        st.metric("Well Diversified", well_diversified)

    st.markdown("---")

    # Visualizations
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("HHI Distribution")
        fig = px.histogram(
            filtered_df,
            x='hhi',
            nbins=30,
            title="Vault Concentration Distribution",
            labels={'hhi': 'HHI Score', 'count': 'Number of Vaults'}
        )
        # Add colored zones
        fig.add_vline(x=0.25, line_dash="dash", line_color="green", annotation_text="Well Diversified")
        fig.add_vline(x=0.5, line_dash="dash", line_color="orange", annotation_text="Highly Concentrated")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("HHI vs Number of Markets")
        fig = px.scatter(
            filtered_df,
            x='num_markets',
            y='hhi',
            size='effective_num_positions',
            hover_data=['vault_name'],
            title="Concentration vs Market Count",
            labels={'num_markets': 'Number of Markets', 'hhi': 'HHI Score'}
        )
        fig.add_hline(y=0.5, line_dash="dash", line_color="orange")
        fig.add_hline(y=0.25, line_dash="dash", line_color="green")
        st.plotly_chart(fig, use_container_width=True)

    # Top/Bottom concentration
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🔴 Top 10 Most Concentrated Vaults")
        most_concentrated = filtered_df.nlargest(10, 'hhi')
        fig = px.bar(
            most_concentrated,
            x='vault_name',
            y='hhi',
            color='hhi',
            title="Highest HHI Scores",
            labels={'hhi': 'HHI Score', 'vault_name': 'Vault'}
        )
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("🟢 Top 10 Most Diversified Vaults")
        most_diversified = filtered_df.nsmallest(10, 'hhi')
        fig = px.bar(
            most_diversified,
            x='vault_name',
            y='effective_num_positions',
            color='effective_num_positions',
            title="Highest Effective Number of Positions",
            labels={'effective_num_positions': 'Effective N', 'vault_name': 'Vault'}
        )
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

    # Detailed table
    st.subheader("📋 Concentration Details")

    display_df = filtered_df[[
        'vault_name', 'num_markets', 'hhi', 'effective_num_positions'
    ]].copy()

    display_df.columns = ['Vault Name', '# Markets', 'HHI', 'Effective N']

    # Add interpretation column
    def interpret_hhi(hhi):
        if hhi > 0.5:
            return "🔴 Highly Concentrated"
        elif hhi > 0.25:
            return "🟡 Moderately Concentrated"
        else:
            return "🟢 Well Diversified"

    display_df['Interpretation'] = display_df['HHI'].apply(interpret_hhi)

    # Format numbers
    display_df['HHI'] = display_df['HHI'].apply(lambda x: f"{x:.4f}")
    display_df['Effective N'] = display_df['Effective N'].apply(lambda x: f"{x:.2f}")

    st.dataframe(display_df, use_container_width=True, height=400)

    # Download button
    csv = filtered_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Concentration Data (CSV)",
        data=csv,
        file_name=f"morpho_concentration_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv"
    )

# ============================================================================
# PAGE: LIQUIDITY ANALYSIS
# ============================================================================

def page_liquidity(data):
    """Liquidity analysis page"""

    st.markdown('<p class="main-header">💧 Liquidity Analysis</p>', unsafe_allow_html=True)

    if data['liquidity'].empty:
        st.warning("No liquidity data available.")
        return

    liq_df = data['liquidity'].copy()

    # Explanation
    with st.expander("ℹ️ Understanding Liquidity Analysis"):
        st.markdown("""
        **Liquidity Utilization** measures how much of a market's available liquidity each vault is using:

        - **Available Liquidity** = Total Supply - Total Borrow
        - **Utilization Ratio** = Vault Allocation / Available Liquidity

        **Risk Levels:**
        - >80%: 🔴 Critical - vault dominates market liquidity
        - 50-80%: 🟠 High - significant portion of market
        - 30-50%: 🟡 Moderate - material but manageable
        - <30%: 🟢 Low - adequate liquidity cushion
        """)

    st.markdown("---")

    # Filters
    st.subheader("🔍 Filters")
    col1, col2, col3 = st.columns(3)

    with col1:
        risk_level = st.selectbox(
            "Risk Level",
            ['All', 'Critical (>80%)', 'High (50-80%)', 'Moderate (30-50%)', 'Low (<30%)']
        )

    with col2:
        vault_names = ['All'] + sorted(liq_df['vault_name'].unique().tolist())
        selected_vault = st.selectbox("Vault Name", vault_names, key='liq_vault_select')

    with col3:
        min_allocation = st.number_input("Min Vault Allocation ($)", min_value=0.0, value=0.0, step=10000.0)

    # Apply filters
    filtered_df = liq_df.copy()

    if risk_level == 'Critical (>80%)':
        filtered_df = filtered_df[filtered_df['utilization_ratio'] > 0.8]
    elif risk_level == 'High (50-80%)':
        filtered_df = filtered_df[(filtered_df['utilization_ratio'] > 0.5) & (filtered_df['utilization_ratio'] <= 0.8)]
    elif risk_level == 'Moderate (30-50%)':
        filtered_df = filtered_df[(filtered_df['utilization_ratio'] > 0.3) & (filtered_df['utilization_ratio'] <= 0.5)]
    elif risk_level == 'Low (<30%)':
        filtered_df = filtered_df[filtered_df['utilization_ratio'] <= 0.3]

    if selected_vault != 'All':
        filtered_df = filtered_df[filtered_df['vault_name'] == selected_vault]

    filtered_df = filtered_df[filtered_df['vault_allocation'] >= min_allocation]

    st.markdown(f"**Showing {len(filtered_df)} positions**")

    st.markdown("---")

    # Key metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        critical = len(filtered_df[filtered_df['utilization_ratio'] > 0.8])
        st.metric("🔴 Critical Risk", critical)

    with col2:
        high = len(filtered_df[(filtered_df['utilization_ratio'] > 0.5) & (filtered_df['utilization_ratio'] <= 0.8)])
        st.metric("🟠 High Risk", high)

    with col3:
        moderate = len(filtered_df[(filtered_df['utilization_ratio'] > 0.3) & (filtered_df['utilization_ratio'] <= 0.5)])
        st.metric("🟡 Moderate Risk", moderate)

    with col4:
        low = len(filtered_df[filtered_df['utilization_ratio'] <= 0.3])
        st.metric("🟢 Low Risk", low)

    st.markdown("---")

    # Visualizations
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Utilization Distribution")
        fig = px.histogram(
            filtered_df,
            x='utilization_ratio',
            nbins=30,
            title="Liquidity Utilization Distribution",
            labels={'utilization_ratio': 'Utilization Ratio', 'count': 'Number of Positions'}
        )
        # Add risk zones
        fig.add_vline(x=0.3, line_dash="dash", line_color="green")
        fig.add_vline(x=0.5, line_dash="dash", line_color="orange")
        fig.add_vline(x=0.8, line_dash="dash", line_color="red")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Allocation vs Available Liquidity")
        fig = px.scatter(
            filtered_df,
            x='available_liquidity',
            y='vault_allocation',
            color='utilization_ratio',
            hover_data=['vault_name', 'market_name'],
            title="Vault Position Sizing",
            labels={'available_liquidity': 'Available Liquidity ($)', 'vault_allocation': 'Vault Allocation ($)'}
        )
        st.plotly_chart(fig, use_container_width=True)

    # High risk positions
    st.subheader("⚠️ Highest Risk Positions (Top 15)")
    high_risk = filtered_df.nlargest(15, 'utilization_ratio')

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name='Vault Allocation',
        x=high_risk['vault_name'] + ' - ' + high_risk['market_name'],
        y=high_risk['vault_allocation'],
        marker_color='lightblue'
    ))
    fig.add_trace(go.Bar(
        name='Available Liquidity',
        x=high_risk['vault_name'] + ' - ' + high_risk['market_name'],
        y=high_risk['available_liquidity'],
        marker_color='lightgreen'
    ))
    fig.update_layout(barmode='group', xaxis_tickangle=-45, height=400)
    st.plotly_chart(fig, use_container_width=True)

    # Detailed table
    st.subheader("📋 Liquidity Details")

    display_df = filtered_df[[
        'vault_name', 'market_name', 'vault_allocation',
        'available_liquidity', 'utilization_ratio', 'loan_token_symbol'
    ]].copy()

    display_df.columns = ['Vault', 'Market', 'Allocation', 'Available Liquidity', 'Utilization', 'Token']

    # Add risk level
    def get_risk_level(ratio):
        if ratio > 0.8:
            return "🔴 Critical"
        elif ratio > 0.5:
            return "🟠 High"
        elif ratio > 0.3:
            return "🟡 Moderate"
        else:
            return "🟢 Low"

    display_df['Risk Level'] = display_df['Utilization'].apply(get_risk_level)

    # Format numbers
    display_df['Allocation'] = display_df['Allocation'].apply(lambda x: f"${x:,.2f}")
    display_df['Available Liquidity'] = display_df['Available Liquidity'].apply(lambda x: f"${x:,.2f}")
    display_df['Utilization'] = display_df['Utilization'].apply(lambda x: f"{x:.2%}")

    st.dataframe(display_df, use_container_width=True, height=400)

    # Download button
    csv = filtered_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Liquidity Data (CSV)",
        data=csv,
        file_name=f"morpho_liquidity_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv"
    )

# ============================================================================
# PAGE: PUBLIC ALLOCATORS
# ============================================================================

def page_public_allocators(data):
    """Public allocators page"""

    st.markdown('<p class="main-header">🔄 Public Allocator Configuration</p>', unsafe_allow_html=True)

    if not data['public_allocators']:
        st.warning("No public allocator data available.")
        return

    # Convert to DataFrame
    allocators_list = []
    for vault_addr, config in data['public_allocators'].items():
        allocators_list.append({
            'vault_address': vault_addr,
            'fee': config['fee'],
            'num_flow_caps': len(config['flow_caps'])
        })

    alloc_df = pd.DataFrame(allocators_list)

    # Get vault names
    if not data['vaults'].empty:
        vault_names_map = dict(zip(data['vaults']['address'], data['vaults']['name']))
        alloc_df['vault_name'] = alloc_df['vault_address'].map(vault_names_map).fillna('Unknown')
    else:
        alloc_df['vault_name'] = 'Unknown'

    st.markdown("---")

    # Filters
    st.subheader("🔍 Filters")
    col1, col2 = st.columns(2)

    with col1:
        vault_names = ['All'] + sorted(alloc_df['vault_name'].unique().tolist())
        selected_vault = st.selectbox("Vault Name", vault_names, key='alloc_vault_select')

    with col2:
        min_flow_caps = st.number_input("Min # of Flow Caps", min_value=0, value=0, step=1)

    # Apply filters
    filtered_df = alloc_df.copy()
    if selected_vault != 'All':
        filtered_df = filtered_df[filtered_df['vault_name'] == selected_vault]
    filtered_df = filtered_df[filtered_df['num_flow_caps'] >= min_flow_caps]

    st.markdown(f"**Showing {len(filtered_df)} vaults with public allocators**")

    st.markdown("---")

    # Key metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Vaults with Allocators", len(filtered_df))

    with col2:
        total_flow_caps = filtered_df['num_flow_caps'].sum()
        st.metric("Total Flow Caps", total_flow_caps)

    with col3:
        avg_flow_caps = filtered_df['num_flow_caps'].mean()
        st.metric("Avg Flow Caps/Vault", f"{avg_flow_caps:.1f}")

    st.markdown("---")

    # Visualizations
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Flow Caps Distribution")
        fig = px.histogram(
            filtered_df,
            x='num_flow_caps',
            nbins=20,
            title="Number of Flow Caps per Vault",
            labels={'num_flow_caps': 'Number of Flow Caps', 'count': 'Number of Vaults'}
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Top 10 Vaults by Flow Caps")
        top_vaults = filtered_df.nlargest(10, 'num_flow_caps')
        fig = px.bar(
            top_vaults,
            x='vault_name',
            y='num_flow_caps',
            title="Vaults with Most Flow Caps",
            labels={'num_flow_caps': '# of Flow Caps', 'vault_name': 'Vault'}
        )
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

    # Detailed view
    st.subheader("📋 Flow Cap Details")

    # Select a vault to view details
    selected_vault_detail = st.selectbox(
        "Select Vault for Detailed Flow Caps",
        filtered_df['vault_name'].tolist(),
        key='vault_detail_select'
    )

    if selected_vault_detail:
        vault_addr = filtered_df[filtered_df['vault_name'] == selected_vault_detail]['vault_address'].iloc[0]
        config = data['public_allocators'].get(vault_addr)

        if config:
            st.markdown(f"**Vault:** {selected_vault_detail}")
            st.markdown(f"**Address:** `{vault_addr}`")
            st.markdown(f"**Fee:** {config['fee']}")
            st.markdown(f"**Number of Flow Caps:** {len(config['flow_caps'])}")

            if config['flow_caps']:
                # Create DataFrame for flow caps
                flow_caps_data = []
                for cap in config['flow_caps']:
                    # Get market name if available
                    market_name = cap['market_id'][:16] + "..."
                    if not data['markets'].empty:
                        market_row = data['markets'][data['markets']['market_id'] == cap['market_id']]
                        if not market_row.empty:
                            market_name = market_row.iloc[0]['market_name']

                    flow_caps_data.append({
                        'Market': market_name,
                        'Market ID': cap['market_id'],
                        'Max In': cap['maxIn'],
                        'Max Out': cap['maxOut'],
                        'Flow Type': 'Symmetric' if cap['maxIn'] == cap['maxOut'] else 'Asymmetric'
                    })

                caps_df = pd.DataFrame(flow_caps_data)

                # Format large numbers
                caps_df['Max In Formatted'] = caps_df['Max In'].apply(lambda x: f"{x:,}")
                caps_df['Max Out Formatted'] = caps_df['Max Out'].apply(lambda x: f"{x:,}")

                display_caps_df = caps_df[['Market', 'Max In Formatted', 'Max Out Formatted', 'Flow Type']]
                display_caps_df.columns = ['Market', 'Max In', 'Max Out', 'Flow Type']

                st.dataframe(display_caps_df, use_container_width=True, height=400)

                # Visualize max in vs max out
                st.subheader("Max In vs Max Out")
                fig = go.Figure()
                fig.add_trace(go.Bar(name='Max In', x=caps_df['Market'], y=caps_df['Max In']))
                fig.add_trace(go.Bar(name='Max Out', x=caps_df['Market'], y=caps_df['Max Out']))
                fig.update_layout(barmode='group', xaxis_tickangle=-45, height=400)
                st.plotly_chart(fig, use_container_width=True)

                # Identify asymmetric caps
                asymmetric = caps_df[caps_df['Flow Type'] == 'Asymmetric']
                if not asymmetric.empty:
                    st.warning(f"⚠️ {len(asymmetric)} markets have asymmetric flow caps")

    # Summary table
    st.subheader("📋 Allocator Summary")

    display_df = filtered_df[['vault_name', 'fee', 'num_flow_caps']].copy()
    display_df.columns = ['Vault Name', 'Fee', '# of Flow Caps']

    st.dataframe(display_df, use_container_width=True, height=400)

# ============================================================================
# MAIN APP
# ============================================================================

def main():
    """Main application entry point"""

    # Load data
    with st.spinner("Loading Morpho data... This may take a minute on first load."):
        data = load_morpho_data()

    # Get enhanced fetcher
    enhanced_fetcher = get_enhanced_fetcher()

    # Render sidebar and get selected page
    page = render_sidebar(data)

    # Render selected page
    if page == "🏠 Overview":
        page_overview(data)
    elif page == "📈 Markets":
        page_markets(data)
    elif page == "🏦 Vaults":
        page_vaults(data, enhanced_fetcher)
    elif page == "🎯 Concentration":
        page_concentration(data)
    elif page == "💧 Liquidity":
        page_liquidity(data)
    elif page == "🔄 Public Allocators":
        page_public_allocators(data)
    elif page == "🔬 Market Deep Dive":
        render_market_deep_dive(data, enhanced_fetcher)
    elif page == "🛡️ Liquidity Buffer":
        render_liquidity_buffer(data, enhanced_fetcher)

if __name__ == "__main__":
    main()
