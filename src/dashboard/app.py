# --- WHAT THIS FILE DOES ---
# This file creates the Streamlit dashboard for the racing trader project.
# It loads processed horse racing outputs when they exist and shows instructions when they do not.
# It contains five interview-ready tabs covering market overview, price moves, edge, simulation, and methodology.

from __future__ import annotations

import sys  # Lets Streamlit import the local `src` package from nested app paths.
from pathlib import Path  # Uses safe paths.

import pandas as pd  # Loads and filters project data.
import plotly.express as px  # Creates interactive charts quickly.
import plotly.graph_objects as go  # Creates custom comparison charts.
import streamlit as st  # Builds the dashboard.

PROJECT_ROOT = Path(__file__).resolve().parents[2]  # Resolve the project root folder.
if str(PROJECT_ROOT) not in sys.path:  # Check whether Python can already see the project root.
    sys.path.insert(0, str(PROJECT_ROOT))  # Add the project root for Streamlit execution.

from src.modelling.model_evaluation import add_edge_columns  # Reuses edge calculations.
from src.risk.book_simulator import simulate_book  # Runs book simulation.
from src.risk.drawdown_analysis import analyse_simulation  # Calculates KPI metrics.


FEATURE_FILE = Path("data") / "processed" / "features.csv"  # Feature data path.
PREDICTIONS_FILE = Path("data") / "processed" / "model_predictions.csv"  # Model predictions path.
CALIBRATION_FILE = Path("reports") / "calibration.csv"  # Calibration report path.
GITHUB_URL = "https://github.com/your-username/horse-racing-value-analytics"  # Replace with the real repo URL.


def load_csv(path: Path) -> pd.DataFrame:
    """Load a CSV with dashboard-friendly error handling."""
    try:
        return pd.read_csv(path)  # Load the requested file.
    except FileNotFoundError:
        st.info(f"Missing {path}. Run the ingestion and modelling scripts after placing Horse_Racing_Data.xlsx in data/raw.")  # Help the user.
        return pd.DataFrame()  # Return empty data for safe chart handling.
    except pd.errors.ParserError as error:
        st.error(f"Could not read {path}: {error}")  # Show readable parse error.
        return pd.DataFrame()  # Return empty data.


