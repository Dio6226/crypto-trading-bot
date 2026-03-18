# Quick Start Guide

## Setup in 5 Minutes

### 1. Get API Keys

**Coinbase:**
1. Go to Coinbase Advanced Trade
2. Create API Key with "Trade" permission
3. Save the key name and private key

**OpenAI:**
1. Visit platform.openai.com
2. Create API key
3. Add $5 credit

### 2. Configure
```bash
cp config/config.example.yaml config/config.yaml
nano config/config.yaml  # Add your API keys
```

### 3. Run

**Paper Trading (Simulated):**
```bash
python main.py --mode paper
```

**Backtest:**
```bash
python backtest.py --days 7
```

## Common Issues

**Issue: "No module named 'openai'"**
```bash
pip install -r requirements.txt
```

**Issue: "API authentication failed"**
- Check your API keys in config/config.yaml
- Ensure Coinbase key has "Trade" permission

## Next Steps

- Review logs in `logs/trading.log`
- Adjust risk parameters in config
- Test with small amounts first
