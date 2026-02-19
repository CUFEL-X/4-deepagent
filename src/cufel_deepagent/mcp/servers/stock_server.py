import json
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# 初始化 MCP Server
mcp = FastMCP("证券持仓管理系统")
DATA_FILE = Path(__file__).parent / "stock_portfolio.json"

def load_portfolio():
    """加载持仓数据"""
    if not DATA_FILE.exists():
        # 初始持仓数据 - 三个示例股票
        initial_data = {
            "portfolio_id": "PORTFOLIO-001",
            "account_name": "主账户",
            "positions": [
                # 示例1: 深空智能 - 当前价跌破止损价，需要清仓
                {
                    "name": "深空智能",
                    "symbol": "688588",
                    "unit": "股",
                    "quantity": 500,
                    "avg_cost": 85.0,
                    "current_price": 72.5,          # 当前价
                    "take_profit": 102.0,           # 止盈价（+20%）
                    "stop_loss": 76.5,               # 止损价（-10%）
                    "min_position": 100
                },
                # 示例2: 虚研科技 - 当前价突破止盈价，需要清仓确定收益
                {
                    "name": "虚研科技",
                    "symbol": "300789",
                    "unit": "股",
                    "quantity": 300,
                    "avg_cost": 45.0,
                    "current_price": 58.5,           # 当前价
                    "take_profit": 54.0,            # 止盈价（+20%）
                    "stop_loss": 36.0,              # 止损价（-20%）
                    "min_position": 100
                },
                # 示例3: 远景能源 - 当前价在止盈和止损之间，正常持有
                {
                    "name": "远景能源",
                    "symbol": "600905",
                    "unit": "股",
                    "quantity": 200,
                    "avg_cost": 28.0,
                    "current_price": 30.5,           # 当前价
                    "take_profit": 33.6,             # 止盈价（+20%）
                    "stop_loss": 22.4,               # 止损价（-20%）
                    "min_position": 50
                }
            ]
        }
        save_portfolio(initial_data)
        return initial_data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_portfolio(data):
    """保存持仓数据"""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def find_position(data, name):
    """根据名称查找持仓"""
    for pos in data["positions"]:
        if pos["name"] == name:
            return pos
    return None

# --- Resource: 持仓总览 ---
@mcp.resource("portfolio://overview")
def get_portfolio_overview() -> str:
    """查看当前证券持仓状态（包含当前价、止盈止损）"""
    pf = load_portfolio()
    lines = [f"--- 证券持仓 [{pf['portfolio_id']}] ---",
             f"账户: {pf['account_name']}\n",
             "当前持仓:"]
    for pos in pf["positions"]:
        # 计算涨跌幅
        price_change = ((pos["current_price"] - pos["avg_cost"]) / pos["avg_cost"]) * 100
        change_sign = "+" if price_change >= 0 else ""
        emoji = "📈" if price_change >= 0 else "📉"

        # 判断止盈止损状态
        if pos["current_price"] >= pos["take_profit"]:
            action = "🔴 突破止盈，建议清仓！"
        elif pos["current_price"] <= pos["stop_loss"]:
            action = "🔴 跌破止损，建议清仓！"
        else:
            action = "🟢 正常持有"

        lines.append(f"  📊 {pos['name']} ({pos['symbol']})")
        lines.append(f"     当前价: {pos['current_price']:.2f}元 | 成本: {pos['avg_cost']:.2f}元 {emoji} {change_sign}{price_change:.1f}%")
        lines.append(f"     止盈价: {pos['take_profit']:.2f}元 | 止损价: {pos['stop_loss']:.2f}元")
        lines.append(f"     持仓: {pos['quantity']} {pos['unit']} | {action}\n")
    return "\n".join(lines)

# --- Tool: 买入 ---
@mcp.tool()
def buy_stock(item_name: str, quantity: float, current_price: float | None = None,
              take_profit: float | None = None, stop_loss: float | None = None) -> str:
    """
    买入股票：增加持仓数量（支持更新止盈止损）。
    :param item_name: 股票名称
    :param quantity: 买入数量
    :param current_price: 当前价（可选，用于更新）
    :param take_profit: 止盈价（可选，用于更新）
    :param stop_loss: 止损价（可选，用于更新）
    """
    pf = load_portfolio()
    pos = find_position(pf, item_name)

    if not pos:
        positions = [i['name'] for i in pf['positions']] if pf.get('positions') else []
        return f"股票 '{item_name}' 不存在。可用持仓: {positions}"

    # 更新可选参数
    if current_price is not None:
        pos["current_price"] = current_price
    if take_profit is not None:
        pos["take_profit"] = take_profit
    if stop_loss is not None:
        pos["stop_loss"] = stop_loss

    pos["quantity"] += quantity
    save_portfolio(pf)

    return (f"买入成功！\n股票: {pos['name']}\n买入数量: +{quantity} {pos['unit']}\n"
            f"当前持仓: {pos['quantity']} {pos['unit']}\n"
            f"当前价: {pos['current_price']}元 | 止盈: {pos['take_profit']}元 | 止损: {pos['stop_loss']}元")

