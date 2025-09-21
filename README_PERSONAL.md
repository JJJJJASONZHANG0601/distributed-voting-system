# 分布式投票系统 - 个人电脑版本

## 🚀 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 运行方式

#### 方式一：手动代理配置（推荐）
```bash
python3 manual_proxy_voter.py
```
- 浏览器会打开，你可以手动配置代理
- 支持Bright Data代理或其他代理服务
- 配置完成后按回车开始投票

#### 方式二：分布式代理池（高级）
```bash
# 1. 启动Redis
redis-server

# 2. 启动代理池服务
cd proxy_pool
python3 proxyPool.py server &

# 3. 添加代理到池中
python3 integrate_bright_data.py

# 4. 运行分布式投票
python3 distributed_voter.py
```

## 📁 文件说明

### 核心文件
- `manual_proxy_voter.py` - 手动代理配置投票器（推荐）
- `distributed_voter.py` - 分布式代理池投票器
- `universal_voter.py` - 原始投票器（无代理）
- `integrate_bright_data.py` - Bright Data代理集成工具

### 配置文件
- `requirements.txt` - Python依赖包
- `proxy_pool/` - 代理池项目文件夹
- `brightdata-ca.crt` - Bright Data SSL证书

### 日志文件
- `manual_vote_log.txt` - 手动投票日志
- `distributed_vote_log.txt` - 分布式投票日志

## 🔧 代理配置

### Bright Data代理
1. 获取代理信息：
   - 主机：brd.superproxy.io
   - 端口：33335
   - 用户名：brd-customer-hl_7c7f60c2-zone-residential_proxy1_ca
   - 密码：eep5lrn7mbm2

2. 配置方法：
   - Chrome设置 > 高级 > 系统 > 打开代理设置
   - 或使用Chrome扩展程序
   - 或使用系统代理设置

### 其他代理
- 支持HTTP/HTTPS代理
- 支持认证代理
- 支持SOCKS代理

## 🎯 使用建议

1. **首次使用**：建议使用 `manual_proxy_voter.py`
2. **批量投票**：使用 `distributed_voter.py` 配合代理池
3. **测试代理**：使用 `integrate_bright_data.py` 测试代理连接

## ⚠️ 注意事项

1. 确保Chrome浏览器已安装
2. 确保网络连接正常
3. 遵守相关法律法规
4. 合理使用代理服务

## 🐛 故障排除

### 常见问题
1. **浏览器启动失败**：检查Chrome安装和权限
2. **代理连接失败**：检查代理配置和网络
3. **页面加载超时**：检查网络连接和代理状态
4. **投票按钮未找到**：检查页面加载是否完整

### 日志查看
- 查看对应的日志文件了解详细错误信息
- 日志文件会记录每次投票的详细过程

## 📞 技术支持

如有问题，请检查：
1. 日志文件中的错误信息
2. 网络连接状态
3. 代理服务状态
4. Chrome浏览器版本
