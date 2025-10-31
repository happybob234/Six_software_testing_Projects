#!/usr/bin/env python3
"""
哈夫曼编码压缩工具
项目：基于哈夫曼编码的文本压缩系统
"""

import heapq
import os
import sys
from collections import defaultdict, Counter
from typing import Dict, List, Tuple, BinaryIO
import pickle
import json


class HuffmanCoding:
    """
    核心理论：哈夫曼编码 - 基于字符频率的最优前缀编码
    理论基础：信息熵、贪心算法、二叉树构建
    """

    def __init__(self):
        self.codes = {}
        self.reverse_mapping = {}

    class HeapNode:
        """哈夫曼树节点类"""

        def __init__(self, char, freq):
            self.char = char
            self.freq = freq
            self.left = None
            self.right = None

        def __lt__(self, other):
            return self.freq < other.freq

        def __eq__(self, other):
            if not isinstance(other, HuffmanCoding.HeapNode):
                return False
            return self.freq == other.freq

    def make_frequency_dict(self, text: str) -> Dict[str, int]:
        """关键技术1: 频率统计 - 构建字符频率字典"""
        return Counter(text)

    def build_heap(self, frequency: Dict[str, int]) -> List[HeapNode]:
        """关键技术2: 最小堆构建 - 用于高效获取最小频率节点"""
        heap = []
        for char, freq in frequency.items():
            node = self.HeapNode(char, freq)
            heapq.heappush(heap, node)
        return heap

    def build_huffman_tree(self, heap: List[HeapNode]) -> HeapNode:
        """关键技术3: 哈夫曼树构建 - 贪心算法构建最优前缀编码树"""
        while len(heap) > 1:
            node1 = heapq.heappop(heap)
            node2 = heapq.heappop(heap)

            merged = self.HeapNode(None, node1.freq + node2.freq)
            merged.left = node1
            merged.right = node2

            heapq.heappush(heap, merged)

        return heap[0] if heap else None

    def make_codes_helper(self, root: HeapNode, current_code: str):
        """关键技术4: 编码生成 - 递归生成哈夫曼编码"""
        if root is None:
            return

        if root.char is not None:
            self.codes[root.char] = current_code
            self.reverse_mapping[current_code] = root.char
            return

        self.make_codes_helper(root.left, current_code + "0")
        self.make_codes_helper(root.right, current_code + "1")

    def make_codes(self, root: HeapNode):
        """生成哈夫曼编码表"""
        if root:
            self.make_codes_helper(root, "")

    def get_encoded_text(self, text: str) -> str:
        """关键技术5: 文本编码 - 将文本转换为哈夫曼编码"""
        encoded_text = ""
        for char in text:
            encoded_text += self.codes[char]
        return encoded_text

    def pad_encoded_text(self, encoded_text: str) -> str:
        """关键技术6: 字节填充 - 确保编码文本长度为8的倍数"""
        extra_padding = 8 - len(encoded_text) % 8
        for i in range(extra_padding):
            encoded_text += "0"

        padded_info = "{0:08b}".format(extra_padding)
        encoded_text = padded_info + encoded_text
        return encoded_text

    def get_byte_array(self, padded_encoded_text: str) -> bytearray:
        """关键技术7: 字节转换 - 将二进制字符串转换为字节数组"""
        if len(padded_encoded_text) % 8 != 0:
            print("编码文本长度不是8的倍数")
            exit(0)

        b = bytearray()
        for i in range(0, len(padded_encoded_text), 8):
            byte_segment = padded_encoded_text[i:i + 8]
            b.append(int(byte_segment, 2))
        return b

    def compress(self, input_path: str, output_path: str) -> Dict:
        """
        工程形态1: 压缩引擎
        输入: 文本文件路径
        输出: 压缩文件
        """
        print(f"正在压缩文件: {input_path}")

        # 读取输入文件
        with open(input_path, 'r', encoding='utf-8') as file:
            text = file.read()

        if not text:
            print("文件为空")
            return {}

        # 哈夫曼编码流程
        frequency = self.make_frequency_dict(text)
        heap = self.build_heap(frequency)
        root = self.build_huffman_tree(heap)
        self.make_codes(root)
        encoded_text = self.get_encoded_text(text)
        padded_encoded_text = self.pad_encoded_text(encoded_text)
        byte_array = self.get_byte_array(padded_encoded_text)

        # 写入压缩文件
        with open(output_path, 'wb') as output:
            # 写入编码表
            pickle.dump(self.codes, output)
            # 写入压缩数据
            output.write(bytes(byte_array))

        # 计算压缩统计
        original_size = os.path.getsize(input_path)
        compressed_size = os.path.getsize(output_path)
        compression_ratio = (1 - compressed_size / original_size) * 100

        stats = {
            'original_size': original_size,
            'compressed_size': compressed_size,
            'compression_ratio': compression_ratio,
            'original_file': input_path,
            'compressed_file': output_path
        }

        print(f"压缩完成! 压缩率: {compression_ratio:.2f}%")
        return stats

    def remove_padding(self, padded_encoded_text: str) -> str:
        """移除填充的比特"""
        padded_info = padded_encoded_text[:8]
        extra_padding = int(padded_info, 2)

        padded_encoded_text = padded_encoded_text[8:]
        if extra_padding > 0:
            encoded_text = padded_encoded_text[:-extra_padding]
        else:
            encoded_text = padded_encoded_text

        return encoded_text

    def decode_text(self, encoded_text: str) -> str:
        """关键技术8: 文本解码 - 将哈夫曼编码转换回文本"""
        current_code = ""
        decoded_text = ""

        for bit in encoded_text:
            current_code += bit
            if current_code in self.reverse_mapping:
                character = self.reverse_mapping[current_code]
                decoded_text += character
                current_code = ""

        return decoded_text

    def decompress(self, input_path: str, output_path: str) -> Dict:
        """
        工程形态2: 解压引擎
        输入: 压缩文件路径
        输出: 解压后的文本文件
        """
        print(f"正在解压文件: {input_path}")

        with open(input_path, 'rb') as file:
            # 读取编码表
            self.codes = pickle.load(file)
            self.reverse_mapping = {v: k for k, v in self.codes.items()}

            # 读取压缩数据
            bit_string = ""
            byte = file.read(1)
            while byte:
                byte_val = ord(byte)
                bits = bin(byte_val)[2:].rjust(8, '0')
                bit_string += bits
                byte = file.read(1)

        # 解码流程
        encoded_text = self.remove_padding(bit_string)
        decompressed_text = self.decode_text(encoded_text)

        # 写入解压文件
        with open(output_path, 'w', encoding='utf-8') as output:
            output.write(decompressed_text)

        stats = {
            'compressed_file': input_path,
            'decompressed_file': output_path,
            'decompressed_size': os.path.getsize(output_path)
        }

        print("解压完成!")
        return stats


