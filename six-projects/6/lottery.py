from flask import Flask, request, jsonify
from flask_cors import CORS
import math
import logging
from flask import Flask, request, jsonify, send_from_directory
# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 添加根路由，提供HTML页面
@app.route('/')
def index():
    return send_from_directory('static', '6.html')

class LotteryCalculator:
    """彩票概率计算器"""

    @staticmethod
    def combination(n, k):
        """计算组合数 C(n, k)"""
        if k < 0 or k > n:
            return 0
        if k == 0 or k == n:
            return 1

        k = min(k, n - k)
        result = 1
        for i in range(1, k + 1):
            result = result * (n - k + i) // i
        return result

    @staticmethod
    def calculate_probability(total, drawn, selected, matched):
        """计算中奖概率"""
        if matched > selected or matched > drawn:
            return 0

        numerator = (LotteryCalculator.combination(drawn, matched) *
                     LotteryCalculator.combination(total - drawn, selected - matched))
        denominator = LotteryCalculator.combination(total, selected)

        if denominator == 0:
            return 0

        return numerator / denominator

    @staticmethod
    def format_probability(prob):
        """格式化概率显示"""
        if prob == 0:
            return "0"
        if prob >= 0.01:
            return f"{(prob * 100):.2f}%"

        # 对于极小的概率，使用科学计数法
        scientific = f"{prob:.2e}"
        return f"{scientific.replace('e', ' × 10-1^')} ({(prob * 100):.10f}%)"

    @staticmethod
    def format_number(num):
        """格式化大数字"""
        if num >= 1e9:
            return f"{num / 1e9:.2f}亿"
        elif num >= 1e4:
            return f"{num / 1e4:.2f}万"
        else:
            return f"{num:,}"

    @staticmethod
    def calculate_expected_return(probabilities, jackpot, ticket_cost):
        """计算预期收益"""
        # 假设只有完全匹配所有开奖号码才能获得头奖
        max_match_prob = probabilities[-1] if probabilities else 0
        expected_value = max_match_prob * jackpot
        expected_return = expected_value - ticket_cost
        roi = (expected_return / ticket_cost) * 100 if ticket_cost > 0 else 0

        return {
            "expected_return": expected_return,
            "roi": roi,
            "conclusion": LotteryCalculator.get_conclusion(expected_return)
        }

    @staticmethod
    def get_conclusion(expected_return):
        """根据预期收益给出结论"""
        if expected_return > 0:
            return {
                "text": "从数学期望角度看，该彩票具有正期望值，但实际中奖概率极低，不建议作为投资方式。",
                "type": "positive"
            }
        else:
            return {
                "text": "该彩票的数学期望为负值，属于负和游戏，长期购买会导致资金损失。",
                "type": "negative"
            }


@app.route('/api/calculate', methods=['POST'])
def calculate_probabilities():
    """计算彩票概率和预期收益的API端点"""
    try:
        # 获取请求数据
        data = request.get_json()

        # 验证必需字段
        required_fields = ['totalNumbers', 'drawnNumbers', 'selectedNumbers', 'ticketCost', 'jackpot']
        for field in required_fields:
            if field not in data:
                return jsonify({"error": f"缺少必需字段: {field}"}), 400

        # 提取参数
        total_numbers = int(data['totalNumbers'])
        drawn_numbers = int(data['drawnNumbers'])
        selected_numbers = int(data['selectedNumbers'])
        ticket_cost = float(data['ticketCost'])
        jackpot = float(data['jackpot']) * 10000  # 转换为元

        # 验证参数合理性
        if selected_numbers > total_numbers:
            return jsonify({"error": "选择号码数量不能大于总号码数量"}), 400

        if drawn_numbers > total_numbers:
            return jsonify({"error": "开奖号码数量不能大于总号码数量"}), 400

        # 计算总组合数
        total_combinations = LotteryCalculator.combination(total_numbers, selected_numbers)

        # 计算各奖项概率
        probabilities = []
        max_matches = min(selected_numbers, drawn_numbers)

        for matched in range(max_matches + 1):
            prob = LotteryCalculator.calculate_probability(
                total_numbers, drawn_numbers, selected_numbers, matched
            )
            probabilities.append({
                "matched": matched,
                "probability": prob,
                "formatted_probability": LotteryCalculator.format_probability(prob)
            })

        # 计算预期收益
        expected_return_data = LotteryCalculator.calculate_expected_return(
            [p["probability"] for p in probabilities], jackpot, ticket_cost
        )

        # 构建响应
        response = {
            "total_combinations": total_combinations,
            "formatted_total_combinations": LotteryCalculator.format_number(total_combinations),
            "probabilities": probabilities,
            "expected_return": expected_return_data["expected_return"],
            "formatted_expected_return": f"{expected_return_data['expected_return']:.2f} 元",
            "roi": expected_return_data["roi"],
            "formatted_roi": f"{expected_return_data['roi']:.2f}%",
            "conclusion": expected_return_data["conclusion"]
        }

        logger.info(f"计算完成: 总组合数={total_combinations}, 预期收益={expected_return_data['expected_return']:.2f}")

        return jsonify(response)

    except Exception as e:
        logger.error(f"计算错误: {str(e)}")
        return jsonify({"error": f"计算过程中发生错误: {str(e)}"}), 500


@app.route('/api/preset/<lottery_type>', methods=['GET'])
def get_preset_config(lottery_type):
    """获取预设彩票配置"""
    presets = {
        "standard": {  # 双色球类型
            "totalNumbers": 33,
            "drawnNumbers": 6,
            "selectedNumbers": 6,
            "ticketCost": 2,
            "jackpot": 500
        },
        "simple": {  # 排列三类型
            "totalNumbers": 10,
            "drawnNumbers": 3,
            "selectedNumbers": 3,
            "ticketCost": 2,
            "jackpot": 10
        },
        "custom": {  # 自定义，返回空值
            "totalNumbers": "",
            "drawnNumbers": "",
            "selectedNumbers": "",
            "ticketCost": "",
            "jackpot": ""
        }
    }

    if lottery_type in presets:
        return jsonify(presets[lottery_type])
    else:
        return jsonify({"error": "未知的彩票类型"}), 404


@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查端点"""
    return jsonify({"status": "healthy", "message": "彩票概率计算服务运行正常"})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)