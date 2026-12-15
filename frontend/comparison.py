import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

st.set_page_config(page_title="MySQL vs MongoDB Comparison", layout="wide")

BASE_DIR = Path(__file__).resolve().parent
BENCHMARK_DIR = BASE_DIR.parent / "benchmark"

def load_csv(filename):
    path = BENCHMARK_DIR / filename
    if not path.exists():
        return None
    return pd.read_csv(path)

st.title("📊 MySQL vs MongoDB Comparison")
st.write(
    "This dashboard compares MySQL and MongoDB using both "
    "live application data and controlled experimental workloads."
)

# ============================================================
# LIVE BENCHMARK
# ============================================================

st.header("1. Live Benchmark")
st.write("These measurements use the current data present in each database.")

mysql_live = load_csv("mysql_results.csv")
mongo_live = load_csv("mongo_results.csv")

if mysql_live is not None and mongo_live is not None:
    live_results = pd.concat([mysql_live, mongo_live], ignore_index=True)

    live_table = live_results.pivot(
        index="Test",
        columns="Database",
        values="Time_Seconds"
    )

    st.subheader("Live Performance")
    st.dataframe(
        live_table.style.format("{:.6f} s"),
        use_container_width=True
    )

    fig, ax = plt.subplots(figsize=(10, 5))
    live_table.plot(kind="bar", ax=ax)
    ax.set_xlabel("Workload")
    ax.set_ylabel("Time (Seconds)")
    ax.set_title("Live MySQL vs MongoDB Performance")
    plt.xticks(rotation=0)
    plt.tight_layout()
    st.pyplot(fig)
else:
    st.warning(
        "Live benchmark results are not available yet. "
        "Run mysql_benchmark.py and mongo_benchmark.py first."
    )

# ============================================================
# CONTROLLED BENCHMARK
# ============================================================

st.header("2. Controlled Benchmark")
st.write(
    "This experiment uses the same workload size in both databases "
    "to provide a more controlled comparison."
)

controlled = load_csv("controlled_results.csv")
workload = load_csv("controlled_workload.csv")

if controlled is not None:
    controlled_table = controlled.pivot(
        index="Test",
        columns="Database",
        values="Time_Seconds"
    )

    st.subheader("Controlled Workload Size")

    if workload is not None:
        workload_display = workload.rename(
            columns={
                "Data_Type": "Data Type",
                "Workload_Size": "Workload Size"
            }
        )

        st.dataframe(
            workload_display,
            use_container_width=True,
            hide_index=True
        )

    st.subheader("Controlled Performance")
    st.dataframe(
        controlled_table.style.format("{:.6f} s"),
        use_container_width=True
    )

    fig2, ax2 = plt.subplots(figsize=(10, 5))
    controlled_table.plot(kind="bar", ax=ax2)
    ax2.set_xlabel("Workload")
    ax2.set_ylabel("Time (Seconds)")
    ax2.set_title("Controlled MySQL vs MongoDB Performance")
    plt.xticks(rotation=0)
    plt.tight_layout()
    st.pyplot(fig2)
else:
    st.warning(
        "Controlled benchmark results are not available yet. "
        "Run controlled_benchmark.py first."
    )

# ============================================================
# NESTED COMMENTS
# ============================================================

st.header("3. Nested Comments and Replies")
st.write(
    "Nested comments measure how each database handles comments "
    "together with their replies."
)

if controlled is not None:
    nested = controlled[controlled["Test"] == "Nested Comments"]

    if not nested.empty:
        nested_table = nested.pivot(
            index="Test",
            columns="Database",
            values="Time_Seconds"
        )

        st.dataframe(
            nested_table.style.format("{:.6f} s"),
            use_container_width=True
        )

# ============================================================
# INTERPRETATION
# ============================================================

st.header("4. Experimental Interpretation")

st.info(
    "The results are specific to this project, database design, "
    "hardware, indexes, dataset size, and workload. They should "
    "not be interpreted as a universal ranking of MySQL or MongoDB."
)

st.write(
    "The controlled experiment keeps the workload size equivalent "
    "between the two databases, while the live benchmark reflects "
    "the current application data. Performance can change when the "
    "amount or type of data changes."
)

# ============================================================
# PROJECT WORKLOADS
# ============================================================

st.header("5. Tested Social-Media Workloads")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("### Insert")
    st.write("Adding users and social-media data.")

with col2:
    st.markdown("### Read / Feed")
    st.write("Retrieving posts and generating user feeds.")

with col3:
    st.markdown("### Activity")
    st.write("Aggregating likes, comments, shares and views.")

st.markdown("### Nested Comments")
st.write(
    "Retrieving comments together with their associated replies."
)

st.divider()

st.caption(
    "Multi-Tier Social Media Activity and Feed Management System: "
    "A Comparative Study of MySQL and MongoDB"
)