def apply_sidebar_filters(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Apply year, race type, and field size filters from the sidebar."""
    if dataframe.empty:  # No data means no filters.
        return dataframe  # Return empty frame.
    filtered = dataframe.copy()  # Avoid mutating global data.
    st.sidebar.header("Filters")  # Sidebar section label.
    years = sorted(filtered["event_year"].dropna().astype(int).unique()) if "event_year" in filtered else []  # Available years.
    selected_years = st.sidebar.multiselect("Year", years, default=years)  # Year filter widget.
    if selected_years:  # Apply only when user selected at least one year.
        filtered = filtered[filtered["event_year"].isin(selected_years)]  # Keep selected years.
    race_types = sorted(filtered["race_type"].fillna("Unknown").unique()) if "race_type" in filtered else ["Unknown"]  # Race types.
    selected_race_types = st.sidebar.multiselect("Race type", race_types, default=race_types)  # Race type filter.
    filtered = filtered[filtered["race_type"].fillna("Unknown").isin(selected_race_types)] if "race_type" in filtered else filtered  # Apply type filter.
    min_field = int(filtered["field_size"].min()) if "field_size" in filtered and not filtered.empty else 1  # Slider minimum.
    max_field = int(filtered["field_size"].max()) if "field_size" in filtered and not filtered.empty else 40  # Slider maximum.
    selected_range = st.sidebar.slider("Field size range", min_field, max_field, (min_field, max_field))  # Field size widget.
    filtered = filtered[(filtered["field_size"] >= selected_range[0]) & (filtered["field_size"] <= selected_range[1])] if "field_size" in filtered else filtered  # Apply field filter.
    return filtered  # Return filtered data.


def market_overview_tab(dataframe: pd.DataFrame) -> None:
    """Render Tab 1: Market Overview."""
    if dataframe.empty:  # Stop when no real data exists.
        st.warning("Place Horse_Racing_Data.xlsx in data/raw and run the pipeline to populate Market Overview.")  # Friendly instruction.
        return  # Nothing more to render.
    heatmap_data = dataframe.pivot_table(index="field_size", columns="race_class", values="overround", aggfunc="mean")  # Overround grid.
    fig_heatmap = px.imshow(heatmap_data, aspect="auto", labels={"color": "Average overround"})  # Chart 1 heatmap.
    st.plotly_chart(fig_heatmap, use_container_width=True)  # Display Chart 1.
    class_counts = dataframe["drift_classification"].value_counts().reset_index()  # Count movement labels.
    class_counts.columns = ["classification", "runner_count"]  # Clear column names.
    fig_bar = px.bar(class_counts, x="classification", y="runner_count", color="classification")  # Chart 2 bar chart.
    st.plotly_chart(fig_bar, use_container_width=True)  # Display Chart 2.


def price_movement_tab(features: pd.DataFrame, predictions: pd.DataFrame) -> None:
    """Render Tab 2: Price Movement Analyser."""
    if features.empty:  # Stop when no feature data exists.
        st.warning("Run feature engineering after loading Horse_Racing_Data.xlsx.")  # Friendly instruction.
        return  # Nothing more to render.
    race_ids = sorted(features["race_id"].dropna().unique())  # Available races.
    selected_race = st.selectbox("Select a race", race_ids)  # Race dropdown.
    race = features[features["race_id"] == selected_race].copy()  # Selected race rows.
    long_prices = race.melt(
        id_vars=["runner_name", "drift_classification"],  # Keep runner and label.
        value_vars=["price_t30", "price_t10", "price_t5", "price_t1", "bsp"],  # Price ladder timeline.
        var_name="time_point",  # Time point column.
        value_name="price",  # Decimal odds column.
    )
    fig_ladder = px.line(long_prices, x="time_point", y="price", color="runner_name", line_dash="drift_classification", markers=True)  # Chart 3 price ladder.
    st.plotly_chart(fig_ladder, use_container_width=True)  # Display Chart 3.
    table = race[["runner_name", "price_t30", "price_t5", "bsp", "drift_classification"]].copy()  # Base table columns.
    if not predictions.empty and "model_fair_value" in predictions.columns:  # Add model value when available.
        values = predictions[predictions["race_id"] == selected_race][["runner_id", "model_fair_value"]]  # Prediction values.
        table = table.merge(race[["runner_id", "runner_name"]], on="runner_name", how="left").merge(values, on="runner_id", how="left")  # Merge fair value.
        table = table.drop(columns=["runner_id"])  # Remove technical id.
    st.dataframe(table, use_container_width=True)  # Display runner table.


def edge_detector_tab(predictions: pd.DataFrame) -> None:
    """Render Tab 3: Edge Detector."""
    if predictions.empty:  # Stop when predictions do not exist.
        st.warning("Train the fair value model to populate Edge Detector.")  # Friendly instruction.
        return  # Nothing more to render.
    predictions = add_edge_columns(predictions)  # Ensure edge columns exist.
    plot_data = predictions[(predictions["model_fair_value"] <= 100) & (predictions["market_bsp"] <= 100)].copy()  # Keep scatter readable.
    fig_scatter = px.scatter(plot_data, x="model_fair_value", y="market_bsp", color="is_value_bet", hover_name="runner_name")  # Chart 4 scatter.
    diagonal_max = 100.0  # Fixed readable diagonal limit.
    fig_scatter.add_trace(go.Scatter(x=[1, diagonal_max], y=[1, diagonal_max], mode="lines", name="Equal price"))  # Value comparison diagonal.
    st.plotly_chart(fig_scatter, use_container_width=True)  # Display Chart 4.
    top_value = predictions[predictions["is_value_bet"]].sort_values("value_ratio", ascending=False).head(20)  # Top 20 liquid value rows.
    table_columns = ["race_id", "runner_name", "market_odds", "model_fair_value", "value_ratio"]  # Core value table columns.
    st.dataframe(top_value[table_columns], use_container_width=True)  # Value table.
    calibration = load_csv(CALIBRATION_FILE)  # Load calibration report.
    if not calibration.empty:  # Plot only when report exists.
        fig_calibration = px.line(calibration, x="predicted_mean", y="actual_win_rate", markers=True)  # Chart 5 reliability diagram.
        fig_calibration.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Perfect calibration"))  # Ideal line.
        st.plotly_chart(fig_calibration, use_container_width=True)  # Display Chart 5.


def simulator_tab() -> None:
    """Render Tab 4: Trading Book Simulator."""
    starting_bankroll = st.slider("Starting bankroll", 100, 10000, 1000, step=100)  # Bankroll slider.
    kelly_fraction = st.slider("Kelly fraction", 0.1, 1.0, 0.25, step=0.05)  # Kelly fraction slider.
    try:
        simulation = simulate_book(float(starting_bankroll), float(kelly_fraction))  # Run main simulation.
    except Exception as error:
        st.warning(f"Simulation needs model predictions first: {error}")  # Friendly error.
        return  # Nothing more to render.
    if simulation.empty:  # No value bets means no chart.
        st.info("No value bets found under the current model rules.")  # Explain empty result.
        return  # Stop tab rendering.
    simulation["cumulative_pnl"] = simulation["bankroll"] - float(starting_bankroll)  # Cumulative P&L.
    fig_pnl = px.line(simulation, x="race_number", y="cumulative_pnl")  # Chart 6 P&L curve.
    st.plotly_chart(fig_pnl, use_container_width=True)  # Display Chart 6.
    comparison = []  # Stores multiple Kelly paths.
    for label, fraction in [("Full Kelly", 1.0), ("Half Kelly", 0.5), ("Quarter Kelly", 0.25)]:  # Required comparison paths.
        path = simulate_book(float(starting_bankroll), fraction)  # Simulate each fraction.
        if not path.empty:  # Add only available paths.
            path["kelly_type"] = label  # Label the curve.
            comparison.append(path)  # Store it.
    if comparison:  # Plot comparison when at least one path exists.
        combined = pd.concat(comparison, ignore_index=True)  # Combine paths.
        fig_compare = px.line(combined, x="race_number", y="bankroll", color="kelly_type")  # Chart 7 Kelly comparison.
        st.plotly_chart(fig_compare, use_container_width=True)  # Display Chart 7.
    metrics = analyse_simulation(simulation)  # Calculate KPI cards.
    col1, col2, col3, col4 = st.columns(4)  # Four KPI columns.
    col1.metric("Total P&L", f"{simulation['cumulative_pnl'].iloc[-1]:.2f}")  # Total P&L card.
    col2.metric("Max Drawdown", f"{metrics['max_drawdown']:.2%}")  # Max drawdown card.
    col3.metric("Win Rate", f"{metrics['win_rate']:.2%}")  # Win rate card.
    col4.metric("Sharpe Ratio", f"{metrics['sharpe_ratio']:.2f}")  # Sharpe card.


def about_tab() -> None:
    """Render Tab 5: About This Project."""
    st.markdown(
        f"""
This project studies whether horse racing odds are efficient before the off.

It starts with one workbook, `Horse_Racing_Data.xlsx`, containing real GB racing from January-May 2024. The project drops rows with missing exchange SP, creates `winner` from `Place == 1`, normalises implied probabilities, detects steam or drift proxies from `Pre Min`, `Pre Max`, `% BSP reduction`, and `% BSP inflation`, then trains a chronological fair value model on January-March and tests on April-May. The trading simulation applies Kelly sizing, a 5% maximum race exposure rule, and 5% commission on winning bets.

GitHub: {GITHUB_URL}
"""
    )  # Plain English explanation for interviewers.


def main() -> None:
    """Run the Streamlit dashboard."""
    st.set_page_config(page_title="Horse Racing Value Analytics", layout="wide")  # Wide layout for charts.
    st.title("Horse Racing Value Analytics")  # Dashboard title.
    features = load_csv(FEATURE_FILE)  # Load feature data.
    predictions = load_csv(PREDICTIONS_FILE)  # Load model predictions.
    filtered_features = apply_sidebar_filters(features)  # Apply sidebar filters.
    tabs = st.tabs(["Market Overview", "Price Movement Analyser", "Edge Detector", "Trading Book Simulator", "About This Project"])  # Required tabs.
    with tabs[0]:
        market_overview_tab(filtered_features)  # Render Tab 1.
    with tabs[1]:
        price_movement_tab(filtered_features, predictions)  # Render Tab 2.
    with tabs[2]:
        edge_detector_tab(predictions)  # Render Tab 3.
    with tabs[3]:
        simulator_tab()  # Render Tab 4.
    with tabs[4]:
        about_tab()  # Render Tab 5.


if __name__ == "__main__":
    main()  # Start Streamlit app.
