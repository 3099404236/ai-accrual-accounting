"""
AI服务 - 调用小米MiMo API进行智能分析

使用Anthropic API兼容格式，通过requests库直接调用

功能：
1. 自动识别物品类型
2. 判断是消费性支出还是资本性支出
3. 估算资产使用年限
"""

import json
import requests
from datetime import date

from config import XIAOMI_API_KEY, XIAOMI_MODEL, DEFAULT_LIFESPAN, EXPENSE_KEYWORDS
from models import AIAnalysisResult

# Anthropic API 兼容地址
API_URL = "https://api.xiaomimimo.com/anthropic/v1/messages"


def call_mimo_api(system_prompt: str, user_message: str) -> str:
    """
    调用小米MiMo API (Anthropic格式)

    参数:
        system_prompt: 系统提示
        user_message: 用户消息

    返回:
        AI响应文本
    """
    headers = {
        "api-key": XIAOMI_API_KEY,
        "Content-Type": "application/json"
    }

    payload = {
        "model": XIAOMI_MODEL,
        "max_tokens": 1024,
        "system": system_prompt,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": user_message
                    }
                ]
            }
        ],
        "temperature": 0.3,
        "top_p": 0.95,
        "stream": False
    }

    response = requests.post(API_URL, headers=headers, json=payload, timeout=30)
    response.raise_for_status()

    result = response.json()

    # 从Anthropic格式响应中提取文本
    content = result.get("content", [])
    if content and len(content) > 0:
        return content[0].get("text", "")

    return ""


def analyze_expense(description: str, amount: float) -> AIAnalysisResult:
    """
    分析支出，判断类型并估算使用年限

    参数:
        description: 支出描述（如"买了一口炒锅"）
        amount: 金额

    返回:
        AIAnalysisResult: 分析结果
    """
    today = date.today()
    date_str = today.strftime("%Y年%m月%d日")
    weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][today.weekday()]

    # 构建系统提示
    system_prompt = f"""你是MiMo，一个专业的个人财务分析助手，由小米研发。
今天日期：{date_str} {weekday}。你的知识截止日期是2024年12月。

你的任务是分析用户的支出记录，判断：
1. 这是"消费性支出"还是"资本性支出"
   - 消费性支出：当期消耗完毕，如餐饮、交通、娱乐、话费等
   - 资本性支出：能使用较长时间的物品，如电器、家具、电子产品等

2. 如果是资本性支出，估算物品的合理使用年限

请以JSON格式返回，格式如下：
{{
    "is_capital": true或false,
    "category": "物品分类",
    "item_name": "物品名称",
    "useful_life_years": 使用年限数字（消费性支出为0）,
    "reasoning": "判断理由（简短）"
}}

参考使用年限：
- 手机：3年
- 电脑/笔记本：4-5年
- 电视：8年
- 冰箱/洗衣机/空调：10-12年
- 厨具/锅：8-10年
- 家具：10年
- 衣服/鞋子：2年
- 自行车：8年
- 汽车：10年

注意：
- 金额太小的物品（如50元以下的日用品）通常作为消费性支出处理
- 订阅服务（如会员年费）按订阅期限分摊，比如一年会员就是1年
- 房租按租期分摊
- 只返回JSON，不要有其他文字"""

    user_prompt = f"请分析这笔支出：{description}，金额：{amount}元"

    try:
        response_text = call_mimo_api(system_prompt, user_prompt)

        # 尝试解析JSON
        # 有时AI会在JSON前后加上```json和```，需要处理
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()

        result = json.loads(response_text)

        return AIAnalysisResult(
            is_capital=result.get("is_capital", False),
            category=result.get("category", "其他"),
            item_name=result.get("item_name", description),
            useful_life_years=result.get("useful_life_years", 0),
            reasoning=result.get("reasoning", "")
        )

    except json.JSONDecodeError as e:
        print(f"AI返回格式解析失败: {e}")
        print(f"原始返回: {response_text}")
        # 降级到规则判断
        return fallback_analysis(description, amount)

    except requests.exceptions.RequestException as e:
        print(f"AI服务网络错误: {e}")
        # 降级到规则判断
        return fallback_analysis(description, amount)

    except Exception as e:
        print(f"AI服务调用失败: {e}")
        # 降级到规则判断
        return fallback_analysis(description, amount)


def fallback_analysis(description: str, amount: float) -> AIAnalysisResult:
    """
    降级分析（当AI服务不可用时）
    使用简单规则判断
    """
    # 检查是否是消费性支出
    for keyword in EXPENSE_KEYWORDS:
        if keyword in description:
            return AIAnalysisResult(
                is_capital=False,
                category="日常消费",
                item_name=description,
                useful_life_years=0,
                reasoning=f"包含关键词'{keyword}'，判断为消费性支出"
            )

    # 检查是否匹配默认使用年限
    for item, years in DEFAULT_LIFESPAN.items():
        if item in description:
            return AIAnalysisResult(
                is_capital=True,
                category=item,
                item_name=description,
                useful_life_years=years,
                reasoning=f"匹配'{item}'，使用默认年限{years}年"
            )

    # 根据金额判断
    if amount < 50:
        return AIAnalysisResult(
            is_capital=False,
            category="日常消费",
            item_name=description,
            useful_life_years=0,
            reasoning="金额较小，作为消费性支出处理"
        )

    # 默认作为资本性支出，使用3年
    return AIAnalysisResult(
        is_capital=True,
        category="其他",
        item_name=description,
        useful_life_years=3,
        reasoning="默认作为资本性支出，使用3年"
    )


def estimate_purchase_impact(amount: float, useful_life_years: float) -> dict:
    """
    估算购买对生活成本的影响

    返回:
        {
            "monthly_cost": 月均成本,
            "daily_cost": 日均成本,
            "yearly_cost": 年均成本
        }
    """
    if useful_life_years <= 0:
        # 消费性支出，当期确认
        return {
            "monthly_cost": amount,
            "daily_cost": amount / 30,
            "yearly_cost": amount * 12
        }

    months = useful_life_years * 12
    monthly_cost = amount / months
    daily_cost = amount / (useful_life_years * 365)
    yearly_cost = amount / useful_life_years

    return {
        "monthly_cost": round(monthly_cost, 2),
        "daily_cost": round(daily_cost, 2),
        "yearly_cost": round(yearly_cost, 2)
    }


if __name__ == "__main__":
    # 测试
    test_cases = [
        ("买了一口炒锅", 300),
        ("今天午饭", 35),
        ("买了一部iPhone 16", 7999),
        ("交了一年房租", 36000),
        ("打车去公司", 25),
        ("买了一台洗衣机", 2500),
    ]

    for desc, amount in test_cases:
        print(f"\n分析: {desc} ({amount}元)")
        result = analyze_expense(desc, amount)
        print(f"  类型: {'资本性支出' if result.is_capital else '消费性支出'}")
        print(f"  分类: {result.category}")
        print(f"  物品: {result.item_name}")
        if result.is_capital:
            print(f"  使用年限: {result.useful_life_years}年")
            impact = estimate_purchase_impact(amount, result.useful_life_years)
            print(f"  月均成本: {impact['monthly_cost']}元")
        print(f"  理由: {result.reasoning}")
