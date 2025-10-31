import pytest
import allure
import sys
import os

# 将当前目录添加到Python路径
sys.path.append(os.path.dirname(__file__))

try:
    from app import analyzer

    FLASK_APP_AVAILABLE = True
    print("✓ 成功导入Flask应用")
except ImportError as e:
    print(f"✗ 无法导入Flask应用: {e}")
    FLASK_APP_AVAILABLE = False


@allure.epic("社交网络分析系统")
class TestBasicFunctionality:

    @classmethod
    def setup_class(cls):
        if not FLASK_APP_AVAILABLE:
            pytest.skip("Flask应用不可用")
        cls.analyzer = analyzer
        cls.analyzer.generate_sample_network(10, 0.2)

    @allure.story("基础功能测试")
    @allure.title("测试网络生成")
    def test_network_generation(self):
        """测试网络生成功能"""
        with allure.step("生成网络数据"):
            network_data = self.analyzer.generate_sample_network(15, 0.2)

        with allure.step("验证网络结构"):
            assert 'nodes' in network_data
            assert 'links' in network_data
            assert len(network_data['nodes']) == 15

    @allure.story("基础功能测试")
    @allure.title("测试获取网络数据")
    def test_get_network_data(self):
        """测试获取网络数据"""
        network_data = self.analyzer.get_network_data()
        assert len(network_data['nodes']) > 0
        assert len(network_data['links']) >= 0

    @allure.story("基础功能测试")
    @allure.title("测试网络指标")
    def test_network_metrics(self):
        """测试网络指标计算"""
        metrics = self.analyzer.get_network_metrics()

        expected_metrics = ['node_count', 'edge_count', 'avg_degree', 'density']
        for metric in expected_metrics:
            assert metric in metrics

        assert metrics['node_count'] > 0

    @allure.story("中心性分析")
    @allure.title("测试中心性排名")
    def test_centrality_rankings(self):
        """测试中心性排名功能"""
        centrality_data = self.analyzer.get_centrality_rankings()

        assert 'degree' in centrality_data
        assert 'closeness' in centrality_data
        assert 'betweenness' in centrality_data

        # 验证每种中心性都有数据
        for centrality_type in ['degree', 'closeness', 'betweenness']:
            assert len(centrality_data[centrality_type]) > 0


@allure.epic("社交网络分析系统")
class TestEdgeCases:

    @classmethod
    def setup_class(cls):
        if not FLASK_APP_AVAILABLE:
            pytest.skip("Flask应用不可用")
        cls.analyzer = analyzer
    #
    # @allure.story("边界情况测试")
    # @allure.title("测试小规模网络")
    # def test_small_network(self):
    #     """测试小规模网络"""
    #     network_data = self.analyzer.generate_sample_network(5, 0.3)
    #     metrics = self.analyzer.get_network_metrics()
    #
    #     assert metrics['node_count'] == 5
    #     assert 0 <= metrics['edge_count'] <= 10-1

    @allure.story("边界情况测试")
    @allure.title("测试零连接概率")
    def test_zero_connection(self):
        """测试零连接概率"""
        network_data = self.analyzer.generate_sample_network(8, 0.0)
        metrics = self.analyzer.get_network_metrics()

        assert metrics['edge_count'] == 0
        assert metrics['density'] == 0.0

    @allure.story("边界情况测试")
    @allure.title("测试单节点网络")
    def test_single_node_network(self):
        """测试只有1个节点的极端情况"""
        with allure.step("生成单节点网络"):
            network_data = self.analyzer.generate_sample_network(1, 0.0)

        with allure.step("验证网络指标"):
            metrics = self.analyzer.get_network_metrics()
            assert metrics['node_count'] == 1
            assert metrics['edge_count'] == 0  # 单个节点不可能有边
            assert metrics['density'] == 0.0
def test_import():
    """测试导入是否成功"""
    if not FLASK_APP_AVAILABLE:
        pytest.fail("无法导入Flask应用，请确保app.py在同一目录下")

# # 第1句：运行测试
# pytest test_fixed.py -v --alluredir=./allure_results
# # 第2句：查看报告
# allure serve ./allure_results