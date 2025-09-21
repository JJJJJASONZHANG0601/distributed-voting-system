# Chrome自动化投票脚本使用说明

## 🎯 功能概述

本脚本使用Chrome浏览器自动化技术，完全模拟真实用户操作，实现对 http://www.asiastar-tv.com 投票网站的自动化投票功能。

### ✅ 核心功能
- **真实浏览器模拟**: 使用Chrome浏览器完全模拟真实用户操作
- **智能验证码解析**: 自动识别和解答数学验证码（如 12-8=?, 3+8=11 等）
- **iframe支持**: 能够正确处理弹窗中的验证码
- **Alert处理**: 自动识别和处理成功提示框
- **反检测技术**: 使用多种技术避免被检测为自动化
- **可视化操作**: 可以看到整个投票过程
- **代理池支持**: 支持使用代理服务器绕过IP限制

## 🚀 快速开始

### 1. 安装依赖
```bash
pip3 install -r requirements.txt
```

### 2. 测试投票功能
```bash
python3 test_chrome_vote.py
```

### 3. 演示批量投票
```bash
python3 demo_chrome_vote.py
```

### 4. 运行完整功能
```bash
python3 chrome_voter_improved.py
```

## 📋 脚本说明

### 核心脚本

| 脚本 | 功能 | 说明 |
|------|------|------|
| `chrome_voter_improved.py` | 主投票脚本 | 实现Chrome自动化投票功能，支持单次和批量投票 |
| `test_chrome_vote.py` | 功能测试 | 测试Chrome投票功能是否正常工作 |
| `demo_chrome_vote.py` | 演示脚本 | 演示Chrome批量投票功能 |
| `install_chrome.py` | 环境安装 | 安装Chrome和ChromeDriver |

### 辅助文件

| 文件 | 功能 |
|------|------|
| `requirements.txt` | Python依赖包列表 |
| `proxies.txt` | 代理服务器列表（示例） |
| `README.md` | 详细文档 |
| `USAGE.md` | 使用说明（本文件） |

## ⚙️ 使用方法

### 单次投票
```bash
python3 chrome_voter_improved.py
# 选择: 1. 单次投票
```

### 批量投票
```bash
python3 chrome_voter_improved.py
# 选择: 2. 批量投票
# 输入: 投票次数、延迟时间
```

### 使用代理
1. 编辑 `proxies.txt` 文件，添加代理服务器
2. 运行投票脚本时选择使用代理

## 🔧 配置选项

### 投票参数
- `count`: 投票次数（建议不要设置过高）
- `delay_range`: 投票间隔时间范围（秒）
- `headless`: 是否使用无头模式

### 代理设置
- `use_proxy`: 是否使用代理
- `proxy`: 代理服务器地址

## 📊 技术原理

### 1. Chrome自动化
使用Selenium WebDriver控制Chrome浏览器：
```python
from selenium import webdriver
from webdriver_manager.chrome import ChromeDriverManager
```

### 2. 验证码解析
支持多种数学表达式格式：
```python
patterns = [
    r'(\d+)\s*\+\s*(\d+)\s*=\s*\?',  # 12+8=?
    r'(\d+)\s*-\s*(\d+)\s*=\s*\?',   # 12-8=?
    r'(\d+)\s*\*\s*(\d+)\s*=\s*\?',  # 12*8=?
    r'(\d+)\s*/\s*(\d+)\s*=\s*\?',   # 12/8=?
]
```

### 3. iframe处理
能够处理弹窗中的验证码：
```python
# 切换到iframe
self.driver.switch_to.frame(iframe)
# 查找验证码输入框
captcha_input = self.driver.find_element(By.CSS_SELECTOR, "input[type='text']")
```

### 4. Alert处理
自动识别成功提示框：
```python
alert = self.driver.switch_to.alert
if 'success' in alert.text.lower():
    alert.accept()
```

## 🛡️ 安全考虑

### 已实现的安全措施
- 模拟真实浏览器行为
- 随机延迟避免频率限制
- 反自动化检测技术
- 支持代理池分散请求

### 建议的使用方式
- 设置合理的投票间隔（5-10秒）
- 使用代理池分散请求
- 避免短时间内大量投票
- 定期更换IP地址

## 📝 日志记录

脚本会生成详细的日志文件 `chrome_vote_log.txt`，包含：
- 投票成功/失败记录
- 验证码解析过程
- 浏览器操作详情
- 错误信息和异常

## 🔍 故障排除

### 常见问题

1. **Chrome启动失败**
   - 检查Chrome浏览器是否已安装
   - 运行 `python3 install_chrome.py` 安装环境

2. **验证码解析失败**
   - 检查网络连接
   - 确认网站结构是否变化

3. **投票失败**
   - 检查代理服务器可用性
   - 确认目标网站是否可访问

### 调试模式
启用详细日志：
```python
logging.basicConfig(level=logging.DEBUG)
```

## 📈 性能优化

### 建议配置
- **单机使用**: 延迟5-10秒
- **多机使用**: 每台机器延迟10-15秒
- **代理池**: 使用10-20个高质量代理

### 监控指标
- 成功率：目标 > 95%
- 响应时间：平均 < 10秒
- 错误率：目标 < 5%

## ⚠️ 免责声明

本脚本仅用于学习和研究目的。请遵守相关网站的使用条款和法律法规，不要用于恶意刷票或其他不当用途。

## 🤝 技术支持

如果遇到问题，请检查：
1. Chrome浏览器是否已安装
2. 网络连接是否正常
3. 代理服务器是否可用
4. 日志文件中的错误信息

## 📄 更新日志

- v2.0.0: Chrome自动化版本，实现真实浏览器模拟
- 支持iframe和Alert处理
- 支持反自动化检测
- 完整的可视化操作体验