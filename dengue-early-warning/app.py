
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from forecast import forecast_next_week
import sqlite3
import secrets
import hashlib
import hmac

st.set_page_config(
    page_title="Dengue Early Warning System",
    page_icon="🦟",
    layout="wide"
)





# ---------- AUTHENTICATION SYSTEM ----------

DB_PATH = Path(__file__).parent / "users.db"

def init_auth_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL
            )
        """)

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        300_000
    ).hex()

def register_user(username, password):
    username = username.strip().lower()

    if len(username) < 3:
        return False, "Username must have at least 3 characters."

    if len(password) < 10:
        return False, "Password must have at least 10 characters."

    salt = secrets.token_hex(16)
    password_hash = hash_password(password, salt)

    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO users VALUES (?, ?, ?)",
                (username, password_hash, salt)
            )
        return True, "Account created. You can now log in."
    except sqlite3.IntegrityError:
        return False, "This username already exists."

def verify_user(username, password):
    username = username.strip().lower()

    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT password_hash, salt FROM users WHERE username = ?",
            (username,)
        ).fetchone()

    if row is None:
        return False

    stored_hash, salt = row
    entered_hash = hash_password(password, salt)

    return hmac.compare_digest(stored_hash, entered_hash)

init_auth_db()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""


    
# ---------- LOGIN AND SIGNUP PAGE ----------

if not st.session_state.logged_in:

    st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #eaf7f3, #f8fbfa);
    }
    .block-container {
        max-width: 1100px;
        padding-top: 3rem;
    }

    
.login-brand {
    background: linear-gradient(145deg, #075e54, #119987);
    color: white;
    padding: 32px 28px;
    border-radius: 22px;
    min-height: 340px;
    box-shadow: 0 12px 32px rgba(7, 94, 84, 0.12);
}

.login-brand h1 {
    color: white;
    font-size: 32px;
    line-height: 1.25;
}

[data-testid="stForm"] {
    background: #ffffff;
    border: 1px solid #dce9e5;
    border-radius: 16px;
    padding: 22px;
    box-shadow: 0 8px 24px rgba(20, 60, 50, 0.06);
}

[data-testid="stForm"] button {
    background: #087f70;
    color: white;
    border: none;
    border-radius: 10px;
    min-height: 46px;
    font-weight: 600;
}

[data-testid="stForm"] button:hover {
    background: #06685c;
    color: white;
}

    .login-brand h1 {
        color: white;
        font-size: 34px;
    }
    .login-brand p {
        color: #e0f2ef;
        line-height: 1.7;
    }
    </style>
    """, unsafe_allow_html=True)

    left, right = st.columns([1, 1], gap="large")

    with left:
        st.markdown("""
        <div class="login-brand">
            <div style="font-size:48px">🦟</div>
            <p>PUBLIC HEALTH MONITORING</p>
            <h1>Dengue Early Warning System</h1>
            <p>
                Monitor weekly dengue trends, compare local areas
                and explore case forecasts in one dashboard.
            </p>
            <hr>
            <p>📊 Case trends · 📍 Area monitoring</p>
            <p>College project prototype</p>
        </div>
        """, unsafe_allow_html=True)

    with right:
        st.markdown("## Welcome back")
        st.write("Login to access your dashboard.")

        login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

        with login_tab:
            with st.form("login_form"):
                login_username = st.text_input("Username")
                login_password = st.text_input(
                    "Password", type="password"
                )
                login_submit = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

            if login_submit:
                if verify_user(login_username, login_password):
                    st.session_state.logged_in = True
                    st.session_state.username = (
                        login_username.strip().lower()
                    )
                    st.rerun()
                else:
                    st.error("Invalid username or password.")

        with signup_tab:
            with st.form("signup_form"):
                new_username = st.text_input("Create username")
                new_password = st.text_input(
                    "Create password", type="password"
                )
                confirm_password = st.text_input(
                    "Confirm password", type="password"
                )
                signup_submit = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

            if signup_submit:
                if new_password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    success, message = register_user(
                        new_username, new_password
                    )
                    if success:
                        st.success(message)
                    else:
                        st.error(message)

        st.caption("Secure sign-in · Dengue monitoring prototype")

    st.stop()

# ---------- END LOGIN PAGE ----------








# User has logged in; allow dashboard access.
st.sidebar.success(
    f"Logged in as {st.session_state.username}"
)

if st.sidebar.button("Logout"):
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.rerun()

# ---------- EXISTING DASHBOARD CONTINUES BELOW ----------




st.title("🦟 Dengue Early Warning System")
st.caption("College Project | Disease Surveillance Dashboard")

st.info(
    "Demo prototype: sample data and risk rules are illustrative. "
    "This is not an official outbreak prediction."
)

# Load sample data or user-uploaded CSV
uploaded_file = st.sidebar.file_uploader(
    "Upload dengue CSV",
    type=["csv"]
)

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
else:
    data_path = Path(__file__).parent / "dengue_data.csv"

    if not data_path.exists():
        st.error("dengue_data.csv file app.py ke folder mein nahi mili.")
        st.stop()

    df = pd.read_csv(data_path)

# Validate required columns
required = [
    "week_start", "area", "cases",
    "rainfall_mm", "avg_temp_c"
]

if not all(col in df.columns for col in required):
    st.error(
        "CSV columns sahi nahi hain. Required columns: "
        + ", ".join(required)
    )
    st.stop()

df["week_start"] = pd.to_datetime(
    df["week_start"], errors="coerce"
)

