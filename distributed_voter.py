#!/usr/bin/env python3
"""
分布式投票系统
基于proxy_pool实现多IP分布式投票
"""

import time
import random
import logging
import requests
import threading
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, NoSuchElementException, UnexpectedAlertPresentException
from webdriver_manager.chrome import ChromeDriverManager
import re
from datetime import datetime, timedelta
import os
import json
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
import queue

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('distributed_vote_log.txt'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DistributedVoter:
    def __init__(self, proxy_pool_url="http://127.0.0.1:5010", total_votes=100, max_workers=5):
        self.vote_url = "http://www.asiastar-tv.com/vote/Vote_Show.asp?InfoId=54a50a53&ClassId=33&Topid=0"
        self.proxy_pool_url = proxy_pool_url
        self.total_votes = total_votes
        self.max_workers = max_workers
        self.successful_votes = 0
        self.failed_votes = 0
        self.start_time = None
    
    def create_proxy_auth_extension(self):
        """创建代理认证扩展"""
        import zipfile
        
        manifest_json = """
{
    "version": "1.0.0",
    "manifest_version": 2,
    "name": "Proxy Auth",
    "permissions": [
        "proxy",
        "tabs",
        "unlimitedStorage",
        "storage",
        "<all_urls>",
        "webRequest",
        "webRequestBlocking"
    ],
    "background": {
        "scripts": ["background.js"]
    },
    "minimum_chrome_version": "22.0.0"
}
        """

        background_js = """
var config = {
    mode: "fixed_servers",
    rules: {
        singleProxy: {
            scheme: "http",
            host: "brd.superproxy.io",
            port: parseInt(33335)
        },
        bypassList: ["localhost"]
    }
};

chrome.proxy.settings.set({value: config, scope: "regular"}, function() {});

function callbackFn(details) {
    return {
        authCredentials: {
            username: "brd-customer-hl_7c7f60c2-zone-residential_proxy1_ca",
            password: "eep5lrn7mbm2"
        }
    };
}

chrome.webRequest.onAuthRequired.addListener(
    callbackFn,
    {urls: ["<all_urls>"]},
    ['blocking']
);
        """

        with zipfile.ZipFile("proxy_auth_extension.zip", 'w') as zp:
            zp.writestr("manifest.json", manifest_json)
            zp.writestr("background.js", background_js)
        self.proxy_queue = queue.Queue()
        self.results = []
        self.lock = threading.Lock()
        
    def get_proxy_from_pool(self):
        """从代理池获取代理"""
        try:
            response = requests.get(f"{self.proxy_pool_url}/get/", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('proxy'):
                    proxy = data['proxy']
                    logger.info(f"✅ 获取代理: {proxy}")
                    return proxy
                else:
                    logger.warning("⚠️ 代理池无可用代理")
                    return None
            else:
                logger.warning(f"⚠️ 获取代理失败: {response.status_code}")
                return None
        except Exception as e:
            logger.warning(f"⚠️ 获取代理异常: {e}")
            return None
    
    def delete_proxy_from_pool(self, proxy):
        """从代理池删除代理"""
        try:
            response = requests.get(f"{self.proxy_pool_url}/delete/?proxy={proxy}", timeout=5)
            if response.status_code == 200:
                logger.info(f"✅ 删除代理: {proxy}")
            else:
                logger.warning(f"⚠️ 删除代理失败: {response.status_code}")
        except Exception as e:
            logger.warning(f"⚠️ 删除代理异常: {e}")
    
    def test_proxy(self, proxy):
        """测试代理是否可用"""
        try:
            if "brd.superproxy.io" in proxy:
                # Bright Data代理需要认证和SSL证书
                proxies = {
                    'http': f'http://brd-customer-hl_7c7f60c2-zone-residential_proxy1_ca:eep5lrn7mbm2@{proxy}',
                    'https': f'http://brd-customer-hl_7c7f60c2-zone-residential_proxy1_ca:eep5lrn7mbm2@{proxy}'
                }
                cert_path = "/Users/jason.zhang/Downloads/brightdata_proxy_ca/New SSL certifcate - MUST BE USED WITH PORT 33335/BrightData SSL certificate (port 33335).crt"
                response = requests.get("https://api.ipify.org", proxies=proxies, timeout=10, verify=cert_path)
            else:
                # 普通代理
                proxies = {
                    'http': f'http://{proxy}',
                    'https': f'http://{proxy}'
                }
                response = requests.get("https://api.ipify.org", proxies=proxies, timeout=10)
            
            if response.status_code == 200:
                ip = response.text.strip()
                logger.info(f"✅ 代理测试成功: {proxy} -> {ip}")
                return True, ip
            else:
                logger.warning(f"⚠️ 代理测试失败: {proxy}")
                return False, None
        except Exception as e:
            logger.warning(f"⚠️ 代理测试异常: {proxy} - {e}")
            return False, None
    
    def setup_driver_with_proxy(self, proxy):
        """设置带代理的Chrome浏览器"""
        try:
            chrome_options = Options()
            
            # 基础设置
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # 代理设置
            if "brd.superproxy.io" in proxy:
                # Bright Data代理 - 使用基本代理设置，通过扩展处理认证
                chrome_options.add_argument(f'--proxy-server=http://{proxy}')
                # 创建代理认证扩展
                self.create_proxy_auth_extension()
                extension_path = os.path.abspath("proxy_auth_extension.zip")
                if os.path.exists(extension_path):
                    chrome_options.add_extension(extension_path)
                    logger.info("✅ 已加载代理认证扩展")
            else:
                chrome_options.add_argument(f'--proxy-server=http://{proxy}')
            
            # 模拟真实用户
            user_agents = [
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            ]
            chrome_options.add_argument(f'--user-agent={random.choice(user_agents)}')
            chrome_options.add_argument('--accept-lang=en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7')
            
            # 禁用图片、CSS、JS等加载以提高速度
            prefs = {
                "profile.managed_default_content_settings.images": 2,
                "profile.managed_default_content_settings.stylesheets": 2,
                "profile.managed_default_content_settings.javascript": 2,
                "profile.managed_default_content_settings.plugins": 2,
                "profile.managed_default_content_settings.popups": 2,
                "profile.managed_default_content_settings.geolocation": 2,
                "profile.managed_default_content_settings.media_stream": 2,
                "profile.default_content_setting_values.notifications": 2,
                "profile.default_content_setting_values.camera": 2,
                "profile.default_content_setting_values.microphone": 2,
            }
            chrome_options.add_experimental_option("prefs", prefs)
            
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            driver.implicitly_wait(10)
            
            logger.info(f"✅ 代理浏览器启动成功: {proxy}")
            return driver
            
        except Exception as e:
            logger.error(f"❌ 代理浏览器启动失败: {proxy} - {e}")
            return None

    def solve_math_captcha(self, text):
        """解析数学验证码"""
        patterns = [
            r'(\d+)\s*\+\s*(\d+)\s*=\s*\?',  # 12+8=?
            r'(\d+)\s*-\s*(\d+)\s*=\s*\?',   # 12-8=?
            r'(\d+)\s*\*\s*(\d+)\s*=\s*\?',  # 12*8=?
            r'(\d+)\s*/\s*(\d+)\s*=\s*\?',   # 12/8=?
            r'(\d+)\s*\+\s*(\d+)\s*=',       # 12+8=
            r'(\d+)\s*-\s*(\d+)\s*=',        # 12-8=
            r'(\d+)\s*\*\s*(\d+)\s*=',       # 12*8=
            r'(\d+)\s*/\s*(\d+)\s*=',        # 12/8=
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                num1, num2 = int(match.group(1)), int(match.group(2))
                
                if '+' in match.group(0):
                    answer = num1 + num2
                    operator = '+'
                elif '-' in match.group(0):
                    answer = num1 - num2
                    operator = '-'
                elif '*' in match.group(0):
                    answer = num1 * num2
                    operator = '*'
                elif '/' in match.group(0):
                    answer = num1 / num2
                    operator = '/'
                else:
                    continue
                
                logger.info(f"🧮 解析验证码: {num1} {operator} {num2} = {answer}")
                return str(answer)
        
        logger.warning("❌ 未找到数学验证码")
        return None

    def human_like_delay(self, min_seconds=1, max_seconds=3):
        """模拟人类操作延迟"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)

    def human_like_typing(self, element, text):
        """模拟人类打字"""
        element.clear()
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))

    def single_vote_with_proxy(self, vote_id, proxy):
        """使用代理执行单次投票"""
        driver = None
        try:
            logger.info(f"🎯 开始分布式投票 #{vote_id} (代理: {proxy})")
            
            # 测试代理
            is_valid, proxy_ip = self.test_proxy(proxy)
            if not is_valid:
                logger.warning(f"⚠️ 代理无效: {proxy}")
                return False, f"代理无效: {proxy}"
            
            # 设置浏览器
            driver = self.setup_driver_with_proxy(proxy)
            if not driver:
                return False, f"浏览器启动失败: {proxy}"
            
            # 1. 访问投票页面
            driver.get(self.vote_url)
            time.sleep(5)  # 给扩展时间处理代理认证
            
            # 检查是否有IP限制提示
            try:
                alert = driver.switch_to.alert
                alert_text = alert.text
                if "IP" in alert_text and "24h" in alert_text:
                    logger.warning(f"⚠️ 检测到IP限制: {alert_text}")
                    alert.accept()
                    return False, f"IP限制: {proxy_ip}"
                alert.accept()
            except:
                pass
            
            # 2. 查找并点击投票按钮
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='VoteRadio.asp']"))
                )
                
                vote_button = driver.find_element(By.CSS_SELECTOR, "a[href*='VoteRadio.asp']")
                
                driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", vote_button)
                time.sleep(1)
                
                ActionChains(driver).move_to_element(vote_button).perform()
                time.sleep(0.8)
                
                time.sleep(0.5)
                
                driver.execute_script("arguments[0].click();", vote_button)
                logger.info("✅ 点击投票按钮成功")
                
            except TimeoutException:
                logger.error("❌ 未找到投票按钮，可能页面未完全加载")
                return False, "未找到投票按钮"
            except Exception as e:
                logger.error(f"❌ 点击投票按钮出错: {e}")
                return False, f"点击出错: {e}"
            
            # 3. 等待验证码弹窗出现
            time.sleep(3.5)
            
            # 检查是否跳转到Radioivote.asp页面
            current_url = driver.current_url
            logger.info(f"🔍 当前URL: {current_url}")
            
            if "Radioivote.asp" in current_url:
                logger.info("🔄 检测到页面跳转到Radioivote.asp，需要返回主页面")
                driver.get(self.vote_url)
                time.sleep(2)
                vote_button = driver.find_element(By.CSS_SELECTOR, "a[href*='VoteRadio.asp']")
                driver.execute_script("arguments[0].click();", vote_button)
                logger.info("✅ 重新点击投票按钮")
                time.sleep(3.5)
            
            # 检查是否有iframe
            iframes = driver.find_elements(By.TAG_NAME, "iframe")
            logger.info(f"🔍 发现 {len(iframes)} 个iframe")
            
            # 4. 查找验证码输入框
            captcha_input = None
            max_retries = 3
            
            for retry in range(max_retries):
                try:
                    if iframes:
                        driver.switch_to.frame(iframes[0])
                        captcha_input = WebDriverWait(driver, 8).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='text']"))
                        )
                        logger.info("✅ 在iframe中找到验证码输入框")
                        break
                    else:
                        logger.error("❌ 未找到iframe")
                        return False, "未找到iframe"
                        
                except TimeoutException:
                    logger.warning(f"⚠️ 第{retry+1}次尝试：iframe中未找到验证码输入框")
                    driver.switch_to.default_content()
                    if retry < max_retries - 1:
                        logger.info("🔄 尝试关闭iframe并重新投票...")
                        try:
                            close_button = None
                            
                            try:
                                close_button = driver.find_element(By.XPATH, "//a[contains(text(), 'Close')]")
                                logger.info("✅ 通过XPath找到Close按钮")
                            except:
                                try:
                                    close_button = driver.find_element(By.XPATH, "//a[contains(text(), 'X')]")
                                    logger.info("✅ 通过XPath找到X按钮")
                                except:
                                    try:
                                        close_button = driver.find_element(By.CSS_SELECTOR, "a[href='javascript:void(0)']")
                                        logger.info("✅ 通过href找到close按钮")
                                    except:
                                        logger.warning("⚠️ 未找到任何close按钮")
                            
                            if close_button:
                                driver.execute_script("arguments[0].click();", close_button)
                                logger.info("✅ 点击close按钮关闭iframe")
                            else:
                                logger.warning("⚠️ 未找到close按钮，尝试按ESC键")
                                from selenium.webdriver.common.keys import Keys
                                driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                            time.sleep(1)
                            
                            vote_button = driver.find_element(By.CSS_SELECTOR, "a[href*='VoteRadio.asp']")
                            driver.execute_script("arguments[0].click();", vote_button)
                            logger.info("✅ 重新点击投票按钮")
                            
                            time.sleep(3)
                            iframes = driver.find_elements(By.TAG_NAME, "iframe")
                            logger.info(f"🔍 重新检查iframe，发现 {len(iframes)} 个")
                            
                        except Exception as e:
                            logger.warning(f"⚠️ 关闭iframe失败: {e}")
                            self.human_like_delay(2, 3)
                            continue
                    else:
                        self.human_like_delay(2, 3)
                        continue
                except Exception as e:
                    logger.warning(f"⚠️ 第{retry+1}次尝试：检查iframe失败: {e}")
                    driver.switch_to.default_content()
                    if retry < max_retries - 1:
                        self.human_like_delay(2, 3)
                        continue
            
            if not captcha_input:
                logger.error("❌ 多次尝试后仍未找到验证码输入框")
                return False, "未找到验证码输入框"
                
            # 5. 解析验证码
            page_text = driver.page_source
            captcha_answer = self.solve_math_captcha(page_text)
            
            if not captcha_answer:
                logger.error("❌ 无法解析验证码")
                return False, "无法解析验证码"
            
            # 6. 输入验证码答案
            logger.info(f"⌨️ 输入验证码答案: {captcha_answer}")
            self.human_like_typing(captcha_input, captcha_answer)
            time.sleep(1)
            
            # 7. 查找并点击提交按钮
            try:
                submit_button = driver.find_element(By.CSS_SELECTOR, "input[type='submit']")
                driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", submit_button)
                time.sleep(0.5)
                
                ActionChains(driver).move_to_element(submit_button).perform()
                time.sleep(0.3)
                
                driver.execute_script("arguments[0].click();", submit_button)
                logger.info("✅ 点击提交按钮成功")
                
            except NoSuchElementException:
                logger.error("❌ 未找到提交按钮")
                return False, "未找到提交按钮"
            
            # 8. 等待提交结果
            time.sleep(3)
            
            # 9. 检查投票结果
            try:
                alert = driver.switch_to.alert
                alert_text = alert.text
                logger.info(f"📢 收到提示框: {alert_text}")
                
                # IP限制，立刻结束
                if "IP" in alert_text and "24h" in alert_text:
                    logger.warning(f"⛔ 本机IP已达上限: {alert_text}")
                    alert.accept()
                    return False, f"IP限制: {proxy_ip}"

                if any(keyword in alert_text.lower() for keyword in ['success', 'thank', '成功', '投票成功', '感谢']):
                    logger.info("✅ 投票成功!")
                    alert.accept()
                    return True, f"投票成功: {proxy_ip}"
                else:
                    logger.warning(f"⚠️ 未知提示框: {alert_text}")
                    alert.accept()
                    return False, f"未知提示: {alert_text}"
                    
            except Exception:
                page_text = driver.page_source.lower()
                if any(keyword in page_text for keyword in ['success', 'thank', '成功', '投票成功', '感谢', '防刷新', '自动跳转']):
                    logger.info("✅ 投票成功!")
                    return True, f"投票成功: {proxy_ip}"
                else:
                    logger.warning("⚠️ 投票可能失败")
                    return False, f"投票失败: {proxy_ip}"
                    
        except UnexpectedAlertPresentException as e:
            logger.error(f"❌ 投票过程出错 (Alert): {e.alert_text}")
            return False, f"Alert错误: {e.alert_text}"
        except Exception as e:
            logger.error(f"❌ 投票过程出错: {e}")
            return False, f"投票错误: {e}"
        finally:
            if driver:
                driver.quit()
            driver.switch_to.default_content() if driver else None

    def worker_thread(self, vote_id):
        """工作线程"""
        try:
            # 获取代理
            proxy = self.get_proxy_from_pool()
            if not proxy:
                logger.warning(f"⚠️ 无法获取代理，跳过投票 #{vote_id}")
                return
            
            # 执行投票
            success, result = self.single_vote_with_proxy(vote_id, proxy)
            
            # 更新统计
            with self.lock:
                if success:
                    self.successful_votes += 1
                    logger.info(f"✅ 第 {vote_id} 票成功! 总成功: {self.successful_votes}")
                else:
                    self.failed_votes += 1
                    logger.warning(f"❌ 第 {vote_id} 票失败! 总失败: {self.failed_votes}")
                
                self.results.append({
                    "vote_id": vote_id,
                    "proxy": proxy,
                    "success": success,
                    "result": result,
                    "timestamp": datetime.now().isoformat()
                })
            
            # 如果失败，删除代理
            if not success:
                self.delete_proxy_from_pool(proxy)
            
        except Exception as e:
            logger.error(f"❌ 工作线程出错: {e}")

    def run_distributed_voting(self):
        """运行分布式投票"""
        logger.info(f"🚀 开始分布式投票，目标: {self.total_votes} 票，工作线程: {self.max_workers}")
        
        self.start_time = datetime.now()
        
        # 使用线程池执行投票
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            futures = [executor.submit(self.worker_thread, i+1) for i in range(self.total_votes)]
            
            # 等待所有任务完成
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    logger.error(f"❌ 任务执行出错: {e}")
        
        # 最终统计
        total_time = datetime.now() - self.start_time
        success_rate = (self.successful_votes / self.total_votes) * 100 if self.total_votes > 0 else 0
        
        logger.info(f"🏁 分布式投票完成!")
        logger.info(f"📊 总票数: {self.total_votes}")
        logger.info(f"✅ 成功: {self.successful_votes}")
        logger.info(f"❌ 失败: {self.failed_votes}")
        logger.info(f"📈 成功率: {success_rate:.2f}%")
        logger.info(f"⏱️ 总用时: {total_time}")
        logger.info(f"⚡ 平均速度: {self.total_votes / total_time.total_seconds() * 60:.1f} 票/分钟")
        
        # 保存结果
        self.save_results()
        
        return self.successful_votes, self.failed_votes

    def save_results(self):
        """保存投票结果"""
        try:
            with open('distributed_vote_results.json', 'w', encoding='utf-8') as f:
                json.dump(self.results, f, ensure_ascii=False, indent=2)
            logger.info("✅ 投票结果已保存到 distributed_vote_results.json")
        except Exception as e:
            logger.error(f"❌ 保存结果失败: {e}")

def main():
    print("🚀 分布式投票系统")
    print("=" * 60)
    print("⚠️ 此系统使用proxy_pool实现多IP分布式投票")
    print("⚠️ 请确保proxy_pool服务正在运行")
    print("⚠️ 请确保遵守相关法律法规和网站使用条款")
    print("=" * 60)
    
    # 1. 检查proxy_pool服务
    try:
        response = requests.get("http://127.0.0.1:5010/count/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            proxy_count = data.get('count', 0)
            print(f"✅ Proxy Pool服务正常，可用代理: {proxy_count}")
        else:
            print("❌ Proxy Pool服务异常")
            return
    except Exception as e:
        print(f"❌ 无法连接到Proxy Pool服务: {e}")
        print("请先启动proxy_pool服务:")
        print("  python proxyPool.py server")
        return
    
    # 2. 获取配置
    while True:
        try:
            total_votes = int(input(f"\n请输入投票数量: "))
            if total_votes <= 0:
                print("❌ 投票数量必须大于0")
                continue
            break
        except ValueError:
            print("❌ 请输入有效的数字")
    
    while True:
        try:
            max_workers = int(input(f"请输入并发线程数 (建议1-10): "))
            if max_workers <= 0 or max_workers > 20:
                print("❌ 并发线程数应在1-20之间")
                continue
            break
        except ValueError:
            print("❌ 请输入有效的数字")
    
    # 3. 显示最终配置
    print(f"\n📊 最终配置:")
    print(f"   投票数量: {total_votes}")
    print(f"   并发线程: {max_workers}")
    print(f"   代理池: http://127.0.0.1:5010")
    print(f"   预计时间: {total_votes / max_workers * 2 / 60:.1f} 分钟")
    print(f"   预计成功率: 70-90%")
    
    # 自动确认，用于测试
    confirm = 'y'
    print(f"✅ 自动确认开始 {total_votes} 票分布式投票")
    
    # 4. 开始分布式投票
    voter = DistributedVoter(total_votes=total_votes, max_workers=max_workers)
    
    try:
        success, failed = voter.run_distributed_voting()
        
        print(f"\n🎉 分布式投票完成!")
        print(f"✅ 成功: {success}")
        print(f"❌ 失败: {failed}")
        print(f"📈 成功率: {(success / total_votes) * 100:.2f}%")
        
    except KeyboardInterrupt:
        print("\n⏹️ 用户中断投票")
    except Exception as e:
        print(f"\n❌ 投票过程出错: {e}")

if __name__ == "__main__":
    main()
