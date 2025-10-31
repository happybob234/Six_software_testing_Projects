import pytest
import allure
import json
import time
from datetime import datetime
import sys
import os

# 将当前目录添加到Python路径
sys.path.append(os.path.dirname(__file__))

# 直接导入Flask应用组件进行测试
try:
    from app import analyzer

    FLASK_APP_AVAILABLE = True
    print("✓ 成功导入Flask应用")
except ImportError as e:
    print(f"✗ 无法导入Flask应用: {e}")
    FLASK_APP_AVAILABLE = False

# 如果Flask应用不可用，跳过所有测试
if not FLASK_APP_AVAILABLE:
    pytestmark = pytest.mark.skip(reason="Flask应用不可用")


@allure.epic("社交网络分析系统")
@allure.feature("核心功能测试")
class TestSocialNetworkAnalyzer:

    @classmethod
    def setup_class(cls):
        """测试类初始化"""
        cls.analyzer = analyzer
        # 确保有初始数据
        cls.analyzer.generate_sample_network(20, 0.2)
        print("测试类初始化完成")


@allure.story("网络生成功能")
class TestNetworkGeneration(TestSocialNetworkAnalyzer):

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """每个测试方法前的准备"""
        # 重置测试数据
        self.analyzer.generate_sample_network(15, 0.2)
        yield

    @allure.title("测试生成默认网络")
    def test_generate_default_network(self):
        with allure.step("生成默认网络"):
            network_data = self.analyzer.generate_sample_network()

        with allure.step("验证网络数据结构"):
            assert 'nodes' in network_data, "网络数据应该包含nodes"
            assert 'links' in network_data, "网络数据应该包含links"
            assert len(network_data['nodes']) > 0, "节点数量应该大于0"

            # 验证节点数据结构
            node = network_data['nodes'][0]
            expected_fields = ['id', 'name', 'degree', 'closeness', 'betweenness']
            for field in expected_fields:
                assert field in node, f"节点应该包含{field}字段"

    @allure.title("测试生成不同规模的网络")
    def test_generate_various_networks(self):
        test_cases = [
            (10, 0.3),
            (25, 0.15),
            (30, 0.1),
            (5, 0.5)
        ]

        for num_nodes, prob in test_cases:
            with allure.step(f"测试 {num_nodes} 节点, 连接概率 {prob}"):
                network_data = self.analyzer.generate_sample_network(num_nodes, prob)

                assert len(network_data['nodes']) == num_nodes
                # 验证节点ID连续性
                node_ids = [node['id'] for node in network_data['nodes']]
                assert set(node_ids) == set(range(num_nodes))


@allure.story("网络数据获取")
class TestNetworkData(TestSocialNetworkAnalyzer):

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """每个测试方法前的准备"""
        self.analyzer.generate_sample_network(15, 0.2)
        yield

    @allure.title("测试获取网络数据")
    def test_get_network_data(self):
        with allure.step("获取网络数据"):
            network_data = self.analyzer.get_network_data()

        with allure.step("验证数据结构"):
            assert 'nodes' in network_data
            assert 'links' in network_data
            assert len(network_data['nodes']) > 0

    @allure.title("测试节点数据完整性")
    def test_node_data_integrity(self):
        network_data = self.analyzer.get_network_data()
        nodes = network_data['nodes']

        for node in nodes:
            assert isinstance(node['id'], int)
            assert isinstance(node['name'], str)
            assert node['name'].startswith('用户')
            assert isinstance(node['degree'], int)
            assert 0 <= node['closeness'] <= 1
            assert 0 <= node['betweenness'] <= 1


