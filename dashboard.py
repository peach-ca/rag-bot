import streamlit as st
import pandas as pd
import sqlite3

st.title("LLM Monitoring Dashboard")

conn = sqlite3.connect("logs.db")

df = pd.read_sql_query("SELECT * FROM logs", conn)

conn.close()

col1, col2, col3 = st.columns(3)

col1.metric("総リクエスト数", len(df))

if not df.empty:
    avg_latency = df["latency_ms"].mean() / 1000
    error_rate = (df["status"] == "error").mean() * 100

    col2.metric("平均応答時間", f"{avg_latency:.2f} 秒")
    col3.metric("エラー率", f"{error_rate:.1f} %")

st.subheader("応答時間の推移")
st.line_chart(df.set_index("id")["latency_ms"])

st.subheader("リクエストログ")
st.dataframe(df)