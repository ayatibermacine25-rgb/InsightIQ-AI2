import io
import csv
import pandas as pd


def load_dataset(file):
    """Read and validate uploaded CSV or Excel files."""
    filename = file.filename.lower()
    content = file.read()

    if not content or not content.strip():
        raise ValueError(
            "The uploaded file is empty. Please upload a file containing data."
        )

    if filename.endswith(".csv"):
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = content.decode("latin-1")

        try:
            reader = csv.reader(
                io.StringIO(text),
                strict=True
            )
            rows = [row for row in reader if row]

            if not rows:
                raise ValueError("The uploaded CSV file is empty.")

            expected_fields = len(rows[0])

            for line_number, row in enumerate(rows[1:], start=2):
                if len(row) > expected_fields:
                    raise ValueError(
                        f"Invalid CSV format: line {line_number} "
                        "contains more fields than the header."
                    )

        except csv.Error:
            raise ValueError(
                "Invalid CSV format. Please check the quotation marks "
                "and file structure."
            )

        try:
            return pd.read_csv(io.StringIO(text))
        except pd.errors.ParserError:
            raise ValueError(
                "Invalid CSV format. Please check the file structure."
            )

    if filename.endswith((".xlsx", ".xls")):
        try:
            return pd.read_excel(io.BytesIO(content))
        except Exception as exc:
            raise ValueError(
                "Invalid Excel file. Please upload a valid XLSX or XLS file."
            ) from exc

    raise ValueError("Unsupported file type. Upload CSV or Excel.")

def analyze_dataframe(df):
    """Analyze dataset and generate automatic insights."""

    if df.empty:
        raise ValueError("The uploaded file is empty.")

    if len(df.columns) == 0:
        raise ValueError("The dataset has no columns.")

    missing = df.isnull().sum()
    numeric = df.select_dtypes(include="number")

    statistics = {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "duplicates": int(df.duplicated().sum()),
        "missing_total": int(df.isnull().sum().sum()),
        "column_names": [str(col) for col in df.columns],
        "dtypes": {
            str(col): str(dtype)
            for col, dtype in df.dtypes.items()
        },
        "missing": {
            str(col): int(value)
            for col, value in missing.items()
        },
        "missing_percentage": {
            str(col): round((value / len(df)) * 100, 2)
            for col, value in missing.items()
        },
        "numeric_summary": numeric.describe().round(2).to_dict(),
        "numeric_columns": len(numeric.columns),
        "anomalies": [],
        "correlations": [],
        "insights": []
    }

    # 1. Anomaly detection using IQR
    for column in numeric.columns:
        values = numeric[column].dropna()

        if len(values) < 4:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1

        if iqr == 0:
            continue

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        outliers = values[(values < lower) | (values > upper)]

        if len(outliers) > 0:
            statistics["anomalies"].append({
                "column": str(column),
                "count": int(len(outliers)),
                "percentage": round(len(outliers) / len(values) * 100, 2),
                "lower_bound": round(float(lower), 2),
                "upper_bound": round(float(upper), 2),
                "examples": [
                    round(float(value), 2)
                    for value in outliers.head(5)
                ]
            })

    # 2. Correlation analysis
    if len(numeric.columns) >= 2:
        correlation_matrix = numeric.corr(method="pearson")

        for i, column_a in enumerate(correlation_matrix.columns):
            for column_b in correlation_matrix.columns[i + 1:]:
                value = correlation_matrix.loc[column_a, column_b]

                if pd.notna(value):
                    statistics["correlations"].append({
                        "column_a": str(column_a),
                        "column_b": str(column_b),
                        "value": round(float(value), 3)
                    })

        statistics["correlations"].sort(
            key=lambda item: abs(item["value"]),
            reverse=True
        )

    # 3. Automatic insights
    insights = statistics["insights"]

    rows = statistics["rows"]
    missing_total = statistics["missing_total"]
    duplicates = statistics["duplicates"]

    if missing_total:
        missing_percentage = round(
            missing_total / (rows * statistics["columns"]) * 100, 2
        )
        insights.append(
            f"The dataset contains {missing_total} missing values "
            f"({missing_percentage}% of all cells)."
        )
    else:
        insights.append("No missing values were detected.")

    if duplicates:
        insights.append(
            f"{duplicates} duplicate rows were found."
        )
    else:
        insights.append("No duplicate rows were detected.")

    if len(numeric.columns) > 0:
        insights.append(
            f"The dataset contains {len(numeric.columns)} numeric columns."
        )
    else:
        insights.append(
            "No numeric columns were found for statistical analysis."
        )

    if statistics["anomalies"]:
        total_outliers = sum(
            item["count"] for item in statistics["anomalies"]
        )
        insights.append(
            f"{total_outliers} potential outlier values were detected "
            "using the IQR method. Review them before making decisions."
        )
    else:
        insights.append(
            "No potential outliers were detected using the IQR method."
        )

    if statistics["correlations"]:
        strongest = statistics["correlations"][0]
        value = strongest["value"]
        strength = abs(value)

        if strength >= 0.9:
            strength_label = "very strong"
        elif strength >= 0.7:
            strength_label = "strong"
        elif strength >= 0.4:
            strength_label = "moderate"
        elif strength >= 0.2:
            strength_label = "weak"
        else:
            strength_label = "very weak"

        direction = (
            "positive" if value > 0
            else "negative" if value < 0
            else "no linear"
        )

        insights.append(
            f"The strongest detected linear relationship is between "
            f"{strongest['column_a']} and {strongest['column_b']}. "
            f"It shows a {strength_label} {direction} correlation "
            f"(Pearson r = {value:.3f}). "
            "Correlation does not imply causation."
        )
    elif len(numeric.columns) >= 2:
        insights.append(
            "No valid numeric correlation pairs could be calculated. "
            "Some columns may contain constant values or insufficient data."
        )
    else:
        insights.append(
            "At least two numeric columns are needed for correlation analysis."
        )

    # 4. Data quality score
    total_cells = rows * statistics["columns"]

    missing_ratio = missing_total / total_cells if total_cells else 0
    duplicate_ratio = duplicates / rows if rows else 0

    quality_score = max(
        0,
        round(100 - (missing_ratio * 70) - (duplicate_ratio * 30))
    )

    statistics["quality_score"] = quality_score

    if quality_score >= 90:
        statistics["quality_label"] = "Excellent"
    elif quality_score >= 75:
        statistics["quality_label"] = "Good"
    elif quality_score >= 50:
        statistics["quality_label"] = "Fair"
    else:
        statistics["quality_label"] = "Needs Improvement"

    preview = df.head(10).fillna("").to_html(
        classes="data-table",
        index=False,
        border=0

    )
    return (
        statistics,
        preview,
        numeric,
        statistics["anomalies"],
        statistics["correlations"],
        statistics["insights"]
    )

