# 🤖 AI-Powered Cryptocurrency Trading System

> 🚧 **Status**: Active Development | Exploring AI's capabilities in financial decision-making

An experimental automated trading bot using GPT-4 for cryptocurrency market analysis. This is a **learning project** investigating whether Large Language Models can make profitable trading decisions in real-time markets.

## 🎯 Project Goals

**Primary Goal**: Understand how AI can (or cannot) handle complex financial decisions in volatile cryptocurrency markets

**Secondary Goals**:
- Build production-grade system architecture with proper separation of concerns
- Master real-time API integration and data processing
- Learn algorithmic trading concepts: risk management, position sizing, backtesting
- Explore prompt engineering techniques for financial analysis

## ✨ What Works

- ✅ **Clean Architecture**: Modular design with separated agents, risk management, and exchange interfaces
- ✅ **Live Market Data**: Real-time integration with Coinbase Advanced Trade API
- ✅ **Technical Analysis**: Comprehensive indicators (RSI, MACD, Bollinger Bands, volume analysis)
- ✅ **Risk Management**: Automated stop-loss, take-profit, position sizing, daily limits
- ✅ **Backtesting Framework**: Historical validation with performance metrics
- ✅ **Agent Memory**: Conversation history implementation for learning from past trades

## 🏗️ System Architecture
```
┌─────────────────┐
│  Coinbase API   │  ← Live OHLCV market data
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Technical     │  ← Calculate RSI, MACD, Bollinger Bands
│   Indicators    │     Volume analysis, trend detection
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   GPT-4 Agent   │  ← Analyze market with conversation memory
│   with Memory   │     Generate BUY/SELL/HOLD signals
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Risk Manager   │  ← Position sizing, confidence filtering
│                 │     Stop-loss/take-profit, daily limits
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│     Execute     │  ← Paper trading or live execution
└─────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Coinbase Advanced Trade account
- OpenAI API key

### Installation
```bash
# Clone repository
git clone https://github.com/YourUsername/crypto-trading-bot.git
cd crypto-trading-bot

# Install dependencies
pip install -r requirements.txt

# Configure API keys
cp config/config.example.yaml config/config.yaml
# Edit config/config.yaml with your actual API keys

# Run in paper trading mode
python main.py --mode paper
```

### Backtesting
```bash
python backtest.py --days 7 --symbol BTC-USD
```

## ⚠️ Current Challenges

Through testing and iteration, I've discovered several key challenges:

**Decision Quality**
- Win rate currently ~25-40% with GPT-4o-mini
- AI tends to be overly conservative (generates excessive HOLD signals)
- Short-term price prediction (1-hour timeframe) is extremely difficult

**Model Limitations**
- GPT-4o-mini (8B parameters) lacks sufficient reasoning depth for complex financial analysis
- Conversation memory helps but doesn't fully solve decision consistency
- Cost vs performance tradeoff: better models (GPT-4o, Claude 3.5) cost 10-15x more

**Strategy Challenges**
- 1.2% trading fees significantly impact profitability on short-term trades
- Need minimum 5-10% gains to overcome fees and achieve meaningful profit
- Market volatility requires careful balance between stop-loss tightness and allowing for normal fluctuations

## 📚 Key Learnings

Building this system taught me valuable lessons about AI and trading:

**About AI**:
- LLMs aren't magic - they require careful prompt engineering and validation
- Model size matters: 8B parameter models struggle with complex multi-factor analysis
- Conversation memory helps but doesn't guarantee learning
- AI excels at pattern recognition but struggles with short-term prediction

**About Trading**:
- Backtesting reveals hard truths that theory doesn't show
- Transaction costs are a major factor in strategy viability
- Risk management is more important than prediction accuracy
- Even small improvements in win rate can make huge differences in profitability

**About Software Engineering**:
- System architecture matters as much as the algorithm
- Modular design makes iteration and testing much easier
- Proper logging and monitoring are essential for debugging
- Real-time systems require different thinking than batch processing

## 🔄 Next Steps

Based on testing results, I'm exploring:

- [ ] **Upgrade to stronger model** (Claude 3.5 Sonnet or GPT-4o) for better decision quality
- [ ] **Longer timeframes** (daily instead of hourly) to reduce noise and trading frequency
- [ ] **Multi-agent voting** system to improve decision consistency
- [ ] **Prompt engineering optimization** for more aggressive but calculated trading
- [ ] **Portfolio approach** with diversification across multiple assets

## 🛠️ Tech Stack

- **Language**: Python 3.9+
- **AI**: OpenAI GPT-4o-mini (testing GPT-4o and Claude 3.5 Sonnet)
- **Exchange**: Coinbase Advanced Trade API
- **Libraries**:
  - `openai` - GPT integration
  - `pandas`, `numpy` - Data processing
  - `pyyaml` - Configuration
  - Technical indicator implementations

## 📖 Project Structure
```
crypto-trading-bot/
├── config/
│   ├── config.example.yaml    # Template with placeholders
│   └── config.yaml            # Your keys (gitignored)
├── src/
│   ├── agents/
│   │   └── gpt_agent.py       # AI trading agent with memory
│   ├── exchanges/
│   │   └── coinbase_client.py # Coinbase API integration
│   ├── risk/
│   │   └── risk_manager.py    # Risk and position management
│   └── utils/
│       ├── indicators.py      # Technical indicators
│       ├── advanced_indicators.py  # MACD, Bollinger Bands
│       └── logger.py          # Logging utilities
├── main.py                    # Main trading loop
├── backtest.py               # Backtesting framework
└── requirements.txt          # Python dependencies
```

## 📊 Example Output
```
✅ Coinbase client initialized
✅ GPT agent initialized | Model: gpt-4o-mini
✅ Risk manager initialized | Position: 20% | Stop: 4% | Target: 8%
💵 Initial balance: $100.00

🔄 Scanning market...
📊 BTC-USD: $70,245 | RSI: 42 | Trend: NEUTRAL

📊 GPT Analysis: BUY | 65%
   Reason: RSI approaching oversold, MACD showing positive divergence

💰 Position sizing: $100.00 × 20% × 0.65 = $13.00
📈 Opening position: $70,245 | $13.00
   Stop-loss: $67,435 | Take-profit: $75,865

...

✅ Take profit triggered: $75,865 | +8.0% | Net: +$0.92
```

## ⚠️ Important Disclaimers

**This is an educational project, not financial advice.**

- 🚨 **Not profitable yet** - current win rate and strategy need significant improvement
- 🚨 **High risk** - cryptocurrency trading can result in substantial losses
- 🚨 **Experimental** - AI decision-making in finance is unproven and risky
- 🚨 **Not investment advice** - do your own research and risk assessment

**Never trade with money you cannot afford to lose.**

## 📝 License

MIT License - See LICENSE file for details

## 🙏 Acknowledgments

- Built with assistance from Claude AI for rapid prototyping and debugging
- Technical indicator concepts from TA-Lib and professional trading literature
- Risk management principles from algorithmic trading best practices

## 📧 Contact

Questions, suggestions, or want to discuss AI in trading? Feel free to open an issue!

---

**Remember**: The goal of this project is learning, not profit. The real value is understanding how AI works (and doesn't work) in complex decision-making scenarios.