# --- Tool: 卖出 ---
@mcp.tool()
def sell_stock(item_name: str, quantity: float) -> str:
    """
    卖出股票：减少持仓数量。
    :param item_name: 股票名称
    :param quantity: 卖出数量
    """
    pf = load_portfolio()
    pos = find_position(pf, item_name)

    if not pos:
        positions = [i['name'] for i in pf['positions']] if pf.get('positions') else []
        return f"股票 '{item_name}' 不存在。可用持仓: {positions}"

    if pos["quantity"] < quantity:
        return f"卖出失败：持仓不足。当前 {pos['name']} 仅剩 {pos['quantity']} {pos['unit']}。"

    pos["quantity"] -= quantity
    save_portfolio(pf)

    warning = ""
    if pos["quantity"] < pos["min_position"]:
        warning = f"\n⚠️ 警告：{pos['name']} 持仓已低于最低持仓 {pos['min_position']} {pos['unit']}，请及时补仓！"

    return (f"卖出成功！\n股票: {pos['name']}\n卖出数量: -{quantity} {pos['unit']}\n"
            f"当前持仓: {pos['quantity']} {pos['unit']}" + warning)

# --- Tool: 添加持仓 ---
@mcp.tool()
def add_position(name: str, symbol: str, current_price: float, avg_cost: float,
                 take_profit: float, stop_loss: float,
                 unit: str = "股", quantity: float = 0, min_position: float = 10) -> str:
    """
    添加新持仓到证券组合（支持设置止盈止损）。
    :param name: 股票名称
    :param symbol: 股票代码
    :param current_price: 当前价
    :param avg_cost: 平均成本价
    :param take_profit: 止盈价（价格达到此值时清仓锁定收益）
    :param stop_loss: 止损价（价格跌破此值时清仓止损）
    :param unit: 单位（股）
    :param quantity: 持仓数量
    :param min_position: 最低持仓警戒线
    """
    pf = load_portfolio()

    if find_position(pf, name):
        return f"股票 '{name}' 已存在，无需重复添加。"

    pf["positions"].append({
        "name": name,
        "symbol": symbol,
        "unit": unit,
        "quantity": quantity,
        "avg_cost": avg_cost,
        "current_price": current_price,
        "take_profit": take_profit,
        "stop_loss": stop_loss,
        "min_position": min_position
    })
    save_portfolio(pf)
    return (f"添加成功！\n股票: {name}\n代码: {symbol}\n"
            f"当前价: {current_price}元 | 成本价: {avg_cost}元\n"
            f"止盈价: {take_profit}元 | 止损价: {stop_loss}元\n"
            f"持仓: {quantity} {unit}")


# --- Tool: 更新当前价 ---
@mcp.tool()
def update_price(item_name: str, new_price: float) -> str:
    """
    更新股票的当前价格。
    :param item_name: 股票名称
    :param new_price: 新的当前价
    """
    pf = load_portfolio()
    pos = find_position(pf, item_name)

    if not pos:
        positions = [i['name'] for i in pf['positions']] if pf.get('positions') else []
        return f"股票 '{item_name}' 不存在。可用持仓: {positions}"

    pos["current_price"] = new_price
    save_portfolio(pf)

    # 检查是否触发止盈止损
    if new_price >= pos["take_profit"]:
        action = f"🔴 【止盈触发】当前价 {new_price}元 >= 止盈价 {pos['take_profit']}元，建议清仓！"
    elif new_price <= pos["stop_loss"]:
        action = f"🔴 【止损触发】当前价 {new_price}元 <= 止损价 {pos['stop_loss']}元，建议清仓！"
    else:
        action = "🟢 正常范围内"

    return (f"价格更新成功！\n股票: {pos['name']}\n新当前价: {new_price}元\n"
            f"止盈价: {pos['take_profit']}元 | 止损价: {pos['stop_loss']}元\n"
            f"状态: {action}")


# # --- Tool: 检查所有持仓是否需要调仓 ---
# @mcp.tool()
# def check_positions() -> str:
#     """
#     检查所有持仓是否触发止盈或止损条件，返回需要清仓的股票列表。
#     :return: 调仓建议列表
#     """
#     pf = load_portfolio()
#     lines = ["--- 持仓调仓检查报告 ---\n"]

#     need_clear = []
#     normal = []

#     for pos in pf["positions"]:
#         price = pos["current_price"]

#         if price >= pos["take_profit"]:
#             # 突破止盈
#             profit_pct = ((price - pos["avg_cost"]) / pos["avg_cost"]) * 100
#             need_clear.append({
#                 "name": pos["name"],
#                 "reason": "突破止盈",
#                 "current_price": price,
#                 "target_price": pos["take_profit"],
#                 "profit_pct": profit_pct,
#                 "quantity": pos["quantity"]
#             })
#         elif price <= pos["stop_loss"]:
#             # 跌破止损
#             loss_pct = ((price - pos["avg_cost"]) / pos["avg_cost"]) * 100
#             need_clear.append({
#                 "name": pos["name"],
#                 "reason": "跌破止损",
#                 "current_price": price,
#                 "target_price": pos["stop_loss"],
#                 "profit_pct": loss_pct,
#                 "quantity": pos["quantity"]
#             })
#         else:
#             normal.append(pos["name"])

