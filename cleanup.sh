#!/bin/bash

echo "🧹 开始清理项目..."

# 1. 创建 .gitignore
cat > .gitignore << 'EOF'
# API Keys & Secrets
config/config.yaml
cdp_api_key.json
*.pem
*.key
.env

# Data files
*.csv
*.json
!requirements.txt
!package.json
!config.example.yaml

# Logs
logs/
*.log

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
.pytest_cache/

# IDE
.vscode/
.idea/
*.swp
*.swo
.DS_Store

# Mac
.DS_Store

# Temporary files
temp/
tmp/
*.tmp
price_chart.png
optimization_results.json
historical_data.csv
backtest_report_*.json
EOF

echo "✅ .gitignore 创建完成"

# 2. 创建 config.example.yaml
mkdir -p config
cat > config/config.example.yaml << 'EOF'
# 加密货币量化交易系统配置示例

exchange:
  name: coinbase
  api_key_name: "YOUR_COINBASE_API_KEY_NAME"
  private_key: |
    -----BEGIN EC PRIVATE KEY-----
    YOUR_PRIVATE_KEY_CONTENT_HERE
    -----END EC PRIVATE KEY-----
  portfolio_id: "default"

openai:
  api_key: "YOUR_OPENAI_API_KEY"
  model: "gpt-4o-mini"
  temperature: 0.7
  max_tokens: 500

trading:
  symbols:
    BTC-USD:
      enabled: true
      allocation: 0.60
    ETH-USD:
      enabled: true
      allocation: 0.40
  
  risk:
    position_size: 0.20
    stop_loss_pct: 0.04
    take_profit_pct: 0.08
    max_daily_trades: 3
    max_daily_loss_pct: 0.08
    min_trade_amount: 20
  
  schedule:
    enabled: true
    start_hour: 0
    end_hour: 23
    timezone: "America/New_York"

logging:
  level: "INFO"
  log_to_file: true
  log_file: "./logs/trading.log"
EOF

echo "✅ config.example.yaml 创建完成"

# 3. 删除临时文件
echo "🗑️  删除临时文件..."
rm -f historical_data.csv
rm -f price_chart.png
rm -f optimization_results.json
rm -f backtest_report_*.json

# 4. 删除所有 __pycache__
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
echo "✅ __pycache__ 清理完成"

# 5. 创建必要的 __init__.py
touch src/__init__.py
touch src/agents/__init__.py
touch src/exchanges/__init__.py
touch src/risk/__init__.py
touch src/utils/__init__.py
echo "✅ __init__.py 文件确保存在"

# 6. 创建 logs 目录
mkdir -p logs
touch logs/.gitkeep
echo "✅ logs 目录创建完成"

echo ""
echo "═══════════════════════════════════════"
echo "✅ 清理完成！"
echo "═══════════════════════════════════════"
echo ""
echo "请检查:"
echo "  1. config/config.yaml 是否包含真实API密钥（不要上传）"
echo "  2. cdp_api_key.json 是否存在（不要上传）"
echo ""

