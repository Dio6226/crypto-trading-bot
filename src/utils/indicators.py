"""
技术指标计算工具
"""

import numpy as np
import pandas as pd
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


class TechnicalIndicators:
    """技术指标计算"""
    
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> float:
        """
        计算RSI指标
        
        Args:
            prices: 价格列表
            period: 计算周期
        
        Returns:
            RSI值 (0-100)
        """
        if len(prices) < period + 1:
            return 50.0  # 数据不足，返回中性值
        
        prices_array = np.array(prices)
        deltas = np.diff(prices_array)
        
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return round(rsi, 2)
    
    @staticmethod
    def calculate_sma(prices: List[float], period: int = 20) -> float:
        """
        计算简单移动平均线
        
        Args:
            prices: 价格列表
            period: 计算周期
        
        Returns:
            SMA值
        """
        if len(prices) < period:
            return prices[-1] if prices else 0.0
        
        return round(np.mean(prices[-period:]), 2)
    
    @staticmethod
    def calculate_ema(prices: List[float], period: int = 12) -> float:
        """
        计算指数移动平均线
        
        Args:
            prices: 价格列表
            period: 计算周期
        
        Returns:
            EMA值
        """
        if len(prices) < period:
            return prices[-1] if prices else 0.0
        
        df = pd.DataFrame({'price': prices})
        ema = df['price'].ewm(span=period, adjust=False).mean().iloc[-1]
        
        return round(ema, 2)
    
    @staticmethod
    def calculate_macd(prices: List[float]) -> Dict[str, float]:
        """
        计算MACD指标
        
        Args:
            prices: 价格列表
        
        Returns:
            {'macd': MACD值, 'signal': 信号线, 'histogram': 柱状图}
        """
        if len(prices) < 26:
            return {'macd': 0, 'signal': 0, 'histogram': 0}
        
        df = pd.DataFrame({'price': prices})
        
        ema12 = df['price'].ewm(span=12, adjust=False).mean()
        ema26 = df['price'].ewm(span=26, adjust=False).mean()
        
        macd = ema12 - ema26
        signal = macd.ewm(span=9, adjust=False).mean()
        histogram = macd - signal
        
        return {
            'macd': round(macd.iloc[-1], 2),
            'signal': round(signal.iloc[-1], 2),
            'histogram': round(histogram.iloc[-1], 2)
        }
    
    @staticmethod
    def calculate_bollinger_bands(prices: List[float], period: int = 20, std_dev: float = 2.0) -> Dict[str, float]:
        """
        计算布林带
        
        Args:
            prices: 价格列表
            period: 计算周期
            std_dev: 标准差倍数
        
        Returns:
            {'upper': 上轨, 'middle': 中轨, 'lower': 下轨}
        """
        if len(prices) < period:
            current_price = prices[-1] if prices else 0
            return {'upper': current_price, 'middle': current_price, 'lower': current_price}
        
        recent_prices = prices[-period:]
        middle = np.mean(recent_prices)
        std = np.std(recent_prices)
        
        upper = middle + (std_dev * std)
        lower = middle - (std_dev * std)
        
        return {
            'upper': round(upper, 2),
            'middle': round(middle, 2),
            'lower': round(lower, 2)
        }
    
    @staticmethod
    def detect_trend(prices: List[float], short_period: int = 5, long_period: int = 20) -> str:
        """
        检测价格趋势
        
        Args:
            prices: 价格列表
            short_period: 短期周期
            long_period: 长期周期
        
        Returns:
            'UPTREND' | 'DOWNTREND' | 'NEUTRAL'
        """
        if len(prices) < long_period:
            return 'NEUTRAL'
        
        short_sma = np.mean(prices[-short_period:])
        long_sma = np.mean(prices[-long_period:])
        
        diff_pct = ((short_sma - long_sma) / long_sma) * 100
        
        if diff_pct > 1.0:
            return 'UPTREND'
        elif diff_pct < -1.0:
            return 'DOWNTREND'
        else:
            return 'NEUTRAL'
    
    @staticmethod
    def calculate_volume_ratio(volumes: List[float], period: int = 20) -> float:
        """
        计算成交量比率
        
        Args:
            volumes: 成交量列表
            period: 计算周期
        
        Returns:
            当前成交量 / 平均成交量
        """
        if len(volumes) < period or volumes[-1] == 0:
            return 1.0
        
        avg_volume = np.mean(volumes[-period:])
        if avg_volume == 0:
            return 1.0
        
        return round(volumes[-1] / avg_volume, 2)
    
    @staticmethod
    def calculate_atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
        """
        计算平均真实波幅(ATR)
        
        Args:
            highs: 最高价列表
            lows: 最低价列表
            closes: 收盘价列表
            period: 计算周期
        
        Returns:
            ATR值
        """
        if len(closes) < period + 1:
            return 0.0
        
        tr_list = []
        for i in range(1, len(closes)):
            high_low = highs[i] - lows[i]
            high_close = abs(highs[i] - closes[i-1])
            low_close = abs(lows[i] - closes[i-1])
            tr = max(high_low, high_close, low_close)
            tr_list.append(tr)
        
        if len(tr_list) < period:
            return 0.0
        
        atr = np.mean(tr_list[-period:])
        return round(atr, 2)


def analyze_candles(candles: List[Dict]) -> Dict:
    """
    分析K线数据并计算所有技术指标
    
    Args:
        candles: K线数据列表
    
    Returns:
        包含所有技术指标的字典
    """
    if not candles or len(candles) < 2:
        return {}
    
    # 提取数据
    closes = [c['close'] for c in candles]
    highs = [c['high'] for c in candles]
    lows = [c['low'] for c in candles]
    volumes = [c['volume'] for c in candles]
    
    # 计算指标
    ti = TechnicalIndicators()
    
    result = {
        'price': closes[-1],
        'price_change_pct': ((closes[-1] - closes[-2]) / closes[-2] * 100) if len(closes) > 1 else 0,
        'rsi': ti.calculate_rsi(closes),
        'sma_20': ti.calculate_sma(closes, 20),
        'ema_12': ti.calculate_ema(closes, 12),
        'macd': ti.calculate_macd(closes),
        'bollinger': ti.calculate_bollinger_bands(closes),
        'trend': ti.detect_trend(closes),
        'volume_ratio': ti.calculate_volume_ratio(volumes),
        'atr': ti.calculate_atr(highs, lows, closes),
        'price_history': closes[-20:]  # 最近20个价格
    }
    
    return result