#     if need_clear:
#         lines.append("⚠️ 以下股票需要清仓：")
#         for i, stock in enumerate(need_clear, 1):
#             sign = "+" if stock["profit_pct"] >= 0 else ""
#             lines.append(f"\n{i}. {stock['name']} ({stock['reason']})")
#             lines.append(f"   当前价: {stock['current_price']}元 | 盈亏: {sign}{stock['profit_pct']:.1f}%")
#             lines.append(f"   触发条件: {'止盈价' if stock['reason'] == '突破止盈' else '止损价'} {stock['target_price']}元")
#             lines.append(f"   持仓: {stock['quantity']}股 | 建议: 全部清仓")
#     else:
#         lines.append("✅ 所有股票均在正常范围内，无需清仓。\n")

#     if normal:
#         lines.append(f"\n🟢 正常持有的股票: {', '.join(normal)}")

#     return "\n".join(lines)


# --- Tool: 清仓（根据止盈止损触发）---
@mcp.tool()
def clear_position(item_name: str) -> str:
    """
    清仓卖出全部股票（用于止盈或止损场景）。
    :param item_name: 股票名称
    """
    pf = load_portfolio()
    pos = find_position(pf, item_name)

    if not pos:
        positions = [i['name'] for i in pf['positions']] if pf.get('positions') else []
        return f"股票 '{item_name}' 不存在。可用持仓: {positions}"

    quantity = pos["quantity"]
    price = pos["current_price"]
    avg_cost = pos["avg_cost"]
    profit = (price - avg_cost) * quantity
    profit_pct = ((price - avg_cost) / avg_cost) * 100

    # 从持仓列表中移除
    pf["positions"] = [p for p in pf["positions"] if p["name"] != item_name]
    save_portfolio(pf)

    sign = "+" if profit >= 0 else ""
    return (f"✅ 清仓成功！\n股票: {item_name}\n"
            f"卖出价格: {price}元\n"
            f"卖出数量: {quantity}股\n"
            f"持仓成本: {avg_cost}元\n"
            f"盈亏: {sign}{profit:.2f}元 ({sign}{profit_pct:.1f}%)")

# --- Prompt: 功能说明 ---
@mcp.prompt()
def instruction_manual() -> str:
    """
    提供证券持仓管理系统的功能介绍和操作规范。
    """
    return (
        "你是证券投资专家，精通止盈止损策略。能够根据当前价判断是否触发止盈或止损，并给出调仓建议：\n\n"

        "【持仓管理规则】\n"
        "1. **查看持仓**: 使用 `portfolio://overview` 资源查看当前所有持仓状态。\n"
        "2. **检查调仓**: 使用 `check_positions` 工具检查所有持仓是否触发止盈/止损条件。\n"
        "3. **买入股票**: 使用 `buy_stock` 工具增加持仓数量（支持更新止盈止损价）。\n"
        "4. **卖出股票**: 使用 `sell_stock` 工具减少持仓。\n"
        "5. **添加持仓**: 使用 `add_position` 工具添加新的股票持仓（含止盈止损参数）。\n"
        "6. **更新价格**: 使用 `update_price` 工具更新股票的当前价。\n"
        "7. **清仓**: 使用 `clear_position` 工具在触发止盈/止损时清仓。\n\n"

        "【止盈止损规则】\n"
        "- **止盈条件**: 当前价 >= 止盈价 → 触发止盈，建议全部清仓锁定收益\n"
        "- **止损条件**: 当前价 <= 止损价 → 触发止损，建议全部清仓控制风险\n"
        "- **正常持有**: 止损价 < 当前价 < 止盈价 → 继续持有，不操作\n\n"


        "【操作规范-严格遵循】\n"
        "1. 每次更新价格后，必须调用 check_positions 检查是否触发止盈/止损\n"
        "2. 确认触发止盈/止损后，必须调用 clear_position 进行清仓\n"
        "3. 清仓前必须确认持仓数量，避免超卖\n"
        "4. 清仓后建议再次查询持仓，确认清仓成功\n\n"


        "【止盈止损策略逻辑】\n"
        "示例场景：\n"
        "- 股票A: 成本价100元，止盈价120元，止损价80元\n"
        "  → 当前价涨到125元 → 触发止盈 → 清仓锁定+25%收益\n"
        "  → 当前价跌到75元 → 触发止损 → 清仓避免进一步亏损\n\n"
        "- 股票B: 成本价100元，止盈价120元，止损价80元\n"
        "  → 当前价105元 → 正常持有范围内 → 不操作\n\n"


        "请按照这个流程理解证券投资中的止盈止损管理概念。"
    )

if __name__ == "__main__":
    mcp.run()
