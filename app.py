# -*- coding: utf-8 -*-
"""大直午餐快速決策｜互動式網站（Streamlit + scikit-fuzzy）
執行：streamlit run app.py"""
import os
import random
import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from fuzzy_lunch import MODES, build_system, fuzzy_score, satisfaction

st.set_page_config(page_title="大直午餐快速決策", page_icon="🍱", layout="centered")
st.markdown("""<style>
h1,h2,h3{font-family:"Noto Serif TC","Songti TC","PMingLiU",serif!important;letter-spacing:.08em;color:#241509!important}
[data-testid="stSidebar"]{background:#e8d3b3}
[data-testid="stSidebar"] *{color:#241509}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px;background:#fffaf0;border:1px solid #d9c3a0;border-left:6px solid #8a5a3b;box-shadow:0 4px 14px rgba(80,50,25,.12)}
.chip{display:inline-block;border-radius:99px;padding:2px 12px;margin:2px 6px 2px 0;font-size:.88rem;color:#241509;font-weight:500}
.c1{background:#f6d58e}.c2{background:#c5dcb0}.c3{background:#f5bfb2}.c4{background:#c9d8ee}
.banner{display:flex;align-items:center;gap:14px;background:#fffaf0;border-radius:18px;padding:12px 18px;margin-bottom:12px;border:1px solid #d9c3a0}
.banner b{font-family:"Noto Serif TC","Songti TC",serif;font-size:1.6rem;letter-spacing:.08em;color:#241509}
.banner small{display:block;color:#5a4330}
</style>""", unsafe_allow_html=True)

BANNER = """<div class="banner"><svg width="64" height="64" viewBox="0 0 72 72">
<path d="M26 18c-3-4 3-6 0-10M36 18c-3-4 3-6 0-10M46 18c-3-4 3-6 0-10" stroke="#8fb07a" stroke-width="3" fill="none" stroke-linecap="round"/>
<path d="M8 34h56c0 16-12 28-28 28S8 50 8 34z" fill="#8a5a3b"/><ellipse cx="36" cy="34" rx="28" ry="6" fill="#f6d58e"/>
<circle cx="28" cy="33" r="4" fill="#f5bfb2"/><circle cx="40" cy="34" r="4" fill="#c5dcb0"/><circle cx="48" cy="32" r="3" fill="#fffaf0"/>
<path d="M54 10L40 40M60 14L46 42" stroke="#241509" stroke-width="3" stroke-linecap="round"/></svg>
<div><b>大直午餐快速決策</b><small>實踐大學大直校區周邊｜Mamdani 模糊推論，兼顧「快、省、好吃」</small></div></div>"""

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = {"店名": "name", "平均價格(元)": "price", "步行時間(分)": "walk", "出餐時間(分)": "prep", "Google星等": "star"}


@st.cache_data
def load_default():
    return pd.read_excel(os.path.join(HERE, "daZhi_restaurants.xlsx"), sheet_name="店家資料")


@st.cache_resource
def get_system(mode):
    return build_system(mode)


def prepare(raw):
    d = raw.rename(columns=COLS).dropna(subset=list(COLS.values())).copy()
    d["time"] = d["walk"] + d["prep"]
    return d


st.markdown(BANNER, unsafe_allow_html=True)

# ---------- 側邊欄：使用者操作 ----------
with st.sidebar:
    st.header("🥢 今天的午休是…")
    ICON = {"平衡模式": "⚖️", "趕時間模式": "⏱️", "省錢模式": "💰"}
    mode = st.radio("情境", list(MODES), index=0, format_func=lambda m: f"{ICON[m]} {m}")
    tmax = st.slider("最多花幾分鐘（走過去＋等餐）", 5, 60, 30 if mode != "省錢模式" else 40)
    pmax = st.slider("預算上限（元）", 50, 400, 200, 10)
    rmin = st.slider("最低可接受星等", 1.0, 5.0, 3.5, 0.1)
    up = st.file_uploader("（組員用）上傳店家 Excel", type="xlsx")

if "raw" not in st.session_state:
    st.session_state.raw = load_default()
if up is not None:
    st.session_state.raw = pd.read_excel(up, sheet_name="店家資料")

tab1, tab2, tab3, tab4 = st.tabs(["🍜 幫我選午餐", "⚔️ 跟傳統排序比", "🧠 模型怎麼運作", "📋 店家資料"])

# ---------- 計算 ----------
df = prepare(st.session_state.raw)
sim, (pr, tm, st_, sc) = get_system(mode)
df["fuzzy"] = [fuzzy_score(sim, r.price, r.time, r.star) for r in df.itertuples()]
df["satisfaction"] = satisfaction(df, MODES[mode]["w"])
ok = df[(df.price <= pmax) & (df.time <= tmax) & (df.star >= rmin)].sort_values("fuzzy", ascending=False)


