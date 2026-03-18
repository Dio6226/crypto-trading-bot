#!/usr/bin/env python3
"""
加密货币量化交易系统 - 主程序
支持回测、模拟盘和实盘交易
"""

import yaml
import sys
import os
import time
import argparse
from datetime import datetime
from typing import Dict, Optional

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from exchanges.coinbase_client import CoinbaseClient
from agents.gpt_agent import GPTAgent
from risk.risk_manager import RiskManager
from utils.indicators import analyze_candles
from utils.logger import setup_logger
import logging

logger = logging.getLogger(__name__)


class TradingBot:
    """交易机器人"""
    
    def __init__(self, config: Dict, mode: str = "paper"):
        """
        初始化交易机器人
        
        Args:
            config: 配置字典
            mode: 运行模式 (backtest | paper | live)
        """
        self.config = config
        self.mode = mode
        self.running = False
        
        logger.info(f"\n{'='*60}")
        logger.info(f"🤖 初始化交易机器人 | 模式: {mode.upper()}")
        logger.info(f"{'='*60}\n")
        
        # 初始化组件
        self._init_exchange()
        self._init_gpt()
        self._init_risk_manager()
        
        # 持仓管理
        self.positions = {}  # {symbol: position_info}
        
        # 统计信息
        self.stats = {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_pnl': 0.0,
            'start_balance': 0.0
        }
    
    def _init_exchange(self):
        """初始化交易所客户端"""
        exchange_config = self.config['exchange']
        self.exchange = CoinbaseClient(
            api_key_name=exchange_config['api_key_name'],
            private_key=exchange_config['private_key']
        )
    
    def _init_gpt(self):
        """初始化GPT代理"""
        openai_config = self.config['openai']
        self.gpt = GPTAgent(
            api_key=openai_config['api_key'],
            model=openai_config['model'],
            temperature=openai_config.get('temperature', 0.7)
        )
    
    def _init_risk_manager(self):
        """初始化风险管理器"""
        risk_config = self.config['trading']['risk']
        self.risk_manager = RiskManager(risk_config)
    
    def get_account_balance(self, currency: str = "USD") -> float:
        """获取账户余额"""
        balances = self.exchange.get_account_balance()
        return balances.get(currency, 0.0)
    
    def get_market_data(self, symbol: str) -> Optional[Dict]:
        """
        获取市场数据和技术指标
        
        Args:
            symbol: 交易对
        
        Returns:
            市场数据字典
        """
        try:
            # 获取K线数据
            candles = self.exchange.get_candles(symbol, "FIVE_MINUTE", limit=100)
            if not candles:
                logger.error(f"无法获取K线数据: {symbol}")
                return None
            
            # 计算技术指标
            analysis = analyze_candles(candles)
            if not analysis:
                logger.error(f"技术分析失败: {symbol}")
                return None
            
            # 添加额外信息
            analysis['symbol'] = symbol
            analysis['timestamp'] = datetime.now()
            
            # 添加持仓信息
            if symbol in self.positions:
                analysis['position'] = f"{self.positions[symbol]['side']} @ ${self.positions[symbol]['entry_price']:.2f}"
            else:
                analysis['position'] = '空仓'
            
            return analysis
        
        except Exception as e:
            logger.error(f"获取市场数据失败 {symbol}: {e}")
            return None
    
    def execute_trade(self, symbol: str, action: str, size: float) -> Optional[Dict]:
        """
        执行交易
        
        Args:
            symbol: 交易对
            action: BUY 或 SELL
            size: 交易金额(USD)
        
        Returns:
            交易结果
        """
        test_mode = (self.mode == "paper") or self.config['security'].get('test_mode', False)
        
        logger.info(f"\n{'🧪 [测试模式]' if test_mode else '💰 [实盘]'} 执行交易:")
        logger.info(f"   交易对: {symbol}")
        logger.info(f"   操作: {action}")
        logger.info(f"   金额: ${size:.2f}")
        
        # 下单
        order = self.exchange.place_market_order(
            symbol=symbol,
            side=action,
            size=size,
            test_mode=test_mode
        )
        
        if not order:
            logger.error("❌ 订单提交失败")
            return None
        
        # 获取成交价格
        current_price = self.exchange.get_current_price(symbol)
        if not current_price:
            logger.warning("⚠️  无法获取成交价格，使用市场价")
            current_price = 0
        
        # 创建交易记录
        trade_record = {
            'symbol': symbol,
            'side': action,
            'size': size,
            'price': current_price,
            'timestamp': datetime.now(),
            'order_id': order['order_id'],
            'test_mode': test_mode
        }
        
        # 更新持仓
        if action == "BUY":
            self.open_position(symbol, current_price, size)
        elif action == "SELL":
            self.close_position(symbol, current_price)
        
        # 更新统计
        self.stats['total_trades'] += 1
        
        logger.info(f"✅ 交易完成 | 价格: ${current_price:,.2f}")
        
        return trade_record
    
    def open_position(self, symbol: str, entry_price: float, size: float):
        """开仓"""
        stop_loss = self.risk_manager.calculate_stop_loss(entry_price, "BUY")
        take_profit = self.risk_manager.calculate_take_profit(entry_price, "BUY")
        
        self.positions[symbol] = {
            'side': 'BUY',
            'entry_price': entry_price,
            'size': size,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'entry_time': datetime.now()
        }
        
        logger.info(f"📊 开仓记录:")
        logger.info(f"   入场价: ${entry_price:,.2f}")
        logger.info(f"   止损价: ${stop_loss:,.2f} ({self.risk_manager.stop_loss_pct*100}%)")
        logger.info(f"   止盈价: ${take_profit:,.2f} ({self.risk_manager.take_profit_pct*100}%)")
    
    def close_position(self, symbol: str, exit_price: float):
        """平仓"""
        if symbol not in self.positions:
            logger.warning(f"⚠️  无持仓: {symbol}")
            return
        
        position = self.positions[symbol]
        entry_price = position['entry_price']
        size = position['size']
        
        # 计算盈亏
        pnl = ((exit_price - entry_price) / entry_price) * size
        pnl_pct = ((exit_price - entry_price) / entry_price) * 100
        
        logger.info(f"📊 平仓记录:")
        logger.info(f"   入场价: ${entry_price:,.2f}")
        logger.info(f"   出场价: ${exit_price:,.2f}")
        logger.info(f"   盈亏: ${pnl:+.2f} ({pnl_pct:+.2f}%)")
        
        # 更新统计
        self.stats['total_pnl'] += pnl
        if pnl > 0:
            self.stats['winning_trades'] += 1
        else:
            self.stats['losing_trades'] += 1
        
        # 记录交易
        self.risk_manager.record_trade({
            'symbol': symbol,
            'side': 'SELL',
            'size': size,
            'price': exit_price,
            'pnl': pnl
        })
        
        # 删除持仓
        del self.positions[symbol]
    
    def check_positions(self):
        """检查持仓并执行止损止盈"""
        for symbol in list(self.positions.keys()):
            position = self.positions[symbol]
            current_price = self.exchange.get_current_price(symbol)
            
            if not current_price:
                continue
            
            # 检查是否需要平仓
            should_close, reason = self.risk_manager.should_close_position(position, current_price)
            
            if should_close:
                logger.info(f"\n⚠️  {reason}")
                self.execute_trade(symbol, "SELL", position['size'])
    
    def trading_loop(self):
        """交易主循环"""
        logger.info(f"\n{'='*60}")
        logger.info(f"🚀 开始交易循环")
        logger.info(f"{'='*60}\n")
        
        # 获取初始余额
        initial_balance = self.get_account_balance("USD")
        self.stats['start_balance'] = initial_balance
        self.risk_manager.set_initial_capital(initial_balance)
        
        logger.info(f"💵 初始余额: ${initial_balance:,.2f}\n")
        
        symbols = [s for s in self.config['trading']['symbols'].keys() 
                  if self.config['trading']['symbols'][s]['enabled']]
        
        iteration = 0
        
        try:
            self.running = True
            
            while self.running:
                iteration += 1
                logger.info(f"\n{'='*60}")
                logger.info(f"🔄 第 {iteration} 轮扫描 | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                logger.info(f"{'='*60}\n")
                
                # 检查现有持仓
                self.check_positions()
                
                # 扫描所有交易对
                for symbol in symbols:
                    self.process_symbol(symbol)
                
                # 显示统计
                self.show_stats()
                
                # 等待下一轮
                wait_time = 900  # 每900秒扫描一次
                logger.info(f"\n⏰ 等待 {wait_time} 秒...\n")
                time.sleep(wait_time)
        
        except KeyboardInterrupt:
            logger.info("\n\n⚠️  收到中断信号，正在安全关闭...")
            self.running = False
        
        except Exception as e:
            logger.error(f"\n❌ 交易循环出错: {e}")
            self.running = False
        
        finally:
            self.shutdown()
    
    def process_symbol(self, symbol: str):
        """处理单个交易对"""
        logger.info(f"\n📊 分析 {symbol}...")
        
        # 已有持仓则跳过(只检查止损止盈)
        if symbol in self.positions:
            logger.info(f"   ⏸️  已有持仓，跳过")
            return
        
        # 获取市场数据
        market_data = self.get_market_data(symbol)
        if not market_data:
            logger.error(f"   ❌ 获取市场数据失败")
            return
        
        logger.info(f"   价格: ${market_data['price']:,.2f} | RSI: {market_data['rsi']:.1f} | 趋势: {market_data['trend']}")
        
        # GPT分析
        signal = self.gpt.analyze_market(market_data)
        if not signal:
            logger.error(f"   ❌ GPT分析失败")
            return
        
        logger.info(f"   🤖 GPT建议: {signal['action']} | 置信度: {signal['confidence']}%")
        
        # 检查是否持有
        if signal['action'] == 'HOLD':
            logger.info(f"   💤 保持观望")
            return
        
        # 风控检查
        account_balance = self.get_account_balance("USD")
        can_trade, reason = self.risk_manager.can_trade(account_balance, signal)
        
        if not can_trade:
            logger.warning(f"   ⚠️  {reason}")
            return
        
        # 计算仓位
        position_size = self.risk_manager.calculate_position_size(account_balance, signal)
        
        # 执行交易
        if signal['action'] in ['BUY', 'SELL']:
            self.execute_trade(symbol, signal['action'], position_size)
    
    def show_stats(self):
        """显示统计信息"""
        current_balance = self.get_account_balance("USD")
        total_pnl = current_balance - self.stats['start_balance']
        total_trades = self.stats['total_trades']
        win_rate = (self.stats['winning_trades'] / total_trades * 100) if total_trades > 0 else 0
        
        logger.info(f"\n📈 交易统计:")
        logger.info(f"   总交易次数: {total_trades}")
        logger.info(f"   盈利次数: {self.stats['winning_trades']}")
        logger.info(f"   亏损次数: {self.stats['losing_trades']}")
        logger.info(f"   胜率: {win_rate:.1f}%")
        logger.info(f"   总盈亏: ${total_pnl:+.2f}")
        logger.info(f"   当前余额: ${current_balance:,.2f}")
    
    def shutdown(self):
        """关闭系统"""
        logger.info(f"\n{'='*60}")
        logger.info("🛑 正在关闭交易系统...")
        logger.info(f"{'='*60}\n")
        
        # 平掉所有持仓
        if self.positions:
            logger.info("⚠️  检测到未平仓位，正在平仓...")
            for symbol in list(self.positions.keys()):
                current_price = self.exchange.get_current_price(symbol)
                if current_price:
                    self.execute_trade(symbol, "SELL", self.positions[symbol]['size'])
        
        # 显示最终统计
        self.show_stats()
        
        logger.info("\n✅ 系统已安全关闭")


def load_config(config_file: str = "config/config.yaml") -> Dict:
    """加载配置文件"""
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        logger.error(f"❌ 配置文件不存在: {config_file}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ 加载配置失败: {e}")
        sys.exit(1)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='加密货币量化交易系统')
    parser.add_argument('--mode', 
                       choices=['backtest', 'paper', 'live'], 
                       default='paper',
                       help='运行模式: backtest(回测), paper(模拟盘), live(实盘)')
    parser.add_argument('--config', 
                       default='config/config.yaml',
                       help='配置文件路径')
    
    args = parser.parse_args()
    
    # 加载配置
    config = load_config(args.config)
    
    # 设置日志
    log_config = config.get('logging', {})
    setup_logger(
        log_file=log_config.get('log_file', './logs/trading.log'),
        level=log_config.get('level', 'INFO')
    )
    
    # 创建交易机器人
    bot = TradingBot(config, mode=args.mode)
    
    # 开始交易
    if args.mode == 'backtest':
        logger.info("⚠️  回测模式暂未实现，请使用 paper 或 live 模式")
    else:
        bot.trading_loop()


if __name__ == "__main__":
    main()