for col in ["cases", "rainfall_mm", "avg_temp_c"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df["area"] = df["area"].astype("string").str.strip()

df = df.dropna(subset=required)
df = df[df["area"] != ""]

if df.empty:
    st.error("CSV mein valid records nahi mile.")
    st.stop()

if (df["cases"] < 0).any():
    st.error("Cases negative nahi ho sakte. CSV check karo.")
    st.stop()

df["cases"] = df["cases"].astype(int)

# Sidebar area filter
st.sidebar.header("Dashboard Filters")

areas = sorted(df["area"].unique().tolist())

selected_areas = st.sidebar.multiselect(
    "Select areas",
    areas,
    default=areas
)

if not selected_areas:
    st.warning("Dashboard dekhne ke liye ek area select karo.")
    st.stop()

filtered = df[df["area"].isin(selected_areas)].copy()

# Summary cards
latest_date = filtered["week_start"].max()

latest_data = filtered[
    filtered["week_start"] == latest_date
]

total_cases = int(filtered["cases"].sum())
latest_cases = int(latest_data["cases"].sum())

weekly = (
    filtered.groupby("week_start")["cases"]
    .sum()
    .sort_index()
)

if len(weekly) >= 2:
    previous_cases = int(weekly.iloc[-2])
    change = latest_cases - previous_cases
else:
    change = 0

c1, c2, c3 = st.columns(3)

c1.metric("Total Reported Cases", f"{total_cases:,}")
c2.metric("Latest Week Cases", f"{latest_cases:,}")
c3.metric("Change vs Previous Week", f"{change:+,}")

st.caption(f"Latest data week: {latest_date:%d %b %Y}")

# Weekly trend chart
st.subheader("📈 Weekly Dengue Trends")

trend = (
    filtered.groupby(
        ["week_start", "area"], as_index=False
    )["cases"].sum()
)

fig = px.line(
    trend,
    x="week_start",
    y="cases",
    color="area",
    markers=True,
    labels={
        "week_start": "Week",
        "cases": "Reported Cases",
        "area": "Area"
    }
)

st.plotly_chart(fig, use_container_width=True)

# Latest area comparison
st.subheader("📊 Area-wise Case Comparison")

area_cases = (
    latest_data.groupby("area", as_index=False)["cases"]
    .sum()
)

bar = px.bar(
    area_cases,
    x="area",
    y="cases",
    color="cases",
    labels={"area": "Area", "cases": "Latest Reported Cases"}
)

st.plotly_chart(bar, use_container_width=True)

# Illustrative risk classification
st.subheader("🚦 Area Risk Monitoring")

risk_rows = []

for area in selected_areas:
    history = (
        df[df["area"] == area]
        .groupby("week_start")["cases"]
        .sum()
        .sort_index()
    )

    current = int(history.iloc[-1])

    previous = (
        int(history.iloc[-2])
        if len(history) >= 2
        else None
    )

    if current >= 20 or (
        previous is not None
        and previous > 0
        and current > previous * 1.5
    ):
        risk = "High"
    elif current >= 10 or (
        previous is not None and current > previous
    ):
        risk = "Moderate"
    else:
        risk = "Low"

    risk_rows.append({
        "Area": area,
        "Latest Cases": current,
        "Previous Week": previous,
        "Risk Level": risk
    })

risk_df = pd.DataFrame(risk_rows)

def color_risk(value):
    colors = {
        "Low": "background-color: #d1fae5; color: #065f46",
        "Moderate": "background-color: #ffedd5; color: #9a3412",
        "High": "background-color: #fee2e2; color: #991b1b"
    }
    return colors.get(value, "")

st.dataframe(
    risk_df.style.map(color_risk, subset=["Risk Level"]),
    use_container_width=True,
    hide_index=True
)

high_areas = risk_df[
    risk_df["Risk Level"] == "High"
]["Area"].tolist()

if high_areas:
    st.warning(
        "Demo alert: review reports for "
        + ", ".join(high_areas)
        + ". This is not an official health warning."
    )
else:
    st.success("No area meets the illustrative High-risk rule.")

# Weather context
st.subheader("🌧️ Weather Context")

weather = (
    filtered.groupby("area", as_index=False)
    .agg(
        Average_Rainfall_mm=("rainfall_mm", "mean"),
        Average_Temperature_C=("avg_temp_c", "mean")
    )
)

st.dataframe(weather, use_container_width=True, hide_index=True)

# Download filtered data
st.download_button(
    "Download Filtered CSV",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="dengue_filtered_data.csv",
    mime="text/csv"
)

with st.expander("View dataset"):
    st.dataframe(filtered, use_container_width=True)

st.caption(
    "Prototype only | Risk categories are not validated "
    "epidemiological predictions."
)





# Next-week baseline forecast
st.subheader("🔮 Next-Week Case Forecast")

forecast_area = st.selectbox(
    "Choose an area to forecast",
    sorted(filtered["area"].unique())
)

result = forecast_next_week(filtered, forecast_area)

if result is None:
    st.warning(
        "Forecast ke liye kam se kam 3 weeks ka "
        "valid case data chahiye."
    )
else:
    st.metric(
        "Estimated cases for next week",
        result["estimated_cases"]
    )

    st.write("Area:", result["area"])
    st.write(
        "Forecast week:",
        result["forecast_week"].strftime("%d %b %Y")
    )
    st.caption(
        "Method: mean of last 3 reported weeks. "
        "This is a simple baseline, not a validated "
        "outbreak prediction."
    )
