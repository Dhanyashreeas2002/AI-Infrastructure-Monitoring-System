
import streamlit as st
import psutil
import plotly.graph_objects as go
import platform
import requests
import csv
import os
import time

from sklearn.ensemble import IsolationForest
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# PAGE CONFIGURATION
st.set_page_config(
    page_title="AI Infrastructure Monitoring System",
    page_icon="🖥️",
    layout="wide"
)
st.title("🖥️ AI Infrastructure Monitoring System")

st.markdown(
    "Real-Time Infrastructure Health, Resource and Server Monitoring"
)

st.markdown("---")

# Refresh dashboard every 5 seconds
st_autorefresh(interval=5000, key="dashboard_refresh")
# CUSTOM DASHBOARD STYLING

st.markdown("""
<style>
    .stApp {
        background-color: #0E1117;
        color: #FFFFFF;
    }

    h1 {
        color: #58A6FF;
        font-weight: 700;
    }

    h2, h3 {
        color: #79C0FF;
    }

    [data-testid="stMetric"] {
        background-color: #161B22;
        border: 1px solid #30363D;
        padding: 18px;
        border-radius: 12px;
    }

    [data-testid="stMetricValue"] {
        color: #58A6FF;
    }

    .stButton button {
        background-color: #1F6FEB;
        color: white;
        border-radius: 8px;
        border: none;
    }

    .stDownloadButton button {
        background-color: #238636;
        color: white;
        border-radius: 8px;
    }

    hr {
        border-color: #30363D;
    }
</style>
""", unsafe_allow_html=True)

# FILE CONFIGURATION
ALERT_FILE = "alert_history.csv"
LOG_FILE = "server.log"

