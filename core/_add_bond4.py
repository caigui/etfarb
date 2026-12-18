# -*- coding: utf-8 -*-
"""新增 4 只债券 ETF 到 fund_profile（债券 TAB，估值已接入）。

用法：
    python core/_add_bond4.py            # dry-run，打印将要写入的内容
    python core/_add_bond4.py --apply    # 真正写入

口径说明（2026-12-18）：
  · jsl_market='B'  → 出现在看板「债券」TAB
  · category='债券'
  · val_method='bond' → 估值已接入，走 core/bond_cash_etf_valuation.py
        （中证/上证指数日涨跌锚定；4 只均按跟踪指数映射登记在 CASH_BOND_ETF_META）
  · fund_type='LOF' 与 B/C 市场其余标的一致（ETFarb 用 LOF 分支做估值分流）
  · 551560/159112 跟踪 932160（与 551030 同指数）；
        511260 跟踪 H11077（上证10年期国债指数，全价口径）；
        511270 跟踪 950109（上证10年期地方政府债指数，全价口径）。
"""
from __future__ import print_function

import os
import sqlite3
import sys

CODES = [
    # (代码, 名称, 聚宽/集思录指数简称, 跟踪指数展示名, 备注)
    ("551560", "科创债ETF兴业", "AAA科创债",
     "中证AAA科技创新公司债指数(932160)", "沪市·中证AAA科创债"),
    ("159112", "科创债ETF银华", "AAA科创债",
     "中证AAA科技创新公司债指数(932160)", "深市·中证AAA科创债"),
    ("511260", "十年国债ETF国泰", "上证10年期国债指数",
     "上证10年期国债指数(H11077)", "沪市·10年期国债"),
    ("511270", "10年地方债ETF海富通", "上证10年期地方政府债指数",
     "上证10年期地方政府债指数(950109)", "沪市·10年期地方政府债"),
]

HERE = os.path.dirname(os.path.abspath(__file__))


def db_path():
    p = os.environ.get("ARB_MASTER_DB")
    if p and os.path.exists(p):
        return p
    # 复用 core/db.py 的解析（含 Linux 部署路径 /home/ubuntu/arbtest/database/arb_master.db）
    try:
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import db as _db
        if os.path.exists(_db.DB_PATH):
            return _db.DB_PATH
    except Exception:
        pass
    for rel in ("../../lofarb-master/database/arb_master.db",
                "../../LOFarb/database/arb_master.db"):
        cand = os.path.abspath(os.path.join(HERE, rel))
        if os.path.exists(cand):
            return cand
    raise SystemExit("找不到 arb_master.db，请设置 ARB_MASTER_DB")


def main():
    apply = "--apply" in sys.argv
    db = db_path()
    print("DB =", db, "(apply)" if apply else "(dry-run)")
    c = sqlite3.connect(db)
    try:
        existing = {r[0] for r in c.execute("SELECT fund_code FROM fund_profile")}
        todo = [x for x in CODES if x[0] not in existing]
        skip = [x for x in CODES if x[0] in existing]
        print("已在库中（跳过）%d 只: %s" % (len(skip), [x[0] for x in skip]))
        print("待新增 %d 只:" % len(todo))
        for code, name, jsl_idx, idx_name, note in todo:
            print("  %s  %-18s  %-22s  %s" % (code, name, jsl_idx, note))
        if not todo:
            print("无需新增。")
            return
        if not apply:
            print("\n[dry-run] 加 --apply 才会写入。")
            return
        for code, name, jsl_idx, idx_name, note in todo:
            c.execute(
                "INSERT INTO fund_profile "
                "(fund_code, jsl_market, fund_name, fund_type, category, "
                " jsl_index_nm, idx_name, val_method, in_arbtest, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,datetime('now','localtime'))",
                (code, "B", name, "LOF", "债券", jsl_idx, idx_name, "bond", 0))
        c.commit()
        print("\n已写入 %d 只。" % len(todo))
        print("\n--- 写入后 B 市场清单 ---")
        for r in c.execute(
                "SELECT fund_code, fund_name, category, val_method "
                "FROM fund_profile WHERE jsl_market='B' ORDER BY fund_code"):
            print("  %s  %-20s  %s  %s" % r)
    finally:
        c.close()


if __name__ == "__main__":
    main()