class HuffmanGUI:
    """
    工程形态3: 用户界面
    提供命令行交互界面
    """

    def __init__(self):
        self.huffman = HuffmanCoding()

    def display_menu(self):
        """显示主菜单"""
        print("\n" + "=" * 50)
        print("       哈夫曼编码压缩工具")
        print("=" * 50)
        print("1. 压缩文件")
        print("2. 解压文件")
        print("3. 显示压缩统计")
        print("4. 分析文本熵")
        print("5. 退出")
        print("=" * 50)

    def compress_file(self):
        """文件压缩功能"""
        input_file = input("请输入要压缩的文件路径: ")
        output_file = input("请输入压缩后的文件路径: ")

        if not output_file:
            output_file = input_file + ".huff"

        try:
            stats = self.huffman.compress(input_file, output_file)
            self.display_stats(stats)
        except Exception as e:
            print(f"压缩失败: {e}")

    def decompress_file(self):
        """文件解压功能"""
        input_file = input("请输入要解压的文件路径: ")
        output_file = input("请输入解压后的文件路径: ")

        if not output_file:
            if input_file.endswith('.huff'):
                output_file = input_file[:-5] + '_decompressed.txt'
            else:
                output_file = input_file + '_decompressed.txt'

        try:
            stats = self.huffman.decompress(input_file, output_file)
            print(f"文件已解压到: {output_file}")
        except Exception as e:
            print(f"解压失败: {e}")

    def display_stats(self, stats: Dict):
        """显示压缩统计"""
        print("\n压缩统计:")
        print(f"原始文件大小: {stats['original_size']} 字节")
        print(f"压缩后大小: {stats['compressed_size']} 字节")
        print(f"压缩率: {stats['compression_ratio']:.2f}%")

    def analyze_entropy(self):
        """分析文本熵"""
        text = input("请输入要分析的文本: ")
        if not text:
            print("文本不能为空")
            return

        frequency = self.huffman.make_frequency_dict(text)
        total_chars = len(text)

        entropy = 0
        print("\n字符频率分析:")
        print("-" * 30)
        for char, freq in sorted(frequency.items(), key=lambda x: x[1], reverse=True):
            prob = freq / total_chars
            char_display = char if char.isprintable() and char != ' ' else f'ASCII_{ord(char)}'
            print(f"'{char_display}': {freq}次, 概率: {prob:.4f}")
            entropy -= prob * (prob and prob.log2())

        print(f"\n信息熵: {entropy:.4f} bits/字符")
        print(f"理论最小平均码长: {entropy:.4f} bits/字符")

    def run(self):
        """运行主程序"""
        while True:
            self.display_menu()
            choice = input("请选择操作 (1-5): ")

            if choice == '1':
                self.compress_file()
            elif choice == '2':
                self.decompress_file()
            elif choice == '3':
                print("请先进行压缩操作来查看统计信息")
            elif choice == '4':
                self.analyze_entropy()
            elif choice == '5':
                print("感谢使用哈夫曼编码压缩工具!")
                break
            else:
                print("无效选择，请重新输入!")


def main():
    """
    可交付成果: 完整的哈夫曼编码压缩工具
    包含:
    - 核心算法实现
    - 文件压缩解压功能
    - 用户交互界面
    - 性能统计分析
    """
    print("初始化哈夫曼编码压缩系统...")

    # 创建示例文件进行测试
    create_sample_file()

    # 启动GUI
    gui = HuffmanGUI()
    gui.run()


def create_sample_file():
    """创建示例文本文件用于测试"""
    sample_text = """哈夫曼编码是一种高效的数据压缩算法。
它通过给出现频率高的字符较短的编码，出现频率低的字符较长的编码，
来达到无损压缩数据的目的。
This is a sample text for Huffman coding demonstration.
1234567890
!@#$%^&*()"""

    with open("sample.txt", "w", encoding="utf-8") as f:
        f.write(sample_text)
    print("已创建示例文件: sample.txt")


if __name__ == "__main__":
    main()