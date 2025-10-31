#!/usr/bin/env python3
"""
RSA核心算法模块
包含RSA加密解密的数学实现
"""

import random
import math
import hashlib
from typing import Tuple, Optional


class RSACryptoSystem:
    """
    RSA加密系统核心算法
    实现密钥生成、加密、解密、签名等功能
    """

    def __init__(self, key_size: int = 1024):
        self.key_size = key_size
        self.public_key = None
        self.private_key = None
        self.n = None

    def generate_keys(self) -> Tuple[Tuple[int, int], Tuple[int, int]]:
        """生成RSA密钥对"""
        # 生成两个大素数
        p = self._generate_large_prime(self.key_size // 2)
        q = self._generate_large_prime(self.key_size // 2)

        # 确保p和q不同
        while p == q:
            q = self._generate_large_prime(self.key_size // 2)

        # 计算n和欧拉函数φ(n)
        self.n = p * q
        phi = (p - 1) * (q - 1)

        # 选择公钥指数e（通常用65537）
        e = 65537
        while math.gcd(e, phi) != 1:
            e = random.randint(2, phi - 1)

        # 计算私钥指数d
        d = self._modular_inverse(e, phi)

        self.public_key = (e, self.n)
        self.private_key = (d, self.n)

        return self.public_key, self.private_key

    def _generate_large_prime(self, bits: int) -> int:
        """生成大素数"""
        while True:
            num = random.getrandbits(bits)
            num |= (1 << bits - 1) | 1  # 确保是奇数且具有正确的位数

            if self._is_prime(num):
                return num

    def _is_prime(self, n: int, k: int = 128) -> bool:
        """米勒-拉宾素性测试"""
        if n == 2 or n == 3:
            return True
        if n <= 1 or n % 2 == 0:
            return False

        # 将n-1写成2^r * d的形式
        r, d = 0, n - 1
        while d % 2 == 0:
            r += 1
            d //= 2

        # 进行k次测试
        for _ in range(k):
            a = random.randint(2, n - 2)
            x = pow(a, d, n)

            if x == 1 or x == n - 1:
                continue

            for _ in range(r - 1):
                x = pow(x, 2, n)
                if x == n - 1:
                    break
            else:
                return False

        return True

    def _modular_inverse(self, a: int, m: int) -> int:
        """计算模逆元 using extended Euclidean algorithm"""

        def extended_gcd(a, b):
            if a == 0:
                return b, 0, 1
            gcd, x1, y1 = extended_gcd(b % a, a)
            x = y1 - (b // a) * x1
            y = x1
            return gcd, x, y

        gcd, x, _ = extended_gcd(a, m)
        if gcd != 1:
            raise ValueError(f"模逆元不存在，gcd({a}, {m}) = {gcd}")

        return x % m

    def encrypt(self, message: str, public_key: Tuple[int, int] = None) -> str:
        """加密消息"""
        if public_key is None:
            public_key = self.public_key

        e, n = public_key
        encrypted_blocks = []

        # 将消息转换为字节
        message_bytes = message.encode('utf-8')

        # 计算块大小
        block_size = (n.bit_length() - 1) // 8

        for i in range(0, len(message_bytes), block_size):
            block = message_bytes[i:i + block_size]
            # 填充到块大小
            if len(block) < block_size:
                block += b'\x00' * (block_size - len(block))

            block_int = int.from_bytes(block, 'big')
            if block_int >= n:
                raise ValueError("消息块太大，无法加密")

            # 加密: cipher = plain^e mod n
            cipher_int = pow(block_int, e, n)
            encrypted_blocks.append(str(cipher_int))

        return ','.join(encrypted_blocks)

    def decrypt(self, ciphertext: str, private_key: Tuple[int, int] = None) -> str:
        """解密消息"""
        if private_key is None:
            private_key = self.private_key

        d, n = private_key
        encrypted_blocks = [int(block) for block in ciphertext.split(',')]
        decrypted_bytes = b''

        for cipher_int in encrypted_blocks:
            # 解密: plain = cipher^d mod n
            plain_int = pow(cipher_int, d, n)

            # 计算字节长度
            byte_length = (plain_int.bit_length() + 7) // 8
            plain_bytes = plain_int.to_bytes(byte_length, 'big')
            decrypted_bytes += plain_bytes

        # 移除填充的null字节
        try:
            return decrypted_bytes.decode('utf-8').rstrip('\x00')
        except UnicodeDecodeError:
            # 如果解码失败，返回十六进制
            return decrypted_bytes.hex()

    def sign(self, message: str) -> str:
        """数字签名"""
        if not self.private_key:
            raise ValueError("未生成私钥，无法签名")

        # 计算消息哈希
        message_hash = self._hash_message(message)
        hash_int = int.from_bytes(message_hash, 'big')

        # 使用私钥加密哈希
        d, n = self.private_key
        if hash_int >= n:
            # 如果哈希值太大，取其部分
            hash_int = hash_int % (n // 2)

        signature_int = pow(hash_int, d, n)
        return str(signature_int)

    def verify(self, message: str, signature: str, public_key: Tuple[int, int]) -> bool:
        """验证签名"""
        try:
            # 使用公钥解密签名
            e, n = public_key
            signature_int = int(signature)
            decrypted_hash_int = pow(signature_int, e, n)

            # 计算消息哈希
            message_hash = self._hash_message(message)
            message_hash_int = int.from_bytes(message_hash, 'big')

            if message_hash_int >= n:
                message_hash_int = message_hash_int % (n // 2)

            return decrypted_hash_int == message_hash_int
        except:
            return False

    def _hash_message(self, message: str) -> bytes:
        """计算消息哈希"""
        return hashlib.sha256(message.encode()).digest()


# 测试函数
def test_rsa_core():
    """测试RSA核心功能"""
    print("测试RSA核心算法...")

    rsa = RSACryptoSystem(512)  # 使用512位密钥测试
    public_key, private_key = rsa.generate_keys()

    print(f"公钥: {public_key[0]}")
    print(f"私钥: {private_key[0]}")
    print(f"模数: {public_key[1]}")

    # 测试加密解密
    test_message = "Hello, RSA!"
    ciphertext = rsa.encrypt(test_message)
    plaintext = rsa.decrypt(ciphertext)

    print(f"\n原始消息: {test_message}")
    print(f"加密结果: {ciphertext}")
    print(f"解密结果: {plaintext}")
    print(f"加解密测试: {'成功' if test_message == plaintext else '失败'}")

    # 测试数字签名
    signature = rsa.sign(test_message)
    is_valid = rsa.verify(test_message, signature, public_key)

    print(f"\n签名测试: {'成功' if is_valid else '失败'}")


if __name__ == "__main__":
    test_rsa_core()