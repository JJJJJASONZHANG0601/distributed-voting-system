#!/usr/bin/env python3
"""
通用投票脚本
支持代理池和批量投票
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
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, NoSuchElementException, UnexpectedAlertPresentException
from webdriver_manager.chrome import ChromeDriverManager
import re
from datetime import datetime
import os
import requests

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('universal_vote_log.txt'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class UniversalVoter:
    def __init__(self, total_votes=100):
        self.vote_url = "http://www.asiastar-tv.com/vote/Vote_Show.asp?InfoId=54a50a53&ClassId=33&Topid=0"
        self.total_votes = total_votes
        self.driver = None
        self.successful_votes = 0
        self.failed_votes = 0
        self.start_time = None
        self.proxies = []
        self.current_proxy_index = 0
        self.ip_limited = False
        
    def get_current_ip(self):
        """获取当前IP地址"""
        try:
            response = requests.get("https://api.ipify.org", timeout=10)
            if response.status_code == 200:
                current_ip = response.text.strip()
                logger.info(f"✅ 当前IP: {current_ip}")
                return current_ip
            else:
                logger.warning("⚠️ 无法获取当前IP")
                return None
        except Exception as e:
            logger.warning(f"⚠️ 获取IP失败: {e}")
            return None
        
    def setup_driver(self):
        """设置Chrome浏览器（直连模式）"""
        try:
            chrome_options = Options()
            
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            logger.info("🌐 使用直连模式")
            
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
                "profile.managed_default_content_settings.images": 2,  # 禁用图片
                "profile.managed_default_content_settings.stylesheets": 2,  # 禁用CSS
                "profile.managed_default_content_settings.javascript": 2,  # 禁用JS
                "profile.managed_default_content_settings.plugins": 2,  # 禁用插件
                "profile.managed_default_content_settings.popups": 2,  # 禁用弹窗
                "profile.managed_default_content_settings.geolocation": 2,  # 禁用地理位置
                "profile.managed_default_content_settings.media_stream": 2,  # 禁用媒体流
                "profile.default_content_setting_values.notifications": 2,  # 禁用通知
                "profile.default_content_setting_values.camera": 2,  # 禁用摄像头
                "profile.default_content_setting_values.microphone": 2,  # 禁用麦克风
            }
            chrome_options.add_experimental_option("prefs", prefs)
            
            # 额外的性能优化参数
            chrome_options.add_argument("--disable-images")
            chrome_options.add_argument("--disable-javascript")
            chrome_options.add_argument("--disable-plugins")
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-css")
            chrome_options.add_argument("--disable-web-security")
            chrome_options.add_argument("--disable-features=VizDisplayCompositor")
            chrome_options.add_argument("--disable-background-timer-throttling")
            chrome_options.add_argument("--disable-renderer-backgrounding")
            chrome_options.add_argument("--disable-backgrounding-occluded-windows")
            chrome_options.add_argument("--disable-ipc-flooding-protection")
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.driver.implicitly_wait(10)
            
            logger.info("✅ Chrome浏览器启动成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ Chrome浏览器启动失败: {e}")
            return False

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

    def single_vote(self, vote_id):
        """执行单次投票"""
        try:
            logger.info(f"🎯 开始投票 #{vote_id}")
            
            # 1. 访问投票页面
            self.driver.get(self.vote_url)
            time.sleep(2.5)  # 增加等待时间，避免防御机制
            
            # 检查是否有IP限制提示
            try:
                alert = self.driver.switch_to.alert
                alert_text = alert.text
                if "IP" in alert_text and "24h" in alert_text:
                    logger.warning(f"⚠️ 检测到IP限制: {alert_text}")
                    self.ip_limited = True
                    alert.accept()
                    return False
                alert.accept()
            except:
                pass
            
            # 2. 查找并点击投票按钮
            try:
                WebDriverWait(self.driver, 15).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='VoteRadio.asp']"))
                )
                
                vote_button = self.driver.find_element(By.CSS_SELECTOR, "a[href*='VoteRadio.asp']")
                
                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", vote_button)
                time.sleep(1)  # 增加等待时间
                
                ActionChains(self.driver).move_to_element(vote_button).perform()
                time.sleep(0.8)  # 增加等待时间
                
                time.sleep(0.5)  # 增加等待时间
                
                self.driver.execute_script("arguments[0].click();", vote_button)
                logger.info("✅ 点击投票按钮成功")
                
            except TimeoutException:
                logger.error("❌ 未找到投票按钮，可能页面未完全加载")
                return False
            except Exception as e:
                logger.error(f"❌ 点击投票按钮出错: {e}")
                return False
            
            # 3. 等待验证码弹窗出现
            time.sleep(3.5)  # 增加等待时间，确保iframe正常弹出
            
            # 检查是否跳转到Radioivote.asp页面
            current_url = self.driver.current_url
            logger.info(f"🔍 当前URL: {current_url}")
            
            if "Radioivote.asp" in current_url:
                logger.info("🔄 检测到页面跳转到Radioivote.asp，需要返回主页面")
                # 返回主页面
                self.driver.get(self.vote_url)
                time.sleep(2)
                # 重新点击投票按钮
                vote_button = self.driver.find_element(By.CSS_SELECTOR, "a[href*='VoteRadio.asp']")
                self.driver.execute_script("arguments[0].click();", vote_button)
                logger.info("✅ 重新点击投票按钮")
                time.sleep(3.5)  # 等待iframe出现
            
            # 检查是否有iframe
            iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            logger.info(f"🔍 发现 {len(iframes)} 个iframe")
            
            # 4. 查找验证码输入框 (增加重试机制)
            captcha_input = None
            max_retries = 3
            
            for retry in range(max_retries):
                try:
                    if iframes:
                        self.driver.switch_to.frame(iframes[0])
                        captcha_input = WebDriverWait(self.driver, 8).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='text']"))
                        )
                        logger.info("✅ 在iframe中找到验证码输入框")
                        break
                    else:
                        logger.error("❌ 未找到iframe")
                        return False
                        
                except TimeoutException:
                    logger.warning(f"⚠️ 第{retry+1}次尝试：iframe中未找到验证码输入框")
                    self.driver.switch_to.default_content()
                    if retry < max_retries - 1:
                        # 尝试关闭iframe并重新投票
                        logger.info("🔄 尝试关闭iframe并重新投票...")
                        try:
                            # 查找并点击右上角的close按钮
                            close_button = None
                            
                            # 优先使用XPath方法（测试证明有效）
                            try:
                                close_button = self.driver.find_element(By.XPATH, "//a[contains(text(), 'Close')]")
                                logger.info("✅ 通过XPath找到Close按钮")
                            except:
                                try:
                                    close_button = self.driver.find_element(By.XPATH, "//a[contains(text(), 'X')]")
                                    logger.info("✅ 通过XPath找到X按钮")
                                except:
                                    try:
                                        close_button = self.driver.find_element(By.CSS_SELECTOR, "a[href='javascript:void(0)']")
                                        logger.info("✅ 通过href找到close按钮")
                                    except:
                                        logger.warning("⚠️ 未找到任何close按钮")
                            
                            if close_button:
                                self.driver.execute_script("arguments[0].click();", close_button)
                                logger.info("✅ 点击close按钮关闭iframe")
                            else:
                                logger.warning("⚠️ 未找到close按钮，尝试按ESC键")
                                from selenium.webdriver.common.keys import Keys
                                self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                            time.sleep(1)
                            
                            # 重新点击投票按钮
                            vote_button = self.driver.find_element(By.CSS_SELECTOR, "a[href*='VoteRadio.asp']")
                            self.driver.execute_script("arguments[0].click();", vote_button)
                            logger.info("✅ 重新点击投票按钮")
                            
                            # 等待iframe重新出现
                            time.sleep(3)
                            iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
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
                    self.driver.switch_to.default_content()
                    if retry < max_retries - 1:
                        self.human_like_delay(2, 3)
                        continue
            
            if not captcha_input:
                logger.error("❌ 多次尝试后仍未找到验证码输入框")
                return False
                
            # 5. 解析验证码
            page_text = self.driver.page_source
            captcha_answer = self.solve_math_captcha(page_text)
            
            if not captcha_answer:
                logger.error("❌ 无法解析验证码")
                return False
            
            # 6. 输入验证码答案
            logger.info(f"⌨️ 输入验证码答案: {captcha_answer}")
            self.human_like_typing(captcha_input, captcha_answer)
            time.sleep(1)  # 增加等待时间
            
            # 7. 查找并点击提交按钮
            try:
                submit_button = self.driver.find_element(By.CSS_SELECTOR, "input[type='submit']")
                self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", submit_button)
                time.sleep(0.5)  # 增加等待时间
                
                ActionChains(self.driver).move_to_element(submit_button).perform()
                time.sleep(0.3)  # 增加等待时间
                
                self.driver.execute_script("arguments[0].click();", submit_button)
                logger.info("✅ 点击提交按钮成功")
                
            except NoSuchElementException:
                logger.error("❌ 未找到提交按钮")
                return False
            
            # 8. 等待提交结果
            time.sleep(3)  # 增加等待时间
            
            # 9. 检查投票结果
            try:
                alert = self.driver.switch_to.alert
                alert_text = alert.text
                logger.info(f"📢 收到提示框: {alert_text}")
                
                # IP限制，立刻结束
                if "IP" in alert_text and "24h" in alert_text:
                    logger.warning(f"⛔ 本机IP已达上限: {alert_text}")
                    self.ip_limited = True
                    alert.accept()
                    return False

                if any(keyword in alert_text.lower() for keyword in ['success', 'thank', '成功', '投票成功', '感谢']):
                    logger.info("✅ 投票成功!")
                    alert.accept()
                    return True
                else:
                    logger.warning(f"⚠️ 未知提示框: {alert_text}")
                    alert.accept()
                    return False
                    
            except Exception:
                page_text = self.driver.page_source.lower()
                if any(keyword in page_text for keyword in ['success', 'thank', '成功', '投票成功', '感谢', '防刷新', '自动跳转']):
                    logger.info("✅ 投票成功!")
                    return True
                else:
                    logger.warning("⚠️ 投票可能失败")
                    return False
                    
        except UnexpectedAlertPresentException as e:
            logger.error(f"❌ 投票过程出错 (Alert): {e.alert_text}")
            return False
        except Exception as e:
            logger.error(f"❌ 投票过程出错: {e}")
            return False
        finally:
            self.driver.switch_to.default_content() # 确保回到主内容
    
    def run_voting(self):
        """运行投票"""
        logger.info(f"🎯 开始投票，目标: {self.total_votes} 票")
        
        # 显示当前IP
        current_ip = self.get_current_ip()
        
        self.start_time = datetime.now()
        
        # 启动浏览器
        if not self.setup_driver():
            logger.error("❌ 浏览器启动失败")
            return
        
        for i in range(1, self.total_votes + 1):
            try:
                logger.info(f"🌐 使用直连模式 (IP: {current_ip})")
                
                success = self.single_vote(i)
                if self.ip_limited:
                    logger.warning("⛔ 检测到IP限制，提前结束任务")
                    break
                
                if success:
                    self.successful_votes += 1
                    logger.info(f"✅ 第 {i} 票成功! 总成功: {self.successful_votes}")
                else:
                    self.failed_votes += 1
                    logger.warning(f"❌ 第 {i} 票失败! 总失败: {self.failed_votes}")
                
                # 投票间隔 (平衡优化，避免触发防御机制)
                if i < self.total_votes:
                    delay = random.uniform(5, 8)  # 适中的延迟
                    logger.info(f"⏳ 等待 {delay:.1f} 秒...")
                    time.sleep(delay)
                
                # 每5票显示一次进度
                if i % 5 == 0:
                    progress = (i / self.total_votes) * 100
                    success_rate = (self.successful_votes / i) * 100
                    elapsed = datetime.now() - self.start_time
                    estimated_total = elapsed * (self.total_votes / i) if i > 0 else elapsed
                    remaining = estimated_total - elapsed
                    
                    logger.info(f"📈 进度: {progress:.1f}% ({i}/{self.total_votes})")
                    logger.info(f"📊 成功率: {success_rate:.2f}%")
                    logger.info(f"⏱️ 已用时间: {elapsed}, 预计剩余: {remaining}")
                
            except KeyboardInterrupt:
                logger.info("⏹️ 用户中断投票")
                break
            except Exception as e:
                logger.error(f"❌ 第 {i} 票出错: {e}")
                self.failed_votes += 1
        
        # 最终统计
        total_time = datetime.now() - self.start_time
        success_rate = (self.successful_votes / self.total_votes) * 100 if self.total_votes > 0 else 0
        
        logger.info(f"🏁 投票完成!")
        logger.info(f"📊 总票数: {self.total_votes}")
        logger.info(f"✅ 成功: {self.successful_votes}")
        logger.info(f"❌ 失败: {self.failed_votes}")
        logger.info(f"📈 成功率: {success_rate:.2f}%")
        logger.info(f"⏱️ 总用时: {total_time}")
        logger.info(f"⚡ 平均速度: {self.total_votes / total_time.total_seconds() * 60:.1f} 票/分钟")
        
        return self.successful_votes, self.failed_votes
    
    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            logger.info("🔚 浏览器已关闭")

def main():
    print("🎯 直连投票脚本 (支持VPN)")
    print("=" * 60)
    
    # 1. 显示当前IP
    voter = UniversalVoter()
    current_ip = voter.get_current_ip()
    
    print(f"\n📊 当前网络状态:")
    print(f"   当前IP: {current_ip}")
    print(f"   模式: 直连 (建议使用VPN)")
    print(f"   建议: 连接VPN后运行此脚本")
    
    # 2. 获取投票数量
    while True:
        try:
            total_votes = int(input(f"\n请输入投票数量: "))
            if total_votes <= 0:
                print("❌ 投票数量必须大于0")
                continue
            break
        except ValueError:
            print("❌ 请输入有效的数字")
    
    # 3. 显示最终配置
    print(f"\n📊 最终配置:")
    print(f"   投票数量: {total_votes}")
    print(f"   当前IP: {current_ip}")
    print(f"   模式: 直连")
    print(f"   预计时间: {total_votes * 4 / 60:.1f} 分钟")
    print(f"   预计成功率: 70-80%")
    print(f"   优化: 禁用图片/JS/CSS，平衡速度与稳定性，每票间隔5-8秒")
    
    confirm = input(f"\n确认开始 {total_votes} 票投票? (y/n): ").lower()
    if confirm != 'y':
        print("❌ 取消投票")
        return
    
    # 4. 设置投票数量
    voter.total_votes = total_votes
    
    try:
        # 5. 开始投票
        success, failed = voter.run_voting()
        
        print(f"\n🎉 投票完成!")
        print(f"✅ 成功: {success}")
        print(f"❌ 失败: {failed}")
        print(f"📈 成功率: {(success / total_votes) * 100:.2f}%")
        
    except KeyboardInterrupt:
        print("\n⏹️ 用户中断投票")
    except Exception as e:
        print(f"\n❌ 投票过程出错: {e}")
    finally:
        # 关闭浏览器
        voter.close()

if __name__ == "__main__":
    main()
