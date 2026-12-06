import pandas as pd
import streamlit as st
from components.kpi_cards import render_kpi_row
from components.charts import line_chart, bar_chart
from core.ml_engine import available_models, run_time_series_forecast, run_tabular_ml
from workspaces.shared_filters import resolve_workspace_dataframe


def render() -> None:
    st.markdown("### Predictive Healthcare Analytics")
    st.caption("Train and evaluate reproducible machine learning and statistical forecasting models on active hospital datasets without data leakage.")

    df, ds_name = resolve_workspace_dataframe("Unified Hospital Operations (Master)")
    if df.empty:
        st.warning("Active dataset is empty.")
        return

    task = st.selectbox(
        "Select Analytical Modeling Task",
        ["Time-Series Forecasting", "Regression", "Classification", "Clustering", "Anomaly Detection"],
        key="ws12_task",
    )
    models = available_models(task)
    model_name = st.selectbox("Select Algorithm", models, key="ws12_model")

    if task == "Time-Series Forecasting":
        date_candidates = [c for c in df.columns if "date" in c.lower() or "time" in c.lower() or "month" in c.lower()]
        num_candidates = ["(Record Volume)"] + [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            dcol = st.selectbox("Timestamp Column", date_candidates if date_candidates else df.columns.tolist(), key="ws12_dcol")
        with c2:
            vcol = st.selectbox("Target Metric", num_candidates, key="ws12_vcol")
        with c3:
            freq = st.selectbox("Aggregation Frequency", ["D", "W", "MS"], key="ws12_freq")
        with c4:
            horizon = st.slider("Forecast Horizon", 5, 30, 14, key="ws12_hor")

        if st.button("Run Time-Series Forecast", type="primary", key="ws12_run_ts"):
            val_arg = None if vcol == "(Record Volume)" else vcol
            res = run_time_series_forecast(df, dcol, val_arg, freq=freq, horizon=horizon, model_name=model_name)
            if "error" in res:
                st.error(res["error"])
            else:
                m = res["metrics"]
                render_kpi_row([
                    {"label": "Validation MAE", "value": m["MAE"], "unit": "units", "status": "neutral", "description": "Holdout error"},
                    {"label": "Validation RMSE", "value": m["RMSE"], "unit": "units", "status": "neutral", "description": "Root squared error"},
                    {"label": "Validation MAPE", "value": m["MAPE (%)"], "unit": "%", "status": "positive", "description": "Relative accuracy"},
                ])
                fut_df = pd.DataFrame({
                    "Date": res["future_dates"],
                    "Forecast": res["future_values"].round(2),
                    "CI_Lower_95": res["ci_lower"].round(2),
                    "CI_Upper_95": res["ci_upper"].round(2),
                })
                st.plotly_chart(line_chart(fut_df, "Date", ["Forecast", "CI_Lower_95", "CI_Upper_95"], f"{res['metric_label']} Forecast ({model_name})"), width='stretch')
    else:
        all_cols = df.columns.tolist()
        target_col = None
        if task in ["Regression", "Classification"]:
            target_col = st.selectbox("Select Target Variable", all_cols, index=max(0, len(all_cols) - 2), key="ws12_target")
        feat_options = [c for c in all_cols if c != target_col and "id" not in c.lower()]
        features = st.multiselect("Select Predictor Features", feat_options, default=feat_options[:min(5, len(feat_options))], key="ws12_feats")

        if st.button("Train & Evaluate Model", type="primary", key="ws12_run_tab"):
            if not features:
                st.error("Select at least one feature column.")
                return
            res = run_tabular_ml(df, task, model_name, feature_cols=features, target_col=target_col)
            if "error" in res:
                st.error(res["error"])
            else:
                if "metrics" in res:
                    cards = [{"label": k, "value": v, "unit": "", "status": "positive", "description": "Out-of-sample test"} for k, v in res["metrics"].items()]
                    render_kpi_row(cards)
                    if res.get("importances") is not None and not res["importances"].empty:
                        st.plotly_chart(bar_chart(res["importances"], "Feature", "Importance", f"Top Feature Drivers ({model_name})"), width='stretch')
                    st.dataframe(res["preview_df"], width='stretch', hide_index=True)
                elif "result_df" in res:
                    st.success(f"{model_name} completed successfully on {len(res['result_df']):,} records.")
                    st.dataframe(res["result_df"].head(100), width='stretch', hide_index=True)
