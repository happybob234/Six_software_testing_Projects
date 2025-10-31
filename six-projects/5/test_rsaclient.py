import pytest
import allure
import socket
import threading
import time
from rsa_client import RSAClient, ClientCLI
from rsa_core import RSACryptoSystem


class TestRSAClientServer:

    @pytest.fixture
    def rsa_crypto(self):
        return RSACryptoSystem(512)

    @pytest.fixture
    def rsa_client(self):
        return RSAClient(512)

    @pytest.fixture
    def sample_message(self):
        return "Hello, RSA Encryption Test!"

    # ==================== 核心算法测试 ====================
    @allure.feature("核心算法测试")
    class TestCoreAlgorithm:

        @allure.story("密钥生成")
        def test_key_generation(self, rsa_crypto):
            public_key, private_key = rsa_crypto.generate_keys()
            assert public_key is not None
            assert private_key is not None
            assert len(public_key) == 2
            assert len(private_key) == 2

        @allure.story("加密解密")
        def test_encrypt_decrypt(self, rsa_crypto, sample_message):
            public_key, private_key = rsa_crypto.generate_keys()
            ciphertext = rsa_crypto.encrypt(sample_message, public_key)
            plaintext = rsa_crypto.decrypt(ciphertext, private_key)
            assert plaintext == sample_message

        @allure.story("数字签名")
        def test_sign_verify(self, rsa_crypto, sample_message):
            public_key, private_key = rsa_crypto.generate_keys()
            signature = rsa_crypto.sign(sample_message)
            is_valid = rsa_crypto.verify(sample_message, signature, public_key)
            assert is_valid == True

    # ==================== 客户端功能测试 ====================
    @allure.feature("客户端功能测试")
    class TestClientFunctionality:

        @allure.story("客户端初始化")
        def test_client_initialization(self, rsa_client):
            assert rsa_client.client_public_key is not None
            assert rsa_client.client_private_key is not None
            assert rsa_client.is_connected == False

        @allure.story("请求ID生成")
        def test_request_id_generation(self, rsa_client):
            request_id = rsa_client._generate_request_id()
            assert request_id.startswith("req_")
            assert "_" in request_id

    # ==================== 边界情况测试 ====================
    @allure.feature("边界情况测试")
    class TestEdgeCases:

        @allure.story("短消息处理")
        def test_short_message(self, rsa_crypto):
            public_key, private_key = rsa_crypto.generate_keys()
            short_message = "A"
            ciphertext = rsa_crypto.encrypt(short_message, public_key)
            plaintext = rsa_crypto.decrypt(ciphertext, private_key)
            assert plaintext == short_message

        @allure.story("长消息处理")
        def test_long_message(self, rsa_crypto):
            public_key, private_key = rsa_crypto.generate_keys()
            long_message = "A" * 100
            ciphertext = rsa_crypto.encrypt(long_message, public_key)
            plaintext = rsa_crypto.decrypt(ciphertext, private_key)
            assert plaintext == long_message

        @allure.story("特殊字符")
        def test_special_characters(self, rsa_crypto):
            public_key, private_key = rsa_crypto.generate_keys()
            special_message = "Hello! @#$%^&*() 中文测试"
            ciphertext = rsa_crypto.encrypt(special_message, public_key)
            plaintext = rsa_crypto.decrypt(ciphertext, private_key)
            assert plaintext == special_message

        @allure.story("数字消息")
        def test_numeric_message(self, rsa_crypto):
            public_key, private_key = rsa_crypto.generate_keys()
            numeric_message = "1234567890"
            ciphertext = rsa_crypto.encrypt(numeric_message, public_key)
            plaintext = rsa_crypto.decrypt(ciphertext, private_key)
            assert plaintext == numeric_message

    # ==================== 错误处理测试 ====================
    @allure.feature("错误处理测试")
    class TestErrorHandling:

        @allure.story("无效签名验证")
        def test_invalid_signature(self, rsa_crypto, sample_message):
            public_key, private_key = rsa_crypto.generate_keys()
            is_valid = rsa_crypto.verify(sample_message, "invalid_signature", public_key)
            assert is_valid == False

        @allure.story("错误密钥解密")
        def test_wrong_key_decrypt(self, rsa_crypto, sample_message):
            public_key1, private_key1 = rsa_crypto.generate_keys()
            public_key2, private_key2 = rsa_crypto.generate_keys()

            ciphertext = rsa_crypto.encrypt(sample_message, public_key1)
            # 使用错误的私钥解密
            plaintext = rsa_crypto.decrypt(ciphertext, private_key2)
            assert plaintext != sample_message