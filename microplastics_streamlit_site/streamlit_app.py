
import streamlit as st
import pandas as pd
import numpy as np
import altair as alt

st.set_page_config(page_title="Microplastics Status & Solutions", page_icon="🌊", layout="wide")

# ---- Sidebar ----
st.sidebar.title("🌊 Microplastics Dashboard")
st.sidebar.markdown("Upload your CSV or use the sample dataset in the repo (`data/microplastics_sample.csv`).")

uploaded = st.sidebar.file_uploader("Upload CSV (UTF-8)", type=["csv"])
reduction_cleanup = st.sidebar.slider("Cleanup program effectiveness (%)", 0, 90, 20, step=5)
reduction_policy = st.sidebar.slider("Policy effectiveness (filters/bans) (%)", 0, 90, 15, step=5)
show_map = st.sidebar.checkbox("Show map (if lat/lon available)", value=True)

# ---- Data Load ----
@st.cache_data
def load_data(file):
    df = pd.read_csv(file, parse_dates=["date"])
    # Standardize column names if needed
    df.columns = [c.strip().lower() for c in df.columns]
    if "concentration_ug_per_l" not in df.columns:
        st.warning("Column 'concentration_ug_per_L' not found. Using heuristic to find concentration column.")
        # Attempt to find a numeric column that fits
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(num_cols) > 0:
            df = df.rename(columns={num_cols[0]: "concentration_ug_per_l"})
        else:
            st.stop()
    return df

if uploaded is not None:
    df = load_data(uploaded)
else:
    df = pd.read_csv("data/microplastics_sample.csv", parse_dates=["date"])
    df.columns = [c.strip().lower() for c in df.columns]

# ---- Filters ----
countries = sorted(df["country"].dropna().unique().tolist()) if "country" in df.columns else []
selected_countries = st.multiselect("Filter by country", options=countries, default=countries or None)

if selected_countries:
    df = df[df["country"].isin(selected_countries)]

loc_types = sorted(df["location_type"].dropna().unique().tolist()) if "location_type" in df.columns else []
selected_loc_types = st.multiselect("Filter by location type", options=loc_types, default=loc_types or None)
if selected_loc_types:
    df = df[df["location_type"].isin(selected_loc_types)]

# ---- KPIs ----
col1, col2, col3, col4 = st.columns(4)
n_samples = len(df)
avg_conc = df["concentration_ug_per_l"].mean() if "concentration_ug_per_l" in df.columns else np.nan
median_conc = df["concentration_ug_per_l"].median() if "concentration_ug_per_l" in df.columns else np.nan
hotspot_thresh = df["concentration_ug_per_l"].median() + df["concentration_ug_per_l"].std() if "concentration_ug_per_l" in df.columns else np.nan
n_hotspots = int((df["concentration_ug_per_l"] > hotspot_thresh).sum()) if "concentration_ug_per_l" in df.columns else 0

col1.metric("Samples", f"{n_samples}")
col2.metric("Mean conc. (µg/L)", f"{avg_conc:.1f}" if pd.notnull(avg_conc) else "n/a")
col3.metric("Median conc. (µg/L)", f"{median_conc:.1f}" if pd.notnull(median_conc) else "n/a")
col4.metric("Hotspots (>{:.0f} µg/L)".format(hotspot_thresh) if pd.notnull(hotspot_thresh) else "Hotspots", f"{n_hotspots}")

st.markdown("---")

# ---- Time Series ----
if "date" in df.columns and "concentration_ug_per_l" in df.columns:
    ts = df.groupby(pd.Grouper(key="date", freq="M"), as_index=False)["concentration_ug_per_l"].median()
    base = alt.Chart(ts).mark_line(point=True).encode(
        x=alt.X("date:T", title="Month"),
        y=alt.Y("concentration_ug_per_l:Q", title="Median concentration (µg/L)")
    ).properties(title="Monthly Median Microplastics Concentration")
    st.altair_chart(base, use_container_width=True)

