import io
import os
import zipfile
import pandas as pd
import numpy as np
from core.config import STANDARD_SCHEMA_KEYWORDS
from core.database import list_sqlite_tables, read_sqlite_table


SUPPORTED_EXTENSIONS = [
    "csv", "xlsx", "xls", "json", "jsonl", "parquet", "txt", "xml", "zip", "sqlite", "db"
]


def inspect_uploaded_container(file_name: str, file_bytes: bytes) -> dict:
    ext = os.path.splitext(file_name)[1].lower().lstrip(".")
    info = {"ext": ext, "sub_items": [], "error": None}
    try:
        if ext in ["xlsx", "xls"]:
            xl = pd.ExcelFile(io.BytesIO(file_bytes))
            info["sub_items"] = xl.sheet_names
        elif ext == "zip":
            with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
                valid_members = [
                    m for m in zf.namelist()
                    if not m.endswith("/") and os.path.splitext(m)[1].lower().lstrip(".") in SUPPORTED_EXTENSIONS and os.path.splitext(m)[1].lower().lstrip(".") != "zip"
                ]
                info["sub_items"] = valid_members
        elif ext in ["sqlite", "db"]:
            info["sub_items"] = list_sqlite_tables(file_bytes)
    except Exception as exc:
        info["error"] = f"Archive/container inspection failed: {exc}"
    return info


def parse_uploaded_file(
    file_name: str,
    file_bytes: bytes,
    sub_item: str | None = None,
    txt_delimiter: str = ",",
) -> tuple[pd.DataFrame | None, str | None]:
    ext = os.path.splitext(file_name)[1].lower().lstrip(".")
    try:
        if ext == "zip":
            if not sub_item:
                return None, "Please select a supported file inside the ZIP archive."
            with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
                inner_bytes = zf.read(sub_item)
                return parse_uploaded_file(sub_item, inner_bytes, txt_delimiter=txt_delimiter)

        if ext == "csv":
            return pd.read_csv(io.BytesIO(file_bytes)), None

        if ext == "txt":
            sep = "\t" if txt_delimiter == "TAB" else txt_delimiter
            return pd.read_csv(io.BytesIO(file_bytes), sep=sep), None

        if ext in ["xlsx", "xls"]:
            sheet = sub_item if sub_item else 0
            return pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet), None

        if ext == "json":
            try:
                return pd.read_json(io.BytesIO(file_bytes)), None
            except ValueError:
                return pd.read_json(io.BytesIO(file_bytes), lines=True), None

        if ext == "jsonl":
            return pd.read_json(io.BytesIO(file_bytes), lines=True), None

        if ext == "parquet":
            return pd.read_parquet(io.BytesIO(file_bytes)), None

        if ext == "xml":
            return pd.read_xml(io.BytesIO(file_bytes)), None

        if ext in ["sqlite", "db"]:
            tables = list_sqlite_tables(file_bytes)
            if not tables:
                return None, "No tables found in SQLite database."
            target_table = sub_item if sub_item in tables else tables[0]
            return read_sqlite_table(file_bytes, target_table), None

        return None, f"Unsupported file format: .{ext}"
    except Exception as exc:
        return None, f"Failed to parse '{file_name}': {exc}"


def auto_detect_schema_mapping(df: pd.DataFrame) -> dict[str, str]:
    mapping = {}
    lower_cols = {c.lower().strip(): c for c in df.columns}
    for std_field, keywords in STANDARD_SCHEMA_KEYWORDS.items():
        for kw in keywords:
            if kw in lower_cols:
                mapping[std_field] = lower_cols[kw]
                break
            # partial match fallback
            matched = [orig for low, orig in lower_cols.items() if kw in low and std_field not in mapping]
            if matched:
                mapping[std_field] = matched[0]
                break
    return mapping


def apply_schema_mapping(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    rename_dict = {
        raw_col: std_col
        for std_col, raw_col in mapping.items()
        if raw_col and raw_col in df.columns and raw_col != std_col and std_col not in df.columns
    }
    return df.rename(columns=rename_dict)


def compute_data_quality_profile(df: pd.DataFrame) -> dict:
    total_rows, total_cols = df.shape
    total_cells = max(1, total_rows * total_cols)
    missing_cells = int(df.isna().sum().sum())
    completeness_score = round(((total_cells - missing_cells) / total_cells) * 100, 2)
    duplicate_rows = int(df.duplicated().sum())

    col_stats = []
    for col in df.columns:
        s = df[col]
        miss_cnt = int(s.isna().sum())
        miss_pct = round((miss_cnt / max(1, total_rows)) * 100, 2)
        uniq_cnt = int(s.nunique(dropna=True))
        outlier_cnt = 0
        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            clean = s.dropna()
            if len(clean) >= 8:
                q1, q3 = clean.quantile(0.25), clean.quantile(0.75)
                iqr = q3 - q1
                if iqr > 0:
                    outlier_cnt = int(((clean < q1 - 1.5 * iqr) | (clean > q3 + 1.5 * iqr)).sum())
        col_stats.append({
            "Column": col,
            "Data Type": str(s.dtype),
            "Missing Count": miss_cnt,
            "Missing (%)": miss_pct,
            "Unique Values": uniq_cnt,
            "Outliers (IQR)": outlier_cnt,
        })

    return {
        "rows": total_rows,
        "columns": total_cols,
        "missing_cells": missing_cells,
        "completeness_score": completeness_score,
        "duplicate_rows": duplicate_rows,
        "column_profile": pd.DataFrame(col_stats),
    }
