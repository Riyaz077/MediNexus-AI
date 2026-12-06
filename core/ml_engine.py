import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.tree import DecisionTreeRegressor, DecisionTreeClassifier
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier, GradientBoostingRegressor, GradientBoostingClassifier, IsolationForest
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    mean_absolute_error, root_mean_squared_error, r2_score,
    accuracy_score, precision_score, recall_score, f1_score
)
from statsmodels.tsa.holtwinters import ExponentialSmoothing

try:
    from xgboost import XGBRegressor, XGBClassifier
    HAS_XGB = True
except Exception:
    HAS_XGB = False

try:
    from lightgbm import LGBMRegressor, LGBMClassifier
    HAS_LGBM = True
except Exception:
    HAS_LGBM = False


def available_models(task_type: str) -> list[str]:
    if task_type == "Regression":
        models = ["Linear Regression", "Random Forest", "Gradient Boosting", "Decision Tree"]
        if HAS_XGB:
            models.append("XGBoost")
        if HAS_LGBM:
            models.append("LightGBM")
        return models
    elif task_type == "Classification":
        models = ["Logistic Regression", "Random Forest", "Gradient Boosting", "Decision Tree"]
        if HAS_XGB:
            models.append("XGBoost")
        if HAS_LGBM:
            models.append("LightGBM")
        return models
    elif task_type == "Time-Series Forecasting":
        return ["Exponential Smoothing (Holt-Winters)", "Trend + Lag Ridge/Linear Forecast"]
    elif task_type == "Clustering":
        return ["K-Means Segmentation"]
    elif task_type == "Anomaly Detection":
        return ["Isolation Forest"]
    return []


def run_time_series_forecast(
    df: pd.DataFrame,
    date_col: str,
    value_col: str | None = None,
    freq: str = "D",
    horizon: int = 14,
    model_name: str = "Exponential Smoothing (Holt-Winters)",
) -> dict:
    work = df.copy()
    work[date_col] = pd.to_datetime(work[date_col], errors="coerce")
    work = work.dropna(subset=[date_col])

    if value_col and value_col in work.columns and pd.api.types.is_numeric_dtype(work[value_col]):
        ts = work.set_index(date_col)[value_col].resample(freq).sum().fillna(0)
        metric_label = f"Total {value_col}"
    else:
        ts = work.set_index(date_col).resample(freq).size().astype(float)
        metric_label = "Record Volume"

    if len(ts) < 12:
        return {"error": "Insufficient historical time points (minimum 12 periods required) for forecasting."}

    split_idx = max(6, int(len(ts) * 0.8))
    train, test = ts.iloc[:split_idx], ts.iloc[split_idx:]

    if "Exponential Smoothing" in model_name:
        try:
            seasonal_p = 7 if (freq == "D" and len(train) >= 14) else None
            model = ExponentialSmoothing(
                train,
                trend="add",
                seasonal="add" if seasonal_p else None,
                seasonal_periods=seasonal_p,
            ).fit()
            test_pred = model.forecast(len(test))
            full_model = ExponentialSmoothing(
                ts,
                trend="add",
                seasonal="add" if seasonal_p else None,
                seasonal_periods=seasonal_p,
            ).fit()
            future_pred = full_model.forecast(horizon)
        except Exception:
            model = ExponentialSmoothing(train, trend="add").fit()
            test_pred = model.forecast(len(test))
            full_model = ExponentialSmoothing(ts, trend="add").fit()
            future_pred = full_model.forecast(horizon)
    else:
        X_tr = np.arange(len(train)).reshape(-1, 1)
        X_te = np.arange(len(train), len(ts)).reshape(-1, 1)
        reg = LinearRegression().fit(X_tr, train.values)
        test_pred = pd.Series(reg.predict(X_te), index=test.index)
        X_full = np.arange(len(ts)).reshape(-1, 1)
        reg_full = LinearRegression().fit(X_full, ts.values)
        future_idx = pd.date_range(start=ts.index[-1] + pd.tseries.frequencies.to_offset(freq), periods=horizon, freq=freq)
        X_fut = np.arange(len(ts), len(ts) + horizon).reshape(-1, 1)
        future_pred = pd.Series(reg_full.predict(X_fut), index=future_idx)

    test_pred = np.maximum(0, test_pred)
    future_pred = np.maximum(0, future_pred)

    mae = float(mean_absolute_error(test.values, test_pred.values)) if len(test) > 0 else 0.0
    rmse = float(root_mean_squared_error(test.values, test_pred.values)) if len(test) > 0 else 0.0
    non_zero_mask = test.values > 0
    mape = (
        float(np.mean(np.abs((test.values[non_zero_mask] - test_pred.values[non_zero_mask]) / test.values[non_zero_mask])) * 100)
        if non_zero_mask.any() else None
    )

    std_resid = float(np.std(test.values - test_pred.values)) if len(test) > 1 else float(np.std(ts.values) * 0.15)
    ci_lower = np.maximum(0, future_pred.values - 1.96 * std_resid)
    ci_upper = future_pred.values + 1.96 * std_resid

    return {
        "metric_label": metric_label,
        "history": ts.reset_index().rename(columns={date_col: "date", 0: "actual"}),
        "test_actual": test,
        "test_pred": test_pred,
        "future_dates": future_pred.index,
        "future_values": future_pred.values,
        "ci_lower": ci_lower,
        "ci_upper": ci_upper,
        "metrics": {
            "MAE": round(mae, 2),
            "RMSE": round(rmse, 2),
            "MAPE (%)": round(mape, 2) if mape is not None else "N/A",
        },
    }


