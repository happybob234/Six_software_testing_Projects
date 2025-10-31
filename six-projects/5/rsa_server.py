#!/usr/bin/env python3
"""
RSA加密服务器
工程形态：C/S架构服务器端
"""

import socket
import threading
import json
import logging
from typing import Tuple, Dict
import datetime
from rsa_core import RSACryptoSystem


class RSAServer:
    """
    C/S架构服务器端
    提供RSA加密、解密、签名、验证服务
    """

    def __init__(self, host: str = 'localhost', port: int = 8888, key_size: int = 1024):
        self.host = host
        self.port = port
        self.key_size = key_size
        self.rsa = RSACryptoSystem(key_size)
        self.clients: Dict[Tuple[str, int], Dict] = {}
        self.is_running = False

        # 生成服务器密钥对
        self.server_public_key, self.server_private_key = self.rsa.generate_keys()

        # 设置日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('rsa_server.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def start(self):
        """启动服务器"""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            self.socket.bind((self.host, self.port))
            self.socket.listen(5)
            self.is_running = True

            self.logger.info(f"🚀 RSA服务器启动在 {self.host}:{self.port}")
            self.logger.info(f"🔑 服务器公钥: (e={self.server_public_key[0]}, n=...)")
            self.logger.info("📡 等待客户端连接...")

            # 启动接受连接的线程
            accept_thread = threading.Thread(target=self._accept_connections)
            accept_thread.daemon = True
            accept_thread.start()

            # 控制台命令界面
            self._command_interface()

        except Exception as e:
            self.logger.error(f"服务器启动失败: {e}")
        finally:
            self.stop()

    def _accept_connections(self):
        """接受客户端连接"""
        while self.is_running:
            try:
                client_socket, address = self.socket.accept()
                self.logger.info(f"✅ 新客户端连接: {address}")

                # 为每个客户端创建新线程
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_socket, address)
                )
                client_thread.daemon = True
                client_thread.start()

                # 保存客户端信息
                self.clients[address] = {
                    'socket': client_socket,
                    'thread': client_thread,
                    'connected_at': datetime.datetime.now()
                }

            except socket.error:
                if self.is_running:
                    self.logger.error("接受连接时发生错误")
                break

    def _handle_client(self, client_socket: socket.socket, address: Tuple[str, int]):
        """处理客户端请求"""
        try:
            # 发送服务器公钥给客户端
            key_message = {
                'type': 'server_public_key',
                'public_key': self.server_public_key,
                'timestamp': datetime.datetime.now().isoformat(),
                'key_size': self.key_size
            }
            self._send_message(client_socket, key_message)

            while self.is_running:
                # 接收客户端消息
                data = client_socket.recv(4096)
                if not data:
                    break

                try:
                    message = json.loads(data.decode('utf-8'))
                    self._process_request(client_socket, address, message)

                except json.JSONDecodeError:
                    error_response = {
                        'type': 'error',
                        'message': '无效的JSON格式'
                    }
                    self._send_message(client_socket, error_response)

        except Exception as e:
            self.logger.error(f"客户端 {address} 处理错误: {e}")
        finally:
            client_socket.close()
            if address in self.clients:
                del self.clients[address]
            self.logger.info(f"❌ 客户端断开连接: {address}")

    def _process_request(self, client_socket: socket.socket, address: Tuple[str, int], request: dict):
        """处理客户端请求"""
        request_type = request.get('type')
        request_id = request.get('id', 'unknown')

        self.logger.info(f"📨 收到请求 [{request_id}]: {request_type} from {address}")

        try:
            if request_type == 'encrypt':
                response = self._handle_encrypt(request)
            elif request_type == 'decrypt':
                response = self._handle_decrypt(request)
            elif request_type == 'sign':
                response = self._handle_sign(request)
            elif request_type == 'verify':
                response = self._handle_verify(request)
            elif request_type == 'key_exchange':
                response = self._handle_key_exchange(request)
            elif request_type == 'status':
                response = self._handle_status()
            else:
                response = {
                    'type': 'error',
                    'message': f'未知的请求类型: {request_type}',
                    'id': request_id
                }

            response['id'] = request_id
            self._send_message(client_socket, response)
            self.logger.info(f"📤 发送响应 [{request_id}]: {request_type} to {address}")

        except Exception as e:
            error_response = {
                'type': 'error',
                'message': f'处理请求时发生错误: {str(e)}',
                'id': request_id
            }
            self._send_message(client_socket, error_response)
            self.logger.error(f"处理请求 [{request_id}] 错误: {e}")

    def _handle_encrypt(self, request: dict) -> dict:
        """处理加密请求"""
        plaintext = request.get('message', '')
        public_key = request.get('public_key')

        if public_key:
            # 使用客户端提供的公钥加密
            ciphertext = self.rsa.encrypt(plaintext, tuple(public_key))
        else:
            # 使用服务器公钥加密
            ciphertext = self.rsa.encrypt(plaintext, self.server_public_key)

        return {
            'type': 'encrypt_response',
            'ciphertext': ciphertext,
            'original_length': len(plaintext),
            'encrypted_at': datetime.datetime.now().isoformat(),
            'used_key': 'client' if public_key else 'server'
        }

    def _handle_decrypt(self, request: dict) -> dict:
        """处理解密请求"""
        ciphertext = request.get('ciphertext', '')
        private_key = request.get('private_key')

        if private_key and request.get('allow_client_decrypt', False):
            # 使用客户端提供的私钥解密
            plaintext = self.rsa.decrypt(ciphertext, tuple(private_key))
        else:
            # 使用服务器私钥解密
            plaintext = self.rsa.decrypt(ciphertext, self.server_private_key)

        return {
            'type': 'decrypt_response',
            'plaintext': plaintext,
            'original_ciphertext': ciphertext,
            'decrypted_at': datetime.datetime.now().isoformat()
        }

    def _handle_sign(self, request: dict) -> dict:
        """处理签名请求"""
        message = request.get('message', '')
        signature = self.rsa.sign(message)

        return {
            'type': 'sign_response',
            'signature': signature,
            'message_hash': self.rsa._hash_message(message),
            'signed_at': datetime.datetime.now().isoformat()
        }

    def _handle_verify(self, request: dict) -> dict:
        """处理验证请求"""
        message = request.get('message', '')
        signature = request.get('signature', '')
        public_key = tuple(request.get('public_key', self.server_public_key))

        is_valid = self.rsa.verify(message, signature, public_key)

        return {
            'type': 'verify_response',
            'valid': is_valid,
            'message': message,
            'verified_at': datetime.datetime.now().isoformat()
        }

    def _handle_key_exchange(self, request: dict) -> dict:
        """处理密钥交换请求"""
        client_public_key = request.get('public_key')

        if client_public_key:
            # 保存客户端公钥（在实际应用中需要更安全的方式）
            return {
                'type': 'key_exchange_response',
                'status': 'success',
                'server_public_key': self.server_public_key,
                'message': '密钥交换完成'
            }
        else:
            return {
                'type': 'key_exchange_response',
                'status': 'error',
                'message': '未提供客户端公钥'
            }

    def _handle_status(self) -> dict:
        """处理状态查询请求"""
        return {
            'type': 'status_response',
            'server_status': 'running',
            'connected_clients': len(self.clients),
            'key_size': self.key_size,
            'server_start_time': getattr(self, 'start_time', 'unknown'),
            'current_time': datetime.datetime.now().isoformat()
        }

    def _send_message(self, client_socket: socket.socket, message: dict):
        """发送消息给客户端"""
        try:
            data = json.dumps(message, ensure_ascii=False).encode('utf-8')
            client_socket.send(data)
        except Exception as e:
            self.logger.error(f"发送消息失败: {e}")

    def _command_interface(self):
        """服务器控制台命令界面"""
        self.start_time = datetime.datetime.now()

        print("\n" + "=" * 50)
        print("    RSA服务器控制台")
        print("=" * 50)
        print("命令列表:")
        print("  status  - 显示服务器状态")
        print("  clients - 显示连接客户端")
        print("  keys    - 显示服务器密钥信息")
        print("  stop    - 停止服务器")
        print("=" * 50)

        while self.is_running:
            try:
                command = input("\n服务器命令> ").strip().lower()

                if command == 'status':
                    self._show_status()
                elif command == 'clients':
                    self._show_clients()
                elif command == 'keys':
                    self._show_keys()
                elif command == 'stop':
                    self.stop()
                    break
                elif command == '':
                    continue
                else:
                    print("未知命令，请输入: status, clients, keys, stop")

            except (KeyboardInterrupt, EOFError):
                self.stop()
                break
            except Exception as e:
                print(f"命令执行错误: {e}")

    def _show_status(self):
        """显示服务器状态"""
        uptime = datetime.datetime.now() - self.start_time
        print(f"\n📊 服务器状态:")
        print(f"   运行时间: {uptime}")
        print(f"   连接客户端: {len(self.clients)}")
        print(f"   密钥大小: {self.key_size} bits")
        print(f"   服务器地址: {self.host}:{self.port}")
        print(f"   运行状态: {'运行中' if self.is_running else '已停止'}")

    def _show_clients(self):
        """显示连接客户端"""
        if not self.clients:
            print("\n📭 没有客户端连接")
            return

        print(f"\n👥 连接客户端 ({len(self.clients)}):")
        for i, (address, info) in enumerate(self.clients.items(), 1):
            connected_time = datetime.datetime.now() - info['connected_at']
            print(f"   {i}. {address[0]}:{address[1]} - 连接时间: {connected_time}")

    def _show_keys(self):
        """显示服务器密钥信息"""
        e, n = self.server_public_key
        d, _ = self.server_private_key

        print(f"\n🔑 服务器密钥信息:")
        print(f"   公钥 e: {e}")
        print(f"   私钥 d: {d}")
        print(f"   模数 n: {n}")
        print(f"   n的位数: {n.bit_length()} bits")

    def stop(self):
        """停止服务器"""
        self.is_running = False
        self.logger.info("🛑 正在停止服务器...")

        # 关闭所有客户端连接
        for address, info in self.clients.items():
            try:
                info['socket'].close()
            except:
                pass

        # 关闭服务器socket
        try:
            self.socket.close()
        except:
            pass

        self.logger.info("✅ 服务器已停止")


def main():
    """主函数"""
    print("=" * 60)
    print("        RSA加密服务器 - C/S架构服务器端")
    print("=" * 60)
    print("核心理论: 欧拉定理、扩展欧几里得算法")
    print("关键技术: 大数运算、模幂运算、素数检测")
    print("工程形态: C/S架构、多线程服务器")
    print("可交付成果: RSA加密服务端程序")
    print("=" * 60)

    # 服务器配置
    host = input("服务器地址 (默认: localhost): ").strip() or 'localhost'
    port = input("服务器端口 (默认: 8888): ").strip() or '8888'
    key_size = input("密钥大小 (默认: 1024): ").strip() or '1024'

    try:
        port = int(port)
        key_size = int(key_size)

        if key_size < 512:
            print("密钥大小至少为512位")
            return

        server = RSAServer(host, port, key_size)
        server.start()

    except ValueError:
        print("端口和密钥大小必须是数字")
    except Exception as e:
        print(f"服务器启动失败: {e}")


if __name__ == "__main__":
    main()