if not os.path.exists(ALERT_FILE) or os.path.getsize(ALERT_FILE) == 0:
    with open(ALERT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Timestamp", "Event"])

# SESSION STATE
if "cpu_history" not in st.session_state:
    st.session_state.cpu_history = []

if "ram_history" not in st.session_state:
    st.session_state.ram_history = []

if "disk_history" not in st.session_state:
    st.session_state.disk_history = []

if "alert_history" not in st.session_state:
    st.session_state.alert_history = []

if "last_alert_state" not in st.session_state:
    st.session_state.last_alert_state = None

if "log_results" not in st.session_state:
    st.session_state.log_results = None

# LOAD SAVED ALERT HISTORY
if not st.session_state.alert_history:
    try:
        with open(ALERT_FILE, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            st.session_state.alert_history = [
                row for row in reader
                if row.get("Timestamp") and row.get("Event")
            ]
    except (OSError, csv.Error):
        st.session_state.alert_history = []

# SYSTEM INFORMATION
st.header("📊 System Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Operating System", platform.system())

with col2:
    st.metric("Processor", platform.processor() or "Not available")

with col3:
    st.metric("Python Version", platform.python_version())

# RESOURCE MONITORING
st.header("💻 Resource Monitoring")

cpu_usage = psutil.cpu_percent(interval=0.5)
ram_usage = psutil.virtual_memory().percent
disk_usage = psutil.disk_usage("/").percent

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("CPU Usage", f"{cpu_usage:.1f}%")

with col2:
    st.metric("RAM Usage", f"{ram_usage:.1f}%")

with col3:
    st.metric("Disk Usage", f"{disk_usage:.1f}%")

# Save resource history
current_time = datetime.now().strftime("%H:%M:%S")

st.session_state.cpu_history.append({
    "Time": current_time,
    "Usage": cpu_usage
})

st.session_state.ram_history.append({
    "Time": current_time,
    "Usage": ram_usage
})

st.session_state.disk_history.append({
    "Time": current_time,
    "Usage": disk_usage
})

# Keep only the latest 20 readings
st.session_state.cpu_history = st.session_state.cpu_history[-20:]
st.session_state.ram_history = st.session_state.ram_history[-20:]
st.session_state.disk_history = st.session_state.disk_history[-20:]

# INFRASTRUCTURE HEALTH STATUS
st.header("🩺 Infrastructure Health Status")

health_col1, health_col2, health_col3 = st.columns(3)

with health_col1:
    if cpu_usage > 80:
        st.error("CPU Status: High Usage")
    else:
        st.success("CPU Status: Healthy")

with health_col2:
    if ram_usage > 80:
        st.error("RAM Status: High Usage")
    else:
        st.success("RAM Status: Healthy")

with health_col3:
    if disk_usage > 85:
        st.error("Disk Status: High Usage")
    else:
        st.success("Disk Status: Healthy")

# NETWORK MONITORING
st.header("🌐 Network Monitoring")

network = psutil.net_io_counters()

sent_mb = network.bytes_sent / (1024 * 1024)
received_mb = network.bytes_recv / (1024 * 1024)

col1, col2 = st.columns(2)

with col1:
    st.metric("Data Sent", f"{sent_mb:.2f} MB")

with col2:
    st.metric("Data Received", f"{received_mb:.2f} MB")

# RESOURCE USAGE CHART

st.header("📈 Resource Usage Overview")

resource_chart = go.Figure(
    data=[
        go.Bar(
            x=["CPU", "RAM", "Disk"],
            y=[cpu_usage, ram_usage, disk_usage],
            text=[
                f"{cpu_usage:.1f}%",
                f"{ram_usage:.1f}%",
                f"{disk_usage:.1f}%"
            ],
            textposition="auto"
        )
    ]
)

resource_chart.update_layout(
    title="Live System Resource Utilization",
    title_x=0.5,
    yaxis_title="Usage Percentage (%)",
    yaxis_range=[0, 100],
    height=400,
    template="plotly_dark",
    paper_bgcolor="#0E1117",
    plot_bgcolor="#161B22",
    font=dict(color="white")
)

st.plotly_chart(resource_chart, use_container_width=True)

# RESOURCE HISTORY CHARTS
st.header("📉 Resource Usage History")

history_col1, history_col2, history_col3 = st.columns(3)

with history_col1:
    cpu_fig = go.Figure()
    cpu_fig.add_trace(
        go.Scatter(
            x=[item["Time"] for item in st.session_state.cpu_history],
            y=[item["Usage"] for item in st.session_state.cpu_history],
            mode="lines+markers",
            name="CPU"
        )
    )
    cpu_fig.update_layout(
    title="CPU Usage History",
    yaxis_title="Usage (%)",
    template="plotly_dark"
)
    st.plotly_chart(cpu_fig, use_container_width=True)

with history_col2:
    ram_fig = go.Figure()
    ram_fig.add_trace(
        go.Scatter(
            x=[item["Time"] for item in st.session_state.ram_history],
            y=[item["Usage"] for item in st.session_state.ram_history],
            mode="lines+markers",
            name="RAM"
        )
    )
    ram_fig.update_layout(
    title="RAM Usage History",
    yaxis_title="Usage (%)",
    template="plotly_dark"
)
    st.plotly_chart(ram_fig, use_container_width=True)

with history_col3:
    disk_fig = go.Figure()
    disk_fig.add_trace(
        go.Scatter(
            x=[item["Time"] for item in st.session_state.disk_history],
            y=[item["Usage"] for item in st.session_state.disk_history],
            mode="lines+markers",
            name="Disk"
        )
    )
    disk_fig.update_layout(
    title="Disk Usage History",
    yaxis_title="Usage (%)",
    template="plotly_dark"
)
    st.plotly_chart(disk_fig, use_container_width=True)

# AI ANOMALY DETECTION
st.header("🤖 AI-Based Anomaly Detection")

resource_data = [
    [cpu_usage, ram_usage, disk_usage]
]

if len(st.session_state.cpu_history) >= 10:
    training_data = [
        [
            st.session_state.cpu_history[i]["Usage"],
            st.session_state.ram_history[i]["Usage"],
            st.session_state.disk_history[i]["Usage"]
        ]
        for i in range(len(st.session_state.cpu_history))
    ]

    try:
        model = IsolationForest(
            contamination=0.1,
            random_state=42
        )

        model.fit(training_data)

        prediction = model.predict(resource_data)[0]

        if prediction == -1:
            st.warning("AI Detection: Unusual system resource pattern detected.")
        else:
            st.success("AI Detection: No unusual resource pattern detected.")

    except ValueError:
        st.info("Collecting more system data for anomaly detection.")

else:
    st.info(
        f"Collecting system readings. "
        f"{len(st.session_state.cpu_history)}/10 readings available."
    )

# SYSTEM REPORT DOWNLOAD
st.header("📄 System Monitoring Report")

report_time = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")

system_report = f"""
AI INFRASTRUCTURE MONITORING REPORT

Generated On: {report_time}

SYSTEM INFORMATION
Operating System: {platform.system()}
Processor: {platform.processor()}
Python Version: {platform.python_version()}

RESOURCE USAGE
CPU Usage: {cpu_usage:.1f}%
RAM Usage: {ram_usage:.1f}%
Disk Usage: {disk_usage:.1f}%

NETWORK MONITORING
Data Sent: {sent_mb:.2f} MB
Data Received: {received_mb:.2f} MB
"""

st.download_button(
    label="📥 Download System Monitoring Report",
    data=system_report,
    file_name="system_monitoring_report.txt",
    mime="text/plain"
)

# SERVER LOG ANALYZER
st.header("📋 Server Log Analyzer")
uploaded_file = st.file_uploader(
    "Upload a server log file",
    type=["log", "txt"]
)

if uploaded_file is not None:
    log_text = uploaded_file.getvalue().decode(
        "utf-8",
        errors="replace"
    )

elif os.path.exists(LOG_FILE):
    with open(LOG_FILE, "r", encoding="utf-8", errors="replace") as file:
        log_text = file.read()

else:
    log_text = ""

if st.button("Analyze Server Logs"):

    if not log_text.strip():
        st.warning("No log data found. Upload a log file or create server.log.")
    else:
        lines = log_text.splitlines()

        info_logs = []
        warning_logs = []
        error_logs = []

        for line in lines:
            upper_line = line.upper()

            if "ERROR" in upper_line:
                error_logs.append(line)
            elif "WARNING" in upper_line or "WARN" in upper_line:
                warning_logs.append(line)
            elif "INFO" in upper_line:
                info_logs.append(line)

        st.session_state.log_results = {
            "total": len(lines),
            "info": info_logs,
            "warning": warning_logs,
            "error": error_logs
        }

if st.session_state.log_results is not None:

    results = st.session_state.log_results

    st.subheader("Server Log Analysis Report")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Log Entries", results["total"])

    with col2:
        st.metric("Information", len(results["info"]))

    with col3:
        st.metric("Warnings", len(results["warning"]))

    with col4:
        st.metric("Errors", len(results["error"]))

    if results["error"]:
        st.subheader("❌ Error Messages")
        for message in results["error"]:
            st.error(message)

    if results["warning"]:
        st.subheader("⚠️ Warning Messages")
        for message in results["warning"]:
            st.warning(message)

    if not results["error"] and not results["warning"]:
        st.success("No errors or warnings found.")

    severity_chart = go.Figure(
        data=[
            go.Bar(
                x=["Information", "Warnings", "Errors"],
                y=[
                    len(results["info"]),
                    len(results["warning"]),
                    len(results["error"])
                ],
                text=[
                    len(results["info"]),
                    len(results["warning"]),
                    len(results["error"])
                ],
                textposition="auto"
            )
        ]
    )

    severity_chart.update_layout(
        title="Log Severity Distribution",
        yaxis_title="Number of Entries"
    )

    st.plotly_chart(severity_chart, use_container_width=True)

    log_report = f"""
SERVER LOG ANALYSIS REPORT

Generated On: {report_time}

Total Log Entries: {results["total"]}
Information: {len(results["info"])}
Warnings: {len(results["warning"])}
Errors: {len(results["error"])}

ERROR MESSAGES
{chr(10).join(results["error"]) or "No errors found."}

WARNING MESSAGES
{chr(10).join(results["warning"]) or "No warnings found."}
"""

    st.download_button(
        label="📥 Download Log Analysis Report",
        data=log_report,
        file_name="server_log_analysis_report.txt",
        mime="text/plain"
    )

# SERVER STATUS MONITORING
st.header("🌍 Server Status Monitoring")

website_url = st.text_input(
    "Enter website URL",
    value="https://www.google.com"
)

if st.button("Check Server Status"):

    if not website_url.startswith(("http://", "https://")):
        website_url = "https://" + website_url

    try:
        start_time = time.time()

        response = requests.get(
            website_url,
            timeout=5
        )

        response_time = time.time() - start_time

        st.metric("HTTP Status Code", response.status_code)
        st.metric("Response Time", f"{response_time:.2f} seconds")

        if response.ok:
            st.success("Website responded successfully.")
        else:
            st.error("Website returned an HTTP error status.")

    except requests.RequestException as error:
        st.error(f"Server check failed: {error}")

# PROCESS MONITORING
st.header("⚙️ Process Monitoring")

process_list = []

for process in psutil.process_iter(
    ["pid", "name", "username", "memory_percent", "status"]
):
    try:
        process_list.append(process.info)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        continue

st.metric("Total Running Processes", len(process_list))

process_list.sort(
    key=lambda process: process.get("memory_percent") or 0,
    reverse=True
)

st.subheader("Top 10 Processes by Memory Usage")

st.dataframe(
    process_list[:10],
    use_container_width=True
)
# SYSTEM ALERTS AND EVENT TRACKING
st.header("🚨 System Alerts and Event Tracking")

alerts = []

if cpu_usage > 80:
    alerts.append("High CPU usage detected.")

if ram_usage > 80:
    alerts.append("High RAM usage detected.")

if disk_usage > 85:
    alerts.append("High disk usage detected.")

# Detect alert state changes
current_alert_state = tuple(alerts)

if st.session_state.last_alert_state is None:
    st.session_state.last_alert_state = current_alert_state

    if alerts:
        event_time = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")
        event_message = ", ".join(alerts)

        st.session_state.alert_history.append({
            "Timestamp": event_time,
            "Event": event_message
        })

        with open(ALERT_FILE, "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([event_time, event_message])

elif current_alert_state != st.session_state.last_alert_state:

    event_time = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")

    if alerts:
        event_message = ", ".join(alerts)
    else:
        event_message = "All monitored resources returned to normal."

    st.session_state.alert_history.append({
        "Timestamp": event_time,
        "Event": event_message
    })

    with open(ALERT_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([event_time, event_message])

    st.session_state.last_alert_state = current_alert_state

# Display active alerts
st.subheader("Current Active Alerts")

if alerts:
    for alert in alerts:
        st.error(alert)
else:
    st.success("No active infrastructure alerts.")

st.metric("Total Active Alerts", len(alerts))

# ALERT HISTORY
st.subheader("📜 Alert History")

if st.session_state.alert_history:
    st.dataframe(
        st.session_state.alert_history,
        use_container_width=True
    )
else:
    st.info("No alert events recorded yet.")

# INFRASTRUCTURE EVENT REPORT

st.header("📑 Infrastructure Event Report")

event_report_time = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")

if st.session_state.alert_history:
    event_rows = [
        f'{event["Timestamp"]} | {event["Event"]}'
        for event in st.session_state.alert_history
    ]

    event_details = "\n".join(event_rows)

else:
    event_details = "No alert events recorded."

event_report = f"""
INFRASTRUCTURE EVENT REPORT

Generated On: {event_report_time}

Current Active Alerts: {len(alerts)}

Event History:
{event_details}
"""
st.download_button(
    label="📥 Download Infrastructure Event Report",
    data=event_report.encode("utf-8"),
    file_name="infrastructure_event_report.txt",
    mime="text/plain",
    key="download_infrastructure_event_report"
)
# FOOTER
st.divider()
st.caption(
    "AI Infrastructure Monitoring System | "
    "Built with Python, Streamlit, Psutil, Plotly and Scikit-learn"
)
