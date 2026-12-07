"""Uji statistik Tahap 5, diporting dari bagian 4 notebook.

Selang kepercayaan bootstrap pada notebook tidak dihitung ulang di sini agar aplikasi cepat
dimuat. Angka utama (statistik uji, effect size, koefisien regresi) sama dengan notebook.
"""
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf


def _epsilon_squared(h, n, k):
    return (h - k + 1) / (n - k)


def _rank_biserial(x, y):
    u = stats.mannwhitneyu(x, y, alternative="two-sided").statistic
    return 2 * u / (len(x) * len(y)) - 1


def _kruskal(df, group, value):
    groups = [g[value].values for _, g in df.groupby(group, observed=True)]
    h, p = stats.kruskal(*groups)
    return {"H": float(h), "p": float(p), "epsilon2": float(_epsilon_squared(h, len(df), len(groups)))}


def compute(att, robod):
    out = {}

    out["h1"] = {
        "ukuran_ruang": _kruskal(att, "room_size", "seat_util"),
        "hari": _kruskal(att, "day", "seat_util"),
        "waktu": _kruskal(att, "time_of_day", "seat_util"),
    }
    rho, p = stats.spearmanr(att["NumSeats"], att["seat_util"])
    out["h1"]["spearman_kapasitas"] = {"rho": float(rho), "p": float(p)}
    out["size_median"] = att.groupby("room_size", observed=True)["seat_util"].median().to_dict()

    tr = att[~att["week13_flag"]].copy()
    tr["log_enrollment"] = np.log(tr["enrollment"])
    tr["class_key"] = (
        tr["year"].astype(str) + "|" + tr["room_name"] + "|" + tr["day"] + "|"
        + tr["start_time"] + "|" + tr["end_time"] + "|" + tr["school"] + "|" + tr["class_type"]
    )
    rho_w, p_w = stats.spearmanr(tr["week"], tr["att_rate"])
    model = smf.ols(
        "att_rate ~ week + log_enrollment + C(lecture) + C(degree_s) + duration_h + C(year)", data=tr
    ).fit(cov_type="cluster", cov_kwds={"groups": tr["class_key"]})
    fe = smf.ols("att_rate ~ week + C(class_key)", data=tr).fit(
        cov_type="cluster", cov_kwds={"groups": tr["class_key"]}
    )
    ci = model.conf_int()
    out["h2"] = {
        "spearman_minggu": {"rho": float(rho_w), "p": float(p_w)},
        "fe_week": {
            "coef": float(fe.params["week"]),
            "ci_low": float(fe.conf_int().loc["week", 0]),
            "ci_high": float(fe.conf_int().loc["week", 1]),
        },
        "r2": float(model.rsquared),
        "n": int(model.nobs),
        "coef": {
            term: {"coef": float(model.params[term]), "ci_low": float(ci.loc[term, 0]),
                   "ci_high": float(ci.loc[term, 1]), "p": float(model.pvalues[term])}
            for term in model.params.index
        },
    }
    for col in ["lecture", "degree_s"]:
        levels = att[col].value_counts().index[:2]
        x = att.loc[att[col] == levels[0], "att_rate"]
        y = att.loc[att[col] == levels[1], "att_rate"]
        out["h2"][f"mw_{col}"] = {
            "grup_1": str(levels[0]), "grup_2": str(levels[1]),
            "median_1": float(x.median()), "median_2": float(y.median()),
            "r": float(abs(_rank_biserial(x, y))),
        }
    out["rho_enrollment"] = float(stats.spearmanr(att["enrollment"], att["att_rate"])[0])

    wh = robod[robod["working_hours"]].dropna(subset=["indoor_co2"]).copy()
    corr_rows = []
    for room, g in wh.groupby("room"):
        corr_rows.append({
            "room": room,
            "wifi": float(stats.spearmanr(g["wifi_connected_devices"], g["occupant_count"])[0]),
            "co2": float(stats.spearmanr(g["indoor_co2"], g["occupant_count"])[0]),
        })
    out["h4_corr"] = pd.DataFrame(corr_rows)
    reg = smf.ols("occupant_count ~ wifi_connected_devices + indoor_co2 + C(room)", data=wh).fit()
    pred = reg.fittedvalues.clip(lower=0)
    out["h4_reg"] = {
        "r2": float(reg.rsquared),
        "mae": float((pred - wh["occupant_count"]).abs().mean()),
        "coef_wifi": float(reg.params["wifi_connected_devices"]),
        "coef_co2": float(reg.params["indoor_co2"]),
    }

    energy_rows = []
    for room, g in robod.groupby("room"):
        empty = g.loc[~g["occupied"]]
        energy_rows.append({
            "room": room,
            "daya_kosong": float(empty["room_power_kw"].mean()),
            "daya_terisi": float(g.loc[g["occupied"], "room_power_kw"].mean()),
            "porsi_energi_kosong": float(empty["room_energy_kwh"].sum() / g["room_energy_kwh"].sum() * 100),
            "porsi_waktu_kosong": float((~g["occupied"]).mean() * 100),
        })
    out["energy"] = pd.DataFrame(energy_rows)
    return out