def detect_visualizations(df, max_categories=12):
    """
    Automatically detect variable types and recommend
    suitable visualizations for the dataset.
    """

    recommendations = []

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    datetime_columns = []
    categorical_columns = []

    # 1. Detect variable types
    for column in df.columns:

        if column in numeric_columns:
            continue

        series = df[column].dropna()

        if series.empty:
            continue

        # Detect datetime columns
        if pd.api.types.is_datetime64_any_dtype(df[column]):
            datetime_columns.append(column)
            continue

        # Try detecting dates in text columns
        if (
            pd.api.types.is_object_dtype(series.dtype)
            or pd.api.types.is_string_dtype(series.dtype)
        ):
            date_pattern = (
                r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}"
                r"(?:[ T].*)?$|"
                r"^\d{1,2}[-/]\d{1,2}[-/]\d{2,4}"
                r"(?:[ T].*)?$"
            )

            date_candidates = series.astype("string").str.match(
                date_pattern,
                na=False
            )

            if date_candidates.mean() >= 0.8:
                converted = pd.to_datetime(
                    series,
                    errors="coerce"
                )

                if converted.notna().mean() >= 0.8:
                    datetime_columns.append(column)
                    continue

        categorical_columns.append(column)

    # 2. Numeric variables: Histograms
    for column in numeric_columns:

        recommendations.append({
            "type": "histogram",
            "x": str(column),
            "y": None,
            "title": f"Distribution of {column}",
            "reason": (
                f"Shows how values are distributed "
                f"in the numeric variable {column}."
            )
        })

    # 3. Date + numeric: Line charts
    for date_column in datetime_columns:

        for numeric_column in numeric_columns:

            recommendations.append({
                "type": "line",
                "x": str(date_column),
                "y": str(numeric_column),
                "title": f"{numeric_column} over time",
                "reason": (
                    f"Shows how {numeric_column} changes "
                    f"over time."
                )
            })

    # 4. Categorical + numeric: Bar charts
    for category_column in categorical_columns:

        unique_count = df[category_column].nunique()

        if 1 < unique_count <= max_categories:

            for numeric_column in numeric_columns:

                recommendations.append({
                    "type": "bar",
                    "x": str(category_column),
                    "y": str(numeric_column),
                    "title": f"{numeric_column} by {category_column}",
                    "reason": (
                        f"Compares {numeric_column} "
                        f"across different {category_column} groups."
                    )
                })

            # Pie chart for small categorical datasets
            if unique_count <= 6:

                recommendations.append({
                    "type": "pie",
                    "x": str(category_column),
                    "y": None,
                    "title": f"Distribution of {category_column}",
                    "reason": (
                        "Shows the proportion of each category."
                    )
                })

    # 5. Two numeric variables: Scatter plots
    for i, column_a in enumerate(numeric_columns):

        for column_b in numeric_columns[i + 1:]:

            recommendations.append({
                "type": "scatter",
                "x": str(column_a),
                "y": str(column_b),
                "title": f"{column_a} vs {column_b}",
                "reason": (
                    "Explores the relationship between "
                    "two numeric variables."
                )
            })

    # 6. Categorical variables without numeric columns
    if not numeric_columns:

        for column in categorical_columns:

            unique_count = df[column].nunique()

            if 1 < unique_count <= max_categories:

                recommendations.append({
                    "type": "bar_count",
                    "x": str(column),
                    "y": None,
                    "title": f"Count by {column}",
                    "reason": (
                        "Compares the number of records "
                        "in each category."
                    )
                })

    return {
        "numeric_columns": [str(c) for c in numeric_columns],
        "categorical_columns": [str(c) for c in categorical_columns],
        "datetime_columns": [str(c) for c in datetime_columns],
        "recommendations": recommendations
    }

