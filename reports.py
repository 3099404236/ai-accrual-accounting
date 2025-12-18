"""
报表生成模块

提供两套报表：
1. 现金流报表（收付实现制）- 实际花了多少钱
2. 权责发生制报表 - 真实生活成本是多少
3. 资产负债表 - 你的"家当"值多少钱
4. 每日生活成本统计
"""

from datetime import date, timedelta
from typing import List, Optional
from collections import defaultdict

from database import (
    get_transactions, get_assets, get_depreciation_records,
    run_monthly_depreciation
)
from models import TransactionType


def get_cash_flow_report(
    start_date: date = None,
    end_date: date = None,
    period: str = "month"
) -> dict:
    """
    现金流报表（收付实现制）

    统计实际的现金收支情况

    参数:
        start_date: 开始日期
        end_date: 结束日期
        period: 期间类型 ("day", "month", "year")

    返回:
        现金流报表数据
    """
    if end_date is None:
        end_date = date.today()
    if start_date is None:
        if period == "month":
            start_date = date(end_date.year, end_date.month, 1)
        elif period == "year":
            start_date = date(end_date.year, 1, 1)
        else:
            start_date = end_date

    transactions = get_transactions(start_date=start_date, end_date=end_date)

    # 统计
    total_income = 0
    total_expense = 0  # 消费性支出
    total_capital = 0  # 资本性支出

    income_by_category = defaultdict(float)
    expense_by_category = defaultdict(float)

    for t in transactions:
        if t.transaction_type == TransactionType.INCOME:
            total_income += t.amount
            income_by_category[t.category] += t.amount
        elif t.transaction_type == TransactionType.EXPENSE:
            total_expense += t.amount
            expense_by_category[t.category] += t.amount
        elif t.transaction_type == TransactionType.CAPITAL:
            total_capital += t.amount
            expense_by_category[t.category] += t.amount

    total_outflow = total_expense + total_capital
    net_cash_flow = total_income - total_outflow

    return {
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat()
        },
        "summary": {
            "total_income": round(total_income, 2),
            "total_expense": round(total_expense, 2),
            "total_capital": round(total_capital, 2),
            "total_outflow": round(total_outflow, 2),
            "net_cash_flow": round(net_cash_flow, 2)
        },
        "income_by_category": dict(income_by_category),
        "expense_by_category": dict(expense_by_category),
        "transaction_count": len(transactions)
    }


def get_accrual_report(
    year: int = None,
    month: int = None
) -> dict:
    """
    权责发生制报表

    统计"真实生活成本"：
    - 消费性支出：当期全额计入
    - 资本性支出：按折旧计入

    参数:
        year: 年份
        month: 月份

    返回:
        权责发生制报表数据
    """
    if year is None:
        year = date.today().year
    if month is None:
        month = date.today().month

    period = f"{year}-{month:02d}"

    # 先执行折旧计提（确保当期折旧已计算）
    run_monthly_depreciation(period)

    # 获取当月交易
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)

    transactions = get_transactions(start_date=start_date, end_date=end_date)

    # 统计收入和消费性支出
    total_income = 0
    total_expense = 0  # 消费性支出（当期确认）
    expense_by_category = defaultdict(float)

    for t in transactions:
        if t.transaction_type == TransactionType.INCOME:
            total_income += t.amount
        elif t.transaction_type == TransactionType.EXPENSE:
            total_expense += t.amount
            expense_by_category[t.category] += t.amount

    # 获取当期折旧
    depreciation_records = get_depreciation_records(period=period)
    total_depreciation = sum(r.amount for r in depreciation_records)

    # 按资产分类统计折旧
    assets = {a.id: a for a in get_assets(include_disposed=True)}
    depreciation_by_category = defaultdict(float)
    for r in depreciation_records:
        if r.asset_id in assets:
            category = assets[r.asset_id].category
            depreciation_by_category[category] += r.amount

    # 真实生活成本 = 消费性支出 + 折旧
    true_cost = total_expense + total_depreciation

    # 计算日均成本
    days_in_month = (end_date - start_date).days + 1
    daily_cost = true_cost / days_in_month if days_in_month > 0 else 0

    return {
        "period": period,
        "summary": {
            "total_income": round(total_income, 2),
            "total_expense": round(total_expense, 2),
            "total_depreciation": round(total_depreciation, 2),
            "true_living_cost": round(true_cost, 2),
            "daily_cost": round(daily_cost, 2),
            "net_result": round(total_income - true_cost, 2)
        },
        "expense_by_category": dict(expense_by_category),
        "depreciation_by_category": dict(depreciation_by_category),
        "depreciation_count": len(depreciation_records)
    }


