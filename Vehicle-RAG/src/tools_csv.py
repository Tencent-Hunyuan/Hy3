"""结构化数据查询工具：销量 + 人口（pandas 本地查询）"""
import pandas as pd

import config

# ---- 缓存 DataFrame ----
_sales_df = None
_pop_urban_df = None
_pop_detail_dfs = None


def _read_csv_safe(path):
    """多编码兼容读取 CSV"""
    for enc in ["utf-8", "gbk", "gb2312", "gb18030"]:
        try:
            return pd.read_csv(path, encoding=enc)
        except (UnicodeDecodeError, Exception):
            continue
    raise RuntimeError(f"无法解析 CSV: {path}")


def _load_sales() -> pd.DataFrame:
    global _sales_df
    if _sales_df is None:
        _sales_df = _read_csv_safe(config.MARKET_CSV)
    return _sales_df


def _load_pop_urban() -> pd.DataFrame:
    """加载 2-6 城镇人口比重（宽表，含 2015-2024 各年）"""
    global _pop_urban_df
    if _pop_urban_df is None:
        df = _read_csv_safe(config.POPULATION_DIR / "2-6 分地区年末城镇人口比重.csv")
        _pop_urban_df = df.melt(
            id_vars=["地区"],
            var_name="年份",
            value_name="城镇化率_%",
        )
        _pop_urban_df["年份"] = _pop_urban_df["年份"].astype(int)
    return _pop_urban_df


def _load_pop_detail() -> pd.DataFrame:
    """加载 2-8 所有年份的城乡构成 CSV，合并为一张表。自动处理编码。"""
    global _pop_detail_dfs
    if _pop_detail_dfs is None:
        pattern_dir = config.POPULATION_DIR / "2-8 分地区人口的城乡构成和出生率、死亡率、自然增长率"
        dfs = []
        for f in sorted(pattern_dir.glob("*.csv")):
            dfs.append(_read_csv_safe(f))
        _pop_detail_dfs = pd.concat(dfs, ignore_index=True)
    return _pop_detail_dfs


# ============================================================
# 销量查询
# ============================================================

VEHICLE_TYPE_MAP = {
    "乘用车": "乘用车合计",
    "轿车": "轿车",
    "mpv": "MPV",
    "suv": "SUV",
}

SALES_COLUMNS = {
    "乘用车合计": ("乘用车合计_绝对量_万辆", "乘用车合计_同比增速_%"),
    "轿车": ("轿车_绝对量_万辆", "轿车_同比增速_%"),
    "MPV": ("MPV_绝对量_万辆", "MPV_同比增速_%"),
    "SUV": ("SUV_绝对量_万辆", "SUV_同比增速_%"),
}


def query_sales(vehicle_type: str = "乘用车合计",
                start_year: int = 2007,
                end_year: int = 2024) -> dict:
    """查询销量数据。

    Returns:
        {
            "records": [{年份, 绝对量_万辆, 同比增速_%}, ...],
            "summary": {"total": ..., "avg": ..., "peak_year": ..., "valley_year": ..., "cagr": ...}
        }
    """
    df = _load_sales()
    vt = vehicle_type.strip()
    # 模糊匹配
    for key in VEHICLE_TYPE_MAP:
        if key.upper() in vt.upper() or vt.upper() in key.upper():
            vt = VEHICLE_TYPE_MAP[key]
            break
    if vt not in SALES_COLUMNS:
        vt = "乘用车合计"

    vol_col, rate_col = SALES_COLUMNS[vt]
    mask = (df["年份"] >= start_year) & (df["年份"] <= end_year)
    sub = df.loc[mask, ["年份", vol_col, rate_col]].copy()
    sub.columns = ["年份", "绝对量_万辆", "同比增速_%"]

    if sub.empty:
        return {"records": [], "summary": {}, "vehicle_type": vt}

    records = sub.to_dict(orient="records")
    summary = {
        "车辆类型": vt,
        "时间范围": f"{start_year}-{end_year}",
        "总销量_万辆": round(sub["绝对量_万辆"].sum(), 1),
        "年均销量_万辆": round(sub["绝对量_万辆"].mean(), 1),
        "峰值年份": int(sub.loc[sub["绝对量_万辆"].idxmax(), "年份"]),
        "峰值销量_万辆": round(sub["绝对量_万辆"].max(), 1),
        "谷值年份": int(sub.loc[sub["绝对量_万辆"].idxmin(), "年份"]),
        "谷值销量_万辆": round(sub["绝对量_万辆"].min(), 1),
        "最高增速年份": int(sub.loc[sub["同比增速_%"].idxmax(), "年份"]) if not sub["同比增速_%"].isna().all() else None,
        "最高增速_%": round(sub["同比增速_%"].max(), 1) if not sub["同比增速_%"].isna().all() else None,
    }
    return {"records": records, "summary": summary, "vehicle_type": vt}


