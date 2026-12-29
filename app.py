import re
import calendar
import os
import io
from flask import send_file
from modules.reports import (
    generate_report,
    save_report,
    get_report_history,
    get_report_by_id,
    save_latest_analysis,
    get_latest_analysis
)
import pandas as pd
from modules.ai_assistant import generate_response, interpret_dataset
from modules.pdf_intelligence import analyze_pdf
import requests
from modules.research import conduct_research
import json
from modules.competitor_monitoring import monitor_competitors
import plotly.express as px
import plotly.utils
from modules.website_analyzer import analyze_website
from modules.data_analyzer import (
    load_dataset,
    analyze_dataframe,
    clean_dataframe,
    detect_visualizations
)
from flask import Flask, render_template, request
from modules.comparison import compare_websites
from modules.company_research import analyze_company
from modules.seo_analyzer import analyze_seo
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024


app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)

@app.route("/")
def home():
    reports = get_report_history()
    latest_analysis = get_latest_analysis()

    stats = latest_analysis["statistics"] if latest_analysis else {}
    rows = stats.get("rows", 0) or 0
    columns = stats.get("columns", 0) or 0
    missing = stats.get("missing_total", 0) or 0
    total_cells = rows * columns

    data_completeness = (
        round(max(0, min(100, 100 - (missing / total_cells * 100))), 1)
        if total_cells else 0
    )

    return render_template(
        "dashboard.html",
        reports=reports[:5],
        total_reports=len(reports),
        latest_analysis=latest_analysis,
        data_completeness=data_completeness
    )


@app.route("/analyzer", methods=["GET", "POST"])
def analyzer():
    result = None
    error = None
    chart_json = None

    if request.method == "POST":
        uploaded_file = request.files.get("file")

        if not uploaded_file or not uploaded_file.filename:
            error = "Please select a file first."

        else:
            try:
                df = load_dataset(uploaded_file)
                print("DEBUG DTYPES:", df.dtypes.to_dict(), flush=True)
                cleaning_method = request.form.get(
                    "cleaning_method", "none"
                )
                remove_duplicates = (
                    request.form.get("remove_duplicates") == "yes"
                )

                cleaning_summary = None

                if cleaning_method != "none" or remove_duplicates:
                    df, cleaning_summary = clean_dataframe(
                        df,
                        cleaning_method,
                        remove_duplicates
                    )

                # Export cleaned data
                action = request.form.get("action", "analyze")

                if action == "export_csv":
                    output = io.BytesIO()
                    output.write(
                        df.to_csv(index=False).encode("utf-8-sig")
                    )
                    output.seek(0)

                    return send_file(
                        output,
                        mimetype="text/csv",
                        as_attachment=True,
                        download_name="insightiq_cleaned_data.csv"
                    )

                if action == "export_excel":
                    output = io.BytesIO()
                    df.to_excel(output, index=False)
                    output.seek(0)

                    return send_file(
                        output,
                        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        as_attachment=True,
                        download_name="insightiq_cleaned_data.xlsx"
                    )

                # Analyze dataset
                (
                    statistics,
                    preview,
                    numeric,
                    outliers,
                    correlations,
                    insights
                ) = analyze_dataframe(df)

                result = {
                    "statistics": statistics,
                    "preview": preview,
                    "outliers": outliers,
                    "correlations": correlations,
                    "insights": insights,
                    "cleaning": cleaning_summary
                }

                save_latest_analysis(uploaded_file.filename, statistics)

                # Generate automatic visualizations
                visualization_info = detect_visualizations(df)
                charts = []

                for recommendation in visualization_info["recommendations"]:
                    chart_type = recommendation["type"]
                    x_column = recommendation["x"]
                    y_column = recommendation["y"]
                    title = recommendation["title"]

                    try:
                        if chart_type == "histogram":
                            fig = px.histogram(
                                df,
                                x=x_column,
                                title=title,
                                template="plotly_dark"
                            )

                        elif chart_type == "line":
                            date_df = df.copy()
                            date_df[x_column] = pd.to_datetime(
                                date_df[x_column],
                                errors="coerce"
                            )
                            date_df = date_df.dropna(subset=[x_column])
                            date_df = date_df.sort_values(x_column)

                            fig = px.line(
                                date_df,
                                x=x_column,
                                y=y_column,
                                title=title,
                                template="plotly_dark"
                            )

                            print(
                                "DEBUG:",
                                title,
                                "TYPE =", fig.data[0].type,
                                "MODE =", fig.data[0].mode,
                                flush=True
                            )

                        elif chart_type == "bar":
                            grouped = (
                                df.groupby(x_column, dropna=False)[y_column]
                                .mean()
                                .reset_index()
                            )

                            fig = px.bar(
                                grouped,
                                x=x_column,
                                y=y_column,
                                title=title,
                                template="plotly_dark"
                            )

                        elif chart_type == "pie":
                            counts = df[x_column].value_counts().reset_index()
                            counts.columns = [x_column, "count"]

                            fig = px.pie(
                                counts,
                                names=x_column,
                                values="count",
                                title=title,
                                template="plotly_dark"
                            )

                        elif chart_type == "scatter":
                            fig = px.scatter(
                                df,
                                x=x_column,
                                y=y_column,
                                title=title,
                                template="plotly_dark"
                            )

                        elif chart_type == "bar_count":
                            counts = df[x_column].value_counts().reset_index()
                            counts.columns = [x_column, "count"]

                            fig = px.bar(
                                counts,
                                x=x_column,
                                y="count",
                                title=title,
                                template="plotly_dark"
                            )

                        else:
                            continue

                        charts.append({
                            "title": title,
                            "reason": recommendation["reason"],
                            "figure": json.loads(
                                json.dumps(
                                    fig,
                                    cls=plotly.utils.PlotlyJSONEncoder
                                )
                            )
                        })

                    except Exception as chart_error:
                        print(
                            f"Chart generation error ({title}): "
                            f"{chart_error}"
                        )

                chart_json = json.dumps(charts)
                print("DEBUG TOTAL CHARTS:", len(charts), flush=True)
                print("DEBUG CHART TITLES:", [c["title"] for c in charts], flush=True)
                result["visualization_info"] = visualization_info

            except Exception as exc:
                error = str(exc)

    return render_template(
        "analyzer.html",
        result=result,
        error=error,
        chart_json=chart_json
    )

