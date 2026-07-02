import streamlit as st
import pandas as pd
from streamlit_autorefresh import st_autorefresh
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

st.set_page_config(page_title="Attention Dashboard", layout="wide")

st_autorefresh(interval=3000, key="refresh")

st.title("🎯 AI Attention Dashboard")

# 🔘 DATA SOURCE SELECTION
data_type = st.radio("Select Data Source", ["Live", "Recorded"])

if data_type == "Live":
    file_path = "../backend/live_data.csv"
else:
    file_path = "../backend/recorded_data.csv"

# Load data
try:
    df = pd.read_csv(file_path)
except:
    st.error("⚠️ Data file not found. Run system first.")
    st.stop()

df["attention"] = df["status"].apply(lambda x: 1 if x == "Attentive" else 0)

# ---------------- ALERT ----------------
st.subheader("🚨 Live Alerts")

recent = df.tail(10)
alerts = recent[recent["status"] == "Not Attentive"]

if not alerts.empty:
    for _, row in alerts.iterrows():
        st.error(f"⚠️ Student {row['student_id']} is NOT attentive!")
else:
    st.success("✅ All students attentive")

# ---------------- METRICS ----------------
st.subheader("📊 Statistics")

total = len(df)
attentive = len(df[df["status"] == "Attentive"])
not_attentive = len(df[df["status"] == "Not Attentive"])
percentage = (attentive / total) * 100 if total > 0 else 0

col1, col2, col3 = st.columns(3)
col1.metric("Total", total)
col2.metric("Attentive", attentive)
col3.metric("Not Attentive", not_attentive)

st.write(f"### 🎯 Attention Percentage: {percentage:.2f}%")

# ---------------- CHARTS ----------------
st.subheader("📈 Student Performance")
student_avg = df.groupby("student_id")["attention"].mean()
st.bar_chart(student_avg)

st.subheader("📉 Attention Timeline")
st.line_chart(df["attention"])

# ---------------- PDF REPORT ----------------
st.subheader("📄 Generate Report")

def generate_pdf():
    doc = SimpleDocTemplate("attention_report.pdf")
    styles = getSampleStyleSheet()
    content = []

    content.append(Paragraph(f"{data_type} Attention Report", styles["Title"]))
    content.append(Spacer(1, 10))

    content.append(Paragraph(f"Total Records: {total}", styles["Normal"]))
    content.append(Paragraph(f"Attentive: {attentive}", styles["Normal"]))
    content.append(Paragraph(f"Not Attentive: {not_attentive}", styles["Normal"]))
    content.append(Paragraph(f"Attention %: {percentage:.2f}%", styles["Normal"]))
    content.append(Spacer(1, 10))

    content.append(Paragraph("Student-wise Performance:", styles["Heading2"]))

    for student, value in student_avg.items():
        content.append(Paragraph(f"Student {student}: {value*100:.2f}%", styles["Normal"]))

    doc.build(content)

if st.button("Generate PDF Report"):
    generate_pdf()
    st.success("✅ Report Generated!")

    with open("attention_report.pdf", "rb") as file:
        st.download_button(
            label="📥 Download Report",
            data=file,
            file_name=f"{data_type}_report.pdf",
            mime="application/pdf"
        )

# ---------------- FOOTER ----------------
st.markdown("---")
st.write("🚀 Live + Recorded Attention Monitoring System")