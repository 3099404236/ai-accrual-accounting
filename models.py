"""
数据模型定义

核心概念：
1. Transaction（交易记录）- 记录每一笔实际的收支
2. Asset（资产）- 需要折旧的物品
3. Depreciation（折旧记录）- 每月的折旧分摊记录
"""

from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional
from enum import Enum


class TransactionType(Enum):
    """交易类型"""
    INCOME = "income"           # 收入
    EXPENSE = "expense"         # 消费性支出（当期确认）
    CAPITAL = "capital"         # 资本性支出（需要折旧）


@dataclass
class Transaction:
    """交易记录"""
    id: Optional[int]
    description: str            # 描述（如"买了一口炒锅"）
    amount: float               # 金额
    transaction_type: TransactionType  # 类型
    category: str               # 分类（AI识别）
    transaction_date: date      # 交易日期
    created_at: datetime        # 创建时间
    asset_id: Optional[int] = None  # 关联的资产ID（如果是资本性支出）

    def to_dict(self):
        return {
            "id": self.id,
            "description": self.description,
            "amount": self.amount,
            "transaction_type": self.transaction_type.value,
            "category": self.category,
            "transaction_date": self.transaction_date.isoformat(),
            "created_at": self.created_at.isoformat(),
            "asset_id": self.asset_id
        }


@dataclass
class Asset:
    """资产（需要折旧的物品）"""
    id: Optional[int]
    name: str                   # 资产名称
    original_cost: float        # 原始成本
    useful_life_months: int     # 使用寿命（月）
    purchase_date: date         # 购买日期
    residual_value: float       # 残值（通常为0）
    category: str               # 分类
    monthly_depreciation: float # 月折旧额
    accumulated_depreciation: float  # 累计折旧
    is_disposed: bool           # 是否已处置
    created_at: datetime

    @property
    def current_value(self) -> float:
        """当前账面价值"""
        return max(0, self.original_cost - self.accumulated_depreciation)

    @property
    def remaining_months(self) -> int:
        """剩余折旧月数"""
        today = date.today()
        months_passed = (today.year - self.purchase_date.year) * 12 + (today.month - self.purchase_date.month)
        return max(0, self.useful_life_months - months_passed)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "original_cost": self.original_cost,
            "useful_life_months": self.useful_life_months,
            "purchase_date": self.purchase_date.isoformat(),
            "residual_value": self.residual_value,
            "category": self.category,
            "monthly_depreciation": self.monthly_depreciation,
            "accumulated_depreciation": self.accumulated_depreciation,
            "current_value": self.current_value,
            "remaining_months": self.remaining_months,
            "is_disposed": self.is_disposed
        }


@dataclass
class DepreciationRecord:
    """折旧记录（每月）"""
    id: Optional[int]
    asset_id: int               # 关联的资产
    period: str                 # 期间（如 "2024-01"）
    amount: float               # 本期折旧额
    accumulated: float          # 截至本期累计折旧
    created_at: datetime


@dataclass
class AIAnalysisResult:
    """AI分析结果"""
    is_capital: bool            # 是否是资本性支出
    category: str               # 分类
    item_name: str              # 物品名称
    useful_life_years: float    # 建议使用年限（年）
    reasoning: str              # AI的判断理由