@app.route("/pdf", methods=["GET", "POST"])
def pdf_intelligence():
    result = None
    error = None

    if request.method == "POST":
        uploaded_file = request.files.get("pdf_file")

        if not uploaded_file or not uploaded_file.filename:
            error = "Please select a PDF file."

        elif not uploaded_file.filename.lower().endswith(".pdf"):
            error = "Only PDF files are supported."

        else:
            try:
                result = analyze_pdf(uploaded_file)

                if not result["text"].strip():
                    error = "No readable text found in this PDF."
                    result = None

            except Exception as exc:
                error = f"Could not read this PDF: {exc}"

    return render_template(
        "pdf.html",
        result=result,
        error=error
    )


@app.route("/health")
def health():
    return {
        "status": "ok",
        "application": "InsightIQ AI"
    }


@app.route("/website", methods=["GET", "POST"])
def website_analyzer():
    result = None
    error = None

    if request.method == "POST":
        url = request.form.get("url", "").strip()

        if not url:
            error = "Please enter a website URL."
        else:
            try:
                result = analyze_website(url)
            except Exception as exc:
                error = str(exc)

    return render_template(
        "website.html",
        result=result,
        error=error
    )

@app.route("/website/report", methods=["POST"])
def generate_website_report():

    url = request.form.get("url", "").strip()

    try:
        # Re-analyze the website to obtain fresh results
        result = analyze_website(url)

        # Build findings from actual analysis
        findings = f"""
Website URL: {result['url']}

Website Title: {result['title']}

Meta Description: {result['description']}

HTTP Status: {result['status_code']}

Total Words: {result['words_count']}

Total Links: {result['links_count']}

Total Images: {result['images_count']}

H1 Headings: {len(result['h1'])}

H2 Headings: {len(result['h2'])}

Content Length: {result['content_length']} characters

Most Common Words:
{', '.join(word + ' (' + str(count) + ')' for word, count in result['common_words'])}
"""

        # Generate recommendations based on actual results
        recommendations = []

        if result["title"] == "No title found":
            recommendations.append("Add a descriptive page title.")

        if result["description"] == "No description found":
            recommendations.append("Add a meta description.")

        if not result["h1"]:
            recommendations.append("Add an H1 heading to the page.")

        if len(result["h1"]) > 1:
            recommendations.append("Review the page structure and use one main H1 heading.")

        if result["images_count"] == 0:
            recommendations.append("Consider adding relevant images.")

        if result["words_count"] < 300:
            recommendations.append("Consider adding more useful page content.")

        if not recommendations:
            recommendations.append(
                "No major basic structure issues were detected. "
                "Continue improving content quality and user experience."
            )

        recommendations_text = "\n".join(
            "- " + item for item in recommendations
        )

        title = "Website Analysis Report"

        content, mimetype, filename = generate_report(
            title,
            "InsightIQ AI",
            findings,
            recommendations_text,
            "pdf"
        )

        save_report(
            title,
            "InsightIQ AI",
            findings,
            recommendations_text,
            "pdf"
        )

        return send_file(
            io.BytesIO(content),
            mimetype=mimetype,
            as_attachment=True,
            download_name=filename
        )

    except Exception as exc:
        return render_template(
            "website.html",
            result=None,
            error=str(exc)
        )

