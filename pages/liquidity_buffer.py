"""
Liquidity Buffer Analysis Page
Analyzes how much liquidity can be withdrawn before a target market is affected
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime


def render_liquidity_buffer(data, enhanced_fetcher):
    """Render the Liquidity Buffer Analysis page"""

    st.markdown('<p class="main-header">🛡️ Liquidity Buffer Analysis</p>', unsafe_allow_html=True)

    # Explanation
    with st.expander("ℹ️ What is Liquidity Buffer Analysis?"):
        st.markdown("""
        **Liquidity Buffer** measures how much liquidity can be withdrawn from a vault before a specific market is affected.

        **How it works:**
        - Each vault has a **withdraw queue** that determines the order markets are tapped for withdrawals
        - Position 0 is withdrawn first, then position 1, position 2, etc.
        - The **buffer** is all liquidity at positions BEFORE your target market
        - If your market is at position 0: **Critical Risk** (no buffer)
        - If your market is at position 5: Positions 0-4 act as a protective buffer

        **Risk Levels:**
        - 🔴 **Critical**: $0 buffer (market is first in withdraw queue)
        - 🟠 **Low**: < $1M buffer
        - 🟡 **Medium**: $1M - $10M buffer
        - 🟢 **Safe**: > $10M buffer

        **Example:**
        ```
        Vault: XYZ (Total: $10M)
        Withdraw Queue:
          [0] USDC/WETH:   $2M  ← Buffer
          [1] DAI/WSTETH:  $3M  ← Buffer
          [2] USDC/WBTC:   $1M  ← YOUR TARGET MARKET
          [3] ETH/USDC:    $4M

        Buffer = $2M + $3M = $5M (50% of vault)
        Risk Level: Medium
        ```
        This means $5M must be withdrawn before USDC/WBTC is touched.
        """)

    st.markdown("---")

    if data['markets'].empty:
        st.warning("No market data available.")
        return

    markets_df = data['markets']

    # Market selector
    st.subheader("🎯 Select Target Market")

    col1, col2 = st.columns(2)

    with col1:
        # Get unique loan tokens
        loan_tokens = sorted(markets_df['loan_token_symbol'].unique().tolist())
        selected_loan = st.selectbox("Loan Asset", loan_tokens, index=loan_tokens.index('USDC') if 'USDC' in loan_tokens else 0)

    with col2:
        # Filter collateral tokens based on selected loan
        available_markets = markets_df[markets_df['loan_token_symbol'] == selected_loan]
        collateral_tokens = sorted(available_markets['collateral_token_symbol'].unique().tolist())

        if collateral_tokens:
            selected_collateral = st.selectbox("Collateral Asset", collateral_tokens)
        else:
            st.warning(f"No markets found for {selected_loan}")
            return

    target_market_name = f"{selected_collateral}/{selected_loan}"

    # Find target market
    target_market = markets_df[
        (markets_df['loan_token_symbol'] == selected_loan) &
        (markets_df['collateral_token_symbol'] == selected_collateral)
    ]

    if target_market.empty:
        st.warning(f"Market {target_market_name} not found.")
        return

    # Display target market info
    st.markdown(f"### 📊 Target Market: {target_market_name}")
    st.markdown("---")

    # Run buffer analysis
    if st.button("🔍 Run Buffer Analysis", type="primary", use_container_width=True):

        with st.spinner(f"Analyzing liquidity buffer for {target_market_name} across top 100 vaults..."):
            # Don't pass vault_addresses - let the fetcher get top 100 by TVL from GraphQL
            # This matches the TypeScript implementation which fetches fresh sorted vaults

            try:
                buffer_analysis = enhanced_fetcher.calculate_liquidity_buffer(
                    target_loan=selected_loan,
                    target_collateral=selected_collateral,
                    vault_addresses=None  # Fetch top 100 by TVL (matches TypeScript)
                )

                results = buffer_analysis.get('results', [])
                summary = buffer_analysis.get('summary', {})

                if not results:
                    st.warning(f"No vaults found with {target_market_name} in their withdraw queue.")
                    return

                # Store results in session state
                st.session_state['buffer_results'] = results
                st.session_state['buffer_summary'] = summary
                st.session_state['target_market_name'] = target_market_name

            except Exception as e:
                st.error(f"Error running buffer analysis: {e}")
                return

    # Display results if available
    if 'buffer_results' in st.session_state and st.session_state.get('target_market_name') == target_market_name:
        results = st.session_state['buffer_results']
        summary = st.session_state['buffer_summary']

        st.success(f"✓ Analysis complete! Found {summary['total_vaults']} vaults with {target_market_name}")

        st.markdown("---")

        # Summary metrics
        st.subheader("📈 Summary Statistics")

        col1, col2, col3, col4, col5 = st.columns(5)

        with col1:
            st.metric("Total Vaults", summary['total_vaults'])

        with col2:
            st.metric("Total Buffer", f"${summary['total_buffer']:,.0f}")

        with col3:
            st.metric("Total Target Supply", f"${summary['total_target_supply']:,.0f}")

        with col4:
            st.metric("Avg Buffer %", f"{summary['avg_buffer_pct']:.2f}%")

        with col5:
            weighted_avg_position = sum(r.target_position * r.target_market_supply for r in results) / summary['total_target_supply'] if summary['total_target_supply'] > 0 else 0
            st.metric("Avg Queue Position", f"{weighted_avg_position:.1f}")

        st.markdown("---")

        # Risk distribution
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("🎨 Risk Distribution")

            risk_data = pd.DataFrame({
                'Risk Level': ['Critical', 'Low', 'Medium', 'Safe'],
                'Count': [
                    summary['critical_count'],
                    summary['low_count'],
                    summary['medium_count'],
                    summary['safe_count']
                ],
                'Color': ['#e74c3c', '#f39c12', '#f1c40f', '#2ecc71']
            })

            fig = px.pie(
                risk_data,
                values='Count',
                names='Risk Level',
                color='Risk Level',
                color_discrete_map={
                    'Critical': '#e74c3c',
                    'Low': '#f39c12',
                    'Medium': '#f1c40f',
                    'Safe': '#2ecc71'
                },
                title="Vaults by Risk Level"
            )

            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("📊 Top 10 Vaults by Buffer")

            top_10 = results[:10]
            df_top10 = pd.DataFrame([
                {
                    'Vault': r.vault_symbol,
                    'Buffer (USD)': r.buffer_usd
                }
                for r in top_10
            ])

            fig = px.bar(
                df_top10,
                x='Vault',
                y='Buffer (USD)',
                color='Buffer (USD)',
                color_continuous_scale='Viridis',
                title="Highest Buffer Protection"
            )

            fig.update_layout(xaxis_tickangle=-45)

            st.plotly_chart(fig, use_container_width=True)

        st.markdown("---")

        # Detailed results table
        st.subheader("📋 Detailed Buffer Analysis")

        # Create DataFrame
        results_data = []
        for r in results:
            risk_emoji = {
                'critical': '🔴',
                'low': '🟠',
                'medium': '🟡',
                'safe': '🟢'
            }

            results_data.append({
                'Vault': r.vault_name,
                'Symbol': r.vault_symbol,
                'Total Assets': r.total_assets_usd,
                'Queue Position': r.target_position,
                'Target Supply': r.target_market_supply,
                'Buffer USD': r.buffer_usd,
                'Buffer %': r.buffer_percentage,
                'Risk': f"{risk_emoji.get(r.risk_level, '')} {r.risk_level.title()}",
                'Markets Before': len(r.markets_before)
            })

        df_results = pd.DataFrame(results_data)

        # Format display
        display_df = df_results.copy()
        display_df['Total Assets'] = display_df['Total Assets'].apply(lambda x: f"${x:,.0f}")
        display_df['Target Supply'] = display_df['Target Supply'].apply(lambda x: f"${x:,.0f}")
        display_df['Buffer USD'] = display_df['Buffer USD'].apply(lambda x: f"${x:,.0f}")
        display_df['Buffer %'] = display_df['Buffer %'].apply(lambda x: f"{x:.2f}%")

        st.dataframe(display_df, use_container_width=True, height=500)

        # Download button
        csv = df_results.to_csv(index=False)
        st.download_button(
            label="📥 Download Buffer Analysis (CSV)",
            data=csv,
            file_name=f"liquidity_buffer_{target_market_name.replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

        st.markdown("---")

        # Critical risk warnings
        critical_vaults = [r for r in results if r.risk_level == 'critical']

        if critical_vaults:
            st.warning(f"⚠️ **{len(critical_vaults)} vaults have CRITICAL risk** (market is first in withdraw queue)")

            with st.expander(f"View {len(critical_vaults)} Critical Risk Vaults"):
                for vault in critical_vaults:
                    st.markdown(f"- **{vault.vault_name}** ({vault.vault_symbol}): ${vault.target_market_supply:,.0f} at position 0")

        # Expandable details for selected vault
        st.markdown("---")
        st.subheader("🔍 Vault Details Explorer")

        vault_names = [r.vault_name for r in results]
        selected_vault_name = st.selectbox("Select a vault to view detailed buffer breakdown", vault_names)

        if selected_vault_name:
            selected_result = next(r for r in results if r.vault_name == selected_vault_name)

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Vault Symbol", selected_result.vault_symbol)
                st.metric("Total Assets", f"${selected_result.total_assets_usd:,.0f}")

            with col2:
                st.metric("Target Position", selected_result.target_position)
                st.metric("Target Supply", f"${selected_result.target_market_supply:,.0f}")

            with col3:
                st.metric("Buffer Amount", f"${selected_result.buffer_usd:,.0f}")
                st.metric("Buffer %", f"{selected_result.buffer_percentage:.2f}%")

            if selected_result.markets_before:
                st.markdown("#### Markets Providing Buffer Protection")

                buffer_markets = pd.DataFrame(selected_result.markets_before)
                buffer_markets = buffer_markets.sort_values('position')

                # Format
                buffer_markets['Position'] = buffer_markets['position']
                buffer_markets['Market'] = buffer_markets['market']
                buffer_markets['Supply USD'] = buffer_markets['supply_usd'].apply(lambda x: f"${x:,.0f}")

                st.dataframe(buffer_markets[['Position', 'Market', 'Supply USD']], use_container_width=True)

                # Waterfall chart
                fig = go.Figure(go.Waterfall(
                    name="Buffer Buildup",
                    orientation="v",
                    measure=["relative"] * len(buffer_markets) + ["total"],
                    x=[f"[{row['position']}] {row['market']}" for _, row in buffer_markets.iterrows()] + ["Total Buffer"],
                    y=list(buffer_markets['supply_usd']) + [0],
                    text=[f"${x:,.0f}" for x in buffer_markets['supply_usd']] + [f"${selected_result.buffer_usd:,.0f}"],
                    textposition="outside",
                    connector={"line": {"color": "rgb(63, 63, 63)"}}
                ))

                fig.update_layout(
                    title=f"Buffer Accumulation for {selected_result.vault_name}",
                    showlegend=False,
                    height=500
                )

                st.plotly_chart(fig, use_container_width=True)

            else:
                st.info("This vault has the target market at position 0 (no buffer).")

    else:
        st.info("👆 Select a market and click 'Run Buffer Analysis' to begin.")
