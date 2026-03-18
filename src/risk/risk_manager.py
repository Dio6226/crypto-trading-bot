"""风险管理系统 - 优化版"""
import logging
from typing import Dict
from datetime import datetime

logger = logging.getLogger(__name__)

class RiskManager:
    """风险管理器"""
    
    def __init__(self, config: Dict):
        self.position_size = config.get('position_size', 0.20)
        self.stop_loss_pct = config.get('stop_loss_pct', 0.04)
        self.take_profit_pct = config.get('take_profit_pct', 0.08)
        self.max_daily_trades = config.get('max_daily_trades', 3)
        self.max_daily_loss_pct = config.get('max_daily_loss_pct', 0.08)
        self.min_trade_amount = config.get('min_trade_amount', 20)
        
        self.daily_trades = []
        self.daily_pnl = 0.0
        self.initial_capital = 0.0
        self.current_date = datetime.now().date()
        
        logger.info(f"✅ 风险管理器初始化 | 仓位: {self.position_size*100}% | 止损: {self.stop_loss_pct*100}% | 止盈: {self.take_profit_pct*100}%")
    
    def reset_daily_stats(self):
        """重置每日统计"""
        current_date = datetime.now().date()
        if current_date != self.current_date:
            logger.info(f"📅 新交易日 | 昨日: {len(self.daily_trades)}笔 | 盈亏: ${self.daily_pnl:.2f}")
            self.daily_trades = []
            self.daily_pnl = 0.0
            self.current_date = current_date
    
    def can_trade(self, account_balance: float, signal: Dict) -> tuple:
        """检查是否可以交易"""
        self.reset_daily_stats()
        
        if len(self.daily_trades) >= self.max_daily_trades:
            return False, f"已达每日交易限制({self.max_daily_trades}次)"
        
        if self.initial_capital > 0:
            daily_loss_pct = abs(self.daily_pnl / self.initial_capital)
            if self.daily_pnl < 0 and daily_loss_pct >= self.max_daily_loss_pct:
                return False, f"已达每日亏损限制({self.max_daily_loss_pct*100}%)"
        
        confidence = signal.get('confidence', 0)
        # 降低置信度要求到45%
        if confidence < 45:
            return False, f"信号置信度过低({confidence}%)"
        
        if account_balance < self.min_trade_amount:
            return False, f"余额不足(${account_balance:.2f} < ${self.min_trade_amount})"
        
        return True, "风控通过"
    
    def calculate_position_size(self, account_balance: float, signal: Dict) -> float:
        """计算仓位大小"""
        base_size = account_balance * self.position_size
        confidence = signal.get('confidence', 50)
        confidence_factor = max(0.5, confidence / 100.0)  # 最低0.5
        suggested_size = signal.get('suggested_size', 0.7)  # 默认0.7
        
        final_size = base_size * confidence_factor * suggested_size
        final_size = max(final_size, self.min_trade_amount)
        final_size = min(final_size, account_balance * 0.4)  # 最多40%
        
        logger.info(f"💰 计算仓位: ${account_balance:.2f} → ${final_size:.2f}")
        return round(final_size, 2)
    
    def calculate_stop_loss(self, entry_price: float, side: str) -> float:
        """计算止损价"""
        if side == "BUY":
            return round(entry_price * (1 - self.stop_loss_pct), 2)
        else:
            return round(entry_price * (1 + self.stop_loss_pct), 2)
    
    def calculate_take_profit(self, entry_price: float, side: str) -> float:
        """计算止盈价"""
        if side == "BUY":
            return round(entry_price * (1 + self.take_profit_pct), 2)
        else:
            return round(entry_price * (1 - self.take_profit_pct), 2)
    
    def should_close_position(self, position: Dict, current_price: float) -> tuple:
        """检查是否应该平仓"""
        if not position:
            return False, "无持仓"
        
        side = position.get('side', '')
        stop_loss = position.get('stop_loss', 0)
        take_profit = position.get('take_profit', 0)
        
        if side == "BUY" and current_price <= stop_loss:
            return True, f"触发止损 (${current_price:.2f} <= ${stop_loss:.2f})"
        elif side == "SELL" and current_price >= stop_loss:
            return True, f"触发止损 (${current_price:.2f} >= ${stop_loss:.2f})"
        
        if side == "BUY" and current_price >= take_profit:
            return True, f"触发止盈 (${current_price:.2f} >= ${take_profit:.2f})"
        elif side == "SELL" and current_price <= take_profit:
            return True, f"触发止盈 (${current_price:.2f} <= ${take_profit:.2f})"
        
        return False, "持仓中"
    
    def record_trade(self, trade: Dict):
        """记录交易"""
        self.daily_trades.append({
            'timestamp': datetime.now(),
            'symbol': trade.get('symbol'),
            'side': trade.get('side'),
            'size': trade.get('size'),
            'pnl': trade.get('pnl', 0)
        })
        self.daily_pnl += trade.get('pnl', 0)
        logger.info(f"📝 记录交易 | 今日第{len(self.daily_trades)}笔 | 盈亏: ${self.daily_pnl:+.2f}")
    
    def set_initial_capital(self, capital: float):
        """设置初始资金"""
        self.initial_capital = capital
        logger.info(f"💵 初始资金: ${capital:.2f}")
