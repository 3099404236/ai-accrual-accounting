"""
核心记账功能

整合AI分析和数据库操作，提供完整的记账流程
"""

from datetime import date
from typing import Optional

from database import (
    init_database, add_transaction, add_asset, get_transactions,
    get_assets, run_monthly_depreciation, get_asset_by_id
)
from models import TransactionType, AIAnalysisResult
from ai_service import analyze_expense, estimate_purchase_impact


def record_expense(
    description: str,
    amount: float,
    transaction_date: date = None,
    use_ai: bool = True
) -> dict:
    """
    记录一笔支出

    参数:
        description: 支出描述（如"买了一口炒锅"）
        amount: 金额
        transaction_date: 交易日期（默认今天）
        use_ai: 是否使用AI分析（默认True）

    返回:
        记录结果
    """
    if transaction_date is None:
        transaction_date = date.today()

    # 使用AI分析
    if use_ai:
        analysis = analyze_expense(description, amount)
    else:
        # 不使用AI时，默认作为消费性支出
        analysis = AIAnalysisResult(
            is_capital=False,
            category="其他",
            item_name=description,
            useful_life_years=0,
            reasoning="未使用AI分析"
        )

    result = {
        "description": description,
        "amount": amount,
        "date": transaction_date.isoformat(),
        "analysis": {
            "is_capital": analysis.is_capital,
            "category": analysis.category,
            "item_name": analysis.item_name,
            "useful_life_years": analysis.useful_life_years,
            "reasoning": analysis.reasoning
        }
    }

    if analysis.is_capital:
        # 资本性支出：创建资产并记录交易
        useful_life_months = int(analysis.useful_life_years * 12)

        asset_id = add_asset(
            name=analysis.item_name,
            original_cost=amount,
            useful_life_months=useful_life_months,
            purchase_date=transaction_date,
            category=analysis.category
        )

        transaction_id = add_transaction(
            description=description,
            amount=amount,
            transaction_type=TransactionType.CAPITAL,
            category=analysis.category,
            transaction_date=transaction_date,
            asset_id=asset_id
        )

        # 计算分摊影响
        impact = estimate_purchase_impact(amount, analysis.useful_life_years)

        result["transaction_id"] = transaction_id
        result["asset_id"] = asset_id
        result["impact"] = impact
        result["message"] = (
            f"已记录资本性支出：{analysis.item_name}\n"
            f"原值：{amount}元，使用年限：{analysis.useful_life_years}年\n"
            f"月均成本：{impact['monthly_cost']}元，日均成本：{impact['daily_cost']}元"
        )

    else:
        # 消费性支出：直接记录交易
        transaction_id = add_transaction(
            description=description,
            amount=amount,
            transaction_type=TransactionType.EXPENSE,
            category=analysis.category,
            transaction_date=transaction_date
        )

        result["transaction_id"] = transaction_id
        result["message"] = f"已记录消费性支出：{description}，金额：{amount}元"

    return result


def record_income(
    description: str,
    amount: float,
    category: str = "收入",
    transaction_date: date = None
) -> dict:
    """
    记录一笔收入

    参数:
        description: 收入描述
        amount: 金额
        category: 分类
        transaction_date: 日期

    返回:
        记录结果
    """
    if transaction_date is None:
        transaction_date = date.today()

    transaction_id = add_transaction(
        description=description,
        amount=amount,
        transaction_type=TransactionType.INCOME,
        category=category,
        transaction_date=transaction_date
    )

    return {
        "transaction_id": transaction_id,
        "description": description,
        "amount": amount,
        "category": category,
        "date": transaction_date.isoformat(),
        "message": f"已记录收入：{description}，金额：{amount}元"
    }


def record_capital_expense_manual(
    description: str,
    amount: float,
    useful_life_years: float,
    category: str = "其他",
    transaction_date: date = None
) -> dict:
    """
    手动记录资本性支出（不使用AI）

    参数:
        description: 描述
        amount: 金额
        useful_life_years: 使用年限
        category: 分类
        transaction_date: 日期

    返回:
        记录结果
    """
    if transaction_date is None:
        transaction_date = date.today()

    useful_life_months = int(useful_life_years * 12)

    asset_id = add_asset(
        name=description,
        original_cost=amount,
        useful_life_months=useful_life_months,
        purchase_date=transaction_date,
        category=category
    )

    transaction_id = add_transaction(
        description=description,
        amount=amount,
        transaction_type=TransactionType.CAPITAL,
        category=category,
        transaction_date=transaction_date,
        asset_id=asset_id
    )

    impact = estimate_purchase_impact(amount, useful_life_years)

    return {
        "transaction_id": transaction_id,
        "asset_id": asset_id,
        "description": description,
        "amount": amount,
        "useful_life_years": useful_life_years,
        "category": category,
        "date": transaction_date.isoformat(),
        "impact": impact,
        "message": (
            f"已记录资本性支出：{description}\n"
            f"原值：{amount}元，使用年限：{useful_life_years}年\n"
            f"月均成本：{impact['monthly_cost']}元"
        )
    }


def get_asset_details(asset_id: int) -> Optional[dict]:
    """
    获取资产详情

    返回资产的完整信息，包括：
    - 基本信息
    - 折旧情况
    - 剩余价值
    """
    asset = get_asset_by_id(asset_id)
    if not asset:
        return None

    return {
        "id": asset.id,
        "name": asset.name,
        "category": asset.category,
        "original_cost": asset.original_cost,
        "purchase_date": asset.purchase_date.isoformat(),
        "useful_life_months": asset.useful_life_months,
        "useful_life_years": asset.useful_life_months / 12,
        "monthly_depreciation": round(asset.monthly_depreciation, 2),
        "accumulated_depreciation": round(asset.accumulated_depreciation, 2),
        "current_value": round(asset.current_value, 2),
        "remaining_months": asset.remaining_months,
        "depreciation_progress": round(
            asset.accumulated_depreciation / (asset.original_cost - asset.residual_value) * 100
            if asset.original_cost > asset.residual_value else 100,
            1
        ),
        "is_disposed": asset.is_disposed
    }


def process_monthly_depreciation(period: str = None) -> dict:
    """
    处理月度折旧

    参数:
        period: 期间（如"2024-01"），默认当前月

    返回:
        处理结果
    """
    if period is None:
        today = date.today()
        period = f"{today.year}-{today.month:02d}"

    total = run_monthly_depreciation(period)

    return {
        "period": period,
        "total_depreciation": round(total, 2),
        "message": f"{period}月度折旧计提完成，本期折旧总额：{round(total, 2)}元"
    }


if __name__ == "__main__":
    # 初始化数据库
    init_database()

    # 测试记账
    print("=" * 50)
    print("测试记账功能")
    print("=" * 50)

    # 测试消费性支出
    result = record_expense("今天午饭吃了麻辣烫", 28)
    print(f"\n{result['message']}")

    # 测试资本性支出
    result = record_expense("买了一口苏泊尔炒锅", 299)
    print(f"\n{result['message']}")

    # 测试收入
    result = record_income("12月工资", 15000)
    print(f"\n{result['message']}")
