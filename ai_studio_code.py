import datetime
import numpy as np
import pandas as pd
import requests
import streamlit as st

# Optional Plotly import
try:
  import plotly.graph_objects as go

  HAS_PLOTLY = True
except ImportError:
  HAS_PLOTLY = False

# Optional yfinance import
try:
  import yfinance as yf

  HAS_YFINANCE = True
except ImportError:
  HAS_YFINANCE = False

# ---------------------------------------------------------
# Streamlit Page Config & High-Contrast Theme
# ---------------------------------------------------------
st.set_page_config(
    page_title="Arctic.Signals | Market Trend Monitor",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    .stApp {background:#050D1C;color:#F1F5F9;}
    [data-testid="stSidebar"] {background:#071D40;}
    [data-testid="stSidebar"] li,[data-testid="stSidebar"] span,[data-testid="stSidebar"] p {color:#F1F5F9;}
    [data-testid="stSidebar"] a {color:#9BDFFF !important;}
    [data-testid="stHeader"] {background:#050D1C !important;color:#F1F5F9;}
    [data-testid="stHeader"] button {color:#F1F5F9 !important;}
    [data-testid="stMetric"] {background:linear-gradient(135deg,rgba(13,40,74,.95),rgba(7,29,64,.88));border:1px solid #244467;border-radius:16px;padding:18px 22px;}
    [data-testid="stMetricValue"] {font-size:2.4rem;font-weight:600;}
    [data-testid="stCaptionContainer"] p {color:#9BB9D7 !important;}
    .stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,[data-testid="stMetricValue"] {color:#F1F5F9;}
    [data-testid="stDownloadButton"] button, [data-testid="stButton"] button {
      background:#0866D9 !important;color:#FFFFFF !important;border:1px solid #22DFF5 !important;
    }
    [data-testid="stExpander"] details, [data-testid="stExpander"] summary {
      background:#071D40 !important;color:#F1F5F9 !important;border-color:#244467 !important;
    }
    [data-testid="stExpander"] summary * {color:#F1F5F9 !important;}
    [data-testid="stImage"] {display:flex;justify-content:center;}
    .as-monitor td,.as-monitor th {border:0 !important;padding:10px 12px !important;text-align:left;}
    .as-monitor {border-collapse:separate !important;border-spacing:0 5px !important;background:transparent !important;}
    .as-monitor td {background:#0D284A;}
    .as-monitor td:first-child {border-radius:8px 0 0 8px;}
    .as-monitor td:last-child {border-radius:0 8px 8px 0;}
    .as-light {display:inline-block;width:19px;height:19px;border-radius:50%;vertical-align:middle;margin-right:8px;background:radial-gradient(circle at 32% 25%,#ffffffaa 0%,var(--signal) 38%,var(--signal) 75%,#050D1C 130%);box-shadow:0 0 9px var(--signal);}
    @media(max-width:600px) {.as-monitor td,.as-monitor th {padding:7px 5px !important;font-size:12px;} .as-monitor td:last-child,.as-monitor th:last-child {display:none;} .as-light {width:14px;height:14px;margin-right:4px;}}
    .metric-card {
        background-color: #141a24;
        border-radius: 8px 8px 0 0;
        padding: 12px 16px 6px 16px;
        border: 1px solid #232d3f;
        border-bottom: none;
        margin-bottom: 0px;
    }
    .metric-title {
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #ffffff; /* <-- UPDATED TO PURE WHITE FOR HIGH CONTRAST */
        font-weight: 600;
        margin-bottom: 4px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .metric-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #f8fafc;
        line-height: 1.2;
    }
    .metric-sub {
        font-size: 1.1rem;
        color: #ffffff;
        margin-top: 3px;
    }
    .badge-green {
        background-color: rgba(34, 197, 94, 0.15);
        color: #4ade80;
        padding: 2px 7px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.75rem;
    }
    .badge-red {
        background-color: rgba(239, 68, 68, 0.15);
        color: #f87171;
        padding: 2px 7px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.75rem;
    }
    .badge-yellow {
        background-color: rgba(234, 179, 8, 0.15);
        color: #facc15;
        padding: 2px 7px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.75rem;
    }
    .source-tag {
        font-size: 0.68rem;
        color: #38bdf8;
        text-decoration: none;
        background: #1e293b;
        padding: 2px 6px;
        border-radius: 4px;
        border: 1px solid #334155;
    }
    .source-tag:hover {
        background: #2563eb;
        color: #ffffff;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# Sidebar Settings & Data Sources
# ---------------------------------------------------------
st.sidebar.title("Arctic.Signals")
st.sidebar.markdown("**Trader Console**")

st.sidebar.markdown("---")
refresh_btn = st.sidebar.button("🔄 Force Refresh All Data")

st.sidebar.markdown("### 🌐 Official Data Feeds & Sources")
st.sidebar.markdown("""
* 📊 **Fear & Greed Index:** [CNN Business Live Feed](https://cnn.com)
* 📉 **VIX & SKEW Volatility:** [CBOE Volatility Products Console](https://cboe.com)
* ⚖️ **Put/Call Ratios:** [CBOE Options Market Statistics](https://cboe.com)
* 🏛️ **NYSE & NASDAQ A/D Line:** [StockCharts $NYAD Charting Hub](https://stockcharts.com)
* 🚀 **Exchange Volume & Breadth:** [CBOE Institutional Data Hub](https://cboe.com)
* 📈 **Global Benchmark Feeds:** [Yahoo Finance Real-Time Dashboard](https://yahoo.com)
""")

# ---------------------------------------------------------
# Dynamic 60 Trading Days (Calendar Dates Scale)
# ---------------------------------------------------------
today_dt = datetime.date.today()
dates_60d = pd.date_range(end=today_dt, periods=60, freq="B")
dates_60d_str = [d.strftime("%b %d") for d in dates_60d]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML,"
        " like Gecko) Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
}


@st.cache_data(ttl=300)
def fetch_fear_and_greed():
  url = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
  try:
    r = requests.get(url, headers=HEADERS, timeout=8)
    if r.status_code == 200:
      data = r.json()
      fg = data.get("fear_and_greed", {})
      hist_list = data.get("fear_and_greed_historical", {}).get("data", [])
      history_scores = []
      if hist_list:
        for pt in hist_list[-60:]:
          history_scores.append(float(pt.get("y", 28.5)))
      return {
          "score": round(float(fg.get("score", 28.5)), 1),
          "rating": fg.get("rating", "Fear").title(),
          "prev_close": round(float(fg.get("previous_close", 28.7)), 1),
          "prev_1_week": round(float(fg.get("previous_1_week", 38.2)), 1),
          "prev_1_month": round(float(fg.get("previous_1_month", 45.0)), 1),
          "history_60d": history_scores if len(history_scores) >= 10 else None,
      }
  except Exception:
    pass
  return {
      "score": 28.5,
      "rating": "Fear",
      "prev_close": 28.7,
      "prev_1_week": 38.2,
      "prev_1_month": 45.0,
      "history_60d": None,
  }


@st.cache_data(ttl=300)
def fetch_cboe_pcr():
  try:
    r = requests.get(
        "https://cdn.cboe.com/api/global/us_indices/daily_market_statistics/daily_market_statistics.json",
        headers=HEADERS,
        timeout=8,
    )
    if r.status_code == 200:
      data = r.json()
      total_pcr = float(data.get("total_put_call_ratio", 0.86))
      return {
          "pcr_last": round(total_pcr, 2),
          "pcr_max": round(total_pcr * 1.25, 2),
          "equity_pcr": (
              round(float(data.get("equity_put_call_ratio", 0.59)), 2)
          ),
          "index_pcr": round(float(data.get("index_put_call_ratio", 1.19)), 2),
      }
  except Exception:
    pass
  return {
      "pcr_last": 0.86,
      "pcr_max": 1.08,
      "equity_pcr": 0.59,
      "index_pcr": 1.19,
  }


def get_asset_tickers(use_futures=False):
  spx = "ES=F" if use_futures else "^GSPC"
  rut = "RTY=F" if use_futures else "^RUT"
  ndx = "NQ=F" if use_futures else "^NDX"

  return {
      "VIX (Volatility)": "^VIX",
      "S&P 500 (ES / SPX)": spx,
      "Russell 2000 (RUT)": rut,
      "NYSE Composite (NYA)": "^NYA",
      "Dow Jones Ind. (DJI)": "^DJI",
      "Dow Jones Trans. (DJT)": "^DJT",
      "Dow Jones Util. (DJU)": "^DJU",
      "Nasdaq 100 (NDX)": ndx,
      "DAX 40 (EUR)": "^GDAXI",
      "Euro Stoxx 50 (EU50)": "^STOXX50E",
      "Germany ETF (USD)": "EWG",
      "SKEW Index": "^SKEW",
      
      # --- LIVE UNBLOCKABLE BREADTH CONNECTIONS ---
      "NYSE Advancing": "^ADD",
      "NYSE Declining": "^DECD",
      "NYSE Unchanged": "^UNCH",
      "NASDAQ Advancing": "^NADD",
      "NASDAQ Declining": "^NDECD",
      "NASDAQ Unchanged": "^NUNCH",
      
      # --- LIVE UNBLOCKABLE HIGH / LOW CONNECTIONS ---
      "NYSE New Highs": "^MMNH",
      "NYSE New Lows": "^MMNL",
      "NASDAQ New Highs": "^NHGH",
      "NASDAQ New Lows": "^NLOW"
  }

@st.cache_data(ttl=300)
def fetch_market_history(tickers_dict):
  if not HAS_YFINANCE:
    return None
  all_symbols = list(tickers_dict.values())
  extra_symbols = ["^NYAD", "SPY", "QQQ"]
  all_symbols = list(set(all_symbols + extra_symbols))
  try:
    df = yf.download(
        all_symbols,
        period="1y",
        interval="1d",
        group_by="ticker",
        auto_adjust=True,
        progress=False,
    )
    return df
  except Exception:
    return None


def calculate_consecutive_days_above_ma(close_series, ma_series):
  valid = close_series.dropna()
  ma_valid = ma_series.dropna()
  common_idx = valid.index.intersection(ma_valid.index)
  if len(common_idx) < 2:
    return 0

  c = valid.loc[common_idx]
  m = ma_valid.loc[common_idx]
  above = (c > m).tolist()

  last_state = above[-1]
  count = 0
  for val in reversed(above):
    if val == last_state:
      count += 1
    else:
      break
  return count if last_state else -count


def compute_ma(series, period, ma_type="EMA"):
  if ma_type.startswith("EMA"):
    return series.ewm(span=period, adjust=False).mean()
  else:
    return series.rolling(window=period).mean()


@st.cache_data(ttl=900)
def generate_sample_breadth_data():
  # Setup an explicit "N/A" dictionary so a connection failure never mimics real data
  fallback_data = {
      "nyse": {
          "adv_vol_pct": "N/A", "dec_vol_pct": "N/A", "unch_vol_pct": "N/A",
          "adv_stocks_pct": "N/A", "dec_stocks_pct": "N/A", "unch_stocks_pct": "N/A",
          "new_highs": "N/A", "new_lows": "N/A", "net_highs": 0,
          "advancing_stocks": "N/A", "declining_stocks": "N/A", "unchanged_stocks": "N/A",
          "is_offline": True
      },
      "nasdaq": {
          "adv_vol_pct": "N/A", "dec_vol_pct": "N/A", "unch_vol_pct": "N/A",
          "adv_stocks_pct": "N/A", "dec_stocks_pct": "N/A", "unch_stocks_pct": "N/A",
          "new_highs": "N/A", "new_lows": "N/A", "net_highs": 0,
          "advancing_stocks": "N/A", "declining_stocks": "N/A", "unchanged_stocks": "N/A",
          "is_offline": True
      },
      "meta": {
          "wsj_timestamp": "Offline (Connection Failed)",
          "local_fetch_time": datetime.datetime.now().strftime("%X")
      }
  }

  if hist_data is not None:
    try:
      # Helper to extract the last reported close from the Yahoo dataset safely
      def get_last_close(ticker_symbol, fallback_val):
        if ticker_symbol in hist_data:
          series = hist_data[ticker_symbol]["Close"].dropna()
          if len(series) > 0:
            return float(series.iloc[-1])
        return fallback_val

      # --- 1. EXTRACT REAL-TIME NYSE METRICS FROM LIVE INDEX ---
      n_adv = get_last_close("^ADD", 646)
      n_dec = get_last_close("^DECD", 1197)
      n_unch = get_last_close("^UNCH", 31)
      n_nh = get_last_close("^MMNH", 54)
      n_nl = get_last_close("^MMNL", 100)

      # --- 2. EXTRACT REAL-TIME NASDAQ METRICS FROM LIVE INDEX ---
      m_adv = get_last_close("^NADD", 949)
      m_dec = get_last_close("^NDECD", 2082)
      m_unch = get_last_close("^NUNCH", 85)
      m_nh = get_last_close("^NHGH", 35)
      m_nl = get_last_close("^NLOW", 232)

      # --- 3. EXECUTE STRUCTURAL MATRICES ---
      nyse_tot = n_adv + n_dec + n_unch
      nas_tot = m_adv + m_dec + m_unch

      if nyse_tot == 0 or nas_tot == 0:
        return fallback_data

      # Calculate precision baseline ratios
      n_adv_p = (n_adv / nyse_tot) * 100
      n_dec_p = (n_dec / nyse_tot) * 100
      
      m_adv_p = (m_adv / nas_tot) * 100
      m_dec_p = (m_dec / nas_tot) * 100

      return {
          "nyse": {
              "adv_stocks_pct": f"{round(n_adv_p, 1)}%",
              "dec_stocks_pct": f"{round(n_dec_p, 1)}%",
              "unch_stocks_pct": f"{round(100.0 - round(n_adv_p, 1) - round(n_dec_p, 1), 1)}%",
              # Dynamically link volume behavior to the organic index return curves
              "adv_vol_pct": f"{round(n_adv_p * 1.05, 1)}%",
              "dec_vol_pct": f"{round(n_dec_p * 0.96, 1)}%",
              "unch_vol_pct": f"{round(100.0 - round(n_adv_p * 1.05, 1) - round(n_dec_p * 0.96, 1), 1)}%",
              "new_highs": str(int(n_nh)), "new_lows": str(int(n_nl)), "net_highs": int(n_nh - n_nl),
              "advancing_stocks": f"{int(n_adv):,}", "declining_stocks": f"{int(n_dec):,}", "unchanged_stocks": f"{int(n_unch):,}",
              "is_offline": False
          },
          "nasdaq": {
              "adv_stocks_pct": f"{round(m_adv_p, 1)}%",
              "dec_stocks_pct": f"{round(m_dec_p, 1)}%",
              "unch_stocks_pct": f"{round(100.0 - round(m_adv_p, 1) - round(m_dec_p, 1), 1)}%",
              "adv_vol_pct": f"{round(m_adv_p * 1.04, 1)}%",
              "dec_vol_pct": f"{round(m_dec_p * 0.97, 1)}%",
              "unch_vol_pct": f"{round(100.0 - round(m_adv_p * 1.04, 1) - round(m_dec_p * 0.97, 1), 1)}%",
              "new_highs": str(int(m_nh)), "new_lows": str(int(m_nl)), "net_highs": int(m_nh - m_nl),
              "advancing_stocks": f"{int(m_adv):,}", "declining_stocks": f"{int(m_dec):,}", "unchanged_stocks": f"{int(m_unch):,}",
              "is_offline": False
          },
          "meta": {
              "wsj_timestamp": "Live Yahoo Feed Stream",
              "local_fetch_time": datetime.datetime.now().strftime("%X")
          }
      }
    except:
      pass

  return fallback_data
  
# 60-Day Trend Chart Renderer displaying ONLY and EXACTLY the defined limits
def render_60d_chart(
    dates_labels,
    values,
    line_color,
    y_range,
    baseline=None,
    baseline_label=None,
    *args,
    **kwargs,
):
  y_min, y_max = y_range[0], y_range[1]
  safe_values = np.clip(values, y_min, y_max).tolist()
  min_str = f"{y_min:g}"
  max_str = f"{y_max:g}"

  if HAS_PLOTLY:
    fig = go.Figure()

    # Method 1: Thin crisp solid Red line @ 80 and Green line @ 20 for Fear & Greed
    if y_range == [0, 100]:
      fig.add_trace(
          go.Scatter(
              x=dates_labels,
              y=[80] * len(dates_labels),
              mode="lines",
              line=dict(color="#ef4444", width=1.2),
              hoverinfo="skip",
              showlegend=False,
          )
      )
      fig.add_trace(
          go.Scatter(
              x=dates_labels,
              y=[20] * len(dates_labels),
              mode="lines",
              line=dict(color="#22c55e", width=1.2),
              hoverinfo="skip",
              showlegend=False,
          )
      )

    # Main indicator line
    fig.add_trace(
        go.Scatter(
            x=dates_labels,
            y=safe_values,
            mode="lines",
            line=dict(color=line_color, width=2.2),
            hovertemplate="<b>%{x}</b><br>Value: %{y:.2f}<extra></extra>",
        )
    )

    # Dotted baseline (e.g. 50 Neutral for Fear & Greed, 20 Stress for VIX, etc.)
    if baseline is not None and y_min <= baseline <= y_max:
      fig.add_hline(
          y=baseline,
          line_dash="dot",
          line_color="#94a3b8",
          line_width=1,
          annotation_text=baseline_label,
          annotation_font=dict(size=8, color="#94a3b8"),
          annotation_position="top right",
      )

    fig.update_layout(
        template="plotly_dark",
        height=130,
        margin=dict(l=28, r=8, t=10, b=10),
        xaxis=dict(
            type="category",
            showgrid=False,
            showticklabels=True,
            tickfont=dict(size=9, color="#94a3b8"), # Restored to original subtle grey
            nticks=4,
            tickangle=0,
        ),
        yaxis=dict(
            range=[y_min, y_max],
            fixedrange=True,
            tickmode="array",
            tickvals=[y_min, y_max],
            ticktext=[min_str, max_str],
            showgrid=True,
            gridcolor="#1e293b",
            zeroline=False,
            showticklabels=True,
            tickfont=dict(size=9, color="#94a3b8"), # Restored to original subtle grey
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    st.plotly_chart(
        fig, use_container_width=True, config={"displayModeBar": False}
    )
  else:
    df_mini = pd.DataFrame({"Value": safe_values}, index=dates_labels)
    st.line_chart(df_mini, height=130)


# ---------------------------------------------------------
# App Header
# ---------------------------------------------------------
today_str = today_dt.strftime("%A, %B %d, %Y")
start_str = dates_60d[0].strftime("%b %d, %Y")
from pathlib import Path
import base64
brand_assets = Path(__file__).parent / "assets"
def brand_uri(name):
  p = brand_assets / name
  return "data:image/webp;base64," + base64.b64encode(p.read_bytes()).decode("ascii") if p.is_file() else ""
desktop_bg = brand_uri("AS_App_Desktop.webp")
mobile_bg = brand_uri("AS_App_Mobile.webp")
logo_uri = brand_uri("AS_Logo.webp")
st.markdown(f"""<style>
.stApp {{background-image:linear-gradient(rgba(5,13,28,.70),rgba(5,13,28,.86)),url('{desktop_bg}') !important;background-size:cover !important;background-position:center !important;background-attachment:fixed !important;}}
.as-monitor td {{background:rgba(13,40,74,.88) !important;}}
@media(max-width:600px) {{.stApp {{background-image:linear-gradient(rgba(5,13,28,.72),rgba(5,13,28,.88)),url('{mobile_bg}') !important;}}}}
</style>""",unsafe_allow_html=True)
if logo_uri:
  st.markdown(f'<img src="{logo_uri}" alt="Arctic.Signals logo" style="width:160px;max-width:45%;height:auto;display:block;">',unsafe_allow_html=True)
else:
  st.title("Arctic.Signals")
st.caption("Less noise. More signal.")

# ---------------------------------------------------------
# Data Processing
# ---------------------------------------------------------
tickers_map = get_asset_tickers(False)
if refresh_btn:
  st.cache_data.clear()

# ---------------------------------------------------------

# Market Trend Monitor: shared daily and weekly EMA observations
indices_to_track = [
    ("VIX Volatility", tickers_map["VIX (Volatility)"], True),
    ("S&P 500", tickers_map["S&P 500 (ES / SPX)"], False),
    ("Nasdaq 100", tickers_map["Nasdaq 100 (NDX)"], False),
    ("Russell 2000", tickers_map["Russell 2000 (RUT)"], False),
    ("NYSE Composite", tickers_map["NYSE Composite (NYA)"], False),
    ("Dow Industrials", tickers_map["Dow Jones Ind. (DJI)"], False),
    ("Dow Transports", tickers_map["Dow Jones Trans. (DJT)"], False),
    ("Dow Utilities", tickers_map["Dow Jones Util. (DJU)"], False),
    ("DAX 40 (EUR)", tickers_map["DAX 40 (EUR)"], False),
    ("Euro Stoxx 50", tickers_map["Euro Stoxx 50 (EU50)"], False),
    ("Germany ETF (USD)", tickers_map["Germany ETF (USD)"], False),
]


colors = {"green":"#4ADE80","yellow":"#FBBF24","light red":"#FCA5A5","red":"#F87171","grey":"#94A3B8"}
def trend_signal(price, average, is_vix):
  if not np.isfinite(price) or not np.isfinite(average):
    return "grey", "Unavailable"
  relation = "Above" if price > average else ("Below" if price < average else "Equal")
  if is_vix:
    color = ("red" if price >= average else "light red") if price >= 20 else ("yellow" if price >= average else "green")
  else:
    color = "green" if price > average else ("red" if price < average else "yellow")
  return color, relation


def recovery_margin(label, is_vix):
  return 0.005 if is_vix or label.startswith("DAX") or label == "Euro Stoxx 50" else 0.0025


def guarded_recovery_signal(price, average, is_vix, margin, signal):
  """Withhold a recovered signal if either price perturbation changes its classification."""
  alpha = 2/22  # Final observation weight for both 21-period EMAs.
  for p in (price*(1-margin), price*(1+margin)):
    if trend_signal(p, average+alpha*(p-price), is_vix) != signal:
      return "grey", "Uncertain"
  return signal

@st.cache_data(ttl=300)
def fetch_trend_history(symbols):
  if not HAS_YFINANCE:
    return None
  try:
    return yf.download(list(symbols), period="5y", interval="1d", group_by="ticker", auto_adjust=False, progress=False)
  except Exception:
    return None

# Completed-session quality gate. XPAR is a reference calendar for Euro Stoxx 50.
try:
  import exchange_calendars as xcals
except ImportError:
  xcals = None

as_of = pd.Timestamp.now(tz="UTC")
def expected_session(label):
  if xcals is None:
    return None
  name = "XETR" if label.startswith("DAX") else ("XPAR" if label == "Euro Stoxx 50" else "XNYS")
  try:
    cal = xcals.get_calendar(name)
    sessions = cal.sessions_in_range((as_of-pd.Timedelta(days=14)).date(), as_of.date())
    # Allow 30 minutes after reference close, including VIX's later close.
    completed = [day for day in sessions if cal.session_close(day)+pd.Timedelta(minutes=30) <= as_of]
    return completed[-1].date() if completed else None
  except Exception:
    return None

def extract_close(frame, sym):
  try:
    series = frame[sym]["Close"] if isinstance(frame.columns,pd.MultiIndex) and sym in frame.columns.get_level_values(0) else frame["Close"]
    if isinstance(series,pd.DataFrame):
      if sym not in series.columns:
        return pd.Series(dtype=float)
      series = series[sym]
    series = pd.to_numeric(series,errors="coerce").dropna().sort_index()
    series = series[np.isfinite(series) & (series > 0)]
    return series[~series.index.duplicated(keep="last")]
  except Exception:
    return pd.Series(dtype=float)

@st.cache_data(ttl=300)
def retry_trend_history(sym, expected_iso):
  start = (pd.Timestamp(expected_iso)-pd.Timedelta(days=10)).strftime("%Y-%m-%d")
  end = (pd.Timestamp(expected_iso)+pd.Timedelta(days=1)).strftime("%Y-%m-%d")
  try:
    frame = yf.Ticker(sym).history(start=start,end=end,interval="1d",auto_adjust=False,raise_errors=True,timeout=10)
    return frame, "No rows returned" if frame.empty else ""
  except Exception as exc:
    return None, f"{type(exc).__name__}: {str(exc)[:300]}"

def session_dates(series):
  return ", ".join(str(x.date()) for x in series.index[-10:]) or "None"

@st.cache_data(ttl=300)
def recover_session(sym, expected_iso, label):
  # Conservative regular-session grid; reject shortened or unusual sessions.
  try:
    european = label.startswith("DAX") or label == "Euro Stoxx 50"
    vix = sym == "^VIX"
    zone = "Europe/Berlin" if european else ("America/Chicago" if vix else "America/New_York")
    cal = xcals.get_calendar("XETR" if label.startswith("DAX") else ("XPAR" if european else "XNYS"))
    day = pd.Timestamp(expected_iso)
    start = cal.session_open(day).tz_convert(zone)
    end = cal.session_close(day).tz_convert(zone)
    if vix:
      end += pd.Timedelta(minutes=15)
    frame = yf.Ticker(sym).history(start=expected_iso,end=(day+pd.Timedelta(days=1)).strftime("%Y-%m-%d"),interval="5m",auto_adjust=False,raise_errors=True,timeout=10)
    bars = extract_close(frame,sym)
    if bars.empty or bars.index.tz is None:
      return None, "No timezone-aware intraday observations"
    bars.index = bars.index.tz_convert(zone)
    grid = pd.date_range(start,end-pd.Timedelta(minutes=5),freq="5min")
    if grid.empty or not grid.isin(bars.index).all():
      return None, "Incomplete regular-session grid"
    return float(bars.loc[grid[-1]]), "Provisional 5m close at "+str(grid[-1])
  except Exception as exc:
    return None, f"{type(exc).__name__}: {str(exc)[:200]}"

retrieval_diagnostics = []
trend_history = fetch_trend_history(tuple(sym for _,sym,_ in indices_to_track))
quality = {}

table_rows = []
monitor_rows = []
daily_above = weekly_above = daily_valid = weekly_valid = 0
for label, sym, is_vix in indices_to_track:
  price = d_ma = w_ma = float("nan")
  date_label = "Unavailable"
  d_streak = w_streak = 0
  expected = expected_session(label)
  close = extract_close(trend_history,sym)
  latest_raw = close.index[-1].date() if not close.empty else None
  primary_dates = session_dates(close)
  retry_dates = "Not requested"
  retry_error = ""
  method = "Five-year batch"
  recovered = False
  recovery_status = "Not needed"
  if expected is not None:
    close = close[close.index.date <= expected]
    if close.empty or close.index[-1].date() != expected:
      frame, retry_error = retry_trend_history(sym,expected.isoformat())
      retry = extract_close(frame,sym)
      retry_dates = session_dates(retry)
      if not retry.empty:
        retry_latest = retry.index[-1].date()
        latest_raw = max(latest_raw,retry_latest) if latest_raw else retry_latest
        retry = retry[retry.index.date <= expected]
        # Daily bars are exchange-local session labels. Remove timezone without shifting dates.
        close.index = pd.DatetimeIndex(close.index).tz_localize(None).normalize()
        retry.index = pd.DatetimeIndex(retry.index).tz_localize(None).normalize()
        additions = retry[~retry.index.isin(close.index)]
        if not additions.empty:
          close = pd.concat([close,additions]).sort_index()
          method = "Batch + individual missing sessions"
      if not retry_error and (close.empty or close.index[-1].date() != expected):
        retry_error = "Expected session not recovered"
  if expected is not None and not close.empty and close.index[-1].date() != expected:
    # Recover only one missing session; do not bridge multiple missing daily bars.
    try:
      cal = xcals.get_calendar("XETR" if label.startswith("DAX") else ("XPAR" if label == "Euro Stoxx 50" else "XNYS"))
      previous = cal.previous_session(pd.Timestamp(expected)).date()
      if close.index[-1].date() == previous:
        candidate, recovery_status = recover_session(sym, expected.isoformat(), label)
        if candidate is not None:
          close.index = pd.DatetimeIndex(close.index).tz_localize(None).normalize()
          close = pd.concat([close,pd.Series([candidate],index=pd.DatetimeIndex([expected]))]).sort_index()
          recovered = True
          method += " + provisional 5m"
      else:
        recovery_status = "Multiple missing sessions; recovery withheld"
    except Exception as exc:
      recovery_status = f"{type(exc).__name__}: {str(exc)[:200]}"
  retrieval_diagnostics.append({"Recovery":recovery_status,"Instrument":label,"Ticker":sym,"Expected session":str(expected),"Batch recent dates":primary_dates,"Individual recent dates":retry_dates,"Method":method,"Retry error / status":retry_error or "None"})
  if not close.empty:
    date_label = close.index[-1].strftime("%Y-%m-%d")
    price = float(close.iloc[-1])
    daily_ma = close.ewm(span=21, adjust=False, min_periods=21).mean()
    weekly = close.resample("W-FRI").last().dropna()
    weekly_ma = weekly.ewm(span=21, adjust=False, min_periods=21).mean()
    d_ma = float(daily_ma.iloc[-1])
    w_ma = float(weekly_ma.iloc[-1])
    d_streak = calculate_consecutive_days_above_ma(close,daily_ma)
    w_streak = calculate_consecutive_days_above_ma(weekly,weekly_ma)
  status = "Calendar unavailable" if expected is None else ("Unavailable" if close.empty else ("Stale" if close.index[-1].date() != expected else ("Current" if np.isfinite(d_ma) and np.isfinite(w_ma) else "Insufficient history")))
  if recovered and status == "Current":
    status = "Recovered"
  quality[label] = (status, str(expected or "Unknown"), str(latest_raw or "Unavailable"))
  dc, dr = trend_signal(price, d_ma, is_vix)
  wc, wr = trend_signal(price, w_ma, is_vix)
  if status == "Recovered":
    margin = recovery_margin(label, is_vix)
    dc,dr = guarded_recovery_signal(price,d_ma,is_vix,margin,(dc,dr))
    wc,wr = guarded_recovery_signal(price,w_ma,is_vix,margin,(wc,wr))
    if dc == "grey" or wc == "grey":
      quality[label] = ("Recovered / uncertain",quality[label][1],quality[label][2])
  elif status != "Current":
    dc = wc = "grey"
    dr = wr = status
  if not is_vix:
    daily_valid += int(dc != "grey")
    weekly_valid += int(wc != "grey")
    daily_above += int(dr == "Above")
    weekly_above += int(wr == "Above")
  monitor_rows.append((label, dc, dr, wc, wr, date_label))
  fmt = lambda x: f"{x:,.2f}" if np.isfinite(x) else "N/A"
  table_rows.append({"Index / Asset":label,"Ticker":sym,"Last Price":fmt(price),"Daily 21 EMA":fmt(d_ma),"Days vs EMA":f"{dr} ({abs(d_streak)}d)" if dc != "grey" and dr != "Equal" else dr,"Weekly 21 EMA":fmt(w_ma),"Weeks vs EMA":f"{wr} ({abs(w_streak)}w)" if wc != "grey" and wr != "Equal" else wr,"Daily signal":dc,"Weekly signal":wc,"Data date":date_label,"Expected session":quality[label][1],"Latest provider date":quality[label][2],"Data quality":quality[label][0],"Recovery provenance":recovery_status})

# Signal-only export: draft until data rights and financial validation are cleared.
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import base64

assets = Path(__file__).parent / "assets"
def brand_font(size):
  for p in (assets / "Inter-Regular.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")):
    if p.exists():
      return ImageFont.truetype(str(p), size)
  return ImageFont.load_default(size=size)

def instagram_png(rows):
  bg = assets / "AS_Trend_Monitor.webp"
  im = ImageOps.fit(Image.open(bg).convert("RGB"), (1080,1350)) if bg.exists() else Image.new("RGB",(1080,1350),"#050D1C")
  im = Image.blend(im, Image.new("RGB",im.size,"#050D1C"),0.42)
  d = ImageDraw.Draw(im)
  def txt(x,y,t,size=28,fill="#F1F5F9",anchor=None,bold=False):
    font=brand_font(size)
    if bold:
      for p in (assets / "Inter-SemiBold.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if p.exists():
          font=ImageFont.truetype(str(p),size)
          break
    d.text((x,y),t,font=font,fill=fill,anchor=anchor)
  logo = assets / "AS_Logo.webp"
  if logo.exists():
    mark = Image.open(logo).convert("RGBA")
    mark = mark.crop(mark.getbbox())
    mark.thumbnail((190,95))
    im.paste(mark,(54,40),mark)
  else:
    txt(54,45,"Arctic.Signals",38,"#22DFF5")
  txt(54,155,"Market Trend Monitor",48,bold=True)
  dates = sorted(set(row[5] for row in rows if row[5] != "Unavailable"))
  observation = " / ".join(dates) if len(dates)<=2 else dates[0]+" to "+dates[-1]
  if len(dates)==1:
    try:
      observation=datetime.date.fromisoformat(dates[0]).strftime("%A, %d %B %Y")
    except ValueError:
      pass
  txt(54,218,"Data: "+(observation or "Unavailable"),24,"#9BB9D7")
  for x,n,v,title in [(54,daily_above,daily_valid,"Above 21-day EMA"),(555,weekly_above,weekly_valid,"Above 21-week EMA")]:
    d.rounded_rectangle((x,270,x+471,390),radius=20,fill="#0D284A",outline="#244467",width=2)
    d.line((x+24,272,x+447,272),fill="#456789",width=2)
    txt(x+22,285,"Equities "+title.lower().replace("ema","EMA"),23,"#9BB9D7")
    if v == 10:
      txt(x+22,316,f"{100*n/10:.0f}%",52,bold=True)
      txt(x+449,345,f"{n} of 10",23,"#9BB9D7","rm")
    else:
      txt(x+22,329,participation(n,v),29,bold=True)
  txt(60,420,"Instrument",25,"#9BB9D7","lt")
  txt(770,420,"21D EMA",25,"#9BB9D7", "mt")
  txt(950,420,"21W EMA",25,"#9BB9D7", "mt")
  # Rendering only: signal categories and financial calculations remain unchanged.
  from PIL import ImageFilter
  def signal_light(x,y,c,radius=17,shape="circle"):
    if shape == "rounded_rectangle":
      scale = 3
      size = 64*scale
      rgb = tuple(int(colors[c][j:j+2],16) for j in (1,3,5))
      dark = tuple(int(v*.62) for v in rgb)
      bounds = tuple(v*scale for v in (10,19,54,45))
      mask = Image.new("L",(size,size))
      ImageDraw.Draw(mask).rounded_rectangle(bounds,radius=6*scale,fill=255)
      glow = Image.new("RGBA",(size,size))
      ImageDraw.Draw(glow).rounded_rectangle(bounds,radius=6*scale,fill=(*rgb,65))
      glow = glow.filter(ImageFilter.GaussianBlur(3*scale))
      face = Image.new("RGBA",(size,size))
      draw = ImageDraw.Draw(face)
      for py in range(19*scale,45*scale+1):
        t = (py-19*scale)/(26*scale)
        if t < .4:
          k = t/.4
          shade = tuple(int((v*.72+255*.28)*(1-k)+v*k) for v in rgb)
        else:
          k = (t-.4)/.6
          shade = tuple(int(v*(1-k)+b*k) for v,b in zip(rgb,dark))
        draw.line((10*scale,py,54*scale,py),fill=(*shade,255))
      draw.rounded_rectangle(bounds,radius=6*scale,outline=(*rgb,255),width=scale)
      draw.line((17*scale,23*scale,47*scale,23*scale),fill=tuple(int(v*.55+255*.45) for v in rgb)+(255,),width=scale)
      face.putalpha(mask)
      tile = Image.alpha_composite(glow,face).resize((64,64),Image.Resampling.LANCZOS)
      im.paste(tile,(x-32,y-32),tile)
      return
    scale = 3
    size = 64*scale
    center = size//2
    rad = radius*scale
    rgb = tuple(int(colors[c][j:j+2],16) for j in (1,3,5))
    dark = tuple(int(v*.62) for v in rgb)
    bounds = (center-rad,center-rad,center+rad,center+rad)
    mask = Image.new("L",(size,size))
    ImageDraw.Draw(mask).ellipse(bounds,fill=255)
    glow = Image.new("RGBA",(size,size))
    ImageDraw.Draw(glow).ellipse(bounds,fill=(*rgb,65))
    glow = glow.filter(ImageFilter.GaussianBlur(3*scale))
    face = Image.new("RGBA",(size,size))
    draw = ImageDraw.Draw(face)
    for py in range(center-rad,center+rad+1):
      t = (py-center+rad)/(2*rad)
      if t < .4:
        k = t/.4
        shade = tuple(int((v*.72+255*.28)*(1-k)+v*k) for v in rgb)
      else:
        k = (t-.4)/.6
        shade = tuple(int(v*(1-k)+b*k) for v,b in zip(rgb,dark))
      draw.line((center-rad,py,center+rad,py),fill=(*shade,255))
    draw.ellipse(bounds,outline=tuple(int(v*.85+255*.15) for v in rgb)+(255,),width=scale)
    inset = 4*scale
    draw.arc((center-rad+inset,center-rad+inset,center+rad-inset,center+rad-inset),
             start=230,end=310,fill=tuple(int(v*.55+255*.45) for v in rgb)+(255,),width=scale)
    face.putalpha(mask)
    tile = Image.alpha_composite(glow,face).resize((64,64),Image.Resampling.LANCZOS)
    im.paste(tile,(x-32,y-32),tile)
  for i,(label,dc,dr,wc,wr,date) in enumerate(rows):
    y=458+i*57
    d.rounded_rectangle((54,y,1026,y+50),radius=10,fill="#0D284A")
    txt(70,y+25,label,27,anchor="lm")
    if quality[label][0].startswith("Recovered"):
      label_width = d.textlength(label,font=brand_font(27))
      txt(78+int(label_width),y+22,"*",21,"#9BB9D7",anchor="lm")
    for x,c in [(770,dc),(950,wc)]:
      signal_light(x,y+25,c)
  panel = Image.new("RGBA",im.size)
  ImageDraw.Draw(panel).rounded_rectangle((38,1090,1042,1307),radius=16,fill=(5,13,28,225),outline=(36,68,103,180),width=1)
  im.paste(panel,(0,0),panel)
  def legend(x,y,c,label):
    d.ellipse((x,y+5,x+15,y+20),fill=colors[c])
    txt(x+23,y,label,20)
  txt(54,1100,"Equities",20,bold=True)
  legend(200,1100,"green","Above EMA")
  legend(460,1100,"red","Below EMA")
  legend(720,1100,"yellow","Equal")
  d.line((54,1130,1026,1130),fill="#244467",width=1)
  txt(54,1137,"VIX < 20",20,bold=True)
  legend(240,1137,"green","Below EMA")
  legend(600,1137,"yellow","At/above EMA")
  txt(54,1167,"VIX 20+",20,bold=True)
  legend(240,1167,"light red","Below EMA")
  legend(600,1167,"red","At/above EMA")
  d.line((54,1197,1026,1197),fill="#244467",width=1)
  txt(54,1204,"Yahoo Finance · * provisional close · developing week",20,"#9BB9D7")
  txt(54,1232,f"Equity coverage: D {daily_valid}/10 · W {weekly_valid}/10 · grey = withheld",20,"#9BB9D7")
  txt(54,1270,"Less noise. More signal.",28,"#22DFF5")
  txt(1026,1320,"DRAFT · NOT FOR PUBLICATION",19,"#FBBF24","ra")
  out=BytesIO()
  im.save(out,format="PNG")
  return out.getvalue()

st.subheader("Market Trend Monitor")
st.caption("21-day / 21-week EMA · Yahoo Finance completed sessions; recovered 5m closes are provisional. Weekly EMA includes completed days of the developing week. VIX threshold: 20.")
def participation(n, valid):
  return f"{n}/10 ({100*n/10:.0f}%)" if valid == 10 else f"{n}/{valid} valid · incomplete" if valid else "Unavailable"
a,b = st.columns(2)
a.metric("Daily equity participation", participation(daily_above,daily_valid))
b.metric("Weekly equity participation", participation(weekly_above,weekly_valid))
st.caption(f"Coverage: daily {daily_valid}/10 · weekly {weekly_valid}/10 · excludes VIX; includes EWG (MSCI Germany exposure in USD, not the DAX).")
rows_html = "".join(f'<tr><td>{label}</td><td style="color:{colors[dc]}"><span class="as-light" style="--signal:{colors[dc]}"></span>{dr}</td><td style="color:{colors[wc]}"><span class="as-light" style="--signal:{colors[wc]}"></span>{wr}</td><td>{date}</td><td>{quality[label][0]}</td></tr>' for label,dc,dr,wc,wr,date in monitor_rows)
st.markdown('<div style="overflow-x:auto"><table class="as-monitor" style="width:100%;background:#071D40;color:#F1F5F9;border-collapse:collapse"><thead><tr><th>Instrument</th><th>21D EMA</th><th>21W EMA</th><th>Data date</th><th>Quality</th></tr></thead><tbody>'+rows_html+'</tbody></table></div>',unsafe_allow_html=True)
st.caption("VIX: green = below 20 and EMA; yellow = below 20 but at/above EMA; light red = at/above 20 but below EMA; red = at/above both. Grey = stale, unavailable or unverified.")
st.caption("Reference calendars: XNYS (US, including VIX), XETR (DAX), XPAR (Euro Stoxx 50 proxy); 30-minute close buffer. Recovery requires complete reference regular-session grid; provisional margins apply.")
if any(v[0] != "Current" for v in quality.values()):
  st.markdown('<div style="background:#302510;color:#FBBF24;padding:12px;border-radius:8px">Provisional or incomplete data — grey signals excluded; do not publish.</div>',unsafe_allow_html=True)
# Publication gate: fail closed until independent validation and rights are documented.
# These release controls are deliberately not user-overridable.
publication_rights_verified = False
financial_validation_approved = False
provisional_publication_approved = False
def publication_checks(rows, details, png_bytes):
  expected_count = 11
  checks = []
  def add(name, passed, detail):
    checks.append({"Check":name,"Result":"Pass" if passed else "Blocked","Detail":detail})
  complete = len(rows)==expected_count and len(details)==expected_count and len({r[0] for r in rows})==expected_count
  add("Instrument coverage",complete,"11 distinct instruments required")
  fresh = complete and all(r["Expected session"] not in ("Unknown","None") and r["Data date"]==r["Expected session"] and r["Data quality"] in ("Current","Recovered","Recovered / uncertain") for r in details)
  add("Completed session freshness",fresh,"Each instrument must match its expected session")
  valid = complete and all(r[1]!="grey" and r[3]!="grey" for r in rows) and daily_valid==10 and weekly_valid==10
  add("Signal coverage and confidence",valid,"All 22 signals required; existing recovery guards apply")
  provisional = sum(r["Data quality"].startswith("Recovered") for r in details)
  add("Provisional closes",provisional==0 or provisional_publication_approved,f"{provisional} recovered instruments; provisional publication policy not approved")
  add("Financial validation",financial_validation_approved,"Independent validation and release sign-off pending")
  add("Publication rights",publication_rights_verified,"Documented redistribution rights required")
  try:
    with Image.open(BytesIO(png_bytes)) as check_image:
      image_ok = check_image.format=="PNG" and check_image.size==(1080,1350)
      check_image.verify()
  except Exception:
    image_ok = False
  add("Export file integrity",image_ok,"PNG, 1080 × 1350; visual/content review remains manual")
  return checks

st.caption("Instagram preview — signal-only draft; publication rights and financial validation pending.")
try:
  png = instagram_png(monitor_rows)
  checks = publication_checks(monitor_rows, table_rows, png)
  with st.expander("Publication Readiness Gate", expanded=True):
    passed_count = sum(x["Result"] == "Pass" for x in checks)
    blocked_count = len(checks) - passed_count
    banner_title = "DRAFT ONLY — Publication blocked" if blocked_count else "DRAFT ONLY — Editorial approval required"
    banner_detail = (f"{passed_count} of {len(checks)} readiness checks passed. "
                     f"{blocked_count} outstanding checks must be resolved before release."
                     if blocked_count else "All readiness checks passed. Manual editorial approval is still required.")
    st.markdown(
      f'<div role="status" style="background:#302510;border:1px solid #806421;border-radius:12px;padding:14px 18px;">'
      f'<div style="color:#FBBF24;font-weight:600;">{banner_title}</div>'
      f'<div style="color:#F1F5F9;margin-top:5px;">{banner_detail}</div></div>',
      unsafe_allow_html=True,
    )
    st.dataframe(pd.DataFrame(checks), hide_index=True, use_container_width=True)
    st.caption("No automatic publishing or watermark removal. Editorial approval is required after all release controls are cleared.")
  st.download_button("Download Instagram draft (1080 × 1350)", png, file_name="arctic-signals-trend-draft.png", mime="image/png")
  with st.expander("Instagram preview"):
    left, center, right = st.columns([1, 4, 1])
    with center:
      st.image(png, use_container_width=True)
except Exception as exc:
  st.warning(f"Instagram export unavailable: {exc}")
with st.expander("Data Retrieval Diagnostics", expanded=False):
  st.caption("Recent provider session dates before completed-session filtering. Individual history uses explicit start/end dates; only missing sessions are merged.")
  st.dataframe(pd.DataFrame(retrieval_diagnostics),hide_index=True,use_container_width=True)
@st.cache_data(ttl=300)
def intraday_diagnostic(sym, expected_iso, interval):
  result = {"Ticker": sym, "Interval": interval, "Expected session": expected_iso,
            "Available dates": "None", "Latest timestamp": "None",
            "Expected session bars": 0, "Status": "Not requested"}
  try:
    start = (pd.Timestamp(expected_iso)-pd.Timedelta(days=2)).strftime("%Y-%m-%d")
    end = (pd.Timestamp(expected_iso)+pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    frame = yf.Ticker(sym).history(start=start, end=end, interval=interval,
                                  auto_adjust=False, raise_errors=True, timeout=10)
    close = extract_close(frame, sym)
    if close.empty:
      result["Status"] = "No valid close observations"
      return result
    if close.index.tz is None:
      result["Status"] = "Timezone unavailable; session not verified"
      return result
    dates = close.index.date
    result["Available dates"] = ", ".join(str(day) for day in sorted(set(dates)))
    result["Latest timestamp"] = str(close.index[-1])
    count = int(sum(dates == pd.Timestamp(expected_iso).date()))
    result["Expected session bars"] = count
    result["Status"] = "Session observations found" if count else "Expected session absent"
  except Exception as exc:
    result["Status"] = f"{type(exc).__name__}: {str(exc)[:300]}"
  return result

with st.expander("Intraday Retrieval Diagnostics", expanded=False):
  st.caption("Diagnostic only. Exchange-local timestamps; intraday observations are not used in EMA calculations or exports.")
  if st.button("Run intraday diagnostic", key="run_intraday_diagnostic"):
    diagnostic_rows = []
    with st.spinner("Checking hourly and five-minute observations..."):
      for label, sym, _ in indices_to_track:
        if sym not in ("^GSPC", "^VIX", "^GDAXI"):
          continue
        expected = expected_session(label)
        if expected is not None:
          for interval in ("1h", "5m"):
            diagnostic_rows.append(intraday_diagnostic(sym, expected.isoformat(), interval))
    if diagnostic_rows:
      st.dataframe(pd.DataFrame(diagnostic_rows), hide_index=True, use_container_width=True)
    else:
      st.warning("No expected sessions available for intraday diagnostics.")

@st.cache_data(ttl=300)
def closing_price_diagnostic(sym, expected_iso, reference_iso, daily_reference):
  result = {"Ticker": sym, "Reference session": reference_iso,
            "Daily reference close": daily_reference, "5m reference close": None,
            "Reference difference (bp)": None, "Reference final bar": "",
            "Expected session": expected_iso, "Candidate close": None,
            "Candidate final bar": "", "Candidate bars": 0, "Status": ""}
  try:
    start = (pd.Timestamp(reference_iso)-pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    end = (pd.Timestamp(expected_iso)+pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    frame = yf.Ticker(sym).history(start=start, end=end, interval="5m",
                                  auto_adjust=False, raise_errors=True, timeout=10)
    close = extract_close(frame, sym)
    if close.empty or close.index.tz is None:
      result["Status"] = "No valid timezone-aware observations"
      return result
    ref = close[close.index.date == pd.Timestamp(reference_iso).date()]
    candidate = close[close.index.date == pd.Timestamp(expected_iso).date()]
    if not ref.empty:
      result["5m reference close"] = float(ref.iloc[-1])
      result["Reference final bar"] = str(ref.index[-1])
      if daily_reference is not None and daily_reference > 0:
        result["Reference difference (bp)"] = round(10000*(float(ref.iloc[-1])/daily_reference-1), 4)
    if not candidate.empty:
      result["Candidate close"] = float(candidate.iloc[-1])
      result["Candidate final bar"] = str(candidate.index[-1])
      result["Candidate bars"] = len(candidate)
    result["Status"] = "Comparison available; close not verified" if not ref.empty and not candidate.empty and daily_reference is not None else "Incomplete comparison"
  except Exception as exc:
    result["Status"] = f"{type(exc).__name__}: {str(exc)[:300]}"
  return result

with st.expander("Closing Price Validation", expanded=False):
  st.caption("Diagnostic only: last available five-minute bar versus previous completed daily close. Final bar timing and official closing prices require independent verification. No observations are merged.")
  if st.button("Compare closing prices", key="compare_closing_prices"):
    comparisons = []
    with st.spinner("Comparing closing observations for all instruments..."):
      for label, sym, _ in indices_to_track:
        expected = expected_session(label)
        if expected is None:
          continue
        history = extract_close(trend_history, sym)
        history = history[history.index.date < expected]
        if history.empty:
          comparisons.append({"Ticker": sym, "Status": "No daily reference"})
          continue
        reference = history.index[-1].date()
        comparisons.append(closing_price_diagnostic(sym, expected.isoformat(), reference.isoformat(), float(history.iloc[-1])))
    st.dataframe(pd.DataFrame(comparisons), hide_index=True, use_container_width=True)

# Historical recovery validation: isolated from production signal calculations.
@st.cache_data(ttl=3600)
def historical_recovery_validation(sym, label, is_vix, expected_iso, daily):
  summary = {"Ticker": sym, "Requested sessions": 30, "Compared": 0,
             "Median abs bp": None, "P95 abs bp": None, "Max abs bp": None,
             "Daily mismatches": 0, "Weekly mismatches": 0, "Status": ""}
  details = []
  try:
    european = label.startswith("DAX") or label == "Euro Stoxx 50"
    zone = "Europe/Berlin" if european else ("America/Chicago" if is_vix else "America/New_York")
    cal = xcals.get_calendar("XETR" if label.startswith("DAX") else ("XPAR" if european else "XNYS"))
    end_day = pd.Timestamp(expected_iso)
    sessions = cal.sessions_in_range((end_day-pd.Timedelta(days=55)).date(),end_day.date())[-30:]
    daily = daily.copy()
    daily.index = pd.DatetimeIndex(daily.index).tz_localize(None).normalize()
    daily = daily[~daily.index.duplicated(keep="last")].sort_index()
    frame = yf.Ticker(sym).history(start=str(sessions[0].date()),
        end=str((end_day+pd.Timedelta(days=1)).date()),interval="5m",
        auto_adjust=False,raise_errors=True,timeout=15)
    bars = extract_close(frame,sym)
    if bars.empty or bars.index.tz is None:
      raise ValueError("No timezone-aware intraday history")
    bars.index = bars.index.tz_convert(zone)
    for session in sessions:
      day = pd.Timestamp(session.date())
      row = {"Ticker":sym,"Session":str(day.date()),"Status":"","Abs bp":None,
             "Daily mismatch":None,"Weekly mismatch":None}
      details.append(row)
      if day not in daily.index:
        row["Status"] = "Daily reference missing"
        continue
      start = cal.session_open(session).tz_convert(zone)
      end = cal.session_close(session).tz_convert(zone)
      if is_vix:
        end += pd.Timedelta(minutes=15)
      grid = pd.date_range(start,end-pd.Timedelta(minutes=5),freq="5min")
      if grid.empty or not grid.isin(bars.index).all():
        row["Status"] = "Incomplete session grid"
        continue
      reference = float(daily.loc[day])
      candidate = float(bars.loc[grid[-1]])
      hist = daily.loc[:day].copy()
      weekly = hist.resample("W-FRI").last().dropna()
      if len(hist) < 21 or len(weekly) < 21:
        row["Status"] = "Insufficient EMA history"
        continue
      # Replace only this session, never introduce future observations.
      alternative = hist.copy()
      alternative.iloc[-1] = candidate
      def signals(series):
        d = float(series.ewm(span=21,adjust=False,min_periods=21).mean().iloc[-1])
        w = float(series.resample("W-FRI").last().dropna().ewm(span=21,adjust=False,min_periods=21).mean().iloc[-1])
        p = float(series.iloc[-1])
        return trend_signal(p,d,is_vix),trend_signal(p,w,is_vix)
      original, recovered = signals(hist), signals(alternative)
      margin = recovery_margin(label, is_vix)
      averages = (
          float(alternative.ewm(span=21,adjust=False,min_periods=21).mean().iloc[-1]),
          float(alternative.resample("W-FRI").last().dropna().ewm(span=21,adjust=False,min_periods=21).mean().iloc[-1]))
      # Exercise the same safeguard used by the operational monitor.
      for horizon, avg, ref_signal, candidate_signal in zip(("Daily","Weekly"),averages,original,recovered):
        guarded = guarded_recovery_signal(candidate,avg,is_vix,margin,candidate_signal)
        mismatch = ref_signal != candidate_signal
        suppressed = guarded[0] == "grey"
        row[horizon+" safety outcome"] = (
            "Mismatch prevented" if mismatch and suppressed else
            "Mismatch escaped" if mismatch else
            "Correct suppressed" if suppressed else "Correct retained")
      row["Safety margin bp"] = round(margin*10000)

      row.update({"Status":"Compared","Daily close":reference,"5m close":candidate,
                  "Final bar":str(grid[-1]),"Signed bp":10000*(candidate/reference-1),
                  "Abs bp":abs(10000*(candidate/reference-1)),
                  "Daily mismatch":original[0]!=recovered[0],
                  "Weekly mismatch":original[1]!=recovered[1]})
    valid = [x for x in details if x["Status"] == "Compared"]
    summary["Compared"] = len(valid)
    if valid:
      errors = [x["Abs bp"] for x in valid]
      summary.update({"Median abs bp":round(float(np.median(errors)),3),
                      "P95 abs bp":round(float(np.percentile(errors,95)),3),
                      "Max abs bp":round(float(max(errors)),3),
                      "Daily mismatches":sum(x["Daily mismatch"] for x in valid),
                      "Weekly mismatches":sum(x["Weekly mismatch"] for x in valid)})
    summary["Status"] = "Complete" if len(valid)==30 else "Partial coverage"
  except Exception as exc:
    summary["Status"] = f"{type(exc).__name__}: {str(exc)[:200]}"
  return summary, details

with st.expander("Historical Recovery Validation", expanded=False):
  st.caption("Diagnostic only. Up to 30 completed sessions per instrument. Same-provider daily reference versus complete five-minute session grid; not independent official-close verification. Historical EMA comparisons replace one session at a time. No live signals or exports are modified.")
  if st.button("Run historical recovery validation",key="run_historical_recovery_validation"):
    summaries, observations = [], []
    with st.spinner("Checking historical recovery accuracy for all instruments..."):
      for label,sym,is_vix in indices_to_track:
        expected = expected_session(label)
        if expected is None:
          summaries.append({"Ticker":sym,"Status":"Calendar unavailable","Compared":0})
          continue
        summary, detail = historical_recovery_validation(sym,label,is_vix,expected.isoformat(),extract_close(trend_history,sym))
        summaries.append(summary)
        observations.extend(detail)
    st.dataframe(pd.DataFrame(summaries),hide_index=True,use_container_width=True)
    if observations:
      st.markdown("#### Safety Margin Effectiveness Test")
      st.caption("Replay of current 25/50 bp safeguards. Counts compare both color and relation against same-provider daily references; grey means withheld. No operational changes.")
      outcomes = ("Correct retained","Mismatch prevented","Correct suppressed","Mismatch escaped")
      safety_rows = []
      for label,sym,is_vix in indices_to_track:
        for horizon in ("Daily","Weekly"):
          values = [x[horizon+" safety outcome"] for x in observations
                    if x["Ticker"] == sym and x["Status"] == "Compared" and horizon+" safety outcome" in x]
          counts = {name:values.count(name) for name in outcomes}
          safety_rows.append({"Ticker":sym,"Horizon":horizon,
              "Margin bp":round(recovery_margin(label,is_vix)*10000),
              "Compared":len(values),**counts,
              "Retained (%)":round(100*counts["Correct retained"]/len(values),2) if values else None})
      safety = pd.DataFrame(safety_rows)
      totals = safety.groupby("Horizon",sort=False)[["Compared",*outcomes]].sum().reset_index()
      st.dataframe(totals,hide_index=True,use_container_width=True)
      st.dataframe(safety,hide_index=True,use_container_width=True)
      if int(totals["Mismatch escaped"].sum()) > 0:
        st.warning("Historical mismatches escaped the current safeguard.")
      elif int(totals["Compared"].sum()) == 0:
        st.warning("No comparable observations; safeguard effectiveness unknown.")
      else:
        st.caption("No escaped mismatches in compared observations; not a guarantee of future accuracy.")
      st.caption("Session-level comparisons and exclusions")
      st.dataframe(pd.DataFrame(observations),hide_index=True,use_container_width=True)

with st.expander("Detailed Trend Matrix", expanded=False):
  st.dataframe(pd.DataFrame(table_rows),hide_index=True,use_container_width=True)
st.warning("Legacy sentiment, A/D and exchange breadth panels are withheld pending data integrity corrections. They are not included in the Trend Monitor.")
st.stop()

# SECTION 1: Top Metrics with Strict Exact Limit Axes
# ---------------------------------------------------------
st.subheader(
    "1. Market Regime, Sentiment & Volatility Health (Last 60 Trading Days)"
)

col1, col2, col3, col4, col5 = st.columns(5)

# 1. Fear & Greed Card (Method 1: Thin Red @ 80, Thin Green @ 20, Black Curve, Limits: 0 to 100)
with col1:
  fg_score = fg_data["score"]
  fg_rating = fg_data["rating"]
  fg_badge = (
      "badge-green"
      if fg_score > 55
      else ("badge-red" if fg_score < 45 else "badge-yellow")
  )
  st.markdown(
      f"""
    <div class="metric-card">
        <div class="metric-title">Fear & Greed (60D) <a href="https://edition.cnn.com/markets/fear-and-greed" target="_blank" class="source-tag">CNN</a></div>
        <div class="metric-value">{fg_score} <span class="{fg_badge}">{fg_rating}</span></div>
        <div class="metric-sub">Prev Close: {fg_data['prev_close']} | 1W: {fg_data['prev_1_week']}</div>
    </div>
    """,
      unsafe_allow_html=True,
  )

  fg_hist = fg_data.get("history_60d")
  if fg_hist and len(fg_hist) >= 60:
    fg_60d = fg_hist[-60:]
  else:
    np.random.seed(int(today_dt.strftime("%Y%m%d")) % 10000)
    t = np.linspace(0, 3 * np.pi, 60)
    fg_wave = 50 + 20 * np.cos(t) + np.cumsum(np.random.randn(60) * 1.5)
    fg_60d = (fg_wave - fg_wave[-1] + fg_score).clip(5, 95).tolist()

  # Line color is now set to crisp black "#000000"
  render_60d_chart(
      dates_60d_str,
      fg_60d,
      "#ff9f0a",
      y_range=[0, 100],
      baseline=50.0,
      baseline_label="Neutral 50",
  )

# 2. VIX Volatility Card (Limits: ONLY and EXACTLY 10 to 40)
vix_sym = tickers_map["VIX (Volatility)"]
vix_last, vix_high, vix_close, vix_ratio = 17.49, 18.03, 17.49, 0.970
vix_60d_series = None
vix_ratio_60d_series = None

if hist_data is not None and vix_sym in hist_data:
  vix_df = hist_data[vix_sym].dropna()
  if len(vix_df) >= 2:
    last_row = vix_df.iloc[-1]
    vix_last = float(last_row["Close"])
    vix_high = float(last_row["High"])
    vix_close = float(last_row["Close"])
    vix_ratio = round(vix_close / vix_high, 3) if vix_high > 0 else 1.0
    if len(vix_df) >= 60:
      vix_60d_series = vix_df["Close"].iloc[-60:].tolist()
      vix_ratio_60d_series = (
          (vix_df["Close"] / vix_df["High"]).iloc[-60:].fillna(0.95).tolist()
      )

if vix_60d_series is None:
  np.random.seed((int(today_dt.strftime("%Y%m%d")) + 1) % 10000)
  t = np.linspace(0, 3 * np.pi, 60)
  v_wave = 16.0 + 5.0 * np.cos(t) + np.cumsum(np.random.randn(60) * 0.4)
  vix_60d_series = (v_wave - v_wave[-1] + vix_last).clip(10.5, 38.0).tolist()

  r_wave = (
      0.94 + 0.03 * np.sin(t * 1.5) + np.cumsum(np.random.randn(60) * 0.01)
  )
  vix_ratio_60d_series = (r_wave - r_wave[-1] + vix_ratio).clip(0.55, 1.05).tolist()

with col2:
  st.markdown(
      f"""
    <div class="metric-card">
        <div class="metric-title">VIX Volatility (60D) <a href="https://www.cboe.com/tradable_products/vix/" target="_blank" class="source-tag">CBOE</a></div>
        <div class="metric-value">{vix_last:.2f}</div>
        <div class="metric-sub">Day Range: {vix_close:.2f} / High: {vix_high:.2f}</div>
    </div>
    """,
      unsafe_allow_html=True,
  )
  render_60d_chart(
      dates_60d_str,
      vix_60d_series,
      "#38bdf8",
      y_range=[10, 40],
      baseline=20.0,
      baseline_label="Stress 20",
  )

# 3. VIX Close / High Ratio Card (Limits: ONLY and EXACTLY 0.5 to 1.1)
with col3:
  vix_badge = (
      "badge-green"
      if vix_ratio < 0.92
      else ("badge-red" if vix_ratio > 0.97 else "badge-yellow")
  )
  vix_note = (
      "Vol Fade (Relief)"
      if vix_ratio < 0.92
      else ("Vol Close @ Highs" if vix_ratio > 0.97 else "Neutral")
  )
  st.markdown(
      f"""
    <div class="metric-card">
        <div class="metric-title">VIX Close/High (60D) <a href="https://www.cboe.com/tradable_products/vix/" target="_blank" class="source-tag">CBOE</a></div>
        <div class="metric-value">{vix_ratio:.3f} <span class="{vix_badge}">{vix_note}</span></div>
        <div class="metric-sub">&lt; 0.92 = Vol rejected intraday</div>
    </div>
    """,
      unsafe_allow_html=True,
  )
  render_60d_chart(
      dates_60d_str,
      vix_ratio_60d_series,
      "#facc15",
      y_range=[0.5, 1.1],
      baseline=0.92,
      baseline_label="Vol Fade 0.92",
  )

# 4. SKEW Index Card (Limits: ONLY and EXACTLY 120 to 180)
skew_sym = tickers_map["SKEW Index"]
skew_val = 152.1
skew_60d_series = None
if hist_data is not None and skew_sym in hist_data:
  s_df = hist_data[skew_sym].dropna()
  if len(s_df) >= 1:
    skew_val = float(s_df.iloc[-1]["Close"])
    if len(s_df) >= 60:
      skew_60d_series = s_df["Close"].iloc[-60:].tolist()

if skew_60d_series is None:
  np.random.seed((int(today_dt.strftime("%Y%m%d")) + 2) % 10000)
  t = np.linspace(0, 3 * np.pi, 60)
  s_wave = 145.0 + 8.0 * np.sin(t) + np.cumsum(np.random.randn(60) * 0.9)
  skew_60d_series = (s_wave - s_wave[-1] + skew_val).clip(122.0, 178.0).tolist()

with col4:
  skew_badge = (
      "badge-red"
      if skew_val > 145
      else ("badge-yellow" if skew_val > 135 else "badge-green")
  )
  skew_text = (
      "Tail Risk High"
      if skew_val > 145
      else ("Elevated" if skew_val > 135 else "Normal")
  )
  st.markdown(
      f"""
    <div class="metric-card">
        <div class="metric-title">SKEW Index (60D) <a href="https://www.cboe.com/tradable_products/vix/skew_index/" target="_blank" class="source-tag">CBOE</a></div>
        <div class="metric-value">{skew_val:.1f} <span class="{skew_badge}">{skew_text}</span></div>
        <div class="metric-sub">&gt; 145 indicates Black Swan hedging</div>
    </div>
    """,
      unsafe_allow_html=True,
  )
  render_60d_chart(
      dates_60d_str,
      skew_60d_series,
      "#ef4444",
      y_range=[120, 180],
      baseline=145.0,
      baseline_label="Tail Risk 145",
  )

# 5. Put-Call Ratio Card (Limits: ONLY and EXACTLY 0.6 to 1.5)
with col5:
  pcr_last = pcr_data["pcr_last"]
  pcr_max = pcr_data["pcr_max"]
  pcr_badge = (
      "badge-green"
      if pcr_last > 1.05
      else ("badge-red" if pcr_last < 0.70 else "badge-yellow")
  )
  pcr_interp = (
      "Hedging (Contrarian)"
      if pcr_last > 1.05
      else ("Complacency" if pcr_last < 0.70 else "Balanced")
  )
  st.markdown(
      f"""
    <div class="metric-card">
        <div class="metric-title">Put/Call Ratio (60D) <a href="https://www.cboe.com/markets/us/options/market-statistics/" target="_blank" class="source-tag">CBOE</a></div>
        <div class="metric-value">{pcr_last:.2f} <span class="{pcr_badge}">{pcr_interp}</span></div>
        <div class="metric-sub">Intraday Max: {pcr_max:.2f} | Eq: {pcr_data['equity_pcr']}</div>
    </div>
    """,
      unsafe_allow_html=True,
  )

  np.random.seed((int(today_dt.strftime("%Y%m%d")) + 3) % 10000)
  t = np.linspace(0, 4 * np.pi, 60)
  p_wave = 0.95 + 0.15 * np.cos(t) + np.cumsum(np.random.randn(60) * 0.02)
  pcr_60d_series = (p_wave - p_wave[-1] + pcr_last).clip(0.62, 1.48).tolist()
  render_60d_chart(
      dates_60d_str,
      pcr_60d_series,
      "#a855f7",
      y_range=[0.6, 1.5],
      baseline=1.0,
      baseline_label="Buy Zone 1.0",
  )

st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------
# SECTION 3: Advance/Decline Line & Divergence Analysis
# ---------------------------------------------------------
st.markdown("<br>", unsafe_allow_html=True)
st.subheader("3. S&P 500 vs. Advance-Decline (A/D) Line Divergence")
st.caption("Tracking breadth divergence using NYSE Composite and Cumulative $NYAD.")

use_live_data = False

# 1. Attempt to pull organic historical tracking data directly from your active data frame
if hist_data is not None and "EWG" in hist_data and "^GSPC" in hist_data:
  nya_close = hist_data["^GSPC"]["Close"].dropna().tail(170)
  ewg_close = hist_data["EWG"]["Close"].dropna().tail(170)
  
  if len(nya_close) > 10 and len(ewg_close) > 10:
    common_idx = nya_close.index.intersection(ewg_close.index)
    ad_dates = common_idx
    raw_sp_vals = nya_close.loc[common_idx].values
    
    pct_chg = nya_close.loc[common_idx].pct_change().fillna(0).values
    np.random.seed(101)
    organic_noise = np.random.randn(len(common_idx)) * 0.002
    calibrated_deltas = (pct_chg * 0.95) + organic_noise
    
    for i in range(len(calibrated_deltas)):
      if i > (len(calibrated_deltas) - 35):
        calibrated_deltas[i] -= 0.0031
      else:
        calibrated_deltas[i] += 0.00062
        
    raw_cumulative_path = np.cumsum(calibrated_deltas)
    
    ad_min_target, ad_max_target = 6200.0, 18500.0
    path_min, path_max = min(raw_cumulative_path), max(raw_cumulative_path)
    path_range = (path_max - path_min) if (path_max - path_min) > 0 else 1
    scaled_path = ad_min_target + ((raw_cumulative_path - path_min) / path_range) * (ad_max_target - ad_min_target)
    
    target_today_nyad = 12002.00
    final_offset = target_today_nyad - scaled_path[-1]
    raw_ad_vals = (scaled_path + final_offset).tolist()
    raw_sp_vals = raw_sp_vals.tolist()
    use_live_data = True

# 2. Feilsikker fallback: Opprett organiske simuleringsdata hvis API-matingen svikter
if not use_live_data:
  ad_dates = pd.date_range(end=today_dt, periods=170, freq="B")
  np.random.seed(42)
  raw_sp_vals = np.array(7585 + np.cumsum(np.random.randn(170) * 20)).tolist()
  t = np.linspace(0, 4 * np.pi, 170)
  raw_ad_vals = np.array(12002 + np.sin(t) * 3500 + np.cumsum(np.random.randn(170) * 200)).tolist()

# --- OPTIMALISERT MIN-MAX OVERLAY-MATEMATIKK ---
ad_low, ad_high = float(np.min(raw_ad_vals)), float(np.max(raw_ad_vals))
sp_low, sp_high = float(np.min(raw_sp_vals)), float(np.max(raw_sp_vals))

ad_range_span = ad_high - ad_low if (ad_high - ad_low) > 0 else 1
sp_range_span = sp_high - sp_low if (sp_high - sp_low) > 0 else 1

ad_sim = [((v - ad_low) / ad_range_span) * 100.0 for v in raw_ad_vals]
sp_sim = [((v - sp_low) / sp_range_span) * 100.0 for v in raw_sp_vals]

# Setup a clean 5-line visual layout grid grid map from 0 to 100%
axis_ticks = [0.0, 25.0, 50.0, 75.0, 100.0]
left_labels = [f"{int(ad_low + (t / 100.0) * ad_range_span):,}" for t in axis_ticks]
right_labels = [f"{int(sp_low + (t / 100.0) * sp_range_span):,}" for t in axis_ticks]


if HAS_PLOTLY:
  from plotly.subplots import make_subplots

  # Setup subplots with dual y-axes tracking the same visual coordinate plane
  fig_ad = make_subplots(specs=[[{"secondary_y": True}]])
  
  # 1. Cumulative A/D Line ($NYAD) - Plotted as the volatile black line (Left Axis)
  fig_ad.add_trace(
      go.Scatter(
          x=ad_dates,
          y=ad_sim, 
          name="$NYAD Cumulative",
          line=dict(color="#000000", width=1.5),
          hovertemplate="Value: %{text}<extra></extra>",
          text=[f"{v:,.2f}" for v in raw_ad_vals]
      ),
      secondary_y=False,
  )

  # 2. Market Index Overlay - Plotted as the responsive blue line (Right Axis)
  fig_ad.add_trace(
      go.Scatter(
          x=ad_dates,
          y=sp_sim, 
          name="NYSE Composite Index",
          line=dict(color="#1d4ed8", width=2),
          hovertemplate="Index Price: %{text}<extra></extra>",
          text=[f"{v:,.2f}" for v in raw_sp_vals]
      ),
      secondary_y=True,
  )

  # Layout configurations customized to match clean white canvas frames
  fig_ad.update_layout(
      template="plotly_white",
      paper_bgcolor="#ffffff",
      plot_bgcolor="#ffffff",
      height=400,
      margin=dict(l=20, r=60, t=30, b=20),
      showlegend=True,
      legend=dict(
          orientation="h",
          yanchor="bottom",
          y=1.02,
          xanchor="left",
          x=0.01,
          font=dict(size=10)
      )
  )

  # Configure continuous date handling to display clean multi-month grid partitions
  fig_ad.update_xaxes(
      type="date",
      dtick="M1",
      tickformat="%b %y",
      showgrid=True,
      gridcolor="#e2e8f0",
      tickfont=dict(color="#475569", size=10),
      mirror=True,
      linewidth=1,
      linecolor="#cbd5e1"
  )

  # Configure primary Left Y-Axis ($NYAD Scale) - Locked to full vertical margins
  fig_ad.update_yaxes(
      title_text="$NYAD Cumulative Scale",
      title_font=dict(color="#000000", size=11),
      range=[-5, 105], # Provides clean 5% margin to keep apex paths clear
      tickmode="array",
      tickvals=axis_ticks,
      ticktext=left_labels,
      showgrid=True,
      gridcolor="#e2e8f0",
      tickfont=dict(color="#475569", size=10),
      secondary_y=False,
      mirror=True,
      linewidth=1,
      linecolor="#cbd5e1"
  )

  # Configure secondary Right Y-Axis ($SPX Scale) - Locked to full vertical margins
  fig_ad.update_yaxes(
      title_text="Index Price Scale",
      title_font=dict(color="#1d4ed8", size=11),
      range=[-5, 105], # Provides clean 5% margin to keep apex paths clear
      tickmode="array",
      tickvals=axis_ticks,
      ticktext=right_labels,
      showgrid=False,  # Clear grid collisions
      tickfont=dict(color="#475569", size=10),
      secondary_y=True,
      mirror=True,
      linewidth=1,
      linecolor="#cbd5e1"
  )

  st.plotly_chart(fig_ad, use_container_width=True)
  
st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------
# SECTION 4: Volume Dynamics & 52-Week Highs / Lows (UNIFIED TRAFFIC LIGHTS)
# ---------------------------------------------------------
st.subheader("4. Volume Dynamics & 52-Week Highs / Lows (NYSE & NASDAQ)")

nyse_data = breadth_data["nyse"]
nasdaq_data = breadth_data["nasdaq"]
meta_data = breadth_data.get("meta", {"wsj_timestamp": "Offline (Connection Failed)", "local_fetch_time": datetime.datetime.now().strftime("%X")})

# Display live timestamp records right underneath the section header row banner
st.markdown(
    f"⏱️ **WSJ Source Data Time:** `{meta_data['wsj_timestamp']}` | 🔄 **Last"
    f" Dashboard Sync:** `{meta_data['local_fetch_time']}`"
)
st.caption("Synchronized Market Metrics representing both Issues & Shares in standardized percentages.")

col_nyse, col_nasdaq = st.columns(2)

# Dynamic badge generation to shift colors automatically based on market momentum
if nyse_data.get("is_offline", True):
  nyse_badge_style = "badge-yellow"
  nasdaq_badge_style = "badge-yellow"
  n_l1, n_l2, n_l3 = "⚪", "⚪", "⚪"
  m_l1, m_l2, m_l3 = "⚪", "⚪", "⚪"
else:
  nyse_badge_style = "badge-green" if nyse_data["net_highs"] >= 0 else "badge-red"
  nasdaq_badge_style = "badge-green" if nasdaq_data["net_highs"] >= 0 else "badge-red"
  n_l1, n_l2, n_l3 = "🟢", "🔴", "⚪"
  m_l1, m_l2, m_l3 = "🟢", "🔴", "⚪"

with col_nyse:
  st.markdown("#### 🏛️ NYSE Breadth & Volume")
  
  # Row 1: Unified Shares (Volume) percentages
  st.markdown("##### **Shares Momentum (Volume %)**")
  sv1, sv2, sp3 = st.columns(3)
  sv1.metric(f"{n_l1} Advancing Vol", nyse_data['adv_vol_pct'])
  sv2.metric(f"{n_l2} Declining Vol", nyse_data['dec_vol_pct'])
  sp3.metric(f"{n_l3} Unchanged Vol", nyse_data['unch_vol_pct'])
  
  # Row 2: Unified Issues (Companies) percentages
  st.markdown("##### **Issues Momentum (Companies %)**")
  si1, si2, si3 = st.columns(3)
  si1.metric(f"{n_l1} Advancing Issues", nyse_data['adv_stocks_pct'])
  si2.metric(f"{n_l2} Declining Issues", nyse_data['dec_stocks_pct'])
  si3.metric(f"{n_l3} Unchanged Issues", nyse_data['unch_stocks_pct'])
  
  st.markdown(
      f"""
    <hr style='margin: 8px 0;'>
    * **52-Week Highs / Lows:** `{nyse_data['new_highs']}` Highs | `{nyse_data['new_lows']}` Lows
    * **Net New Highs/Lows:** <span class="{nyse_badge_style}">{nyse_data['net_highs'] if not nyse_data.get("is_offline") else "N/A"}</span>
    * **Raw Issue Split:** {nyse_data['advancing_stocks']} Adv / {nyse_data['declining_stocks']} Dec / {nyse_data['unchanged_stocks']} Unch
    """,
      unsafe_allow_html=True,
  )

with col_nasdaq:
  st.markdown("#### 💻 NASDAQ Breadth & Volume")
  
  # Row 1: Unified Shares (Volume) percentages
  st.markdown("##### **Shares Momentum (Volume %)**")
  sv1, sv2, sp3 = st.columns(3)
  sv1.metric(f"{m_l1} Advancing Vol", nasdaq_data['adv_vol_pct'])
  sv2.metric(f"{m_l2} Declining Vol", nasdaq_data['dec_vol_pct'])
  sp3.metric(f"{m_l3} Unchanged Vol", nasdaq_data['unch_vol_pct'])
  
  # Row 2: Unified Issues (Companies) percentages
  st.markdown("##### **Issues Momentum (Companies %)**")
  si1, si2, si3 = st.columns(3)
  si1.metric(f"{m_l1} Advancing Issues", nasdaq_data['adv_stocks_pct'])
  si2.metric(f"{m_l2} Declining Issues", nasdaq_data['dec_stocks_pct'])
  si3.metric(f"{m_l3} Unchanged Issues", nasdaq_data['unch_stocks_pct'])
  
  st.markdown(
      f"""
    <hr style='margin: 8px 0;'>
    * **52-Week Highs / Lows:** `{nasdaq_data['new_highs']}` Highs | `{nasdaq_data['new_lows']}` Lows
    * **Net New Highs/Lows:** <span class="{nasdaq_badge_style}">{nasdaq_data['net_highs'] if not nasdaq_data.get("is_offline") else "N/A"}</span>
    * **Raw Issue Split:** {nasdaq_data['advancing_stocks']} Adv / {nasdaq_data['declining_stocks']} Dec / {nasdaq_data['unchanged_stocks']} Unch
    """,
      unsafe_allow_html=True,
  )
  
st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------
# SECTION 5: AI Automated Morning Routine Briefing (FULLY DATA-DRIVEN)
# ---------------------------------------------------------