def why(r):
    tips = []
    if r.price <= 80: tips.append("價格親民")
    if r.time <= 12: tips.append("很快吃到")
    if r.star >= 4.3: tips.append("評價穩")
    return "、".join(tips) or "各項條件表現中等"


def mf_plot(r):
    fig, ax = plt.subplots(1, 3, figsize=(11, 2.6))
    for a, v, x, t in zip(ax, (pr, tm, st_), (r.price, r.time, r.star), ("價格(元)", "總耗時(分)", "Google星等")):
        for term in v.terms.values():
            a.plot(v.universe, term.mf, label=term.label)
        a.axvline(x, color="#7a5436", ls="--"); a.set_title(f"{t}：{x:g}"); a.legend(fontsize=7)
    fig.patch.set_alpha(0); plt.tight_layout()
    return fig


with tab1:
    if ok.empty:
        st.warning("沒有符合條件的店，試著放寬時間、預算或星等。")
    else:
        if st.button("🎲 別猶豫，幫我從前三名挑一間！", width="stretch"):
            pick = ok.head(3).sample(1).iloc[0]
            st.success(f"今天就吃「{pick['name']}」！推薦指數 {pick['fuzzy']:.0f}，{pick['time']:.0f} 分鐘內吃到。")
        for i, r in enumerate(ok.head(8).itertuples(), 1):
            with st.container(border=True):
                c1, c2 = st.columns([4, 1])
                c1.subheader(f"{['🥇','🥈','🥉'][i-1] if i<=3 else str(i)+'.'} {r.name}")
                c1.caption(why(r))
                c2.metric("推薦指數", f"{r.fuzzy:.0f}")
                st.progress(min(int(r.fuzzy), 100))
                st.markdown(f'<span class="chip c1">💰 均價 {r.price:g} 元</span><span class="chip c2">⏱️ 步行{r.walk:g}＋出餐{r.prep:g}＝{r.time:g} 分</span><span class="chip c3">⭐ {r.star:g}</span>', unsafe_allow_html=True)
                st.link_button("📍 地圖", f"https://www.google.com/maps/search/?api=1&query={r.name}")
                with st.expander("🔍 為什麼推薦？（隸屬函數）"):
                    st.pyplot(mf_plot(r)); plt.close("all")

with tab2:
    if ok.empty:
        st.info("目前沒有符合條件的店。")
    else:
        sets = {"模糊推薦": ok.sort_values("fuzzy", ascending=False),
                "只看星等": ok.sort_values("star", ascending=False),
                "只找最近": ok.sort_values("walk")}
        cols = st.columns(3)
        for c, (k, d) in zip(cols, sets.items()):
            t3 = d.head(3)
            c.markdown(f"**{k}**")
            for n in t3["name"]: c.write("・" + n)
            c.caption(f"前三名平均：{t3.price.mean():.0f} 元、{t3.time.mean():.0f} 分、{t3.star.mean():.2f}★")
        st.caption("只看星等容易推到又貴又要等的店；只找最近可能評價普通；模糊推薦同時兼顧三件事。")
        cmp = pd.DataFrame({k: [d.head(3).satisfaction.mean()] for k, d in sets.items()}, index=["Top3 綜合滿意度"])
        st.bar_chart(cmp.T)

with tab3:
    st.markdown("輸入 **價格、總耗時（步行＋出餐）、Google 星等**，各分「低／中／高」模糊集合，套用 **27 條規則**，"
                "AND 取 min、同結論取 max，再以 **重心法** 解模糊化為 0～100 分。")
    fig, ax = plt.subplots(1, 4, figsize=(14, 3))
    for a, v, t in zip(ax, (pr, tm, st_, sc), ("價格", "總耗時", "星等", "推薦指數")):
        for term in v.terms.values(): a.plot(v.universe, term.mf, label=term.label)
        a.set_title(f"{mode}｜{t}"); a.legend(fontsize=6)
    fig.patch.set_alpha(0); plt.tight_layout(); st.pyplot(fig); plt.close("all")
    st.subheader("🧪 自己試試看")
    c = st.columns(3)
    p = c[0].number_input("價格", 0, 400, 80); t = c[1].number_input("總耗時(分)", 0, 60, 10); s = c[2].number_input("星等", 1.0, 5.0, 4.2, 0.1)
    st.metric("推薦指數", f"{fuzzy_score(sim, p, t, s):.1f}")

with tab4:
    st.caption("⚠️ 預設為範例預估值，正式使用請換成實地蒐集資料。可直接編輯表格，推薦會即時更新。")
    st.session_state.raw = st.data_editor(st.session_state.raw, num_rows="dynamic", width="stretch")
