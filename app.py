import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="P2P Goods Receipt Control",
    page_icon="📦",
    layout="wide"
)

# ---------- STYLE ----------
st.markdown("""
<style>
.main {background:#f7f9fb;}
.kpi {
    background:white;
    padding:18px;
    border-radius:8px;
    border:1px solid #e1e5e9;
    text-align:left;
}
.kpi-value {font-size:25px;font-weight:700;}
.kpi-label {font-size:13px;color:#5f6b76;}
.section {
    font-size:20px;
    font-weight:700;
    margin-top:15px;
}
</style>
""", unsafe_allow_html=True)

# ---------- SEEDED DATA ----------
data = [
    ["PO1001", "ABC Supplies", "MAT-101", 100, 98, 5, 12500, 2, "Within Tolerance"],
    ["PO1002", "XYZ Components", "MAT-205", 500, 420, 5, 68000, 8, "Exception"],
    ["PO1003", "Global Parts", "MAT-310", 200, 215, 5, 32000, 6, "Exception"],
    ["PO1004", "Prime Industrial", "MAT-420", 1000, 990, 3, 45000, 3, "Within Tolerance"],
    ["PO1005", "Metro Engineering", "MAT-515", 300, 270, 5, 27500, 7, "Exception"],
    ["PO1006", "Delta Systems", "MAT-620", 150, 150, 5, 18000, 2, "Within Tolerance"],
    ["PO1007", "Nova Materials", "MAT-715", 400, 380, 5, 41000, 6, "Exception"],
]

columns = [
    "PO", "Vendor", "Material", "Ordered", "Received",
    "Tolerance", "Invoice Value", "Cycle Days", "Status"
]

df = pd.DataFrame(data, columns=columns)

# Calculate variance
df["Variance %"] = ((df["Received"] - df["Ordered"]) / df["Ordered"] * 100).round(1)
df["Priority"] = df["Variance %"].abs().apply(
    lambda x: "High" if x > 10 else ("Medium" if x > 5 else "Low")
)

# ---------- STATE ----------
if "decisions" not in st.session_state:
    st.session_state.decisions = {}

# ---------- HEADER ----------
st.title("P2P Goods Receipt Control")
st.caption(
    "SAP P2P | Detect quantity discrepancies, apply tolerance and route invoice exceptions"
)

# ---------- KPI CALCULATION ----------
total = len(df)
exceptions = len(df[df["Status"] == "Exception"])
cycle_time = round(df["Cycle Days"].mean(), 1)
exception_rate = round((exceptions / total) * 100, 1)
blocked_value = int(df.loc[df["Status"] == "Exception", "Invoice Value"].sum())

resolved = sum(
    1 for x in st.session_state.decisions.values()
    if x in ["Accepted", "Review Complete"]
)

current_blocked = max(0, blocked_value - resolved * 15000)
current_exception_rate = round(
    max(0, (exceptions - resolved) / total * 100), 1
)
current_cycle = round(max(1, cycle_time - resolved * 0.5), 1)

# ---------- KPI CARDS ----------
st.markdown('<div class="section">Key Performance Indicators</div>',
            unsafe_allow_html=True)

k1, k2, k3 = st.columns(3)

with k1:
    st.markdown(
        f'<div class="kpi"><div class="kpi-label">GR-to-Invoice Cycle Time</div>'
        f'<div class="kpi-value">{current_cycle} days</div>'
        f'<div class="kpi-label">Simulated</div></div>',
        unsafe_allow_html=True
    )

with k2:
    st.markdown(
        f'<div class="kpi"><div class="kpi-label">Exception Rate</div>'
        f'<div class="kpi-value">{current_exception_rate}%</div>'
        f'<div class="kpi-label">Simulated</div></div>',
        unsafe_allow_html=True
    )

with k3:
    st.markdown(
        f'<div class="kpi"><div class="kpi-label">Blocked-Invoice Value</div>'
        f'<div class="kpi-value">₹{current_blocked:,.0f}</div>'
        f'<div class="kpi-label">Simulated</div></div>',
        unsafe_allow_html=True
    )

# ---------- SIDEBAR ----------
st.sidebar.header("Work Queue Filters")

search = st.sidebar.text_input("Search PO / Vendor")

status_filter = st.sidebar.selectbox(
    "Status",
    ["All", "Exception", "Within Tolerance"]
)

priority_filter = st.sidebar.selectbox(
    "Priority",
    ["All", "High", "Medium", "Low"]
)

filtered = df.copy()

if search:
    filtered = filtered[
        filtered["PO"].str.contains(search, case=False) |
        filtered["Vendor"].str.contains(search, case=False)
    ]

if status_filter != "All":
    filtered = filtered[filtered["Status"] == status_filter]

if priority_filter != "All":
    filtered = filtered[filtered["Priority"] == priority_filter]

# ---------- WORK QUEUE ----------
st.markdown('<div class="section">Goods Receipt Work Queue</div>',
            unsafe_allow_html=True)

display = filtered[
    ["PO", "Vendor", "Ordered", "Received",
     "Variance %", "Tolerance", "Priority", "Status"]
].copy()

display["Variance"] = display["Variance %"].astype(str) + "%"

st.dataframe(
    display.drop(columns=["Variance %"]),
    width="stretch",
    hide_index=True
)

# ---------- RECORD SELECTION ----------
if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()

