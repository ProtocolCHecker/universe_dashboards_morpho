"""
Market Deep Dive Page
Comprehensive analysis for a single market including:
- Historical liquidity
- Historical utilization
- Historical APR
- Supply & borrow positions
- IRM analysis
- Oracle details
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import time


def render_market_deep_dive(data, enhanced_fetcher):
    """Render the Market Deep Dive page"""

    st.markdown('<p class="main-header">🔬 Market Deep Dive</p>', unsafe_allow_html=True)

    if data['markets'].empty:
        st.warning("No market data available.")
        return

    markets_df = data['markets']

    # Market selector
    st.subheader("📍 Select Market")
    col1, col2 = st.columns([3, 1])

    with col1:
        # Create market options
        market_options = {}
        for idx, row in markets_df.iterrows():
            market_name = f"{row['collateral_token_symbol']}/{row['loan_token_symbol']}"
            display_name = f"{market_name} - Supply: ${row['total_supply_assets']:,.0f}"
            market_options[display_name] = row['market_id']

        selected_display = st.selectbox(
            "Choose a market to analyze",
            list(market_options.keys())
        )

        if not selected_display:
            st.info("Please select a market to begin analysis.")
            return

        selected_market_id = market_options[selected_display]

    with col2:
        # Time range selector for historical data
        time_range = st.selectbox(
            "Time Range",
            ["7 Days", "30 Days", "90 Days", "1 Year", "All Time"],
            index=1  # Default to 30 days
        )

    # Map time range to timestamps and interval
    time_mapping = {
        "7 Days": (7, "HOUR"),
        "30 Days": (30, "DAY"),
        "90 Days": (90, "DAY"),
        "1 Year": (365, "DAY"),
        "All Time": (730, "WEEK")  # ~2 years
    }

    days, interval = time_mapping[time_range]
    end_timestamp = int(time.time())
    start_timestamp = end_timestamp - (days * 24 * 60 * 60)

    st.markdown("---")

    # Get selected market details
    market_row = markets_df[markets_df['market_id'] == selected_market_id].iloc[0]
    market_name = f"{market_row['collateral_token_symbol']}/{market_row['loan_token_symbol']}"

    # Display current market stats
    st.subheader(f"📊 Current Market Stats: {market_name}")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Supply", f"${market_row['total_supply_assets']:,.0f}")

    with col2:
        st.metric("Total Borrow", f"${market_row['total_borrow_assets']:,.0f}")

    with col3:
        utilization = (market_row['total_borrow_assets'] / market_row['total_supply_assets'] * 100) if market_row['total_supply_assets'] > 0 else 0
        st.metric("Utilization", f"{utilization:.2f}%")

    with col4:
        available = market_row['total_supply_assets'] - market_row['total_borrow_assets']
        st.metric("Available Liquidity", f"${available:,.0f}")

    st.markdown("---")

    # Create tabs for different analyses
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📈 Historical Liquidity",
        "📊 Historical Utilization",
        "💰 Historical APR",
        "👥 Positions",
        "⚙️ IRM Analysis",
        "🔮 Oracle Details"
    ])

    # ========================================================================
    # TAB 1: Historical Liquidity
    # ========================================================================
    with tab1:
        st.subheader("Historical Liquidity Analysis")

        with st.spinner("Fetching historical liquidity data..."):
            hist_state = enhanced_fetcher.fetch_market_historical_state(
                selected_market_id,
                interval=interval,
                start_timestamp=start_timestamp,
                end_timestamp=end_timestamp
            )

        if hist_state and "historicalState" in hist_state:
            hist_data = hist_state["historicalState"]

            supply_data = hist_data.get("supplyAssetsUsd", [])
            borrow_data = hist_data.get("borrowAssetsUsd", [])

            if supply_data and borrow_data:
                # Create DataFrame
                df_supply = pd.DataFrame(supply_data)
                df_supply['timestamp'] = pd.to_datetime(df_supply['x'], unit='s')
                df_supply['Supply (USD)'] = df_supply['y'].astype(float)

                df_borrow = pd.DataFrame(borrow_data)
                df_borrow['timestamp'] = pd.to_datetime(df_borrow['x'], unit='s')
                df_borrow['Borrow (USD)'] = df_borrow['y'].astype(float)

                # Merge
                df_merged = pd.merge(df_supply[['timestamp', 'Supply (USD)']],
                                    df_borrow[['timestamp', 'Borrow (USD)']],
                                    on='timestamp', how='outer')
                df_merged['Available Liquidity'] = df_merged['Supply (USD)'] - df_merged['Borrow (USD)']

                # Plot
                fig = go.Figure()

                fig.add_trace(go.Scatter(
                    x=df_merged['timestamp'],
                    y=df_merged['Supply (USD)'],
                    name='Total Supply',
                    line=dict(color='#2ecc71', width=2)
                ))

                fig.add_trace(go.Scatter(
                    x=df_merged['timestamp'],
                    y=df_merged['Borrow (USD)'],
                    name='Total Borrow',
                    line=dict(color='#e74c3c', width=2)
                ))

                fig.add_trace(go.Scatter(
                    x=df_merged['timestamp'],
                    y=df_merged['Available Liquidity'],
                    name='Available Liquidity',
                    line=dict(color='#3498db', width=2, dash='dot')
                ))

                fig.update_layout(
                    title=f"Liquidity Over Time - {market_name}",
                    xaxis_title="Date",
                    yaxis_title="USD Value",
                    hovermode='x unified',
                    height=500
                )

                st.plotly_chart(fig, use_container_width=True)

                # Summary stats
                col1, col2, col3 = st.columns(3)
                with col1:
                    avg_supply = df_merged['Supply (USD)'].mean()
                    st.metric("Avg Supply", f"${avg_supply:,.0f}")
                with col2:
                    avg_borrow = df_merged['Borrow (USD)'].mean()
                    st.metric("Avg Borrow", f"${avg_borrow:,.0f}")
                with col3:
                    avg_available = df_merged['Available Liquidity'].mean()
                    st.metric("Avg Available", f"${avg_available:,.0f}")

            else:
                st.info("No historical liquidity data available for this market.")
        else:
            st.warning("Could not fetch historical liquidity data. The market may be too new or data is unavailable.")

    # ========================================================================
    # TAB 2: Historical Utilization
    # ========================================================================
    with tab2:
        st.subheader("Historical Utilization Rate")

        if hist_state and "historicalState" in hist_state:
            hist_data = hist_state["historicalState"]

            supply_data = hist_data.get("supplyAssetsUsd", [])
            borrow_data = hist_data.get("borrowAssetsUsd", [])

            if supply_data and borrow_data:
                # Calculate utilization
                df_supply = pd.DataFrame(supply_data)
                df_supply['timestamp'] = pd.to_datetime(df_supply['x'], unit='s')
                df_supply['supply'] = df_supply['y'].astype(float)

                df_borrow = pd.DataFrame(borrow_data)
                df_borrow['timestamp'] = pd.to_datetime(df_borrow['x'], unit='s')
                df_borrow['borrow'] = df_borrow['y'].astype(float)

                df_util = pd.merge(df_supply, df_borrow, on='timestamp', how='outer')
                df_util['Utilization (%)'] = (df_util['borrow'] / df_util['supply'] * 100).fillna(0)

                # Plot
                fig = go.Figure()

                fig.add_trace(go.Scatter(
                    x=df_util['timestamp'],
                    y=df_util['Utilization (%)'],
                    name='Utilization Rate',
                    line=dict(color='#9b59b6', width=2),
                    fill='tozeroy',
                    fillcolor='rgba(155, 89, 182, 0.2)'
                ))

                # Add risk zones
                fig.add_hline(y=50, line_dash="dash", line_color="green",
                             annotation_text="Healthy (<50%)", annotation_position="right")
                fig.add_hline(y=80, line_dash="dash", line_color="orange",
                             annotation_text="Elevated (>80%)", annotation_position="right")
                fig.add_hline(y=95, line_dash="dash", line_color="red",
                             annotation_text="Critical (>95%)", annotation_position="right")

                fig.update_layout(
                    title=f"Utilization Rate Over Time - {market_name}",
                    xaxis_title="Date",
                    yaxis_title="Utilization (%)",
                    hovermode='x unified',
                    height=500
                )

                st.plotly_chart(fig, use_container_width=True)

                # Summary stats
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    avg_util = df_util['Utilization (%)'].mean()
                    st.metric("Avg Utilization", f"{avg_util:.2f}%")
                with col2:
                    max_util = df_util['Utilization (%)'].max()
                    st.metric("Max Utilization", f"{max_util:.2f}%")
                with col3:
                    min_util = df_util['Utilization (%)'].min()
                    st.metric("Min Utilization", f"{min_util:.2f}%")
                with col4:
                    high_util_pct = (df_util['Utilization (%)'] > 80).sum() / len(df_util) * 100
                    st.metric("Time >80%", f"{high_util_pct:.1f}%")

            else:
                st.info("No historical utilization data available.")
        else:
            st.warning("Could not fetch historical data.")

    # ========================================================================
    # TAB 3: Historical APR
    # ========================================================================
    with tab3:
        st.subheader("Historical APY/APR Analysis")

        with st.spinner("Fetching historical APY data..."):
            hist_apy = enhanced_fetcher.fetch_market_historical_apy(
                selected_market_id,
                interval=interval,
                start_timestamp=start_timestamp,
                end_timestamp=end_timestamp
            )

        if hist_apy and "historicalState" in hist_apy:
            hist_data = hist_apy["historicalState"]

            supply_apy_data = hist_data.get("supplyApy", [])
            borrow_apy_data = hist_data.get("borrowApy", [])

            if supply_apy_data and borrow_apy_data:
                # Create DataFrames
                df_supply_apy = pd.DataFrame(supply_apy_data)
                df_supply_apy['timestamp'] = pd.to_datetime(df_supply_apy['x'], unit='s')
                df_supply_apy['Supply APY (%)'] = df_supply_apy['y'].astype(float) * 100

                df_borrow_apy = pd.DataFrame(borrow_apy_data)
                df_borrow_apy['timestamp'] = pd.to_datetime(df_borrow_apy['x'], unit='s')
                df_borrow_apy['Borrow APY (%)'] = df_borrow_apy['y'].astype(float) * 100

                # Merge
                df_apy = pd.merge(df_supply_apy[['timestamp', 'Supply APY (%)']],
                                 df_borrow_apy[['timestamp', 'Borrow APY (%)']],
                                 on='timestamp', how='outer')

                # Plot
                fig = make_subplots(specs=[[{"secondary_y": False}]])

                fig.add_trace(go.Scatter(
                    x=df_apy['timestamp'],
                    y=df_apy['Supply APY (%)'],
                    name='Supply APY',
                    line=dict(color='#2ecc71', width=2)
                ))

                fig.add_trace(go.Scatter(
                    x=df_apy['timestamp'],
                    y=df_apy['Borrow APY (%)'],
                    name='Borrow APY',
                    line=dict(color='#e74c3c', width=2)
                ))

                fig.update_layout(
                    title=f"APY Over Time - {market_name}",
                    xaxis_title="Date",
                    yaxis_title="APY (%)",
                    hovermode='x unified',
                    height=500
                )

                st.plotly_chart(fig, use_container_width=True)

                # Show current rewards if available
                if "state" in hist_apy:
                    state = hist_apy["state"]
                    rewards = state.get("rewards")

                    if rewards:
                        st.subheader("💎 Current Reward Incentives")

                        for reward in rewards:
                            asset = reward.get("asset", {})
                            supply_apr = reward.get("supplyApr", 0)
                            borrow_apr = reward.get("borrowApr", 0)

                            if supply_apr or borrow_apr:
                                st.markdown(f"**Reward Token:** {asset.get('symbol', 'Unknown')}")
                                col1, col2 = st.columns(2)
                                with col1:
                                    if supply_apr:
                                        st.metric("Supply Reward APR", f"{supply_apr * 100:.2f}%")
                                with col2:
                                    if borrow_apr:
                                        st.metric("Borrow Reward APR", f"{borrow_apr * 100:.2f}%")

                # Summary stats
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    avg_supply_apy = df_apy['Supply APY (%)'].mean()
                    st.metric("Avg Supply APY", f"{avg_supply_apy:.2f}%")
                with col2:
                    avg_borrow_apy = df_apy['Borrow APY (%)'].mean()
                    st.metric("Avg Borrow APY", f"{avg_borrow_apy:.2f}%")
                with col3:
                    max_supply_apy = df_apy['Supply APY (%)'].max()
                    st.metric("Max Supply APY", f"{max_supply_apy:.2f}%")
                with col4:
                    max_borrow_apy = df_apy['Borrow APY (%)'].max()
                    st.metric("Max Borrow APY", f"{max_borrow_apy:.2f}%")

            else:
                st.info("No historical APY data available.")
        else:
            st.warning("Could not fetch historical APY data.")

    # ========================================================================
    # TAB 4: Supply & Borrow Positions
    # ========================================================================
    with tab4:
        st.subheader("Supply & Borrow Position Analysis")

        with st.spinner("Fetching market positions..."):
            positions = enhanced_fetcher.fetch_market_positions(selected_market_id, first=100)

        if positions:
            # Extract state data from positions
            positions_data = []
            for pos in positions:
                user_addr = pos.get('user', {}).get('address', '')
                state = pos.get('state', {})
                positions_data.append({
                    'user_address': user_addr,
                    'supplyAssetsUsd': float(state.get('supplyAssetsUsd', 0)),
                    'borrowAssetsUsd': float(state.get('borrowAssetsUsd', 0)),
                    'collateralUsd': float(state.get('collateralUsd', 0))
                })

            df_positions = pd.DataFrame(positions_data)

            # Separate supply and borrow positions
            supply_positions = df_positions[df_positions['supplyAssetsUsd'] > 0].copy()
            borrow_positions = df_positions[df_positions['borrowAssetsUsd'] > 0].copy()

            # Summary metrics
            st.info(f"📊 Showing top 100 positions. Total supply shown: ${df_positions['supplyAssetsUsd'].sum():,.2f} | Total borrow shown: ${df_positions['borrowAssetsUsd'].sum():,.2f}")

            col1, col2 = st.columns(2)

            with col1:
                st.markdown("### 💰 Top Suppliers (from Top 100 Positions)")
                if not supply_positions.empty:
                    supply_positions = supply_positions.sort_values('supplyAssetsUsd', ascending=False).head(20)

                    # Display table
                    display_supply = supply_positions[['user_address', 'supplyAssetsUsd']].copy()
                    display_supply.columns = ['Address', 'Supply (USD)']
                    display_supply['Address'] = display_supply['Address'].apply(lambda x: f"{x[:6]}...{x[-4:]}")
                    display_supply['Supply (USD)'] = display_supply['Supply (USD)'].apply(lambda x: f"${x:,.2f}")

                    st.dataframe(display_supply, use_container_width=True, height=400)

                    # Concentration within top 100
                    top5_supply = supply_positions.head(5)['supplyAssetsUsd'].sum()
                    top100_supply_total = df_positions['supplyAssetsUsd'].sum()
                    concentration = (top5_supply / top100_supply_total * 100) if top100_supply_total > 0 else 0

                    st.metric("Top 5 Concentration (of Top 100)", f"{concentration:.2f}%")
                else:
                    st.info("No supply positions found.")

            with col2:
                st.markdown("### 📉 Top Borrowers (from Top 100 Positions)")
                if not borrow_positions.empty:
                    borrow_positions = borrow_positions.sort_values('borrowAssetsUsd', ascending=False).head(20)

                    # Display table
                    display_borrow = borrow_positions[['user_address', 'borrowAssetsUsd']].copy()
                    display_borrow.columns = ['Address', 'Borrow (USD)']
                    display_borrow['Address'] = display_borrow['Address'].apply(lambda x: f"{x[:6]}...{x[-4:]}")
                    display_borrow['Borrow (USD)'] = display_borrow['Borrow (USD)'].apply(lambda x: f"${x:,.2f}")

                    st.dataframe(display_borrow, use_container_width=True, height=400)

                    # Concentration within top 100
                    top5_borrow = borrow_positions.head(5)['borrowAssetsUsd'].sum()
                    top100_borrow_total = df_positions['borrowAssetsUsd'].sum()
                    concentration = (top5_borrow / top100_borrow_total * 100) if top100_borrow_total > 0 else 0

                    st.metric("Top 5 Concentration (of Top 100)", f"{concentration:.2f}%")
                else:
                    st.info("No borrow positions found.")

        else:
            st.warning("Could not fetch position data.")

    # ========================================================================
    # TAB 5: IRM Analysis
    # ========================================================================
    with tab5:
        st.subheader("Interest Rate Manager Analysis")

        with st.spinner("Fetching IRM details..."):
            irm_details = enhanced_fetcher.fetch_market_irm_details(selected_market_id)
            irm_curve = enhanced_fetcher.fetch_market_irm_curve(selected_market_id)

        if irm_details:
            # Display IRM parameters
            col1, col2, col3 = st.columns(3)

            with col1:
                irm_address = irm_details.get('irmAddress', 'N/A')
                st.markdown(f"**IRM Address:**")
                st.code(irm_address, language=None)

            with col2:
                lltv_raw = float(irm_details.get('lltv', 0))
                lltv = lltv_raw / (10 ** 18)  # Normalize by 10^18
                st.metric("LLTV", f"{lltv * 100:.2f}%")

            with col3:
                creation_ts = irm_details.get('creationTimestamp')
                if creation_ts:
                    creation_date = datetime.fromtimestamp(creation_ts).strftime('%Y-%m-%d')
                    st.metric("Market Created", creation_date)

            st.markdown("---")

            # Display current IRM state (curve data not available from API)
            if irm_curve:
                st.markdown("### 📊 Current Interest Rate State")

                state = irm_curve.get('state', {})
                current_util = float(state.get('utilization', 0)) * 100
                current_supply_apy = float(state.get('supplyApy', 0)) * 100
                current_borrow_apy = float(state.get('borrowApy', 0)) * 100
                rate_at_target = float(state.get('rateAtUTarget', 0)) * 100

                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("Current Utilization", f"{current_util:.2f}%")

                with col2:
                    st.metric("Current Supply APY", f"{current_supply_apy:.2f}%")

                with col3:
                    st.metric("Current Borrow APY", f"{current_borrow_apy:.2f}%")

                with col4:
                    st.metric("Rate at Target", f"{rate_at_target:.2f}%")

                st.info("💡 The IRM determines how interest rates adjust based on market utilization.")
            else:
                st.info("IRM data not available.")

        else:
            st.warning("Could not fetch IRM details.")

    # ========================================================================
    # TAB 6: Oracle Details
    # ========================================================================
    with tab6:
        st.subheader("Oracle Configuration")

        with st.spinner("Fetching oracle details..."):
            oracle_details = enhanced_fetcher.fetch_market_oracle_details(selected_market_id)

        if oracle_details:
            oracle_address = oracle_details.get('oracleAddress', 'N/A')
            oracle = oracle_details.get('oracle', {})
            oracle_type = oracle.get('type', 'Unknown')
            oracle_data = oracle.get('data', {})

            st.markdown(f"**Oracle Address:**")
            st.code(oracle_address, language=None)

            st.markdown(f"**Oracle Type:** `{oracle_type}`")

            # Show creation info if available
            creation = oracle.get('creationEvent', {})
            if creation:
                col1, col2 = st.columns(2)
                with col1:
                    if 'timestamp' in creation:
                        created_date = datetime.fromtimestamp(creation['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
                        st.markdown(f"**Created:** {created_date}")
                with col2:
                    if 'blockNumber' in creation:
                        st.markdown(f"**Block:** {creation['blockNumber']}")

            st.markdown("---")

            # Handle Chainlink Oracle V2 details
            if oracle_data and ('baseFeedOne' in oracle_data or 'quoteFeedOne' in oracle_data):
                st.markdown("### 🔗 Chainlink Price Feeds")

                # Base feeds
                base_feed_one = oracle_data.get('baseFeedOne')
                base_feed_two = oracle_data.get('baseFeedTwo')

                if base_feed_one:
                    st.markdown("#### Base Feed 1")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.markdown(f"**Pair:** {base_feed_one.get('pair', 'N/A')}")
                    with col2:
                        st.markdown(f"**Vendor:** {base_feed_one.get('vendor', 'N/A')}")
                    with col3:
                        st.markdown(f"**Description:** {base_feed_one.get('description', 'N/A')}")

                    st.code(base_feed_one.get('address', 'N/A'), language=None)

                if base_feed_two:
                    st.markdown("#### Base Feed 2")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.markdown(f"**Pair:** {base_feed_two.get('pair', 'N/A')}")
                    with col2:
                        st.markdown(f"**Vendor:** {base_feed_two.get('vendor', 'N/A')}")
                    with col3:
                        st.markdown(f"**Description:** {base_feed_two.get('description', 'N/A')}")

                    st.code(base_feed_two.get('address', 'N/A'), language=None)

                # Quote feeds
                quote_feed_one = oracle_data.get('quoteFeedOne')
                quote_feed_two = oracle_data.get('quoteFeedTwo')

                if quote_feed_one:
                    st.markdown("#### Quote Feed 1")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.markdown(f"**Pair:** {quote_feed_one.get('pair', 'N/A')}")
                    with col2:
                        st.markdown(f"**Vendor:** {quote_feed_one.get('vendor', 'N/A')}")
                    with col3:
                        st.markdown(f"**Description:** {quote_feed_one.get('description', 'N/A')}")

                    st.code(quote_feed_one.get('address', 'N/A'), language=None)

                if quote_feed_two:
                    st.markdown("#### Quote Feed 2")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.markdown(f"**Pair:** {quote_feed_two.get('pair', 'N/A')}")
                    with col2:
                        st.markdown(f"**Vendor:** {quote_feed_two.get('vendor', 'N/A')}")
                    with col3:
                        st.markdown(f"**Description:** {quote_feed_two.get('description', 'N/A')}")

                    st.code(quote_feed_two.get('address', 'N/A'), language=None)

                st.info("💡 Chainlink oracles combine multiple price feeds to determine the collateral/loan asset price ratio.")

            else:
                st.info(f"Detailed feed information not available for {oracle_type} oracle type.")

        else:
            st.warning("Could not fetch oracle details.")
