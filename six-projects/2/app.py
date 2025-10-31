from flask import Flask, jsonify, request, render_template
import networkx as nx
import json
import numpy as np
import matplotlib.pyplot as plt
import io
import base64
from datetime import datetime
import random

app = Flask(__name__)


class SocialNetworkAnalyzer:
    def __init__(self):
        self.G = None
        self.node_data = []
        self.edge_data = []

    def generate_sample_network(self, num_nodes=25, connection_prob=0.15):
        """生成示例社交网络"""
        # 创建随机图
        self.G = nx.erdos_renyi_graph(num_nodes, connection_prob, seed=42)

        # 为节点添加属性
        for i in range(num_nodes):
            self.G.nodes[i]['name'] = f"用户{chr(65 + i)}"
            self.G.nodes[i]['id'] = i

        # 生成节点数据
        self.node_data = []
        for node in self.G.nodes():
            self.node_data.append({
                'id': node,
                'name': self.G.nodes[node]['name'],
                'degree': self.G.degree[node],
                'closeness': 0,
                'betweenness': 0
            })

        # 生成边数据
        self.edge_data = []
        for edge in self.G.edges():
            self.edge_data.append({
                'source': edge[0],
                'target': edge[1]
            })

        # 计算中心性指标
        self._calculate_centrality()

        return self.get_network_data()

    def _calculate_centrality(self):
        """计算各种中心性指标"""
        # 度中心性
        degree_centrality = nx.degree_centrality(self.G)

        # 接近中心性
        closeness_centrality = nx.closeness_centrality(self.G)

        # 介数中心性
        betweenness_centrality = nx.betweenness_centrality(self.G)

        # 更新节点数据
        for node in self.node_data:
            node_id = node['id']
            node['closeness'] = closeness_centrality[node_id]
            node['betweenness'] = betweenness_centrality[node_id]

    def get_network_data(self):
        """获取网络数据"""
        return {
            'nodes': self.node_data,
            'links': self.edge_data
        }

    def get_network_metrics(self):
        """获取网络整体指标"""
        if self.G is None:
            return {}

        return {
            'node_count': self.G.number_of_nodes(),
            'edge_count': self.G.number_of_edges(),
            'avg_degree': sum(dict(self.G.degree()).values()) / self.G.number_of_nodes(),
            'diameter': nx.diameter(self.G) if nx.is_connected(self.G) else '不连通',
            'avg_path_length': nx.average_shortest_path_length(self.G) if nx.is_connected(self.G) else '不连通',
            'clustering_coef': nx.average_clustering(self.G),
            'density': nx.density(self.G)
        }

    def get_centrality_rankings(self, top_n=10):
        """获取中心性排名"""
        if self.G is None:
            return {}

        # 度中心性排名
        degree_sorted = sorted(self.node_data, key=lambda x: x['degree'], reverse=True)[:top_n]
        degree_ranking = [{'node': node['name'], 'value': node['degree']} for node in degree_sorted]

        # 接近中心性排名
        closeness_sorted = sorted(self.node_data, key=lambda x: x['closeness'], reverse=True)[:top_n]
        closeness_ranking = [{'node': node['name'], 'value': round(node['closeness'], 4)} for node in closeness_sorted]

        # 介数中心性排名
        betweenness_sorted = sorted(self.node_data, key=lambda x: x['betweenness'], reverse=True)[:top_n]
        betweenness_ranking = [{'node': node['name'], 'value': round(node['betweenness'], 4)} for node in
                               betweenness_sorted]

        return {
            'degree': degree_ranking,
            'closeness': closeness_ranking,
            'betweenness': betweenness_ranking
        }

    def get_connected_components(self):
        """获取连通分量信息"""
        if self.G is None:
            return {}

        components = list(nx.connected_components(self.G))
        component_sizes = [len(component) for component in components]

        # 按大小排序
        sorted_components = sorted(zip(components, component_sizes), key=lambda x: x[1], reverse=True)

        component_data = {
            'labels': [],
            'sizes': []
        }

        for i, (component, size) in enumerate(sorted_components):
            if i < 4:  # 只显示前4个最大的分量
                label = f'连通分量{i + 1}' if i > 0 else '主连通分量'
                component_data['labels'].append(label)
                component_data['sizes'].append(size)
            else:
                # 合并剩余的小分量
                if '其他分量' not in component_data['labels']:
                    component_data['labels'].append('其他分量')
                    component_data['sizes'].append(size)
                else:
                    component_data['sizes'][-1] += size

        return component_data

    def generate_network_image(self):
        """生成网络可视化图像"""
        if self.G is None:
            return None

        plt.figure(figsize=(10, 8))

        # 使用spring布局
        pos = nx.spring_layout(self.G, seed=42)

        # 根据度中心性设置节点大小
        node_sizes = [300 + self.G.degree[node] * 100 for node in self.G.nodes()]

        # 根据接近中心性设置节点颜色
        closeness_values = [nx.closeness_centrality(self.G)[node] for node in self.G.nodes()]

        # 绘制网络
        nodes = nx.draw_networkx_nodes(
            self.G, pos,
            node_size=node_sizes,
            node_color=closeness_values,
            cmap=plt.cm.viridis,
            alpha=0.8
        )

        nx.draw_networkx_edges(self.G, pos, alpha=0.5)
        nx.draw_networkx_labels(self.G, pos, font_size=8)

        plt.colorbar(nodes, label='接近中心性')
        plt.title('社交网络可视化')
        plt.axis('off')

        # 转换为base64编码的图像
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
        img_buffer.seek(0)
        img_data = base64.b64encode(img_buffer.getvalue()).decode()
        plt.close()

        return f"data:image/png;base64,{img_data}"


