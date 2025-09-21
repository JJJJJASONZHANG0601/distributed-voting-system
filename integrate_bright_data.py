#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bright Data代理集成脚本
将Bright Data住宅代理添加到Redis代理池中
"""

import redis
import json
import time
import requests
from datetime import datetime

def test_proxy(proxy_info):
    """测试代理是否可用"""
    try:
        proxies = {
            'http': f"http://{proxy_info['username']}:{proxy_info['password']}@{proxy_info['proxy']}",
            'https': f"http://{proxy_info['username']}:{proxy_info['password']}@{proxy_info['proxy']}"
        }
        
        # 使用Bright Data SSL证书
        cert_path = "/Users/jason.zhang/Downloads/brightdata_proxy_ca/New SSL certifcate - MUST BE USED WITH PORT 33335/BrightData SSL certificate (port 33335).crt"
        
        response = requests.get(
            "https://geo.brdtest.com/mygeo.json",
            proxies=proxies,
            timeout=10,
            verify=cert_path
        )
        
        if response.status_code == 200:
            geo_data = response.json()
            print(f"✅ 代理测试成功: {proxy_info['proxy']}")
            print(f"   国家: {geo_data.get('country', 'Unknown')}")
            print(f"   城市: {geo_data.get('city', 'Unknown')}")
            print(f"   IP: {geo_data.get('ip', 'Unknown')}")
            return True
        else:
            print(f"❌ 代理测试失败: {proxy_info['proxy']} - 状态码: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 代理测试异常: {proxy_info['proxy']} - {str(e)}")
        return False

def add_proxy_to_pool(proxy_info):
    """添加代理到Redis代理池"""
    try:
        # 连接Redis
        r = redis.Redis(host='127.0.0.1', port=6379, db=0)
        
        # 准备代理数据
        proxy_data = {
            "proxy": proxy_info["proxy"],
            "username": proxy_info["username"],
            "password": proxy_info["password"],
            "type": "http",
            "country": proxy_info.get("country", "CA"),
            "source": "bright_data",
            "fail_count": 0,
            "last_time": str(int(time.time())),
            "created_time": datetime.now().isoformat()
        }
        
        # 添加到Redis
        proxy_key = proxy_info["proxy"]
        r.hset("use_proxy", proxy_key, json.dumps(proxy_data))
        
        print(f"✅ 代理已添加到代理池: {proxy_key}")
        return True
        
    except Exception as e:
        print(f"❌ 添加代理失败: {str(e)}")
        return False

def main():
    print("🚀 Bright Data代理集成工具")
    print("=" * 50)
    
    # Bright Data代理配置
    bright_data_proxies = [
        {
            "proxy": "brd.superproxy.io:33335",
            "username": "brd-customer-hl_7c7f60c2-zone-residential_proxy1_ca",
            "password": "eep5lrn7mbm2",
            "country": "CA"
        }
    ]
    
    print(f"📋 准备集成 {len(bright_data_proxies)} 个代理...")
    
    success_count = 0
    
    for proxy_info in bright_data_proxies:
        print(f"\n🔍 测试代理: {proxy_info['proxy']}")
        
        # 测试代理
        if test_proxy(proxy_info):
            # 添加到代理池
            if add_proxy_to_pool(proxy_info):
                success_count += 1
        else:
            print(f"⚠️ 跳过无效代理: {proxy_info['proxy']}")
    
    print(f"\n📊 集成完成!")
    print(f"✅ 成功: {success_count}")
    print(f"❌ 失败: {len(bright_data_proxies) - success_count}")
    
    if success_count > 0:
        print(f"\n🎉 代理池已更新，可以开始分布式投票了!")
    else:
        print(f"\n⚠️ 没有成功添加任何代理，请检查配置")

if __name__ == "__main__":
    main()
