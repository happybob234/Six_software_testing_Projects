import pytest
import allure
import os
import tempfile
from huffman import HuffmanCoding


class TestHuffmanCoding:

    @pytest.fixture
    def huffman(self):
        return HuffmanCoding()

    @pytest.fixture
    def sample_text(self):
        return "hello world this is a test text for huffman coding"

    @pytest.fixture
    def sample_file(self, sample_text):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', suffix='.txt') as f:
            f.write(sample_text)
        yield f.name
        if os.path.exists(f.name):
            os.unlink(f.name)

    # ==================== 核心算法测试 ====================
    @allure.feature("核心算法测试")
    class TestCoreAlgorithm:

        @allure.story("频率统计")
        def test_make_frequency_dict(self, huffman, sample_text):
            frequency = huffman.make_frequency_dict(sample_text)
            assert frequency['h'] == 3
            assert frequency['e'] == 3
            assert frequency[' '] == 9

        @allure.story("哈夫曼树构建")
        def test_build_huffman_tree(self, huffman, sample_text):
            frequency = huffman.make_frequency_dict(sample_text)
            heap = huffman.build_heap(frequency)
            root = huffman.build_huffman_tree(heap)
            assert root is not None

        @allure.story("编码生成")
        def test_make_codes(self, huffman, sample_text):
            frequency = huffman.make_frequency_dict(sample_text)
            heap = huffman.build_heap(frequency)
            root = huffman.build_huffman_tree(heap)
            huffman.make_codes(root)
            assert len(huffman.codes) > 0

        @allure.story("填充功能")
        def test_pad_encoded_text(self, huffman):
            test_text = "01" * 5
            padded = huffman.pad_encoded_text(test_text)
            assert len(padded) % 8 == 0

        @allure.story("文本解码")
        def test_decode_text(self, huffman):
            huffman.reverse_mapping = {"0": "a", "1": "b"}
            encoded_text = "0101"
            decoded = huffman.decode_text(encoded_text)
            assert decoded == "abab"

    # ==================== 文件操作测试 ====================
    @allure.feature("文件操作测试")
    class TestFileOperations:

        @allure.story("完整压缩解压流程")
        def test_compress_decompress_cycle(self, huffman, sample_file):
            compressed_file = "test_compressed.huff"
            decompressed_file = "test_decompressed.txt"

            huffman.compress(sample_file, compressed_file)
            assert os.path.exists(compressed_file)

            huffman.decompress(compressed_file, decompressed_file)
            assert os.path.exists(decompressed_file)

            with open(sample_file, 'r', encoding='utf-8') as original:
                original_text = original.read()
            with open(decompressed_file, 'r', encoding='utf-8') as decompressed:
                decompressed_text = decompressed.read()

            assert original_text == decompressed_text

        @allure.story("空文件处理")
        def test_empty_file(self, huffman):
            with tempfile.NamedTemporaryFile(mode='w', delete=False, encoding='utf-8', suffix='.txt') as f:
                f.write("")
            empty_file = f.name

            stats = huffman.compress(empty_file, "empty.huff")
            assert stats == {}
            os.unlink(empty_file)

    # ==================== 边界情况测试 ====================
    @allure.feature("边界情况测试")
    class TestEdgeCases:

        @allure.story("中文文本")
        def test_chinese_text(self, huffman):
            text = "你好世界"
            frequency = huffman.make_frequency_dict(text)
            assert len(frequency) == 4

        @allure.story("重复字符")
        def test_repeated_chars(self, huffman):
            text = "aaaaa"
            frequency = huffman.make_frequency_dict(text)
            assert frequency['a'] == 5