# 创建分析器实例
analyzer = SocialNetworkAnalyzer()


@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')


@app.route('/api/network/generate', methods=['POST'])
def generate_network():
    """生成新的网络数据"""
    try:
        data = request.get_json() or {}
        num_nodes = data.get('num_nodes', 25)
        connection_prob = data.get('connection_prob', 0.15)

        network_data = analyzer.generate_sample_network(num_nodes, connection_prob)
        return jsonify({
            'success': True,
            'data': network_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/network/data')
def get_network_data():
    """获取网络数据"""
    try:
        network_data = analyzer.get_network_data()
        return jsonify({
            'success': True,
            'data': network_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/network/metrics')
def get_network_metrics():
    """获取网络指标"""
    try:
        metrics = analyzer.get_network_metrics()
        return jsonify({
            'success': True,
            'data': metrics
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/network/centrality')
def get_centrality():
    """获取中心性排名"""
    try:
        top_n = request.args.get('top_n', 10, type=int)
        centrality_data = analyzer.get_centrality_rankings(top_n)
        return jsonify({
            'success': True,
            'data': centrality_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/network/components')
def get_components():
    """获取连通分量数据"""
    try:
        component_data = analyzer.get_connected_components()
        return jsonify({
            'success': True,
            'data': component_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/network/visualization')
def get_visualization():
    """获取网络可视化图像"""
    try:
        img_data = analyzer.generate_network_image()
        return jsonify({
            'success': True,
            'data': img_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/report/full')
def get_full_report():
    """获取完整报告数据"""
    try:
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'network_data': analyzer.get_network_data(),
            'metrics': analyzer.get_network_metrics(),
            'centrality': analyzer.get_centrality_rankings(),
            'components': analyzer.get_connected_components(),
            'visualization': analyzer.generate_network_image()
        }
        return jsonify({
            'success': True,
            'data': report_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


if __name__ == '__main__':
    # 初始化示例数据
    analyzer.generate_sample_network()

    app.run(debug=True, host='0.0.0.0', port=5000)