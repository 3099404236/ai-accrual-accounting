"""
AI智能记账软件 - Web版
Flask后端API
"""

from flask import Flask, request, jsonify, render_template, send_from_directory
from datetime import date, datetime
import os

from database import init_database, get_transactions, get_assets, delete_transaction, delete_asset, clear_all_data, update_transaction
from accounting import record_expense, record_income, record_capital_expense_manual, get_asset_details, process_monthly_depreciation
from reports import (
    get_cash_flow_report, get_accrual_report, get_balance_sheet,
    get_daily_living_cost, compare_reports
)
from models import TransactionType

app = Flask(__name__, static_folder='static', template_folder='templates')

# 初始化数据库
init_database()


# ==================== 页面路由 ====================

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


# ==================== API路由 ====================

@app.route('/api/expense', methods=['POST'])
def api_record_expense():
    """记录支出"""
    try:
        data = request.get_json()
        description = data.get('description', '').strip()
        amount = float(data.get('amount', 0))
        date_str = data.get('date')
        use_ai = data.get('use_ai', True)

        if not description:
            return jsonify({'success': False, 'error': '描述不能为空'}), 400
        if amount <= 0:
            return jsonify({'success': False, 'error': '金额必须大于0'}), 400

        transaction_date = None
        if date_str:
            transaction_date = datetime.strptime(date_str, '%Y-%m-%d').date()

        result = record_expense(description, amount, transaction_date, use_ai)
        return jsonify({'success': True, 'data': result})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/income', methods=['POST'])
def api_record_income():
    """记录收入"""
    try:
        data = request.get_json()
        description = data.get('description', '').strip()
        amount = float(data.get('amount', 0))
        category = data.get('category', '收入')
        date_str = data.get('date')

        if not description:
            return jsonify({'success': False, 'error': '描述不能为空'}), 400
        if amount <= 0:
            return jsonify({'success': False, 'error': '金额必须大于0'}), 400

        transaction_date = None
        if date_str:
            transaction_date = datetime.strptime(date_str, '%Y-%m-%d').date()

        result = record_income(description, amount, category, transaction_date)
        return jsonify({'success': True, 'data': result})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/capital', methods=['POST'])
def api_record_capital():
    """手动记录资本性支出"""
    try:
        data = request.get_json()
        description = data.get('description', '').strip()
        amount = float(data.get('amount', 0))
        useful_life_years = float(data.get('useful_life_years', 3))
        category = data.get('category', '其他')
        date_str = data.get('date')

        if not description:
            return jsonify({'success': False, 'error': '描述不能为空'}), 400
        if amount <= 0:
            return jsonify({'success': False, 'error': '金额必须大于0'}), 400

        transaction_date = None
        if date_str:
            transaction_date = datetime.strptime(date_str, '%Y-%m-%d').date()

        result = record_capital_expense_manual(description, amount, useful_life_years, category, transaction_date)
        return jsonify({'success': True, 'data': result})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/transactions', methods=['GET'])
def api_get_transactions():
    """获取交易记录"""
    try:
        start_date_str = request.args.get('start_date')
        end_date_str = request.args.get('end_date')

        start_date = None
        end_date = None

        if start_date_str:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        if end_date_str:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()

        transactions = get_transactions(start_date=start_date, end_date=end_date)
        return jsonify({
            'success': True,
            'data': [t.to_dict() for t in transactions]
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/assets', methods=['GET'])
def api_get_assets():
    """获取资产列表"""
    try:
        assets = get_assets()
        return jsonify({
            'success': True,
            'data': [a.to_dict() for a in assets]
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/asset/<int:asset_id>', methods=['GET'])
def api_get_asset(asset_id):
    """获取资产详情"""
    try:
        asset = get_asset_details(asset_id)
        if not asset:
            return jsonify({'success': False, 'error': '资产不存在'}), 404
        return jsonify({'success': True, 'data': asset})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/report/cash-flow', methods=['GET'])
def api_cash_flow_report():
    """现金流报表"""
    try:
        year = request.args.get('year', type=int) or date.today().year
        month = request.args.get('month', type=int) or date.today().month

        from datetime import timedelta
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)

        report = get_cash_flow_report(start_date=start_date, end_date=end_date)
        return jsonify({'success': True, 'data': report})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/report/accrual', methods=['GET'])
def api_accrual_report():
    """权责发生制报表"""
    try:
        year = request.args.get('year', type=int) or date.today().year
        month = request.args.get('month', type=int) or date.today().month

        report = get_accrual_report(year=year, month=month)
        return jsonify({'success': True, 'data': report})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/report/balance', methods=['GET'])
def api_balance_sheet():
    """资产负债表"""
    try:
        report = get_balance_sheet()
        return jsonify({'success': True, 'data': report})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/report/daily-cost', methods=['GET'])
def api_daily_cost():
    """每日生活成本"""
    try:
        days = request.args.get('days', type=int) or 30
        report = get_daily_living_cost(days=days)
        return jsonify({'success': True, 'data': report})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/report/compare', methods=['GET'])
def api_compare_reports():
    """对比报表"""
    try:
        year = request.args.get('year', type=int) or date.today().year
        month = request.args.get('month', type=int) or date.today().month

        report = compare_reports(year=year, month=month)
        return jsonify({'success': True, 'data': report})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/depreciation', methods=['POST'])
def api_run_depreciation():
    """执行月度折旧"""
    try:
        data = request.get_json() or {}
        period = data.get('period')

        result = process_monthly_depreciation(period)
        return jsonify({'success': True, 'data': result})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/transaction/<int:transaction_id>', methods=['DELETE'])
def api_delete_transaction(transaction_id):
    """删除交易记录"""
    try:
        success = delete_transaction(transaction_id)
        if success:
            return jsonify({'success': True, 'message': '删除成功'})
        else:
            return jsonify({'success': False, 'error': '记录不存在'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/transaction/<int:transaction_id>', methods=['PUT'])
def api_update_transaction(transaction_id):
    """更新交易记录"""
    try:
        data = request.get_json()
        success = update_transaction(
            transaction_id,
            description=data.get('description'),
            amount=data.get('amount'),
            category=data.get('category')
        )
        if success:
            return jsonify({'success': True, 'message': '更新成功'})
        else:
            return jsonify({'success': False, 'error': '更新失败'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/asset/<int:asset_id>', methods=['DELETE'])
def api_delete_asset(asset_id):
    """删除资产"""
    try:
        success = delete_asset(asset_id)
        if success:
            return jsonify({'success': True, 'message': '删除成功'})
        else:
            return jsonify({'success': False, 'error': '资产不存在'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/clear-all', methods=['POST'])
def api_clear_all():
    """清空所有数据"""
    try:
        clear_all_data()
        return jsonify({'success': True, 'message': '所有数据已清空'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("AI智能记账软件 - Web版")
    print("访问地址: http://127.0.0.1:5000")
    print("=" * 50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