selected_po = st.selectbox(
    "Select a purchase order for decision",
    filtered["PO"].tolist()
)

row = df[df["PO"] == selected_po].iloc[0]

# ---------- DETAIL ----------
st.markdown('<div class="section">Decision Details</div>',
            unsafe_allow_html=True)

d1, d2, d3, d4 = st.columns(4)

d1.metric("Purchase Order", row["PO"])
d2.metric("Vendor", row["Vendor"])
d3.metric("Ordered Qty", int(row["Ordered"]))
d4.metric("Received Qty", int(row["Received"]))

variance = row["Variance %"]
tolerance = row["Tolerance"]
abs_variance = abs(variance)

st.write(
    f"**Material:** {row['Material']}  |  "
    f"**Invoice Value:** ₹{row['Invoice Value']:,.0f}"
)

if variance < 0:
    direction = "Under-delivery"
elif variance > 0:
    direction = "Over-delivery"
else:
    direction = "Exact delivery"

st.info(
    f"**{direction}** — Quantity variance is **{variance}%** "
    f"against an allowed tolerance of **{tolerance}%**."
)

# ---------- AI RECOMMENDATION ----------
st.markdown("### 🤖 AI Discrepancy Recommendation")

if row["Ordered"] <= 0 or pd.isna(row["Received"]):
    risk = "HIGH"
    recommendation = "Manual Review"
    reason = "Required quantity data is invalid or missing."
elif abs_variance <= tolerance:
    risk = "LOW"
    recommendation = "Accept for Invoice Processing"
    reason = (
        f"The {abs_variance}% quantity variance is within "
        f"the permitted {tolerance}% tolerance."
    )
elif abs_variance <= 10:
    risk = "MEDIUM"
    recommendation = "Route to Procurement Review"
    reason = (
        f"The {abs_variance}% variance exceeds the "
        f"{tolerance}% tolerance."
    )
else:
    risk = "HIGH"
    recommendation = "Escalate Exception"
    reason = (
        f"The {abs_variance}% variance significantly exceeds "
        f"the permitted {tolerance}% tolerance."
    )

if risk == "LOW":
    st.success(f"**Risk: {risk}**")
elif risk == "MEDIUM":
    st.warning(f"**Risk: {risk}**")
else:
    st.error(f"**Risk: {risk}**")

st.write(f"**Reason:** {reason}")
st.write(f"**Recommended Action:** {recommendation}")

# ---------- CURRENT DECISION ----------
current_decision = st.session_state.decisions.get(selected_po)

if current_decision:
    st.success(f"Current decision: **{current_decision}**")

# ---------- ACTIONS ----------
st.markdown("### Decision Actions")

a1, a2, a3 = st.columns(3)

with a1:
    accept = st.button(
        "✅ Accept for Invoice",
        width="stretch"
    )

with a2:
    review = st.button(
        "🔎 Route to Review",
        width="stretch"
    )

with a3:
    escalate = st.button(
        "🚨 Escalate Exception",
        width="stretch"
    )

# ---------- VALIDATION ----------
if accept:
    if row["Ordered"] <= 0:
        st.error(
            "⚠️ Action blocked\n\n"
            "Reason: PO quantity must be greater than zero."
        )
    elif pd.isna(row["Received"]):
        st.error(
            "⚠️ Action blocked\n\n"
            "Reason: Goods-receipt quantity is missing."
        )
    elif abs_variance > tolerance:
        st.error(
            "⚠️ Action blocked\n\n"
            f"Reason: {abs_variance}% variance exceeds the "
            f"{tolerance}% permitted tolerance. "
            "Route this record for review."
        )
    else:
        st.session_state.decisions[selected_po] = "Accepted"
        st.success(
            "✅ Goods receipt accepted for invoice processing."
        )
        st.rerun()

if review:
    if pd.isna(row["Received"]):
        st.error(
            "⚠️ Action blocked\n\n"
            "Reason: Goods-receipt quantity is required."
        )
    else:
        st.session_state.decisions[selected_po] = "Review Complete"
        st.success(
            "🔎 Exception routed to Procurement Review."
        )
        st.rerun()

if escalate:
    if abs_variance <= tolerance:
        st.warning(
            "This record is within tolerance. "
            "Escalation is not required."
        )
    else:
        st.session_state.decisions[selected_po] = "Escalated"
        st.success(
            "🚨 Exception escalated for procurement decision."
        )
        st.rerun()

# ---------- IMPACT ----------
st.markdown("### KPI Impact")

st.caption("Illustrative / simulated impact based on actions taken in this demo.")

i1, i2, i3 = st.columns(3)

with i1:
    st.write("**GR-to-Invoice Cycle Time**")
    st.write(f"{cycle_time} days → **{current_cycle} days**")

with i2:
    st.write("**Exception Rate**")
    st.write(f"{exception_rate}% → **{current_exception_rate}%**")

with i3:
    st.write("**Blocked-Invoice Value**")
    st.write(f"₹{blocked_value:,.0f} → **₹{current_blocked:,.0f}**")

# ---------- BUSINESS OUTCOME ----------
st.markdown("### Business Outcome")

st.write(
    "The solution identifies goods-receipt discrepancies early, "
    "applies tolerance consistently and routes only genuine "
    "exceptions for procurement review, helping reduce invoice "
    "blocking and processing delays."
)