# ============================================================
# 人口查询（本地 CSV）
# ============================================================

POP_METRIC_MAP = {
    "城镇化率": "城镇化率_%",
    "城镇人口比重": "城镇化率_%",
    "urban_share": "城镇化率_%",
    "总人口": "总人口_年末_万人",
    "人口": "总人口_年末_万人",
    "城镇人口": "城镇人口_人口数_万人",
    "乡村人口": "乡村人口_人口数_万人",
    "出生率": "出生率_千分比",
    "死亡率": "死亡率_千分比",
    "自然增长率": "自然增长率_千分比",
}


def query_population(region: str = "全国",
                     metric: str = "城镇化率",
                     start_year: int = 2015,
                     end_year: int = 2024) -> dict:
    """查询人口数据。

    Returns:
        {"records": [{年份, 地区, 值}, ...], "summary": {...}}
    """
    # 指标映射
    metric_col = None
    metric_label = metric
    for key, col in POP_METRIC_MAP.items():
        if key.upper() in metric.upper() or metric.upper() in key.upper():
            metric_col = col
            metric_label = key
            break

    if metric_col is None:
        metric_col = "城镇化率_%"
        metric_label = "城镇化率"

    # 先尝试 detail 表（含 2017-2024），再试 urban 表（2015-2024）
    detail = _load_pop_detail()
    if metric_col in detail.columns and metric_col != "城镇化率_%":
        # 从 2-8 detail 表查询
        mask = (
            (detail["地区"] == region)
            & (detail["数据年份"] >= start_year)
            & (detail["数据年份"] <= end_year)
        )
        sub = detail.loc[mask, ["数据年份", "地区", metric_col]].copy()
        sub.columns = ["年份", "地区", "值"]
        sub = sub.dropna(subset=["值"])
        sub = sub.sort_values("年份")
    else:
        # 城镇化率从 2-6 urban 表查询
        urban = _load_pop_urban()
        mask = (urban["地区"] == region) & (urban["年份"] >= start_year) & (urban["年份"] <= end_year)
        sub = urban.loc[mask, ["年份", "地区", "城镇化率_%"]].copy()
        sub.columns = ["年份", "地区", "值"]
        sub = sub.dropna(subset=["值"])
        sub = sub.sort_values("年份")

    if sub.empty:
        return {"records": [], "summary": {}, "metric": metric_label, "region": region}

    records = sub.to_dict(orient="records")
    vals = sub["值"].values
    summary = {
        "指标": metric_label,
        "地区": region,
        "时间范围": f"{start_year}-{end_year}",
        "起始值": round(float(vals[0]), 2) if len(vals) > 0 else None,
        "结束值": round(float(vals[-1]), 2) if len(vals) > 0 else None,
        "变化量": round(float(vals[-1]) - float(vals[0]), 2) if len(vals) > 1 else None,
        "最大值": round(float(vals.max()), 2),
        "最小值": round(float(vals.min()), 2),
        "均值": round(float(vals.mean()), 2),
    }
    return {"records": records, "summary": summary, "metric": metric_label, "region": region}


# ============================================================
# 人口中长期预测查询（2021-2050，分年龄段）
# ============================================================

_pop_forecast_df = None


def _load_pop_forecast() -> pd.DataFrame:
    global _pop_forecast_df
    if _pop_forecast_df is None:
        _pop_forecast_df = _read_csv_safe(
            config.POPULATION_DIR / "中国人口中长期变动趋势预测.csv"
        )
    return _pop_forecast_df


# 年龄段列定义（男女合计）
_AGE_GROUPS = ["0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34",
               "35-39", "40-44", "45-49", "50-54", "55-59", "60-64",
               "65-69", "70-74", "75-79", "80-84", "85-89", "90+"]

