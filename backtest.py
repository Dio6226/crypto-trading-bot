#!/usr/bin/env python3
"""
快速回测系统
用历史数据测试策略，几分钟完成几个月的模拟
"""

import yaml
import sys
import os
from datetime import datetime, timedelta
import time
from typing import Dict, List
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from exchanges.coinbase_client import CoinbaseClient
from agents.gpt_agent import GPTAgent
from risk.risk_manager import RiskManager
from utils.indicators import analyze_candles
from utils.logger import setup_logger
import logging

logger = logging.getLogger(__name__)


class Backtester:
    """回测引擎"""
    
    def __init__(self, config: Dict, days: int = 30):
        """
        初始化回测
        
        Args:
            config: 配置
            days: 回测天数
        """
        self.config = config
        self.days = days
        
        logger.info(f"\n{'='*60}")
        logger.info(f"📊 回测系统初始化 | 回测{days}天历史数据")
        logger.info(f"{'='*60}\n")
        
        # 先初始化余额和状态（重要！顺序不能错）
        self.initial_balance = 100.0
        self.current_balance = 100.0
        self.positions = {}
        self.trades = []
        
        # 统计
        self.stats = {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_pnl': 0.0,
            'max_drawdown': 0.0,
            'peak_balance': 100.0
        }
        
        # 然后初始化组件（这样就能访问self.initial_balance了）
        self._init_exchange()
        self._init_gpt()
        self._init_risk_manager()
    
    def _init_exchange(self):
        """初始化交易所（只用于获取历史数据）"""
        exchange_config = self.config['exchange']
        self.exchange = CoinbaseClient(
            api_key_name=exchange_config['api_key_name'],
            private_key=exchange_config['private_key']
        )
    
    def _init_gpt(self):
        """初始化GPT"""
        openai_config = self.config['openai']
        self.gpt = GPTAgent(
            api_key=openai_config['api_key'],
            model=openai_config['model'],
            temperature=openai_config.get('temperature', 0.7)
        )
    
    def _init_risk_manager(self):
        """初始化风险管理"""
        risk_config = self.config['trading']['risk']
        self.risk_manager = RiskManager(risk_config)
        self.risk_manager.set_initial_capital(self.initial_balance)
    
    def download_historical_data(self, symbol: str) -> List[Dict]:
        """
        下载历史数据
        
        注意：这里简化了，实际应该使用专门的历史数据API
        Coinbase的get_candles有时间限制
        """
        logger.info(f"📥 下载 {symbol} 历史数据...")
        
        all_candles = []
        
        try:
            # 尝试获取大量数据
            candles = self.exchange.get_candles(symbol, "FIVE_MINUTE", limit=1000)
            
            if candles:
                all_candles.extend(candles)
                logger.info(f"✅ 获取到 {len(candles)} 条K线数据")
                
                # 计算大约覆盖的时间
                if len(candles) > 1:
                    hours = len(candles) * 5 / 60  # 5分钟K线
                    days_covered = hours / 24
                    logger.info(f"📅 数据覆盖约 {days_covered:.1f} 天")
            else:
                logger.warning("⚠️  未获取到历史数据")
        
        except Exception as e:
            logger.error(f"❌ 获取历史数据失败: {e}")
        
        return all_candles
    
    def simulate_trading(self, symbol: str, candles: List[Dict]):
        """
        模拟交易
        
        Args:
            symbol: 交易对
            candles: 历史K线数据
        """
        logger.info(f"\n🔄 开始回测 {symbol}...")
        logger.info(f"数据点数: {len(candles)}")
        
        # 需要至少100根K线来计算指标
        if len(candles) < 100:
            logger.error("❌ 数据不足，至少需要100根K线")
            return
        
        # 从第100根开始模拟（前100根用于计算指标）
        for i in range(100, len(candles)):
            # 获取当前时间点之前的数据
            historical_candles = candles[i-100:i]
            current_candle = candles[i]
            current_price = current_candle['close']
            
            # 计算技术指标
            analysis = analyze_candles(historical_candles)
            if not analysis:
                continue
            
            analysis['symbol'] = symbol
            analysis['price'] = current_price
            
            # 添加持仓信息
            if symbol in self.positions:
                analysis['position'] = f"持仓 @ ${self.positions[symbol]['entry_price']:.2f}"
            else:
                analysis['position'] = '空仓'
            
            # 检查现有持仓的止损止盈
            if symbol in self.positions:
                should_close, reason = self.risk_manager.should_close_position(
                    self.positions[symbol], 
                    current_price
                )
                
                if should_close:
                    self._close_position(symbol, current_price, reason)
                    continue  # 平仓后跳过本次，下次再考虑开新仓
            
            # 如果已有持仓，跳过
            if symbol in self.positions:
                continue
            
            # GPT分析
            signal = self.gpt.analyze_market(analysis)
            if not signal or signal['action'] == 'HOLD':
                continue
            
            # 风控检查
            can_trade, reason = self.risk_manager.can_trade(self.current_balance, signal)
            if not can_trade:
                continue
            
            # 计算仓位
            position_size = self.risk_manager.calculate_position_size(self.current_balance, signal)
            
            # 执行交易
            if signal['action'] == 'BUY':
                self._open_position(symbol, current_price, position_size, signal)
            
            # 每处理100根K线显示一次进度
            if i % 100 == 0:
                progress = (i / len(candles)) * 100
                logger.info(f"⏳ 进度: {progress:.1f}% | 余额: ${self.current_balance:.2f} | 交易: {len(self.trades)}笔")
    
    def _open_position(self, symbol: str, price: float, size: float, signal: Dict):
        """开仓"""
        stop_loss = self.risk_manager.calculate_stop_loss(price, "BUY")
        take_profit = self.risk_manager.calculate_take_profit(price, "BUY")
        
        self.positions[symbol] = {
            'side': 'BUY',
            'entry_price': price,
            'size': size,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'signal': signal
        }
        
        # 扣除资金（简化，不考虑手续费）
        self.current_balance -= size
        
        logger.debug(f"📈 开仓: {symbol} @ ${price:.2f} | 金额: ${size:.2f}")
    
    def _close_position(self, symbol: str, price: float, reason: str):
        """平仓"""
        if symbol not in self.positions:
            return
        
        position = self.positions[symbol]
        entry_price = position['entry_price']
        size = position['size']
        
        # 计算盈亏
        pnl = ((price - entry_price) / entry_price) * size
        pnl_pct = ((price - entry_price) / entry_price) * 100
        
        # 更新余额
        self.current_balance += size + pnl
        
        # 记录交易
        trade = {
            'symbol': symbol,
            'entry_price': entry_price,
            'exit_price': price,
            'size': size,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'reason': reason,
            'signal': position['signal']
        }
        
        self.trades.append(trade)
        
        # 更新统计
        self.stats['total_trades'] += 1
        if pnl > 0:
            self.stats['winning_trades'] += 1
        else:
            self.stats['losing_trades'] += 1
        
        self.stats['total_pnl'] += pnl
        
        # 更新最大回撤
        if self.current_balance > self.stats['peak_balance']:
            self.stats['peak_balance'] = self.current_balance
        
        drawdown = (self.stats['peak_balance'] - self.current_balance) / self.stats['peak_balance']
        if drawdown > self.stats['max_drawdown']:
            self.stats['max_drawdown'] = drawdown
        
        logger.info(f"📉 平仓: {symbol} | {reason} | 盈亏: ${pnl:+.2f} ({pnl_pct:+.2f}%)")
        
        # 删除持仓
        del self.positions[symbol]
    
    def generate_report(self):
        """生成回测报告"""
        logger.info(f"\n{'='*60}")
        logger.info("📊 回测报告")
        logger.info(f"{'='*60}\n")
        
        # 基本信息
        logger.info(f"初始资金: ${self.initial_balance:.2f}")
        logger.info(f"最终资金: ${self.current_balance:.2f}")
        
        # 收益统计
        total_return = ((self.current_balance - self.initial_balance) / self.initial_balance) * 100
        logger.info(f"总收益率: {total_return:+.2f}%")
        logger.info(f"总盈亏: ${self.stats['total_pnl']:+.2f}")
        
        # 交易统计
        logger.info(f"\n📈 交易统计:")
        logger.info(f"  总交易次数: {self.stats['total_trades']}")
        logger.info(f"  盈利次数: {self.stats['winning_trades']}")
        logger.info(f"  亏损次数: {self.stats['losing_trades']}")
        
        if self.stats['total_trades'] > 0:
            win_rate = (self.stats['winning_trades'] / self.stats['total_trades']) * 100
            logger.info(f"  胜率: {win_rate:.1f}%")
            
            avg_pnl = self.stats['total_pnl'] / self.stats['total_trades']
            logger.info(f"  平均盈亏: ${avg_pnl:+.2f}")
        else:
            logger.warning("  ⚠️  没有完成任何交易")
        
        # 风险指标
        logger.info(f"\n⚠️  风险指标:")
        logger.info(f"  最大回撤: {self.stats['max_drawdown']*100:.2f}%")
        logger.info(f"  峰值资金: ${self.stats['peak_balance']:.2f}")
        
        # 详细交易记录
        if self.trades:
            logger.info(f"\n📋 交易记录（最近10笔）:")
            for i, trade in enumerate(self.trades[-10:], 1):
                logger.info(f"  #{i}: ${trade['entry_price']:.2f} → ${trade['exit_price']:.2f} "
                          f"| 盈亏: {trade['pnl_pct']:+.2f}% | {trade['reason']}")
        
        logger.info(f"\n{'='*60}\n")
        
        # 保存详细报告
        if self.trades:
            self._save_report()
    
    def _save_report(self):
        """保存详细报告到文件"""
        report = {
            'config': {
                'days': self.days,
                'initial_balance': self.initial_balance,
                'position_size': self.config['trading']['risk']['position_size'],
                'stop_loss': self.config['trading']['risk']['stop_loss_pct'],
                'take_profit': self.config['trading']['risk']['take_profit_pct']
            },
            'results': {
                'final_balance': self.current_balance,
                'total_return_pct': ((self.current_balance - self.initial_balance) / self.initial_balance) * 100,
                'total_trades': self.stats['total_trades'],
                'winning_trades': self.stats['winning_trades'],
                'losing_trades': self.stats['losing_trades'],
                'win_rate': (self.stats['winning_trades'] / self.stats['total_trades'] * 100) if self.stats['total_trades'] > 0 else 0,
                'max_drawdown': self.stats['max_drawdown'] * 100
            },
            'trades': self.trades
        }
        
        # 保存为JSON
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"backtest_report_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        logger.info(f"✅ 详细报告已保存: {filename}")


def load_config():
    """加载配置"""
    with open('config/config.yaml', 'r') as f:
        return yaml.safe_load(f)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='快速回测系统')
    parser.add_argument('--days', type=int, default=7, help='回测天数（默认7天）')
    parser.add_argument('--symbol', default='BTC-USD', help='交易对（默认BTC-USD）')
    
    args = parser.parse_args()
    
    # 设置日志
    setup_logger(level="INFO")
    
    # 加载配置
    config = load_config()
    
    # 创建回测器
    backtester = Backtester(config, days=args.days)
    
    # 下载历史数据
    candles = backtester.download_historical_data(args.symbol)
    
    if not candles:
        logger.error("❌ 无法获取历史数据")
        return
    
    # 运行回测
    start_time = time.time()
    backtester.simulate_trading(args.symbol, candles)
    end_time = time.time()
    
    # 生成报告
    backtester.generate_report()
    
    logger.info(f"⏱️  回测耗时: {end_time - start_time:.1f}秒")
    logger.info(f"🎉 回测完成！")


if __name__ == "__main__":
    main()