def clean_dataframe(df, strategy="smart", remove_duplicates=False):
    """Clean missing values and optionally remove duplicate rows."""

    if strategy not in {"none", "smart", "mean", "median", "mode", "drop_rows"}:
        raise ValueError("Invalid cleaning strategy.")

    cleaned = df.copy()

    missing_before = int(cleaned.isnull().sum().sum())
    rows_before = len(cleaned)
    duplicates_before = int(cleaned.duplicated().sum())

    # Handle missing values
    if strategy == "drop_rows":
        cleaned = cleaned.dropna().copy()

    elif strategy != "none":
        for column in cleaned.columns:
            if not cleaned[column].isnull().any():
                continue

            is_numeric = pd.api.types.is_numeric_dtype(cleaned[column])

            if strategy == "smart":
                if is_numeric:
                    fill_value = cleaned[column].median()
                else:
                    modes = cleaned[column].mode(dropna=True)
                    fill_value = modes.iloc[0] if not modes.empty else None

            elif strategy == "mean":
                if not is_numeric:
                    continue
                fill_value = cleaned[column].mean()

            elif strategy == "median":
                if not is_numeric:
                    continue
                fill_value = cleaned[column].median()

            else:
                modes = cleaned[column].mode(dropna=True)
                fill_value = modes.iloc[0] if not modes.empty else None

            if fill_value is not None and pd.notna(fill_value):
                cleaned[column] = cleaned[column].fillna(fill_value)

    # Remove duplicate rows if requested
    duplicates_removed = 0

    if remove_duplicates:
        duplicates_removed = int(cleaned.duplicated().sum())
        cleaned = cleaned.drop_duplicates().copy()

    missing_after = int(cleaned.isnull().sum().sum())
    duplicates_after = int(cleaned.duplicated().sum())

    summary = {
        "strategy": strategy,
        "missing_before": missing_before,
        "missing_after": missing_after,
        "filled": missing_before - missing_after,
        "rows_before": rows_before,
        "rows_after": len(cleaned),
        "rows_removed": rows_before - len(cleaned),
        "duplicates_before": duplicates_before,
        "duplicates_after": duplicates_after,
        "duplicates_removed": duplicates_removed
    }

    return cleaned, summary