@app.route("/comparison", methods=["GET", "POST"])
def website_comparison():
    result = None
    error = None

    if request.method == "POST":
        url1 = request.form.get("url1", "").strip()
        url2 = request.form.get("url2", "").strip()

        if not url1 or not url2:
            error = "Please enter both website URLs."

        elif url1 == url2:
            error = "Please enter two different websites."

        else:
            try:
                result = compare_websites(url1, url2)
            except Exception as exc:
                error = str(exc)

    return render_template(
        "comparison.html",
        result=result,
        error=error
    )


@app.route("/company", methods=["GET", "POST"])
def company_research():
    result = None
    error = None

    if request.method == "POST":
        company_name = request.form.get("company_name", "").strip()
        website = request.form.get("website", "").strip()

        if not website:
            error = "Please enter the company's official website."
        else:
            try:
                result = analyze_company(company_name, website)
            except Exception as exc:
                error = str(exc)

    return render_template(
        "company.html",
        result=result,
        error=error
    )


@app.route("/seo", methods=["GET", "POST"])
def seo_analyzer():
    result = None
    error = None

    if request.method == "POST":
        website = request.form.get("website", "").strip()

        if not website:
            error = "Please enter a website URL."
        else:
            try:
                result = analyze_seo(website)
            except Exception as exc:
                error = str(exc)

    return render_template(
        "seo.html",
        result=result,
        error=error
    )


@app.route("/competitors", methods=["GET", "POST"])
def competitor_monitoring():

    results = None
    error = None

    if request.method == "POST":

        websites_text = request.form.get("websites", "")

        websites = websites_text.splitlines()

        try:
            results = monitor_competitors(websites)

        except Exception as exc:
            error = str(exc)

    return render_template(
        "competitors.html",
        results=results,
        error=error
    )



@app.route("/research", methods=["GET", "POST"])
def ai_research():

    result = None
    error = None

    if request.method == "POST":

        query = request.form.get("query", "").strip()

        try:
            result = conduct_research(query)

        except requests.RequestException:
            error = "Search service is temporarily unavailable. Please try again."

        except Exception as exc:
            error = str(exc)

    return render_template(
        "research.html",
        result=result,
        error=error
    )