def get_balance_sheet() -> dict:
    """
    资产负债表

    统计你拥有的所有物品的"账面价值"

    返回:
        资产负债表数据
    """
    assets = get_assets(include_disposed=False)

    total_original_cost = 0
    total_accumulated_depreciation = 0
    total_current_value = 0

    assets_by_category = defaultdict(list)

    for asset in assets:
        total_original_cost += asset.original_cost
        total_accumulated_depreciation += asset.accumulated_depreciation
        total_current_value += asset.current_value

        assets_by_category[asset.category].append({
            "id": asset.id,
            "name": asset.name,
            "original_cost": round(asset.original_cost, 2),
            "accumulated_depreciation": round(asset.accumulated_depreciation, 2),
            "current_value": round(asset.current_value, 2),
            "purchase_date": asset.purchase_date.isoformat(),
            "remaining_months": asset.remaining_months
        })

    # 按分类汇总
    summary_by_category = {}
    for category, items in assets_by_category.items():
        category_original = sum(i["original_cost"] for i in items)
        category_current = sum(i["current_value"] for i in items)
        summary_by_category[category] = {
            "original_cost": round(category_original, 2),
            "current_value": round(category_current, 2),
            "item_count": len(items)
        }

    return {
        "date": date.today().isoformat(),
        "summary": {
            "total_original_cost": round(total_original_cost, 2),
            "total_accumulated_depreciation": round(total_accumulated_depreciation, 2),
            "total_current_value": round(total_current_value, 2),
            "asset_count": len(assets)
        },
        "by_category": summary_by_category,
        "assets_detail": dict(assets_by_category)
    }


def get_daily_living_cost(days: int = 30) -> dict:
    """
    计算每日生活成本

    参数:
        days: 统计天数

    返回:
        每日生活成本统计
    """
    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)

    # 获取期间内的交易
    transactions = get_transactions(start_date=start_date, end_date=end_date)

    # 统计消费性支出
    total_expense = sum(
        t.amount for t in transactions
        if t.transaction_type == TransactionType.EXPENSE
    )

    # 获取所有资产的月折旧额（按日分摊）
    assets = get_assets(include_disposed=False)
    daily_depreciation = sum(a.monthly_depreciation for a in assets) / 30

    # 日均消费性支出
    daily_expense = total_expense / days if days > 0 else 0

    # 真实日均生活成本
    true_daily_cost = daily_expense + daily_depreciation

    return {
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
            "days": days
        },
        "daily_expense": round(daily_expense, 2),
        "daily_depreciation": round(daily_depreciation, 2),
        "true_daily_cost": round(true_daily_cost, 2),
        "monthly_estimate": round(true_daily_cost * 30, 2),
        "yearly_estimate": round(true_daily_cost * 365, 2)
    }


def compare_reports(year: int = None, month: int = None) -> dict:
    """
    对比收付实现制和权责发生制

    参数:
        year: 年份
        month: 月份

    返回:
        对比报告
    """
    if year is None:
        year = date.today().year
    if month is None:
        month = date.today().month

    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)

    cash_flow = get_cash_flow_report(start_date=start_date, end_date=end_date)
    accrual = get_accrual_report(year=year, month=month)

    # 计算差异
    cash_outflow = cash_flow["summary"]["total_outflow"]
    accrual_cost = accrual["summary"]["true_living_cost"]
    difference = cash_outflow - accrual_cost

    return {
        "period": f"{year}-{month:02d}",
        "cash_flow": {
            "total_outflow": cash_flow["summary"]["total_outflow"],
            "description": "实际花出去的钱（包含大件购买）"
        },
        "accrual": {
            "true_living_cost": accrual["summary"]["true_living_cost"],
            "description": "真实生活成本（大件按月分摊）"
        },
        "difference": {
            "amount": round(difference, 2),
            "explanation": (
                f"本月实际支出比真实成本{'多' if difference > 0 else '少'}{abs(round(difference, 2))}元。"
                + ("这是因为本月购买了大件物品，这些物品的成本会在未来几年慢慢体现。"
                   if difference > 0 else
                   "这说明本月没有大的资本性支出，主要是日常消费。")
            )
        }
    }


def print_monthly_summary(year: int = None, month: int = None):
    """
    打印月度汇总报告
    """
    if year is None:
        year = date.today().year
    if month is None:
        month = date.today().month

    print(f"\n{'='*60}")
    print(f"📊 {year}年{month}月 财务报告")
    print(f"{'='*60}")

    # 现金流
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)

    cash = get_cash_flow_report(start_date=start_date, end_date=end_date)
    print(f"\n📈 现金流（收付实现制）")
    print(f"   收入: {cash['summary']['total_income']:,.2f} 元")
    print(f"   支出: {cash['summary']['total_outflow']:,.2f} 元")
    print(f"      - 日常消费: {cash['summary']['total_expense']:,.2f} 元")
    print(f"      - 大件购买: {cash['summary']['total_capital']:,.2f} 元")
    print(f"   净现金流: {cash['summary']['net_cash_flow']:,.2f} 元")

    # 权责发生制
    accrual = get_accrual_report(year=year, month=month)
    print(f"\n📉 真实成本（权责发生制）")
    print(f"   日常消费: {accrual['summary']['total_expense']:,.2f} 元")
    print(f"   折旧分摊: {accrual['summary']['total_depreciation']:,.2f} 元")
    print(f"   真实生活成本: {accrual['summary']['true_living_cost']:,.2f} 元")
    print(f"   日均成本: {accrual['summary']['daily_cost']:,.2f} 元")

    # 资产
    balance = get_balance_sheet()
    print(f"\n🏠 资产状况")
    print(f"   资产数量: {balance['summary']['asset_count']} 项")
    print(f"   原始总值: {balance['summary']['total_original_cost']:,.2f} 元")
    print(f"   当前价值: {balance['summary']['total_current_value']:,.2f} 元")

    print(f"\n{'='*60}\n")


if __name__ == "__main__":
    print_monthly_summary()
