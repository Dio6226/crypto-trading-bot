"""高级技术指标分析"""
import numpy as np
from typing import List, Dict

class AdvancedIndicators:
    """高级技术指标"""
    
    @staticmethod
    def calculate_macd(prices: List[float], fast=12, slow=26, signal=9) -> Dict:
        """计算MACD"""
        if len(prices) < slow + signal:
            return {'macd': 0, 'signal': 0, 'histogram': 0}
        
        prices_array = np.array(prices)
        
        # EMA计算
        def ema(data, period):
            return np.convolve(data, np.ones(period)/period, mode='valid')[-1] if len(data) >= period else data[-1]
        
        # 快线和慢线
        ema_fast = ema(prices_array, fast)
        ema_slow = ema(prices_array, slow)
        
        macd_line = ema_fast - ema_slow
        
        # 简化的信号线
        signal_line = macd_line * 0.9  # 简化处理
        histogram = macd_line - signal_line
        
        return {
            'macd': round(macd_line, 2),
            'signal': round(signal_line, 2),
            'histogram': round(histogram, 2)
        }
    
    @staticmethod
    def calculate_bollinger_bands(prices: List[float], period=20, std_dev=2) -> Dict:
        """计算布林带"""
        if len(prices) < period:
            return {'upper': 0, 'middle': 0, 'lower': 0, 'position': 0.5}
        
        prices_array = np.array(prices[-period:])
        
        middle = np.mean(prices_array)
        std = np.std(prices_array)
        
        upper = middle + (std_dev * std)
        lower = middle - (std_dev * std)
        
        current_price = prices[-1]
        
        # 价格在布林带中的位置 (0=下轨, 0.5=中轨, 1=上轨)
        if upper != lower:
            position = (current_price - lower) / (upper - lower)
        else:
            position = 0.5
        
        return {
            'upper': round(upper, 2),
            'middle': round(middle, 2),
            'lower': round(lower, 2),
            'position': round(position, 2)
        }
    
    @staticmethod
    def analyze_volume(volumes: List[float], period=20) -> Dict:
        """成交量分析"""
        if len(volumes) < period:
            return {'ratio': 1.0, 'trend': 'neutral', 'spike': False}
        
        recent_volumes = volumes[-period:]
        current_volume = volumes[-1]
        avg_volume = np.mean(recent_volumes[:-1])
        
        ratio = current_volume / avg_volume if avg_volume > 0 else 1.0
        
        # 成交量趋势
        first_half = np.mean(recent_volumes[:period//2])
        second_half = np.mean(recent_volumes[period//2:])
        
        if second_half > first_half * 1.2:
            trend = 'increasing'
        elif second_half < first_half * 0.8:
            trend = 'decreasing'
        else:
            trend = 'stable'
        
        spike = ratio > 2.0
        
        return {
            'ratio': round(ratio, 2),
            'trend': trend,
            'spike': spike,
            'avg_volume': round(avg_volume, 2)
        }


def comprehensive_analysis(candles: List[Dict]) -> Dict:
    """综合技术分析"""
    if not candles or len(candles) < 50:
        return {}
    
    closes = [c['close'] for c in candles]
    volumes = [c['volume'] for c in candles]
    
    # 基础指标
    from utils.indicators import TechnicalIndicators
    ti = TechnicalIndicators()
    
    # 高级指标
    ai = AdvancedIndicators()
    
    # 价格变化
    current_price = closes[-1]
    prev_price = closes[-2] if len(closes) > 1 else current_price
    price_change_pct = ((current_price - prev_price) / prev_price * 100) if prev_price else 0
    
    # MACD
    macd_data = ai.calculate_macd(closes)
    
    # 布林带
    bb_data = ai.calculate_bollinger_bands(closes)
    
    # 成交量
    vol_data = ai.analyze_volume(volumes)
    
    # 趋势强度
    trend = ti.detect_trend(closes)
    sma_20 = np.mean(closes[-20:]) if len(closes) >= 20 else current_price
    sma_50 = np.mean(closes[-50:]) if len(closes) >= 50 else current_price
    trend_strength = abs((sma_20 - sma_50) / sma_50 * 100) if sma_50 else 0
    
    return {
        # 基础
        'price': current_price,
        'price_change_pct': round(price_change_pct, 2),
        
        # 动量
        'rsi': ti.calculate_rsi(closes),
        'macd': macd_data['macd'],
        'macd_signal': macd_data['signal'],
        'macd_histogram': macd_data['histogram'],
        'macd_trend': 'bullish' if macd_data['histogram'] > 0 else 'bearish',
        
        # 趋势
        'trend': trend,
        'trend_strength': round(trend_strength, 2),
        'sma_20': round(sma_20, 2),
        'sma_50': round(sma_50, 2),
        
        # 布林带
        'bb_upper': bb_data['upper'],
        'bb_middle': bb_data['middle'],
        'bb_lower': bb_data['lower'],
        'bb_position': bb_data['position'],
        'bb_signal': 'oversold' if bb_data['position'] < 0.2 else 'overbought' if bb_data['position'] > 0.8 else 'neutral',
        
        # 成交量
        'volume_ratio': vol_data['ratio'],
        'volume_trend': vol_data['trend'],
        'volume_spike': vol_data['spike'],
        
        # 综合信号强度
        'signal_strength': calculate_signal_strength({
            'rsi': ti.calculate_rsi(closes),
            'macd_histogram': macd_data['histogram'],
            'bb_position': bb_data['position'],
            'volume_ratio': vol_data['ratio'],
            'trend': trend
        }),
        
        # 历史数据
        'price_history': closes[-20:]
    }


def calculate_signal_strength(indicators: Dict) -> int:
    """计算综合信号强度 (0-100)"""
    score = 50  # 基础分
    
    # RSI信号
    rsi = indicators.get('rsi', 50)
    if rsi < 30:
        score += 15  # 超卖
    elif rsi > 70:
        score += 15  # 超买
    
    # MACD信号
    macd_hist = indicators.get('macd_histogram', 0)
    if abs(macd_hist) > 100:
        score += 10
    
    # 布林带位置
    bb_pos = indicators.get('bb_position', 0.5)
    if bb_pos < 0.2 or bb_pos > 0.8:
        score += 10
    
    # 成交量确认
    vol_ratio = indicators.get('volume_ratio', 1.0)
    if vol_ratio > 1.5:
        score += 10
    
    # 趋势确认
    trend = indicators.get('trend', 'NEUTRAL')
    if trend != 'NEUTRAL':
        score += 5
    
    return min(100, max(0, score))