@app.route("/assistant", methods=["GET", "POST"])
def ai_assistant():

    response = None
    error = None
    user_message = ""

    if request.method == "POST":

        user_message = request.form.get("message", "").strip()
        uploaded_file = request.files.get("file")

        try:
            if uploaded_file and uploaded_file.filename:

                filename = uploaded_file.filename.lower()

                # CSV and Excel: analyze data and ask AI to interpret it
                if filename.endswith((".csv", ".xlsx", ".xls")):

                    df = load_dataset(uploaded_file)
                    print("DEBUG DTYPES:", df.dtypes.to_dict(), flush=True)

                    (
                        statistics,
                        preview,
                        numeric,
                        outliers,
                        correlations,
                        insights
                    ) = analyze_dataframe(df)

                    # Prepare categorical comparisons for numeric columns
                    group_analysis = {}

                    categorical_columns = df.select_dtypes(
                        include=["object", "category", "string"]
                    ).columns

                    for category_column in categorical_columns:

                        if len(numeric.columns) == 0:
                            break

                        grouped = (
                            df.groupby(category_column, dropna=False)[
                                list(numeric.columns)
                            ]
                            .mean()
                            .round(2)
                            .head(12)
                            .reset_index()
                        )

                        group_analysis[str(category_column)] = (
                            grouped.to_dict(orient="records")
                        )

                    # Calculate reliable rankings using Python
                    ranked_group_analysis = {}

                    for category_column in categorical_columns:
                        for numeric_column in numeric.columns:

                            ranked = (
                                df.groupby(category_column, dropna=False)[numeric_column]
                                .mean()
                                .sort_values(ascending=False)
                                .round(2)
                            )

                            ranked_group_analysis[
                                f"{category_column} by {numeric_column}"
                            ] = [
                                {
                                    "category": str(category),
                                    "average": float(value)
                                }
                                for category, value in ranked.items()
                            ]

                    # Calculate time-series trends using Python
                    time_series_analysis = {}

                    for date_column in df.columns:

                        if not (
                            pd.api.types.is_object_dtype(df[date_column].dtype)
                            or pd.api.types.is_string_dtype(df[date_column].dtype)
                            or pd.api.types.is_datetime64_any_dtype(df[date_column].dtype)
                        ):
                            continue

                        parsed_dates = pd.to_datetime(
                            df[date_column],
                            errors="coerce"
                        )

                        valid_ratio = parsed_dates.notna().mean()

                        if valid_ratio < 0.8 or parsed_dates.nunique() < 2:
                            continue

                        for metric_column in numeric.columns:

                            time_df = pd.DataFrame({
                                "date": parsed_dates,
                                "value": pd.to_numeric(
                                    df[metric_column],
                                    errors="coerce"
                                )
                            }).dropna()

                            if time_df.empty:
                                continue

                            time_df = (
                                time_df.groupby("date")["value"]
                                .mean()
                                .sort_index()
                            )

                            if len(time_df) < 2:
                                continue

                            first_value = float(time_df.iloc[0])
                            last_value = float(time_df.iloc[-1])
                            change = last_value - first_value

                            percentage_change = (
                                round((change / abs(first_value)) * 100, 2)
                                if first_value != 0 else None
                            )

                            direction = (
                                "increasing" if change > 0
                                else "decreasing" if change < 0
                                else "stable"
                            )

                            time_series_analysis[
                                f"{metric_column} over {date_column}"
                            ] = {
                                "first_date": time_df.index[0].strftime("%Y-%m-%d"),
                                "last_date": time_df.index[-1].strftime("%Y-%m-%d"),
                                "first_value": first_value,
                                "last_value": last_value,
                                "absolute_change": round(change, 2),
                                "percentage_change": percentage_change,
                                "direction": direction,
                                "values_by_date": [
                                    {
                                        "date": date.strftime("%Y-%m-%d"),
                                        "value": float(value)
                                    }
                                    for date, value in time_df.items()
                                ]
                            }

                    dataset_context = {
                        "statistics": statistics,
                        "correlations": correlations[:15],
                        "anomalies": outliers,
                        "insights": insights,
                        "group_analysis": group_analysis,
                        "ranked_group_analysis": ranked_group_analysis,
                        "sample_rows": df.head(8).fillna("").to_dict(
                            orient="records"
                        ),
                        "time_series_analysis": time_series_analysis
                    }

                    # Generate reliable business insights using Python
                    business_keywords = [
                        "business insights", "business insight",
                        "business recommendations", "recommendations",
                        "compare", "comparison", "across all",
                        "differences", "between departments",
                        "main insights", "key findings",
                        "أهم الاستنتاجات", "التوصيات",
                        "تحليل الأعمال", "استنتاجات"
                    ]

                    is_business_question = any(
                        word in user_message.lower()
                        for word in business_keywords
                    )

                    if is_business_question:
                        business_parts = []

                        business_parts.append(
                            f"Dataset overview: {statistics['rows']} rows "
                            f"and {statistics['columns']} columns."
                        )

                        business_parts.append(
                            f"Data quality: {statistics['quality_score']}/100 "
                            f"({statistics['quality_label']})."
                        )

                        if salary_ranking := ranked_group_analysis.get(
                            "Department by Salary", []
                        ):
                            ranking_text = "; ".join(
                                f"{item['category']}: "
                                f"${item['average']:,.2f}"
                                for item in salary_ranking
                            )

                            business_parts.append(
                                "Average salary by department, ranked "
                                f"highest to lowest: {ranking_text}."
                            )

                        if correlations:
                            strongest = correlations[0]
                            business_parts.append(
                                f"Strongest numeric correlation: "
                                f"{strongest['column_a']} and "
                                f"{strongest['column_b']}, "
                                f"Pearson r = {strongest['value']}."
                            )

                        if statistics["missing_total"] == 0:
                            business_parts.append(
                                "No missing values were detected."
                            )
                        else:
                            business_parts.append(
                                f"{statistics['missing_total']} missing "
                                "values were detected."
                            )

                        if outliers:
                            business_parts.append(
                                f"{len(outliers)} numeric columns contain "
                                "potential IQR outliers."
                            )
                        else:
                            business_parts.append(
                                "No potential IQR outliers were detected."
                            )

                        business_parts.append(
                            "Recommendations: verify findings with a larger "
                            "and more representative dataset; investigate "
                            "data quality issues if present; do not treat "
                            "correlation as causation; do not make salary, "
                            "hiring, or performance decisions based only "
                            "on age or these descriptive statistics."
                        )

                        response = "\n\n".join(business_parts)

                    # Answer department salary ranking questions directly
                    question = user_message.lower()
                    time_question = any(word in question for word in [
                        "over time", "change over time",
                        "trend", "time series",
                        "throughout the period",
                        "تغير مع الوقت", "التغير مع الزمن"
                    ])

                    requested_start = None
                    requested_end = None

                    period_match = re.search(
                        r"between\s+([a-z]+)\s+and\s+([a-z]+)\s+(\d{4})",
                        question
                    )

                    if period_match:
                        start_month = list(calendar.month_name).index(
                            period_match.group(1).capitalize()
                        ) if period_match.group(1).capitalize() in calendar.month_name else 0

                        end_month = list(calendar.month_name).index(
                            period_match.group(2).capitalize()
                        ) if period_match.group(2).capitalize() in calendar.month_name else 0

                        year = int(period_match.group(3))

                        if start_month and end_month:
                            requested_start = pd.Timestamp(year, start_month, 1)
                            requested_end = (
                                pd.Timestamp(year, end_month, 1)
                                + pd.offsets.MonthEnd(0)
                            )

                    if time_question and time_series_analysis:
                        matching_trends = [
                            (name, values)
                            for name, values in time_series_analysis.items()
                            if any(
                                metric.lower() in name.lower()
                                for metric in numeric.columns
                                if metric.lower() in question
                            )
                        ]

                        if not matching_trends:
                            matching_trends = list(
                                time_series_analysis.items()
                            )

                        response_parts = []

                        for name, trend in matching_trends:

                            if requested_start is not None and requested_end is not None:
                                period_df = pd.DataFrame(
                                    trend["values_by_date"]
                                )
                                period_df["date"] = pd.to_datetime(
                                    period_df["date"]
                                )

                                period_df = period_df[
                                    (period_df["date"] >= requested_start)
                                    & (period_df["date"] <= requested_end)
                                ].sort_values("date")

                                if len(period_df) < 2:
                                    continue

                                first_value = float(period_df.iloc[0]["value"])
                                last_value = float(period_df.iloc[-1]["value"])
                                change = last_value - first_value

                                percentage = (
                                    round(change / abs(first_value) * 100, 2)
                                    if first_value != 0 else None
                                )

                                direction = (
                                    "increasing" if change > 0
                                    else "decreasing" if change < 0
                                    else "stable"
                                )

                                trend = {
                                    "first_date": period_df.iloc[0]["date"].strftime("%Y-%m-%d"),
                                    "last_date": period_df.iloc[-1]["date"].strftime("%Y-%m-%d"),
                                    "first_value": first_value,
                                    "last_value": last_value,
                                    "absolute_change": round(change, 2),
                                    "percentage_change": percentage,
                                    "direction": direction
                                }

                            percentage = trend["percentage_change"]

                            percentage_text = (
                                f" ({percentage:.2f}%)"
                                if percentage is not None
                                else ""
                            )

                            verb = (
                                "increased" if trend["direction"] == "increasing"
                                else "decreased" if trend["direction"] == "decreasing"
                                else "remained stable"
                            )

                            response_parts.append(
                                f"{name}: The value {verb} from "
                                f"{trend['first_value']:,.2f} on "
                                f"{trend['first_date']} to "
                                f"{trend['last_value']:,.2f} on "
                                f"{trend['last_date']}. "
                                f"The absolute change was "
                                f"{trend['absolute_change']:,.2f}"
                                f"{percentage_text}. "
                                f"The overall trend is "
                                f"{trend['direction']}."
                            )

                        response = "\\n\\n".join(response_parts)

                    # Answer questions about causes of time-series changes
                    cause_question = any(word in question for word in [
                        "why", "reason", "cause", "explain",
                        "what explains", "what could explain",
                        "factors behind", "سبب", "لماذا",
                        "ما سبب", "أسباب"
                    ])

                    if cause_question and time_series_analysis:
                        matching_metric = next(
                            (
                                column for column in numeric.columns
                                if column.lower() in question
                            ),
                            None
                        )

                        matching_trend = next(
                            (
                                (name, trend)
                                for name, trend in time_series_analysis.items()
                                if matching_metric
                                and matching_metric.lower() in name.lower()
                            ),
                            None
                        )

                        if matching_trend:
                            name, trend = matching_trend

                            verb = (
                                "increased" if trend["direction"] == "increasing"
                                else "decreased" if trend["direction"] == "decreasing"
                                else "remained stable"
                            )

                            response = (
                                f"The dataset shows that {matching_metric} "
                                f"{verb} from {trend['first_value']:,.2f} "
                                f"to {trend['last_value']:,.2f}, "
                                f"a change of {trend['absolute_change']:,.2f} "
                                f"({trend['percentage_change']:.2f}%). "
                                f"However, this describes what happened, "
                                f"not why it happened. "
                                f"The available analysis does not establish "
                                f"a cause for this change. "
                                f"Additional information would be needed "
                                f"to identify the factors responsible."
                            )

                    salary_question = any(word in question for word in [
                        "salary", "salaries", "wage", "pay",
                        "راتب", "الراتب", "الأجور"
                    ])

                    department_question = any(word in question for word in [
                        "department", "departments", "قسم",
                        "الأقسام", "القسم"
                    ])

                    highest_question = any(word in question for word in [
                        "highest", "highest average", "maximum",
                        "most", "top", "أعلى", "اعلى", "الأعلى"
                    ])

                    lowest_question = any(word in question for word in [
                        "lowest", "lowest average", "minimum",
                        "least", "أقل", "الاقل", "الأقل"
                    ])

                    salary_ranking = ranked_group_analysis.get(
                        "Department by Salary", []
                    )
                    comparison_question = any(word in question for word in [
                        "compare", "comparison", "across all",
                        "differences", "between departments",
                        "قارن", "مقارنة"
                    ])

                    if (
                        salary_question
                        and department_question
                        and comparison_question
                        and salary_ranking
                    ):
                        comparison_parts = [
                            "Average Salary Comparison Across Departments:"
                        ]

                        for item in salary_ranking:
                            comparison_parts.append(
                                f"{item['category']}: "
                                f"${item['average']:,.2f}"
                            )

                        highest = salary_ranking[0]
                        lowest = salary_ranking[-1]

                        comparison_parts.append(
                            f"\n{highest['category']} has the highest "
                            f"average salary, while {lowest['category']} "
                            f"has the lowest."
                        )

                        response = "\n".join(comparison_parts)
                    if (
                        salary_question
                        and department_question
                        and (highest_question or lowest_question)
                        and salary_ranking
                    ):
                        result = (
                            salary_ranking[0]
                            if highest_question
                            else salary_ranking[-1]
                        )

                        label = (
                            "highest"
                            if highest_question
                            else "lowest"
                        )

                        response = (
                            f"According to the dataset, the department "
                            f"with the {label} average salary is "
                            f"{result['category']}, with an average salary "
                            f"of ${result['average']:,.2f}."
                        )

                    elif (
                        not is_business_question
                        and not (time_question and time_series_analysis)
                        and not (cause_question and time_series_analysis)
                    ):
                        response = interpret_dataset(
                            user_message,
                            dataset_context
                        )

                # PDF analysis remains unchanged
                elif filename.endswith(".pdf"):

                    pdf_result = analyze_pdf(uploaded_file)

                    pdf_text = pdf_result.get("text", "")

                    response = (
                        "PDF ANALYSIS RESULTS\n\n"
                        f"Pages: {pdf_result['pages_count']}\n"
                        f"Words: {pdf_result['words']}\n"
                        f"Characters: {pdf_result['characters']}\n\n"
                        "EXTRACTED TEXT:\n\n"
                    )

                    if pdf_text.strip():
                        response += pdf_text[:3000]
                    else:
                        response += (
                            "No extractable text found. "
                            "The PDF may contain scanned images."
                        )

                else:
                    raise ValueError(
                        "Unsupported file. Upload CSV, Excel, or PDF."
                    )

            elif user_message:
                response = generate_response(user_message)

            else:
                raise ValueError(
                    "Please enter a question or upload a file."
                )

        except ValueError as exc:
            error = str(exc)

        except Exception as exc:
            print("Assistant error:", exc)
            error = "Something went wrong. Please try again."

    return render_template(
        "assistant.html",
        response=response,
        error=error,
        user_message=user_message
    )


