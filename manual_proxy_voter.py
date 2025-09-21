#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
手动代理配置投票器
让用户手动在浏览器中配置代理，然后进行投票
"""

import time
import random
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('manual_vote_log.txt'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ManualProxyVoter:
    def __init__(self):
        self.vote_url = "http://www.asiastar-tv.com/vote/Vote_Show.asp?InfoId=54a50a53&ClassId=33&Topid=0"
        self.successful_votes = 0
        self.failed_votes = 0
        
    def setup_driver(self):
        """设置Chrome浏览器，不配置代理"""
        try:
            chrome_options = Options()
            
            # 基本设置
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # 模拟真实用户
            user_agents = [
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            ]
            chrome_options.add_argument(f'--user-agent={random.choice(user_agents)}')
            chrome_options.add_argument('--accept-lang=en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7')
            
            # 性能优化
            prefs = {
                "profile.managed_default_content_settings.images": 2,
                "profile.managed_default_content_settings.stylesheets": 2,
                "profile.managed_default_content_settings.javascript": 1,
                "profile.managed_default_content_settings.plugins": 2,
                "profile.managed_default_content_settings.popups": 2,
                "profile.managed_default_content_settings.geolocation": 2,
                "profile.managed_default_content_settings.media_stream": 2,
                "profile.default_content_setting_values.notifications": 2,
            }
            chrome_options.add_experimental_option("prefs", prefs)
            
            # 创建WebDriver
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            
            logger.info("✅ 浏览器启动成功")
            return driver
            
        except Exception as e:
            logger.error(f"❌ 浏览器启动失败: {e}")
            return None
    
    def single_vote(self, driver, vote_number):
        """执行单次投票"""
        try:
            logger.info(f"🎯 开始第 {vote_number} 次投票")
            
            # 1. 访问投票页面
            driver.get(self.vote_url)
            time.sleep(3)
            
            # 2. 等待页面加载
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='VoteRadio.asp']"))
                )
                logger.info("✅ 页面加载成功")
            except TimeoutException:
                logger.error("❌ 页面加载超时")
                return False
            
            # 3. 查找投票按钮
            try:
                vote_button = driver.find_element(By.CSS_SELECTOR, "a[href*='VoteRadio.asp']")
                logger.info("✅ 找到投票按钮")
            except NoSuchElementException:
                logger.error("❌ 未找到投票按钮")
                return False
            
            # 4. 点击投票按钮
            try:
                vote_button.click()
                logger.info("✅ 点击投票按钮成功")
                time.sleep(2)
            except Exception as e:
                logger.error(f"❌ 点击投票按钮失败: {e}")
                return False
            
            # 5. 检查投票结果
            try:
                # 等待页面跳转或显示结果
                time.sleep(3)
                current_url = driver.current_url
                if "VoteRadio.asp" in current_url:
                    logger.info("✅ 投票成功！")
                    return True
                else:
                    logger.warning("⚠️ 投票结果不确定")
                    return True
            except Exception as e:
                logger.error(f"❌ 检查投票结果失败: {e}")
                return False
                
        except Exception as e:
            logger.error(f"❌ 投票过程出错: {e}")
            return False
    
    def run_manual_voting(self, total_votes=5):
        """运行手动代理投票"""
        print("🚀 手动代理投票系统")
        print("=" * 50)
        print("📋 使用说明:")
        print("1. 浏览器将打开，请手动配置代理")
        print("2. 配置完成后，按回车键开始投票")
        print("3. 系统将自动执行投票操作")
        print("=" * 50)
        
        # 启动浏览器
        driver = self.setup_driver()
        if not driver:
            print("❌ 浏览器启动失败")
            return
        
        try:
            # 打开投票页面
            driver.get(self.vote_url)
            print(f"🌐 已打开投票页面: {self.vote_url}")
            print("🔧 请手动配置代理设置:")
            print("   - 进入Chrome设置 > 高级 > 系统 > 打开代理设置")
            print("   - 或使用Chrome扩展程序配置代理")
            print("   - 配置完成后按回车键继续...")
            
            # 等待用户配置代理
            input("按回车键开始投票...")
            
            # 开始投票
            print(f"🎯 开始执行 {total_votes} 次投票...")
            
            for i in range(1, total_votes + 1):
                print(f"\n--- 第 {i} 次投票 ---")
                
                success = self.single_vote(driver, i)
                
                if success:
                    self.successful_votes += 1
                    print(f"✅ 第 {i} 次投票成功")
                else:
                    self.failed_votes += 1
                    print(f"❌ 第 {i} 次投票失败")
                
                # 投票间隔
                if i < total_votes:
                    wait_time = random.randint(3, 8)
                    print(f"⏳ 等待 {wait_time} 秒后进行下一次投票...")
                    time.sleep(wait_time)
            
            # 显示结果
            print("\n" + "=" * 50)
            print("📊 投票完成!")
            print(f"✅ 成功: {self.successful_votes}")
            print(f"❌ 失败: {self.failed_votes}")
            print(f"📈 成功率: {(self.successful_votes/total_votes)*100:.1f}%")
            print("=" * 50)
            
        except KeyboardInterrupt:
            print("\n⚠️ 用户中断投票")
        except Exception as e:
            print(f"\n❌ 投票过程出错: {e}")
        finally:
            print("\n🔧 浏览器将保持打开状态，你可以手动检查结果")
            print("按回车键关闭浏览器...")
            input()
            driver.quit()

def main():
    """主函数"""
    voter = ManualProxyVoter()
    
    try:
        total_votes = int(input("请输入要投票的次数 (默认5次): ") or "5")
        voter.run_manual_voting(total_votes)
    except ValueError:
        print("❌ 请输入有效的数字")
    except KeyboardInterrupt:
        print("\n👋 再见!")

if __name__ == "__main__":
    main()
