from openai import OpenAIError
from sqlalchemy.exc import SQLAlchemyError
import streamlit as st

from app.charts import build_chart
from app.db import WarehouseNotReady, get_engine, run_select_query, warehouse_status
from app.evaluation import EXAMPLES
from app.insights import generate_insight
from app.llm import generate_sql
from app.validator import InvalidQuery


def main() -> None:
    st.set_page_config(page_title="Olist Analytics Assistant", layout="wide")
    st.title("Olist Analytics Assistant")

    try:
        with get_engine().connect() as connection:
            state = warehouse_status(connection)
    except (SQLAlchemyError, ValueError):
        st.error("Warehouse unavailable. Check database credentials and complete setup.")
        return

    if state != "ready":
        st.warning(f"Warehouse status: {state}. Run the ETL flow and wait for a successful build.")
        return

    with st.expander("Example questions"):
        for example in EXAMPLES:
            st.write(example.question)

    with st.form("analysis"):
        question = st.text_input("Business question", max_chars=500).strip()
        summary_requested = st.checkbox("Send a small result preview to OpenAI for a summary")
        submitted = st.form_submit_button("Run analysis")
    if not submitted:
        return
    if not question:
        st.warning("Enter an analytics question.")
        return

    try:
        with st.spinner("Generating SQL…"):
            sql = generate_sql(question)
    except (OpenAIError, ValueError):
        st.error("The assistant could not generate SQL. Check the API configuration or try again.")
        return

    if sql is None:
        st.info("The available marts cannot answer this question. Try an example question.")
        return

    try:
        with st.spinner("Running query…"):
            frame, truncated = run_select_query(sql)
    except InvalidQuery:
        st.error("The generated query is outside the supported analytics SQL. Try rephrasing.")
        return
    except WarehouseNotReady:
        st.warning("A warehouse refresh started. Try again after it succeeds.")
        return
    except SQLAlchemyError as exc:
        if getattr(getattr(exc, "orig", None), "pgcode", None) == "57014":
            st.error("The query timed out. Try a narrower time range or fewer groups.")
        else:
            st.error("The warehouse could not return the query. Try rephrasing.")
        return
    except ValueError:
        st.error("The query returned an unsupported result shape.")
        return

    with st.expander("Generated SQL"):
        st.code(sql, language="sql")
    if frame.empty:
        st.info("The query returned no rows.")
        return

    st.dataframe(frame, hide_index=True)
    st.caption(f"{len(frame):,} rows shown." + (" The result reached the display limit." if truncated else ""))
    if not truncated:
        chart = build_chart(frame)
        if chart is not None:
            st.plotly_chart(chart, use_container_width=True)
    if summary_requested:
        st.caption("This summary describes the returned row preview.")
        st.text(generate_insight(question, frame, truncated))


if __name__ == "__main__":
    main()
