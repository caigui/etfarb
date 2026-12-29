# -*- coding: utf-8 -*-
"""新增 511580 到 fund_profile（债券 TAB，估值已接入）。

用法：
    python core/_add_bond5.py            # dry-run，打印将要写入的内容
    python core/_add_bond5.py --apply    # 真正写入

口径说明（2026-12-29）：
  · 511580 国债ETF招商（全称：招商中证国债及政策性金融债0-3年ETF）
  · jsl_market='B'  → 出现在看板「债券」TAB
  · category='债券'
  · val_method='bond' → 估值已接入，走 core/bond_cash_etf_valuation.py
        （中证指数日涨跌锚定；跟踪 932200 中证国债及政策性金融债0-3年指数）
  · fund_type='LOF' 与 B/C 市场其余标的一致（ETFarb 用 LOF 分支做估值分流）
  · 932200 为「净价+应计利息+派息」的全价/财富口径（中证编制方案），
        涨幅已含票息，不叠 carry；暂无同指数兄弟 ETF，盘中退化为 carry_only。
"""
from __future__ import print_function

import os
import sqlite3
import sys

CODES = [
    # (代码, 名称, 聚宽/集思录指数简称, 跟踪指数展示名, 备注)
    ("511580", "国债ETF招商", "国债及政金债0-3",
     "中证国债及政策性金融债0-3年指数(932200)", "沪市·0-3年国债及政金债"),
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