def run_tabular_ml(
    df: pd.DataFrame,
    task_type: str,
    model_name: str,
    feature_cols: list[str],
    target_col: str | None = None,
    test_size: float = 0.2,
    n_clusters: int = 3,
    contamination: float = 0.05,
) -> dict:
    clean_df = df[feature_cols + ([target_col] if target_col and target_col in df.columns else [])].dropna().copy()
    if len(clean_df) < 20:
        return {"error": "Insufficient complete rows (minimum 20 non-null records required) for model training."}

    X_raw = pd.get_dummies(clean_df[feature_cols], drop_first=True)
    if X_raw.shape[1] == 0:
        return {"error": "No valid encoded features available after preprocessing."}

    if task_type == "Clustering":
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X_raw)
        km = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
        labels = km.fit_predict(X_scaled)
        clean_df["Cluster"] = labels
        return {
            "task_type": task_type,
            "model_name": model_name,
            "result_df": clean_df,
            "cluster_counts": clean_df["Cluster"].value_counts().sort_index().to_dict(),
            "inertia": round(float(km.inertia_), 2),
        }

    if task_type == "Anomaly Detection":
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X_raw)
        iso = IsolationForest(contamination=contamination, random_state=42)
        preds = iso.fit_predict(X_scaled)
        scores = iso.decision_function(X_scaled)
        clean_df["Anomaly_Flag"] = np.where(preds == -1, "Flagged for Review", "Normal")
        clean_df["Anomaly_Score"] = np.round(scores, 4)
        return {
            "task_type": task_type,
            "model_name": model_name,
            "result_df": clean_df,
            "flagged_count": int((preds == -1).sum()),
            "total_evaluated": len(clean_df),
        }

    if not target_col or target_col not in clean_df.columns:
        return {"error": "Target variable is required for supervised learning."}

    y = clean_df[target_col]
    X_train, X_test, y_train, y_test = train_test_split(X_raw, y, test_size=test_size, random_state=42)

    if task_type == "Regression":
        y_train = pd.to_numeric(y_train, errors="coerce")
        y_test = pd.to_numeric(y_test, errors="coerce")
        if model_name == "Linear Regression":
            model = LinearRegression()
        elif model_name == "Decision Tree":
            model = DecisionTreeRegressor(max_depth=6, random_state=42)
        elif model_name == "Gradient Boosting":
            model = GradientBoostingRegressor(random_state=42)
        elif model_name == "XGBoost" and HAS_XGB:
            model = XGBRegressor(random_state=42, verbosity=0)
        elif model_name == "LightGBM" and HAS_LGBM:
            model = LGBMRegressor(random_state=42, verbose=-1)
        else:
            model = RandomForestRegressor(n_estimators=100, random_state=42)

        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        metrics = {
            "MAE": round(float(mean_absolute_error(y_test, preds)), 3),
            "RMSE": round(float(root_mean_squared_error(y_test, preds)), 3),
            "R2": round(float(r2_score(y_test, preds)), 3),
        }
    else:
        y_train = y_train.astype(str)
        y_test = y_test.astype(str)
        if model_name == "Logistic Regression":
            model = LogisticRegression(max_iter=500)
        elif model_name == "Decision Tree":
            model = DecisionTreeClassifier(max_depth=6, random_state=42)
        elif model_name == "Gradient Boosting":
            model = GradientBoostingClassifier(random_state=42)
        elif model_name == "XGBoost" and HAS_XGB:
            model = XGBClassifier(random_state=42, verbosity=0)
        elif model_name == "LightGBM" and HAS_LGBM:
            model = LGBMClassifier(random_state=42, verbose=-1)
        else:
            model = RandomForestClassifier(n_estimators=100, random_state=42)

        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        metrics = {
            "Accuracy": round(float(accuracy_score(y_test, preds)), 3),
            "Precision (Weighted)": round(float(precision_score(y_test, preds, average="weighted", zero_division=0)), 3),
            "Recall (Weighted)": round(float(recall_score(y_test, preds, average="weighted", zero_division=0)), 3),
            "F1-Score (Weighted)": round(float(f1_score(y_test, preds, average="weighted", zero_division=0)), 3),
        }

    importances = None
    if hasattr(model, "feature_importances_"):
        importances = pd.DataFrame({
            "Feature": X_raw.columns,
            "Importance": model.feature_importances_
        }).sort_values("Importance", ascending=False).head(15)
    elif hasattr(model, "coef_"):
        coef = np.abs(model.coef_[0]) if model.coef_.ndim > 1 else np.abs(model.coef_)
        importances = pd.DataFrame({
            "Feature": X_raw.columns,
            "Importance": coef
        }).sort_values("Importance", ascending=False).head(15)

    preview_df = pd.DataFrame({"Actual": y_test.values, "Predicted": preds}).head(50)

    return {
        "task_type": task_type,
        "model_name": model_name,
        "metrics": metrics,
        "importances": importances,
        "preview_df": preview_df,
    }
