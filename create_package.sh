#!/bin/bash

# 创建项目打包脚本
echo "🚀 创建分布式投票系统打包文件..."

# 创建打包目录
mkdir -p voting_system_package

# 复制核心文件
echo "📁 复制核心文件..."
cp manual_proxy_voter.py voting_system_package/
cp distributed_voter.py voting_system_package/
cp universal_voter.py voting_system_package/
cp integrate_bright_data.py voting_system_package/
cp requirements.txt voting_system_package/
cp README_PERSONAL.md voting_system_package/

# 复制代理池
echo "📁 复制代理池..."
cp -r proxy_pool voting_system_package/

# 复制证书文件
echo "📁 复制证书文件..."
cp brightdata-ca.crt voting_system_package/ 2>/dev/null || echo "⚠️ 证书文件不存在"

# 复制扩展文件
echo "📁 复制扩展文件..."
cp proxy_auth_extension.zip voting_system_package/ 2>/dev/null || echo "⚠️ 扩展文件不存在"

# 创建启动脚本
echo "📁 创建启动脚本..."
cat > voting_system_package/start_manual.sh << 'EOF'
#!/bin/bash
echo "🚀 启动手动代理投票系统..."
python3 manual_proxy_voter.py
EOF

cat > voting_system_package/start_distributed.sh << 'EOF'
#!/bin/bash
echo "🚀 启动分布式投票系统..."
echo "请确保Redis和代理池服务正在运行"
python3 distributed_voter.py
EOF

# 设置执行权限
chmod +x voting_system_package/start_manual.sh
chmod +x voting_system_package/start_distributed.sh

# 创建压缩包
echo "📦 创建压缩包..."
cd voting_system_package
zip -r ../voting_system_package.zip . -x "*.pyc" "__pycache__/*" "*.log" "*.txt"
cd ..

# 显示结果
echo "✅ 打包完成!"
echo "📁 打包目录: voting_system_package/"
echo "📦 压缩包: voting_system_package.zip"
echo ""
echo "📋 包含文件:"
ls -la voting_system_package/

echo ""
echo "🎯 使用方法:"
echo "1. 解压 voting_system_package.zip 到个人电脑"
echo "2. 安装依赖: pip install -r requirements.txt"
echo "3. 运行: python3 manual_proxy_voter.py"