# ---- Category Bar ----
if "category" in df.columns and "concentration_ug_per_l" in df.columns:
    cat = df.groupby("category", as_index=False)["concentration_ug_per_l"].median().sort_values("concentration_ug_per_l", ascending=False)
    bar = alt.Chart(cat).mark_bar().encode(
        x=alt.X("concentration_ug_per_l:Q", title="Median concentration (µg/L)"),
        y=alt.Y("category:N", sort="-x", title="Category"),
        tooltip=["category", "concentration_ug_per_l"]
    ).properties(title="Concentration by Microplastic Category")
    st.altair_chart(bar, use_container_width=True)

# ---- Map (optional) ----
if show_map and {"lat","lon"}.issubset(df.columns):
    st.map(df.rename(columns={"lat":"latitude","lon":"longitude"})[["latitude","longitude"]].dropna())

st.markdown("---")

# ---- Scenario Planner ----
st.subheader("🧪 Scenario: Projected Reduction")
if "concentration_ug_per_l" in df.columns:
    total_reduction = 1 - (1 - reduction_cleanup/100) * (1 - reduction_policy/100)
    df_proj = df.copy()
    df_proj["projected_concentration_ug_per_l"] = df_proj["concentration_ug_per_l"] * (1 - total_reduction)

    comp = df_proj.melt(
        id_vars=[c for c in df_proj.columns if c not in ["concentration_ug_per_l","projected_concentration_ug_per_l"]],
        value_vars=["concentration_ug_per_l","projected_concentration_ug_per_l"],
        var_name="scenario", value_name="value"
    )
    comp["scenario"] = comp["scenario"].replace({
        "concentration_ug_per_l": "Current",
        "projected_concentration_ug_per_l": "Projected"
    })
    comp_ts = comp.groupby(["scenario", pd.Grouper(key="date", freq="M")], as_index=False)["value"].median()
    chart = alt.Chart(comp_ts).mark_line(point=True).encode(
        x=alt.X("date:T", title="Month"),
        y=alt.Y("value:Q", title="Median concentration (µg/L)"),
        color="scenario:N"
    ).properties(title="Current vs Projected Concentration")
    st.altair_chart(chart, use_container_width=True)

    st.info(f"Estimated total reduction = **{total_reduction*100:.1f}%** (cleanup + policy combined).")

# ---- Policy Brief Generator ----
st.subheader("📝 Policy Brief (download)")
brief = st.text_area("Add local context or notes (optional):", "")
avg_now = df["concentration_ug_per_l"].mean() if "concentration_ug_per_l" in df.columns else None

# Guard for df_proj not existing if concentration col missing
try:
    avg_proj = df_proj["projected_concentration_ug_per_l"].mean()
except Exception:
    avg_proj = None

# Build markdown with an f-string inside a normal triple-quoted string by concatenation
policy_md = (
    "# Microplastics Policy Brief\n\n"
    + (f"**Current median concentration:** {median_conc:.1f} µg/L\n" if median_conc is not None else "")
    + (f"**Estimated reduction (combined):** {total_reduction*100:.1f}%\n" if 'total_reduction' in locals() else "")
    + (f"**Projected mean concentration:** {avg_proj:.1f} µg/L\n\n" if avg_proj is not None else "\n")
    + "## Recommended Actions\n"
    + "1. Deploy targeted cleanups at hotspot areas.\n"
    + "2. Install microplastic filters in key outfalls; enforce pre-treatment at high-risk facilities.\n"
    + "3. Seasonal campaigns (post-storm weeks, tourist peaks) with community involvement.\n"
    + "4. Procurement policy: prefer low-shedding textiles; reduce single-use plastic on campus.\n\n"
    + "## Evidence\n"
    + "- Dashboard KPIs and monthly trends indicate persistent hotspots.\n"
    + "- Category analysis highlights priority fragments/films for source control.\n\n"
    + "## Local Context\n"
    + (brief if brief.strip() else "- (Add details in the app and re-download.)") + "\n\n"
    + "*Generated with Streamlit.*\n"
)

st.download_button("⬇️ Download Policy Brief (Markdown)", policy_md, file_name="policy_brief.md")

st.caption("Data schema expected: date, country, location, location_type, category, concentration_ug_per_L, est_daily_intake_mg, lat, lon, notes")
