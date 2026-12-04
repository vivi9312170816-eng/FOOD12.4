# -*- coding: utf-8 -*-
"""
基於模糊推論系統之實踐大學（大直校區）周邊午餐快速決策推薦模型
Mamdani 模糊推論 + 重心法(centroid)解模糊化
套件：scikit-fuzzy、pandas、matplotlib

執行：
    pip install scikit-fuzzy pandas matplotlib openpyxl packaging
    python fuzzy_lunch.py
輸出：output/ 資料夾內的 CSV 與圖表
"""
import os
import itertools
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# ---------- 中文字型（依系統自動選擇） ----------
plt.rcParams["font.sans-serif"] = ["Microsoft JhengHei", "PingFang TC", "Noto Sans CJK TC",
                                   "Heiti TC", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

EXCEL = "daZhi_restaurants.xlsx"
OUT = "output"
os.makedirs(OUT, exist_ok=True)

# ---------- 三種情境的隸屬函數參數 ----------
# 價格(元) 與 總耗時(分) 的 [低/短, 中, 高/長] 參數
MODES = {
    "平衡模式": {"price": ([0, 0, 60, 110], [60, 110, 180], [110, 180, 400, 400]),
               "time":  ([0, 0, 10, 18], [10, 18, 30], [18, 30, 60, 60]),
               "w": (1/3, 1/3, 1/3)},
    "趕時間模式": {"price": ([0, 0, 60, 110], [60, 110, 180], [110, 180, 400, 400]),
                "time":  ([0, 0, 7, 12], [7, 12, 20], [12, 20, 60, 60]),
                "w": (0.2, 0.5, 0.3)},
    "省錢模式": {"price": ([0, 0, 45, 75], [45, 75, 130], [75, 130, 400, 400]),
               "time":  ([0, 0, 10, 18], [10, 18, 30], [18, 30, 60, 60]),
               "w": (0.5, 0.2, 0.3)},
}  # w = 事後評估用的權重 (價格, 時間, 星等)，見 satisfaction()

RATING = ([1, 1, 3.4, 3.9], [3.4, 3.9, 4.4], [3.9, 4.4, 5, 5])
N_OUT = 7  # 輸出分成 7 個等級


def build_system(mode):
    p = MODES[mode]
    price = ctrl.Antecedent(np.arange(0, 401, 1), "price")
    time_ = ctrl.Antecedent(np.arange(0, 61, 1), "time")
    star = ctrl.Antecedent(np.arange(1, 5.01, 0.01), "star")
    score = ctrl.Consequent(np.arange(0, 101, 1), "score", defuzzify_method="centroid")

    price["low"], price["mid"], price["high"] = (fuzz.trapmf(price.universe, p["price"][0]),
                                                 fuzz.trimf(price.universe, p["price"][1]),
                                                 fuzz.trapmf(price.universe, p["price"][2]))
    time_["short"], time_["mid"], time_["long"] = (fuzz.trapmf(time_.universe, p["time"][0]),
                                                   fuzz.trimf(time_.universe, p["time"][1]),
                                                   fuzz.trapmf(time_.universe, p["time"][2]))
    star["low"], star["mid"], star["high"] = (fuzz.trapmf(star.universe, RATING[0]),
                                              fuzz.trimf(star.universe, RATING[1]),
                                              fuzz.trapmf(star.universe, RATING[2]))
    step = 100 / (N_OUT - 1)
    for i in range(N_OUT):
        c = i * step
        score[f"o{i}"] = fuzz.trimf(score.universe, [c - step, c, c + step])

    # 27 條規則：價格(低/中/高) x 耗時(短/中/長) x 星等(低/中/高)
    p_names, t_names, s_names = ["low", "mid", "high"], ["short", "mid", "long"], ["low", "mid", "high"]
    rules = []
    for i, j, k in itertools.product(range(3), range(3), range(3)):
        level = (2 - i) + (2 - j) + k  # 0(最差) ~ 6(最佳)
        rules.append(ctrl.Rule(price[p_names[i]] & time_[t_names[j]] & star[s_names[k]],
                               score[f"o{level}"]))
    sim = ctrl.ControlSystemSimulation(ctrl.ControlSystem(rules))
    return sim, (price, time_, star, score)


def fuzzy_score(sim, p, t, s):
    sim.input["price"] = float(np.clip(p, 0, 400))
    sim.input["time"] = float(np.clip(t, 0, 60))
    sim.input["star"] = float(np.clip(s, 1, 5))
    sim.compute()
    return float(sim.output["score"])


def satisfaction(df, w):
    """事後評估用的『綜合滿意度』代理指標(0~1)：價格越低、耗時越短、星等越高越好，
    以全體店家 min-max 正規化後依情境權重加總。"""
    n = lambda x: (x - x.min()) / (x.max() - x.min())
    return w[0] * (1 - n(df["price"])) + w[1] * (1 - n(df["time"])) + w[2] * n(df["star"])


def main():
    df = pd.read_excel(EXCEL, sheet_name="店家資料")
    df = df.rename(columns={"店名": "name", "平均價格(元)": "price", "步行時間(分)": "walk",
                            "出餐時間(分)": "prep", "Google星等": "star"})
    df = df.dropna(subset=["name", "price", "walk", "prep", "star"]).copy()
    df["time"] = df["walk"] + df["prep"]  # 總耗時 = 步行 + 出餐

    # 圖1：隸屬函數
    for mode in MODES:
        _, (pr, tm, st, sc) = build_system(mode)
        fig, ax = plt.subplots(1, 4, figsize=(18, 3.6))
        for a, v, title in zip(ax, (pr, tm, st, sc), ("價格(元)", "總耗時(分鐘)", "Google星等", "推薦指數(0~100)")):
            for term in v.terms.values():
                a.plot(v.universe, term.mf, label=term.label)
            a.set_title(f"{mode}｜{title}"); a.legend(fontsize=8); a.set_ylim(0, 1.05)
        plt.tight_layout(); fig.savefig(f"{OUT}/fig1_membership_{mode}.png", dpi=150); plt.close(fig)

    summary = []
    for mode, p in MODES.items():
        sim, _ = build_system(mode)
        d = df.copy()
        d["fuzzy"] = [fuzzy_score(sim, r.price, r.time, r.star) for r in d.itertuples()]
        d["rank_fuzzy"] = d["fuzzy"].rank(ascending=False, method="min").astype(int)
        d["rank_star"] = d["star"].rank(ascending=False, method="min").astype(int)
        d["rank_near"] = d["walk"].rank(ascending=True, method="min").astype(int)
        d["satisfaction"] = satisfaction(d, p["w"])
        d.sort_values("fuzzy", ascending=False).to_csv(f"{OUT}/result_{mode}.csv", index=False, encoding="utf-8-sig")

        # 各方法 Top3 的平均指標
        for label, key, asc in [("模糊推論", "fuzzy", False), ("只看星等", "star", False), ("只找最近", "walk", True)]:
            top = d.sort_values(key, ascending=asc).head(3)
            summary.append({"情境": mode, "方法": label, "Top3店家": "、".join(top["name"]),
                            "平均價格": round(top["price"].mean(), 1), "平均耗時": round(top["time"].mean(), 1),
                            "平均星等": round(top["star"].mean(), 2),
                            "綜合滿意度": round(top["satisfaction"].mean(), 3)})
        # Spearman 排名相關
        rho_s = d["fuzzy"].corr(d["star"], method="spearman")
        rho_n = d["fuzzy"].corr(-d["walk"], method="spearman")
        print(f"[{mode}] Spearman：模糊 vs 星等 = {rho_s:.2f}；模糊 vs 距離近 = {rho_n:.2f}")

        # 圖2：Top10 推薦指數
        t10 = d.sort_values("fuzzy", ascending=False).head(10)[::-1]
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.barh(t10["name"], t10["fuzzy"], color="#d9602b")
        ax.set_xlabel("午餐快速推薦指數"); ax.set_title(f"{mode}｜Top 10")
        plt.tight_layout(); fig.savefig(f"{OUT}/fig2_top10_{mode}.png", dpi=150); plt.close(fig)

    sm = pd.DataFrame(summary)
    sm.to_csv(f"{OUT}/summary_compare.csv", index=False, encoding="utf-8-sig")
    print(sm.to_string(index=False))

    # 圖3：三種方法的綜合滿意度對比
    pv = sm.pivot(index="情境", columns="方法", values="綜合滿意度")[["模糊推論", "只看星等", "只找最近"]]
    ax = pv.plot(kind="bar", figsize=(7, 4.5), rot=0)
    ax.set_ylim(0, 1.1); ax.legend(loc="upper center", ncol=3); ax.set_ylabel("Top3 平均綜合滿意度"); ax.set_title("模糊推論 vs 單一條件排序")
    plt.tight_layout(); plt.savefig(f"{OUT}/fig3_compare.png", dpi=150); plt.close()

    # 圖4：價格x耗時 對推薦指數的曲面（星等固定 4.2）
    sim, _ = build_system("平衡模式")
    X, Y = np.meshgrid(np.arange(40, 301, 10), np.arange(4, 41, 2))
    Z = np.array([[fuzzy_score(sim, x, y, 4.2) for x in X[0]] for y in Y[:, 0]])
    fig = plt.figure(figsize=(7, 5)); ax = fig.add_subplot(111, projection="3d")
    ax.plot_surface(X, Y, Z, cmap="viridis"); ax.set_xlabel("價格"); ax.set_ylabel("總耗時"); ax.set_zlabel("指數")
    ax.set_title("控制曲面（星等=4.2）"); fig.savefig(f"{OUT}/fig4_surface.png", dpi=150); plt.close(fig)
    print(f"完成！結果在 {OUT}/")


if __name__ == "__main__":
    main()
