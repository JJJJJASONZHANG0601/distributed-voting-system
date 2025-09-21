#!/usr/bin/env python3
"""
Proxy Pool 安装和配置脚本
"""

import os
import subprocess
import sys
import requests
import time
import json
from datetime import datetime

def install_proxy_pool():
    """安装proxy_pool"""
    print("🔧 开始安装Proxy Pool...")
    
    try:
        # 克隆仓库
        if not os.path.exists("proxy_pool"):
            print("📥 克隆proxy_pool仓库...")
            subprocess.run(["git", "clone", "https://github.com/jhao104/proxy_pool.git"], check=True)
            print("✅ 仓库克隆成功")
        else:
            print("✅ 仓库已存在")
        
        # 进入目录
        os.chdir("proxy_pool")
        
        # 安装依赖
        print("📦 安装依赖...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
        print("✅ 依赖安装成功")
        
        # 配置Redis
        print("🔧 配置Redis...")
        setup_redis()
        
        # 修改配置
        print("⚙️ 修改配置文件...")
        modify_config()
        
        print("✅ Proxy Pool安装完成!")
        return True
        
    except Exception as e:
        print(f"❌ 安装失败: {e}")
        return False

def setup_redis():
    """设置Redis"""
    print("🔧 设置Redis...")
    
    # 检查Redis是否已安装
    try:
        subprocess.run(["redis-server", "--version"], check=True, capture_output=True)
        print("✅ Redis已安装")
    except:
        print("📦 安装Redis...")
        try:
            # macOS
            subprocess.run(["brew", "install", "redis"], check=True)
        except:
            try:
                # Ubuntu/Debian
                subprocess.run(["sudo", "apt-get", "install", "redis-server"], check=True)
            except:
                print("⚠️ 请手动安装Redis: https://redis.io/download")
                return False
    
    # 启动Redis
    print("🚀 启动Redis...")
    try:
        subprocess.Popen(["redis-server"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
        print("✅ Redis启动成功")
    except Exception as e:
        print(f"⚠️ Redis启动失败: {e}")

def modify_config():
    """修改配置文件"""
    config_file = "setting.py"
    
    if os.path.exists(config_file):
        print("⚙️ 修改配置文件...")
        
        # 读取配置
        with open(config_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 修改配置
        content = content.replace(
            'HOST = "0.0.0.0"',
            'HOST = "127.0.0.1"'
        )
        content = content.replace(
            'PORT = 5000',
            'PORT = 5010'
        )
        content = content.replace(
            "DB_CONN = 'redis://:pwd@127.0.0.1:8888/0'",
            "DB_CONN = 'redis://127.0.0.1:6379/0'"
        )
        
        # 写入配置
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print("✅ 配置文件修改完成")

def start_proxy_pool():
    """启动proxy_pool"""
    print("🚀 启动Proxy Pool...")
    
    try:
        # 启动调度程序
        print("📊 启动调度程序...")
        subprocess.Popen([sys.executable, "proxyPool.py", "schedule"], 
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(3)
        
        # 启动API服务
        print("🌐 启动API服务...")
        subprocess.Popen([sys.executable, "proxyPool.py", "server"], 
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(5)
        
        # 检查服务状态
        if check_proxy_pool_status():
            print("✅ Proxy Pool启动成功!")
            return True
        else:
            print("❌ Proxy Pool启动失败")
            return False
            
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        return False

def check_proxy_pool_status():
    """检查proxy_pool状态"""
    try:
        response = requests.get("http://127.0.0.1:5010/count/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            proxy_count = data.get('count', 0)
            print(f"✅ Proxy Pool服务正常，可用代理: {proxy_count}")
            return True
        else:
            print("❌ Proxy Pool服务异常")
            return False
    except Exception as e:
        print(f"❌ 无法连接到Proxy Pool服务: {e}")
        return False

def test_proxy_pool():
    """测试proxy_pool"""
    print("🧪 测试Proxy Pool...")
    
    try:
        # 测试获取代理
        response = requests.get("http://127.0.0.1:5010/get/", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get('proxy'):
                proxy = data['proxy']
                print(f"✅ 获取代理成功: {proxy}")
                
                # 测试代理
                proxies = {
                    'http': f'http://{proxy}',
                    'https': f'http://{proxy}'
                }
                test_response = requests.get("https://api.ipify.org", proxies=proxies, timeout=10)
                if test_response.status_code == 200:
                    ip = test_response.text.strip()
                    print(f"✅ 代理测试成功: {proxy} -> {ip}")
                    return True
                else:
                    print(f"⚠️ 代理测试失败: {proxy}")
                    return False
            else:
                print("⚠️ 代理池无可用代理")
                return False
        else:
            print("❌ 获取代理失败")
            return False
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False

def create_startup_script():
    """创建启动脚本"""
    print("📝 创建启动脚本...")
    
    startup_script = """#!/bin/bash
# Proxy Pool 启动脚本

echo "🚀 启动Proxy Pool..."

# 启动Redis
redis-server &
sleep 2

# 进入proxy_pool目录
cd proxy_pool

# 启动调度程序
python proxyPool.py schedule &
sleep 3

# 启动API服务
python proxyPool.py server &
sleep 5

echo "✅ Proxy Pool启动完成!"
echo "🌐 API地址: http://127.0.0.1:5010"
echo "📊 代理数量: http://127.0.0.1:5010/count/"
"""
    
    with open("start_proxy_pool.sh", "w") as f:
        f.write(startup_script)
    
    # 设置执行权限
    os.chmod("start_proxy_pool.sh", 0o755)
    
    print("✅ 启动脚本创建完成: start_proxy_pool.sh")

def main():
    print("🔧 Proxy Pool 安装和配置工具")
    print("=" * 60)
    
    # 1. 安装proxy_pool
    if not install_proxy_pool():
        print("❌ 安装失败")
        return
    
    # 2. 启动proxy_pool
    if not start_proxy_pool():
        print("❌ 启动失败")
        return
    
    # 3. 测试proxy_pool
    if not test_proxy_pool():
        print("⚠️ 测试失败，但服务可能正常")
    
    # 4. 创建启动脚本
    create_startup_script()
    
    print("\n🎉 Proxy Pool 安装和配置完成!")
    print("=" * 60)
    print("📋 使用说明:")
    print("1. 启动服务: ./start_proxy_pool.sh")
    print("2. 检查状态: http://127.0.0.1:5010/count/")
    print("3. 获取代理: http://127.0.0.1:5010/get/")
    print("4. 运行分布式投票: python distributed_voter.py")
    print("=" * 60)

if __name__ == "__main__":
    main()