@allure.story("网络指标分析")
class TestNetworkMetrics(TestSocialNetworkAnalyzer):

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """每个测试方法前的准备"""
        self.analyzer.generate_sample_network(15, 0.2)
        yield

    @allure.title("测试获取网络指标")
    def test_get_network_metrics(self):
        with allure.step("获取网络指标"):
            metrics = self.analyzer.get_network_metrics()

        with allure.step("验证指标完整性"):
            expected_metrics = [
                'node_count', 'edge_count', 'avg_degree',
                'diameter', 'avg_path_length', 'clustering_coef', 'density'
            ]

            for metric in expected_metrics:
                assert metric in metrics, f"指标应该包含{metric}"

        with allure.step("验证指标合理性"):
            assert metrics['node_count'] > 0
            assert metrics['edge_count'] >= 0
            assert metrics['avg_degree'] >= 0
            assert 0 <= metrics['clustering_coef'] <= 1
            assert 0 <= metrics['density'] <= 1

    @allure.title("测试不同网络的指标")
    def test_metrics_for_different_networks(self):
        # 测试稀疏网络
        self.analyzer.generate_sample_network(20, 0.1)
        sparse_metrics = self.analyzer.get_network_metrics()
        assert sparse_metrics['density'] < 0.2

        # 测试密集网络
        self.analyzer.generate_sample_network(20, 0.4)
        dense_metrics = self.analyzer.get_network_metrics()
        assert dense_metrics['density'] > 0.1


@allure.story("中心性分析")
class TestCentralityAnalysis(TestSocialNetworkAnalyzer):

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """每个测试方法前的准备"""
        self.analyzer.generate_sample_network(15, 0.2)
        yield

    @allure.title("测试获取中心性排名")
    def test_get_centrality_rankings(self):
        with allure.step("获取中心性排名"):
            centrality_data = self.analyzer.get_centrality_rankings()

        with allure.step("验证中心性数据类型"):
            centrality_types = ['degree', 'closeness', 'betweenness']
            for c_type in centrality_types:
                assert c_type in centrality_data, f"应该包含{c_type}中心性"
                assert len(centrality_data[c_type]) > 0

        with allure.step("验证排名数据结构"):
            ranking_item = centrality_data['degree'][0]
            assert 'node' in ranking_item
            assert 'value' in ranking_item
            assert ranking_item['node'].startswith('用户')

    @allure.title("测试不同数量的排名")
    def test_different_topn_rankings(self):
        for top_n in [5, 8, 12]:
            with allure.step(f"测试前{top_n}名排名"):
                centrality_data = self.analyzer.get_centrality_rankings(top_n)

                for c_type in ['degree', 'closeness', 'betweenness']:
                    assert len(centrality_data[c_type]) == top_n

    @allure.title("测试中心性值排序")
    def test_centrality_ordering(self):
        centrality_data = self.analyzer.get_centrality_rankings()

        for c_type in ['degree', 'closeness', 'betweenness']:
            rankings = centrality_data[c_type]
            values = [item['value'] for item in rankings]

            # 验证排名是降序排列的
            assert values == sorted(values, reverse=True), f"{c_type}中心性应该按降序排列"


@allure.story("连通分量分析")
class TestConnectedComponents(TestSocialNetworkAnalyzer):

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """每个测试方法前的准备"""
        self.analyzer.generate_sample_network(15, 0.2)
        yield

    @allure.title("测试获取连通分量")
    def test_get_connected_components(self):
        with allure.step("获取连通分量数据"):
            component_data = self.analyzer.get_connected_components()

        with allure.step("验证数据结构"):
            assert 'labels' in component_data
            assert 'sizes' in component_data
            assert len(component_data['labels']) == len(component_data['sizes'])

        with allure.step("验证分量大小总和"):
            metrics = self.analyzer.get_network_metrics()
            total_nodes = metrics['node_count']
            assert sum(component_data['sizes']) == total_nodes

    @allure.title("测试连通网络的分量")
    def test_connected_network_components(self):
        # 生成一个高概率的连通网络
        self.analyzer.generate_sample_network(10, 0.8)
        component_data = self.analyzer.get_connected_components()

        # 高概率网络应该只有一个主要分量
        assert len(component_data['sizes']) >= 1
        assert component_data['labels'][0] == '主连通分量'


@allure.story("可视化功能")
class TestVisualization(TestSocialNetworkAnalyzer):

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """每个测试方法前的准备"""
        self.analyzer.generate_sample_network(15, 0.2)
        yield

    @allure.title("测试生成网络图像")
    def test_generate_network_image(self):
        with allure.step("生成网络可视化图像"):
            img_data = self.analyzer.generate_network_image()

        with allure.step("验证图像数据格式"):
            assert img_data is not None
            assert img_data.startswith('data:image/png;base64,')

            # 验证base64数据的基本格式
            base64_data = img_data.replace('data:image/png;base64,', '')
            assert len(base64_data) > 1000

    @allure.title("测试图像生成性能")
    def test_visualization_performance(self):
        start_time = time.time()
        img_data = self.analyzer.generate_network_image()
        end_time = time.time()

        generation_time = end_time - start_time
        allure.attach(f"图像生成时间: {generation_time:.3f}秒", name="性能数据")

        assert generation_time < 5.0, "图像生成时间过长"