_CHILDREN_GROUPS = ["0-4", "5-9", "10-14"]                    # 少儿 0-14
_WORKING_GROUPS = ["20-24", "25-29", "30-34", "35-39", "40-44",
                   "45-49", "50-54", "55-59"]                  # 购车主力 20-59
_ELDERLY_GROUPS = ["65-69", "70-74", "75-79", "80-84", "85-89", "90+"]  # 老年 65+


def _sum_age_groups(df: pd.DataFrame, groups: list[str]) -> pd.Series:
    """按年龄段组求和（男女合计）"""
    cols = []
    for g in groups:
        cols.extend([f"{g}_Male", f"{g}_Female"])
    cols = [c for c in cols if c in df.columns]
    return df[cols].sum(axis=1)


FORECAST_METRICS = {
    "总人口": "total",
    "total": "total",
    "劳动年龄人口": "working_age",
    "working_age": "working_age",
    "购车主力人口": "working_age",
    "老年人口": "elderly",
    "elderly": "elderly",
    "老龄化率": "aging_rate",
    "aging_rate": "aging_rate",
    "老龄化": "aging_rate",
    "少儿人口": "children",
    "children": "children",
}


def query_population_forecast(metric: str = "总人口",
                              start_year: int = 2021,
                              end_year: int = 2050) -> dict:
    """查询中国人口中长期预测（2021-2050）。

    metric 可选: 总人口 / 劳动年龄人口 / 购车主力人口 / 老年人口 / 老龄化率 / 少儿人口
    单位: 万人（老龄化率为 %）

    Returns: {"records": [{年份, 值, 指标}, ...], "summary": {...}}
    """
    df = _load_pop_forecast()

    # 指标解析
    mkey = None
    for key, code in FORECAST_METRICS.items():
        if key.upper() in metric.upper() or metric.upper() in key.upper():
            mkey = code
            metric = key if key in FORECAST_METRICS else metric
            break
    if mkey is None:
        mkey = "total"
        metric = "总人口"

    # 计算各指标列
    work = df.copy()
    work["总人口"] = work["Total_Both"]
    work["劳动年龄人口"] = _sum_age_groups(work, _WORKING_GROUPS)
    work["老年人口"] = _sum_age_groups(work, _ELDERLY_GROUPS)
    work["少儿人口"] = _sum_age_groups(work, _CHILDREN_GROUPS)
    work["老龄化率"] = (work["老年人口"] / work["总人口"] * 100).round(2)

    col_map = {
        "total": ("总人口", "万人"),
        "working_age": ("劳动年龄人口", "万人"),
        "elderly": ("老年人口", "万人"),
        "aging_rate": ("老龄化率", "%"),
        "children": ("少儿人口", "万人"),
    }
    col, unit = col_map[mkey]

    mask = (work["Year"] >= start_year) & (work["Year"] <= end_year)
    sub = work.loc[mask, ["Year", col]].copy()
    sub.columns = ["年份", "值"]
    sub = sub.sort_values("年份")

    if sub.empty:
        return {"records": [], "summary": {}, "metric": col, "unit": unit}

    records = [{"年份": int(r["年份"]), "值": round(float(r["值"]), 2), "指标": col}
               for _, r in sub.iterrows()]
    vals = sub["值"].values
    summary = {
        "指标": col,
        "单位": unit,
        "时间范围": f"{start_year}-{end_year}",
        "起始值": round(float(vals[0]), 2),
        "结束值": round(float(vals[-1]), 2),
        "变化量": round(float(vals[-1]) - float(vals[0]), 2),
        "变化率_%": round((float(vals[-1]) / float(vals[0]) - 1) * 100, 2) if vals[0] else None,
        "最大值": round(float(vals.max()), 2),
        "最小值": round(float(vals.min()), 2),
    }
    return {"records": records, "summary": summary, "metric": col, "unit": unit}


# ============================================================
# CLI 测试
# ============================================================

if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    print("=== 人口预测: 劳动年龄人口 2021-2050 ===")
    r = query_population_forecast("劳动年龄人口", 2021, 2050)
    print(f"Summary: {r['summary']}")
    print(f"Records ({len(r['records'])}): {r['records'][:3]}...")

    print("\n=== 人口预测: 老龄化率 2021-2050 ===")
    r = query_population_forecast("老龄化率", 2021, 2050)
    print(f"Summary: {r['summary']}")
