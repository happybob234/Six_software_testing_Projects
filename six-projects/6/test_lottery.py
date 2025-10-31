import pytest
import allure
import json


@allure.epic("彩票概率计算器API测试")
class TestLotteryCalculator:

    @allure.feature("健康检查")
    def test_health_check(self, client):
        """测试健康检查端点"""
        with allure.step("发送GET请求到健康检查端点"):
            response = client.get('/api/health')

        with allure.step("验证响应状态码和内容"):
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['status'] == 'healthy'

    @allure.feature("预设配置")
    @pytest.mark.parametrize("lottery_type,expected_config", [
        ("standard", {"totalNumbers": 33, "drawnNumbers": 6, "selectedNumbers": 6}),
        ("simple", {"totalNumbers": 10, "drawnNumbers": 3, "selectedNumbers": 3}),
        ("custom", {"totalNumbers": "", "drawnNumbers": "", "selectedNumbers": ""})
    ])
    def test_preset_configs(self, client, lottery_type, expected_config):
        """测试各种预设彩票配置"""
        with allure.step(f"获取 {lottery_type} 类型的预设配置"):
            response = client.get(f'/api/preset/{lottery_type}')

        with allure.step("验证响应数据"):
            assert response.status_code == 200
            data = json.loads(response.data)
            for key, value in expected_config.items():
                assert data[key] == value

    @allure.feature("概率计算")
    def test_calculate_probabilities(self, client):
        """测试概率计算功能"""
        test_data = {
            "totalNumbers": 33,
            "drawnNumbers": 6,
            "selectedNumbers": 6,
            "ticketCost": 2,
            "jackpot": 500
        }

        with allure.step("发送概率计算请求"):
            response = client.post('/api/calculate',
                                   data=json.dumps(test_data),
                                   content_type='application/json')

        with allure.step("验证计算响应"):
            assert response.status_code == 200
            data = json.loads(response.data)

            assert 'total_combinations' in data
            assert 'probabilities' in data
            assert 'expected_return' in data
            assert len(data['probabilities']) == 7  # 匹配0-6个号码

    @allure.feature("参数验证")
    def test_invalid_parameters(self, client):
        """测试无效参数处理"""
        invalid_data = {
            "totalNumbers": 10,
            "drawnNumbers": 20,  # 开奖号码大于总号码
            "selectedNumbers": 6,
            "ticketCost": 2,
            "jackpot": 500
        }

        with allure.step("发送包含无效参数的请求"):
            response = client.post('/api/calculate',
                                   data=json.dumps(invalid_data),
                                   content_type='application/json')

        with allure.step("验证错误响应"):
            assert response.status_code == 400
            data = json.loads(response.data)
            assert 'error' in data

    @allure.feature("缺失字段验证")
    def test_missing_fields(self, client):
        """测试缺失必需字段的情况"""
        incomplete_data = {
            "totalNumbers": 33,
            "drawnNumbers": 6
            # 缺少其他必需字段
        }

        with allure.step("发送缺失字段的请求"):
            response = client.post('/api/calculate',
                                   data=json.dumps(incomplete_data),
                                   content_type='application/json')

        with allure.step("验证错误响应"):
            assert response.status_code == 400
            data = json.loads(response.data)
            assert 'error' in data


@pytest.fixture
def client():
    """创建测试客户端"""
    from lottery import app
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--alluredir=./allure_results"])