@app.route("/reports", methods=["GET", "POST"])
def reports_export():

    error = None

    if request.method == "POST":

        title = request.form.get("title", "")
        project = request.form.get("project", "")
        findings = request.form.get("findings", "")
        recommendations = request.form.get("recommendations", "")
        export_format = request.form.get("format", "pdf")

        try:
            content, mimetype, filename = generate_report(
                title,
                project,
                findings,
                recommendations,
                export_format
            )

            # Save report in database
            save_report(
                title,
                project,
                findings,
                recommendations,
                export_format
            )

            return send_file(
                io.BytesIO(content),
                mimetype=mimetype,
                as_attachment=True,
                download_name=filename
            )

        except ValueError as exc:
            error = str(exc)

        except Exception as exc:
            error = "Report generation failed: " + str(exc)

    return render_template(
        "reports.html",
        error=error,
        reports=get_report_history()
    )


@app.route("/reports/download/<int:report_id>")
def download_old_report(report_id):
    report = get_report_by_id(report_id)

    if not report:
        return "Report not found", 404

    content, mimetype, filename = generate_report(
        report["title"],
        report["project"],
        report["findings"],
        report["recommendations"],
        report["export_format"]
    )

    return send_file(
        io.BytesIO(content),
        mimetype=mimetype,
        as_attachment=True,
        download_name=filename
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
