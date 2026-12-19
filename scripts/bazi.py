#!/usr/bin/env python3
"""简化四柱干支与五行分布工具（仅供取名选字参考，非命理精算）。

用法:
    python bazi.py --date 2024-05-20 --hour 10

输出 JSON：四柱、日主、五行分布、粗略强弱判断与宜补五行建议。
局限：节气月采用固定近似日切分，未使用真太阳时与经度校正，
时柱在缺省小时时按 12 点估算。不得用于命理推断或吉凶断言。
"""
import argparse
import json
import sys
from datetime import date

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
GAN_WX = ["木", "木", "火", "火", "土", "土", "金", "金", "水", "水"]
ZHI_WX = ["水", "土", "木", "木", "土", "火", "火", "土", "金", "金", "土", "水"]
# 每月「节」的近似日（1-12 月）：小寒/立春/惊蛰/清明/立夏/芒种/小暑/立秋/白露/寒露/立冬/大雪
JIE_DAY = [6, 4, 6, 5, 6, 6, 7, 8, 8, 8, 7, 7]
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}
WX_ORDER = ["木", "火", "土", "金", "水"]


def gz(index):
    """60 干支序号转干支字符串。"""
    return GAN[index % 10] + ZHI[index % 12]


def julian_day(y, m, d):
    """标准儒略日数（当天正午）。"""
    a = (14 - m) // 12
    yy = y + 4800 - a
    mm = m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045


def compute(y, m, d, hour):
    # 年柱：立春（约 2/4）之前归上一年
    gan_year = y if (m > 2 or (m == 2 and d >= 4)) else y - 1
    year_idx = (gan_year - 4) % 60
    year_gan = year_idx % 10
    year_branch = year_idx % 12

    # 月柱：五虎遁 + 节气月近似切分
    month_branch = m % 12 if d >= JIE_DAY[m - 1] else (m - 1) % 12
    wuhu_start = (year_gan % 5) * 2 + 2  # 寅月月干
    month_gan = (wuhu_start + (month_branch - 2)) % 10

    # 日柱：(JDN + 49) % 60，0 = 甲子
    day_idx = (julian_day(y, m, d) + 49) % 60
    day_gan = day_idx % 10
    day_branch = day_idx % 12

    # 时柱：五鼠遁
    hour_branch = ((hour + 1) // 2) % 12
    wushu_start = (day_gan % 5) * 2  # 子时时干
    hour_gan = (wushu_start + hour_branch) % 10

    gans = [year_gan, month_gan, day_gan, hour_gan]
    zhis = [year_branch, month_branch, day_branch, hour_branch]
    count = dict.fromkeys(WX_ORDER, 0)
    for g in gans:
        count[GAN_WX[g]] += 1
    for z in zhis:
        count[ZHI_WX[z]] += 1

    day_wx = GAN_WX[day_gan]
    month_wx = ZHI_WX[month_branch]
    same = count[day_wx]
    strong = (month_wx == day_wx) or (SHENG[month_wx] == day_wx) or same >= 4
    less_wx = min(WX_ORDER, key=lambda w: (count[w], WX_ORDER.index(w)))
    sheng_me = next(k for k, v in SHENG.items() if v == day_wx)

    if strong:
        suggestion = (
            f"日主{day_wx}偏强，宜取「{SHENG[day_wx]}」或「{KE[day_wx]}」意象的字疏导，"
            f"并兼顾补足最少的「{less_wx}」。"
        )
    else:
        suggestion = (
            f"日主{day_wx}偏弱，宜取「{day_wx}」或「{sheng_me}」意象的字生扶，"
            f"并兼顾补足最少的「{less_wx}」。"
        )

    return {
        "input": {"date": f"{y:04d}-{m:02d}-{d:02d}", "hour": hour,
                  "hour_assumed": False},
        "pillars": {
            "year": GAN[year_gan] + ZHI[year_branch],
            "month": GAN[month_gan] + ZHI[month_branch],
            "day": gz(day_idx),
            "hour": GAN[hour_gan] + ZHI[hour_branch],
        },
        "day_master": f"{GAN[day_gan]}（{day_wx}）",
        "wuxing_count": count,
        "strength": "偏强" if strong else "偏弱",
        "suggestion": suggestion,
        "disclaimer": "简化排盘：节气月为近似日切分，未用真太阳时与经度校正，仅供选字参考，不作为命理精算依据。",
    }


def main():
    parser = argparse.ArgumentParser(description="简化四柱干支与五行分布（取名选字参考）")
    parser.add_argument("--date", required=True, help="公历出生日期 YYYY-MM-DD")
    parser.add_argument("--hour", type=int, default=12, help="公历出生小时 0-23，缺省 12")
    args = parser.parse_args()

    try:
        parts = args.date.split("-")
        if len(parts) != 3:
            raise ValueError
        y, m, d = (int(p) for p in parts)
        date(y, m, d)
    except (ValueError, TypeError):
        print("错误：--date 必须是有效的公历日期 YYYY-MM-DD", file=sys.stderr)
        sys.exit(1)
    if not 0 <= args.hour <= 23:
        print("错误：--hour 必须在 0-23 之间", file=sys.stderr)
        sys.exit(1)

    result = compute(y, m, d, args.hour)
    if not any(a.startswith("--hour") for a in sys.argv[1:]):
        result["input"]["hour_assumed"] = True
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