@allure.story("数据一致性")
class TestDataConsistency(TestSocialNetworkAnalyzer):

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """每个测试方法前的准备"""
        self.analyzer.generate_sample_network(15, 0.2)
        yield

    @allure.title("测试数据一致性")
    def test_data_consistency(self):
        with allure.step("获取所有相关数据"):
            network_data = self.analyzer.get_network_data()
            metrics = self.analyzer.get_network_metrics()
            centrality_data = self.analyzer.get_centrality_rankings()

        with allure.step("验证节点数量一致性"):
            assert len(network_data['nodes']) == metrics['node_count']

        with allure.step("验证边数量一致性"):
            assert len(network_data['links']) == metrics['edge_count']

        with allure.step("验证度中心性计算"):
            total_degree = sum(node['degree'] for node in network_data['nodes'])
            assert total_degree == metrics['edge_count'] * 2

        with allure.step("验证中心性排名节点存在"):
            for c_type in ['degree', 'closeness', 'betweenness']:
                for ranking in centrality_data[c_type]:
                    node_name = ranking['node']
                    # 验证排名中的节点确实存在于网络中
                    node_names = [node['name'] for node in network_data['nodes']]
                    assert node_name in node_names

    @allure.title("测试网络重置后的数据一致性")
    def test_consistency_after_regeneration(self):
        # 记录初始数据
        initial_network = self.analyzer.get_network_data()

        # 重新生成网络
        self.analyzer.generate_sample_network(15, 0.2)
        new_network = self.analyzer.get_network_data()

        # 验证新网络数据完整
        assert len(new_network['nodes']) == 15
        assert 'nodes' in new_network
        assert 'links' in new_network


@allure.story("边界情况测试")
class TestEdgeCases(TestSocialNetworkAnalyzer):

    @allure.title("测试小规模网络")
    def test_small_network(self):
        network_data = self.analyzer.generate_sample_network(3, 0.5)
        metrics = self.analyzer.get_network_metrics()

        assert metrics['node_count'] == 3
        assert 0 <= metrics['edge_count'] <= 3

    @allure.title("测试零连接概率")
    def test_zero_connection_probability(self):
        network_data = self.analyzer.generate_sample_network(10, 0.0)
        metrics = self.analyzer.get_network_metrics()

        assert metrics['edge_count'] == 0
        assert metrics['avg_degree'] == 0
        assert metrics['density'] == 0

    @allure.title("测试高连接概率")
    def test_high_connection_probability(self):
        network_data = self.analyzer.generate_sample_network(8, 0.9)
        metrics = self.analyzer.get_network_metrics()

        # 高概率应该有较多连接
        assert metrics['edge_count'] > 10


def main():
    """主函数，用于直接运行测试"""
    import subprocess

    print("=" * 60)
    print("社交网络分析系统 - 本地单元测试")
    print("=" * 60)

    if not FLASK_APP_AVAILABLE:
        print("错误: 无法导入Flask应用")
        print("请确保 lottery.py 在同一目录下且包含analyzer对象")
        return 1

    # 运行pytest
    pytest_args = [
        "pytest",
        __file__,
        "-v",
        "-s",
        "--alluredir=./allure_results"
    ]

    try:
        result = subprocess.run(pytest_args)

        # 生成allure报告
        if result.returncode in [0, 1]:
            try:
                subprocess.run(["allure", "generate", "./allure_results", "-o", "./allure-report", "--clean"])
                print("✓ Allure报告已生成在 ./allure-report 目录")
                print("使用 'allure serve ./allure_results' 查看报告")
            except:
                print("! Allure命令未找到，请安装Allure以生成HTML报告")

        return result.returncode

    except Exception as e:
        print(f"测试执行失败: {e}")
        return 1


if __name__ == "__main__":
    exit_code = main()
    exit(exit_code)
    # # 运行测试
    # pytest test_social_network.py - v - -alluredir =./ allure - results
    #
    # # 查看报告
    # allure serve./ allure - results
    #