#!/usr/bin/env python3
"""
RSA加密客户端
工程形态：C/S架构客户端
"""

import socket
import json
import logging
import time
from typing import Optional, Tuple
import datetime
from rsa_core import RSACryptoSystem


class RSAClient:
    """
    C/S架构客户端
    连接RSA服务器进行加密操作
    """

    def __init__(self, key_size: int = 1024):
        self.socket = None
        self.server_public_key = None
        self.client_rsa = RSACryptoSystem(key_size)
        self.client_public_key, self.client_private_key = self.client_rsa.generate_keys()
        self.is_connected = False
        self.request_count = 0

        # 设置日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)

    def connect(self, host: str = 'localhost', port: int = 8888) -> bool:
        """连接到服务器"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)  # 10秒超时

            self.logger.info(f"🔗 正在连接服务器 {host}:{port}...")
            self.socket.connect((host, port))

            # 接收服务器公钥
            data = self._receive_message()
            if data and data.get('type') == 'server_public_key':
                self.server_public_key = tuple(data['public_key'])
                self.is_connected = True

                self.logger.info("✅ 连接服务器成功")
                self.logger.info(f"🔑 获取服务器公钥，密钥大小: {data.get('key_size', 'unknown')} bits")

                # 发送客户端公钥进行密钥交换
                self.key_exchange()
                return True
            else:
                self.logger.error("❌ 未能获取服务器公钥")
                return False

        except socket.timeout:
            self.logger.error("⏰ 连接服务器超时")
        except ConnectionRefusedError:
            self.logger.error("❌ 连接被拒绝，请检查服务器是否运行")
        except Exception as e:
            self.logger.error(f"❌ 连接服务器失败: {e}")

        return False

    def key_exchange(self) -> bool:
        """密钥交换"""
        request_id = self._generate_request_id()
        request = {
            'type': 'key_exchange',
            'public_key': self.client_public_key,
            'id': request_id,
            'timestamp': datetime.datetime.now().isoformat()
        }

        response = self._send_request(request)
        if response and response.get('type') == 'key_exchange_response':
            self.logger.info("🔐 密钥交换完成")
            return True
        return False

    def encrypt(self, message: str, use_server_key: bool = True) -> Optional[str]:
        """
        加密消息
        use_server_key: True使用服务器公钥，False使用客户端公钥
        """
        request_id = self._generate_request_id()

        request = {
            'type': 'encrypt',
            'message': message,
            'id': request_id,
            'timestamp': datetime.datetime.now().isoformat()
        }

        if not use_server_key:
            request['public_key'] = self.client_public_key

        response = self._send_request(request)
        if response and response.get('type') == 'encrypt_response':
            self.logger.info(f"🔒 加密完成，密文长度: {len(response['ciphertext'])}")
            return response['ciphertext']

        return None

    def decrypt(self, ciphertext: str, use_server_key: bool = True) -> Optional[str]:
        """
        解密密文
        use_server_key: True使用服务器私钥，False使用客户端私钥
        """
        request_id = self._generate_request_id()

        request = {
            'type': 'decrypt',
            'ciphertext': ciphertext,
            'id': request_id,
            'timestamp': datetime.datetime.now().isoformat()
        }

        if not use_server_key:
            request['private_key'] = self.client_private_key
            request['allow_client_decrypt'] = True

        response = self._send_request(request)
        if response and response.get('type') == 'decrypt_response':
            self.logger.info("🔓 解密完成")
            return response['plaintext']

        return None

    def sign(self, message: str) -> Optional[str]:
        """数字签名"""
        request_id = self._generate_request_id()

        request = {
            'type': 'sign',
            'message': message,
            'id': request_id,
            'timestamp': datetime.datetime.now().isoformat()
        }

        response = self._send_request(request)
        if response and response.get('type') == 'sign_response':
            self.logger.info("📝 签名完成")
            return response['signature']

        return None

    def verify(self, message: str, signature: str, public_key: Tuple[int, int] = None) -> Optional[bool]:
        """验证签名"""
        if public_key is None:
            public_key = self.server_public_key

        request_id = self._generate_request_id()

        request = {
            'type': 'verify',
            'message': message,
            'signature': signature,
            'public_key': public_key,
            'id': request_id,
            'timestamp': datetime.datetime.now().isoformat()
        }

        response = self._send_request(request)
        if response and response.get('type') == 'verify_response':
            is_valid = response['valid']
            status = "有效" if is_valid else "无效"
            self.logger.info(f"✅ 签名验证: {status}")
            return is_valid

        return None

    def get_status(self) -> Optional[dict]:
        """获取服务器状态"""
        request_id = self._generate_request_id()

        request = {
            'type': 'status',
            'id': request_id,
            'timestamp': datetime.datetime.now().isoformat()
        }

        response = self._send_request(request)
        if response and response.get('type') == 'status_response':
            return response

        return None

    def _send_request(self, request: dict) -> Optional[dict]:
        """发送请求到服务器并接收响应"""
        if not self.is_connected:
            self.logger.error("未连接到服务器")
            return None

        try:
            # 发送请求
            data = json.dumps(request, ensure_ascii=False).encode('utf-8')
            self.socket.send(data)

            # 接收响应
            return self._receive_message()

        except socket.timeout:
            self.logger.error("请求超时")
        except Exception as e:
            self.logger.error(f"通信错误: {e}")

        return None

    def _receive_message(self) -> Optional[dict]:
        """接收服务器消息"""
        try:
            data = self.socket.recv(4096)
            if data:
                return json.loads(data.decode('utf-8'))
        except socket.timeout:
            self.logger.error("接收消息超时")
        except json.JSONDecodeError:
            self.logger.error("接收到的消息格式错误")
        except Exception as e:
            self.logger.error(f"接收消息错误: {e}")

        return None

    def _generate_request_id(self) -> str:
        """生成请求ID"""
        self.request_count += 1
        timestamp = int(time.time() * 1000)
        return f"req_{timestamp}_{self.request_count}"

    def disconnect(self):
        """断开连接"""
        if self.socket:
            self.socket.close()
            self.is_connected = False
            self.logger.info("📴 断开服务器连接")


class ClientCLI:
    """客户端命令行界面"""

    def __init__(self):
        self.client = None
        self.connected_server = None

    def run(self):
        """运行客户端界面"""
        print("=" * 60)
        print("        RSA加密客户端 - C/S架构客户端")
        print("=" * 60)
        print("核心理论: 公钥密码学、数字签名")
        print("关键技术: 网络通信、数据加密")
        print("工程形态: C/S架构客户端程序")
        print("可交付成果: RSA加密客户端程序")
        print("=" * 60)

        self._connect_to_server()

        if self.client and self.client.is_connected:
            self._main_menu()
        else:
            print("❌ 无法连接到服务器，程序退出")

    def _connect_to_server(self):
        """连接服务器"""
        host = input("服务器地址 (默认: localhost): ").strip() or 'localhost'
        port = input("服务器端口 (默认: 8888): ").strip() or '8888'
        key_size = input("客户端密钥大小 (默认: 1024): ").strip() or '1024'

        try:
            port = int(port)
            key_size = int(key_size)

            self.client = RSAClient(key_size)
            if self.client.connect(host, port):
                self.connected_server = f"{host}:{port}"
                print(f"✅ 成功连接到服务器 {self.connected_server}")
            else:
                print("❌ 连接服务器失败")

        except ValueError:
            print("❌ 端口和密钥大小必须是数字")

    def _main_menu(self):
        """主菜单"""
        while True:
            print("\n" + "=" * 50)
            print("    RSA客户端菜单")
            print("=" * 50)
            print("1. 加密消息 (使用服务器公钥)")
            print("2. 加密消息 (使用客户端公钥)")
            print("3. 解密消息 (使用服务器私钥)")
            print("4. 解密消息 (使用客户端私钥)")
            print("5. 数字签名")
            print("6. 验证签名")
            print("7. 服务器状态")
            print("8. 客户端密钥信息")
            print("9. 断开连接并退出")
            print("=" * 50)

            choice = input("请选择操作 (1-9): ").strip()

            try:
                if choice == '1':
                    self._encrypt_message(use_server_key=True)
                elif choice == '2':
                    self._encrypt_message(use_server_key=False)
                elif choice == '3':
                    self._decrypt_message(use_server_key=True)
                elif choice == '4':
                    self._decrypt_message(use_server_key=False)
                elif choice == '5':
                    self._sign_message()
                elif choice == '6':
                    self._verify_signature()
                elif choice == '7':
                    self._show_server_status()
                elif choice == '8':
                    self._show_client_keys()
                elif choice == '9':
                    self._disconnect()
                    break
                else:
                    print("❌ 无效选择，请输入1-9")

            except KeyboardInterrupt:
                print("\n👋 用户中断操作")
                self._disconnect()
                break
            except Exception as e:
                print(f"❌ 操作失败: {e}")

    def _encrypt_message(self, use_server_key: bool):
        """加密消息"""
        print(f"\n🔒 {'使用服务器公钥' if use_server_key else '使用客户端公钥'}加密")
        message = input("请输入要加密的消息: ").strip()

        if not message:
            print("❌ 消息不能为空")
            return

        ciphertext = self.client.encrypt(message, use_server_key)
        if ciphertext:
            print(f"\n✅ 加密成功!")
            print(f"   原始消息: {message}")
            print(f"   加密结果: {ciphertext}")
            print(f"   密文长度: {len(ciphertext)} 字符")
        else:
            print("❌ 加密失败")

    def _decrypt_message(self, use_server_key: bool):
        """解密消息"""
        print(f"\n🔓 {'使用服务器私钥' if use_server_key else '使用客户端私钥'}解密")
        ciphertext = input("请输入要解密的密文: ").strip()

        if not ciphertext:
            print("❌ 密文不能为空")
            return

        plaintext = self.client.decrypt(ciphertext, use_server_key)
        if plaintext:
            print(f"\n✅ 解密成功!")
            print(f"   原始密文: {ciphertext}")
            print(f"   解密结果: {plaintext}")
        else:
            print("❌ 解密失败")

    def _sign_message(self):
        """数字签名"""
        print("\n📝 数字签名")
        message = input("请输入要签名的消息: ").strip()

        if not message:
            print("❌ 消息不能为空")
            return

        signature = self.client.sign(message)
        if signature:
            print(f"\n✅ 签名成功!")
            print(f"   消息: {message}")
            print(f"   数字签名: {signature}")
        else:
            print("❌ 签名失败")

    def _verify_signature(self):
        """验证签名"""
        print("\n✅ 验证签名")
        message = input("请输入原始消息: ").strip()
        signature = input("请输入数字签名: ").strip()

        if not message or not signature:
            print("❌ 消息和签名都不能为空")
            return

        is_valid = self.client.verify(message, signature)
        if is_valid is not None:
            status = "有效" if is_valid else "无效"
            print(f"\n📋 签名验证结果: {status}")
        else:
            print("❌ 验证失败")

    def _show_server_status(self):
        """显示服务器状态"""
        print("\n📊 查询服务器状态...")
        status = self.client.get_status()

        if status:
            print(f"\n✅ 服务器状态:")
            print(f"   运行状态: {status.get('server_status', 'unknown')}")
            print(f"   连接客户端数: {status.get('connected_clients', 'unknown')}")
            print(f"   密钥大小: {status.get('key_size', 'unknown')} bits")
            print(f"   当前时间: {status.get('current_time', 'unknown')}")
        else:
            print("❌ 获取服务器状态失败")

    def _show_client_keys(self):
        """显示客户端密钥信息"""
        if self.client and self.client.client_public_key:
            e, n = self.client.client_public_key
            d, _ = self.client.client_private_key

            print(f"\n🔑 客户端密钥信息:")
            print(f"   公钥 e: {e}")
            print(f"   私钥 d: {d}")
            print(f"   模数 n: {n}")
            print(f"   n的位数: {n.bit_length()} bits")
        else:
            print("❌ 客户端密钥未生成")

    def _disconnect(self):
        """断开连接"""
        if self.client:
            self.client.disconnect()
            print("👋 已断开服务器连接")


def main():
    """主函数"""
    try:
        cli = ClientCLI()
        cli.run()
    except KeyboardInterrupt:
        print("\n👋 程序被用户中断")
    except Exception as e:
        print(f"❌ 客户端运行错误: {e}")


if __name__ == "__main__":
    main()