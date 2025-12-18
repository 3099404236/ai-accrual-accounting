#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI智能记账软件 - 权责发生制个人财务管理

功能：
1. 智能识别支出类型（消费性/资本性）
2. 自动估算物品使用年限
3. 按权责发生制计算真实生活成本
4. 生成现金流报表和权责发生制报表
5. 资产负债表管理

作者: AI Assistant
日期: 2024
"""

import sys
from datetime import date, datetime

from database import init_database, get_transactions, get_assets
from accounting import record_expense, record_income, record_capital_expense_manual, get_asset_details
from reports import (
    get_cash_flow_report, get_accrual_report, get_balance_sheet,
    get_daily_living_cost, compare_reports, print_monthly_summary
)
from models import TransactionType


def print_banner():
    """打印欢迎横幅"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║           💰 AI智能记账软件 - 权责发生制版 💰                ║
║                                                               ║
║     让你看清"真实生活成本"，而不是被大件购买打乱节奏        ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """)


def print_menu():
    """打印主菜单"""
    print("""
┌─────────────────────────────────────────┐
│              📋 主菜单                   │
├─────────────────────────────────────────┤
│  1. 记录支出（AI自动识别）              │
│  2. 记录收入                            │
│  3. 手动记录资本性支出                  │
│  4. 查看本月报告                        │
│  5. 查看现金流报表                      │
│  6. 查看权责发生制报表                  │
│  7. 查看资产负债表                      │
│  8. 查看每日生活成本                    │
│  9. 对比两种记账方式                    │
│  10. 查看交易记录                       │
│  11. 查看资产列表                       │
│  0. 退出                                │
└─────────────────────────────────────────┘
    """)


def input_amount(prompt: str = "请输入金额: ") -> float:
    """安全地输入金额"""
    while True:
        try:
            amount = float(input(prompt))
            if amount <= 0:
                print("金额必须大于0，请重新输入")
                continue
            return amount
        except ValueError:
            print("请输入有效的数字")


def input_date(prompt: str = "请输入日期 (YYYY-MM-DD，直接回车为今天): ") -> date:
    """安全地输入日期"""
    while True:
        date_str = input(prompt).strip()
        if not date_str:
            return date.today()
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            print("日期格式错误，请使用 YYYY-MM-DD 格式")


def menu_record_expense():
    """记录支出"""
    print("\n📝 记录支出（AI将自动识别支出类型）")
    print("-" * 40)

    description = input("请描述这笔支出（如：买了一口炒锅）: ").strip()
    if not description:
        print("描述不能为空")
        return

    amount = input_amount()
    transaction_date = input_date()

    print("\n🤖 正在分析...")
    result = record_expense(description, amount, transaction_date)

    print("\n" + "=" * 40)
    print(result["message"])

    if result["analysis"]["is_capital"]:
        print(f"\n📊 AI分析结果:")
        print(f"   类型: 资本性支出")
        print(f"   分类: {result['analysis']['category']}")
        print(f"   使用年限: {result['analysis']['useful_life_years']}年")
        print(f"   判断理由: {result['analysis']['reasoning']}")
    else:
        print(f"\n📊 AI分析结果:")
        print(f"   类型: 消费性支出")
        print(f"   分类: {result['analysis']['category']}")


def menu_record_income():
    """记录收入"""
    print("\n💵 记录收入")
    print("-" * 40)

    description = input("请描述这笔收入（如：12月工资）: ").strip()
    if not description:
        print("描述不能为空")
        return

    amount = input_amount()
    category = input("请输入分类（直接回车默认为'收入'）: ").strip() or "收入"
    transaction_date = input_date()

    result = record_income(description, amount, category, transaction_date)
    print("\n" + result["message"])


def menu_record_capital_manual():
    """手动记录资本性支出"""
    print("\n🏠 手动记录资本性支出")
    print("-" * 40)

    description = input("请输入物品名称: ").strip()
    if not description:
        print("名称不能为空")
        return

    amount = input_amount()

    while True:
        try:
            years = float(input("请输入预计使用年限: "))
            if years <= 0:
                print("年限必须大于0")
                continue
            break
        except ValueError:
            print("请输入有效的数字")

    category = input("请输入分类（如：电器、家具等）: ").strip() or "其他"
    transaction_date = input_date()

    result = record_capital_expense_manual(description, amount, years, category, transaction_date)
    print("\n" + result["message"])


def menu_monthly_report():
    """查看本月报告"""
    print_monthly_summary()


def menu_cash_flow():
    """查看现金流报表"""
    print("\n💸 现金流报表（收付实现制）")
    print("-" * 40)

    year = input("请输入年份（直接回车为今年）: ").strip()
    year = int(year) if year else date.today().year

    month = input("请输入月份（直接回车为本月）: ").strip()
    month = int(month) if month else date.today().month

    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    from datetime import timedelta
    end_date = end_date - timedelta(days=1)

    report = get_cash_flow_report(start_date=start_date, end_date=end_date)

    print(f"\n📊 {year}年{month}月现金流报表")
    print("=" * 40)
    print(f"收入总计: {report['summary']['total_income']:,.2f} 元")
    print(f"支出总计: {report['summary']['total_outflow']:,.2f} 元")
    print(f"  - 日常消费: {report['summary']['total_expense']:,.2f} 元")
    print(f"  - 大件购买: {report['summary']['total_capital']:,.2f} 元")
    print(f"净现金流: {report['summary']['net_cash_flow']:,.2f} 元")

    if report['expense_by_category']:
        print("\n📂 支出分类明细:")
        for cat, amount in sorted(report['expense_by_category'].items(), key=lambda x: -x[1]):
            print(f"  {cat}: {amount:,.2f} 元")


def menu_accrual_report():
    """查看权责发生制报表"""
    print("\n📈 权责发生制报表")
    print("-" * 40)

    year = input("请输入年份（直接回车为今年）: ").strip()
    year = int(year) if year else date.today().year

    month = input("请输入月份（直接回车为本月）: ").strip()
    month = int(month) if month else date.today().month

    report = get_accrual_report(year=year, month=month)

    print(f"\n📊 {year}年{month}月权责发生制报表")
    print("=" * 40)
    print(f"收入总计: {report['summary']['total_income']:,.2f} 元")
    print(f"真实生活成本: {report['summary']['true_living_cost']:,.2f} 元")
    print(f"  - 日常消费: {report['summary']['total_expense']:,.2f} 元")
    print(f"  - 折旧分摊: {report['summary']['total_depreciation']:,.2f} 元")
    print(f"日均成本: {report['summary']['daily_cost']:,.2f} 元")
    print(f"本月结余: {report['summary']['net_result']:,.2f} 元")

    if report['depreciation_by_category']:
        print("\n📂 折旧分类明细:")
        for cat, amount in sorted(report['depreciation_by_category'].items(), key=lambda x: -x[1]):
            print(f"  {cat}: {amount:,.2f} 元/月")


def menu_balance_sheet():
    """查看资产负债表"""
    print("\n🏠 资产负债表")
    print("-" * 40)

    report = get_balance_sheet()

    print(f"\n📊 资产负债表 ({report['date']})")
    print("=" * 40)
    print(f"资产总数: {report['summary']['asset_count']} 项")
    print(f"原始总值: {report['summary']['total_original_cost']:,.2f} 元")
    print(f"累计折旧: {report['summary']['total_accumulated_depreciation']:,.2f} 元")
    print(f"当前价值: {report['summary']['total_current_value']:,.2f} 元")

    if report['by_category']:
        print("\n📂 分类汇总:")
        for cat, data in sorted(report['by_category'].items(), key=lambda x: -x[1]['current_value']):
            print(f"  {cat}: {data['item_count']}项, "
                  f"原值 {data['original_cost']:,.2f} 元, "
                  f"现值 {data['current_value']:,.2f} 元")


def menu_daily_cost():
    """查看每日生活成本"""
    print("\n📅 每日生活成本")
    print("-" * 40)

    days = input("统计最近多少天（直接回车默认30天）: ").strip()
    days = int(days) if days else 30

    report = get_daily_living_cost(days=days)

    print(f"\n📊 最近{days}天生活成本分析")
    print("=" * 40)
    print(f"日均消费支出: {report['daily_expense']:,.2f} 元")
    print(f"日均折旧分摊: {report['daily_depreciation']:,.2f} 元")
    print(f"真实日均成本: {report['true_daily_cost']:,.2f} 元")
    print(f"\n预估月均成本: {report['monthly_estimate']:,.2f} 元")
    print(f"预估年均成本: {report['yearly_estimate']:,.2f} 元")


def menu_compare():
    """对比两种记账方式"""
    print("\n🔄 收付实现制 vs 权责发生制")
    print("-" * 40)

    year = input("请输入年份（直接回车为今年）: ").strip()
    year = int(year) if year else date.today().year

    month = input("请输入月份（直接回车为本月）: ").strip()
    month = int(month) if month else date.today().month

    report = compare_reports(year=year, month=month)

    print(f"\n📊 {report['period']} 两种记账方式对比")
    print("=" * 40)
    print(f"\n💸 收付实现制（实际花出去的钱）:")
    print(f"   {report['cash_flow']['total_outflow']:,.2f} 元")

    print(f"\n📈 权责发生制（真实生活成本）:")
    print(f"   {report['accrual']['true_living_cost']:,.2f} 元")

    print(f"\n📝 差异分析:")
    print(f"   {report['difference']['explanation']}")


def menu_transactions():
    """查看交易记录"""
    print("\n📜 交易记录")
    print("-" * 40)

    transactions = get_transactions()

    if not transactions:
        print("暂无交易记录")
        return

    print(f"\n最近 {min(20, len(transactions))} 条记录:")
    print("-" * 60)

    for t in transactions[:20]:
        type_emoji = {
            TransactionType.INCOME: "💵",
            TransactionType.EXPENSE: "🛒",
            TransactionType.CAPITAL: "🏠"
        }
        emoji = type_emoji.get(t.transaction_type, "📝")
        sign = "+" if t.transaction_type == TransactionType.INCOME else "-"

        print(f"{t.transaction_date} {emoji} {t.description[:20]:20} {sign}{t.amount:>10,.2f} 元  [{t.category}]")


def menu_assets():
    """查看资产列表"""
    print("\n🏠 资产列表")
    print("-" * 40)

    assets = get_assets()

    if not assets:
        print("暂无资产记录")
        return

    print(f"\n共 {len(assets)} 项资产:")
    print("-" * 80)
    print(f"{'名称':20} {'原值':>12} {'现值':>12} {'月折旧':>10} {'剩余月数':>8}")
    print("-" * 80)

    for a in assets:
        print(f"{a.name[:18]:20} {a.original_cost:>12,.2f} {a.current_value:>12,.2f} "
              f"{a.monthly_depreciation:>10,.2f} {a.remaining_months:>8}")


def main():
    """主函数"""
    # 初始化数据库
    init_database()

    print_banner()

    while True:
        print_menu()
        choice = input("请选择操作 [0-11]: ").strip()

        if choice == "0":
            print("\n👋 感谢使用，再见！")
            break
        elif choice == "1":
            menu_record_expense()
        elif choice == "2":
            menu_record_income()
        elif choice == "3":
            menu_record_capital_manual()
        elif choice == "4":
            menu_monthly_report()
        elif choice == "5":
            menu_cash_flow()
        elif choice == "6":
            menu_accrual_report()
        elif choice == "7":
            menu_balance_sheet()
        elif choice == "8":
            menu_daily_cost()
        elif choice == "9":
            menu_compare()
        elif choice == "10":
            menu_transactions()
        elif choice == "11":
            menu_assets()
        else:
            print("无效选择，请重新输入")

        input("\n按回车继续...")


if __name__ == "__main__":
    main()
