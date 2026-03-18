"""带记忆的GPT代理"""
import json
import logging
from typing import Dict, List, Optional
from openai import OpenAI
from datetime import datetime

logger = logging.getLogger(__name__)


class MemoryGPTAgent:
    """带对话记忆的GPT代理"""
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        
        # 对话历史
        self.conversation_history = []
        
        # 交易历史
        self.trade_results = []
        
        logger.info(f"✅ 记忆GPT代理初始化 | 模型: {model}")
    
    def analyze_market(self, market_data: Dict, full_indicators: Dict) -> Optional[Dict]:
        """分析市场（带历史记忆）"""
        try:
            # 构建消息列表
            messages = [
                {"role": "system", "content": self._get_system_prompt()}
            ]
            
            # 添加最近对话历史（最多20条）
            if self.conversation_history:
                messages.extend(self.conversation_history[-20:])
            
            # 添加历史交易总结
            if len(self.trade_results) >= 3:
                summary = self._get_performance_summary()
                messages.append({
                    "role": "system",
                    "content": f"【近期表现】{summary}"
                })
            
            # 当前分析请求
            current_prompt = self._create_enhanced_prompt(market_data, full_indicators)
            messages.append({
                "role": "user",
                "content": current_prompt
            })
            
            # 调用GPT
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=400
            )
            
            content = response.choices[0].message.content.strip()
            
            # 保存到对话历史
            self.conversation_history.append({
                "role": "user",
                "content": current_prompt
            })
            self.conversation_history.append({
                "role": "assistant",
                "content": content
            })
            
            # 限制历史长度
            if len(self.conversation_history) > 40:
                self.conversation_history = self.conversation_history[-40:]
            
            # 解析结果
            if content.startswith('```'):
                content = content.replace('```json', '').replace('```', '').strip()
            
            result = json.loads(content)
            
            # 标准化
            if result.get('action') not in ['BUY', 'SELL', 'HOLD']:
                result['action'] = 'HOLD'
            
            result['confidence'] = max(0, min(100, int(result.get('confidence', 50))))
            
            if 'suggested_size' not in result:
                result['suggested_size'] = 0.6 if result['confidence'] > 70 else 0.4
            
            logger.info(f"📊 GPT: {result['action']} | {result['confidence']}% | {result.get('reason', '')[:50]}")
            
            return result
            
        except Exception as e:
            logger.error(f"分析失败: {e}")
            return None
    
    def record_trade_result(self, trade: Dict):
        """记录交易结果"""
        self.trade_results.append({
            'timestamp': datetime.now(),
            'action': trade.get('action'),
            'pnl': trade.get('pnl', 0),
            'pnl_pct': trade.get('pnl_pct', 0),
            'reason': trade.get('reason', '')
        })
        
        # 只保留最近30笔
        if len(self.trade_results) > 30:
            self.trade_results = self.trade_results[-30:]
    
    def _get_system_prompt(self) -> str:
        """系统提示词"""
        return """你是专业的加密货币量化交易分析师。

【核心原则】
1. 数据驱动决策，不凭感觉
2. 重视风险管理，止损优先
3. 学习历史经验，避免重复错误
4. 只在信号明确时交易

【分析框架】
- 技术指标：多指标确认，避免单一依赖
- 趋势判断：顺势而为，逆势谨慎
- 成交量：必须有量能确认
- 风险收益：至少1.5:1以上

【输出格式】
返回JSON：
{
    "action": "BUY/SELL/HOLD",
    "confidence": 0-100整数,
    "reason": "简短分析（50字内）",
    "suggested_size": 0-1小数
}

谨记：宁可错过，不要做错。"""
    
    def _create_enhanced_prompt(self, market_data: Dict, indicators: Dict) -> str:
        """创建增强提示词"""
        symbol = market_data.get('symbol', 'BTC-USD')
        
        # 基础数据
        price = indicators.get('price', 0)
        change = indicators.get('price_change_pct', 0)
        
        # 技术指标
        rsi = indicators.get('rsi', 50)
        macd_hist = indicators.get('macd_histogram', 0)
        trend = indicators.get('trend', 'NEUTRAL')
        trend_strength = indicators.get('trend_strength', 0)
        
        # 布林带
        bb_position = indicators.get('bb_position', 0.5)
        bb_signal = indicators.get('bb_signal', 'neutral')
        
        # 成交量
        volume_ratio = indicators.get('volume_ratio', 1.0)
        volume_trend = indicators.get('volume_trend', 'stable')
        
        # 综合信号
        signal_strength = indicators.get('signal_strength', 50)
        
        prompt = f"""【{symbol} 市场分析】

━━━ 价格 ━━━
当前: ${price:,.2f} ({change:+.2f}%)

━━━ 趋势 ━━━
方向: {trend} 
强度: {trend_strength:.1f}%
{'📈 趋势强劲' if trend_strength > 2 else '📊 趋势温和' if trend_strength > 1 else '⚠️ 趋势微弱'}

━━━ 技术指标 ━━━
RSI: {rsi:.0f} {'⚠️超卖区' if rsi < 30 else '⚠️超买区' if rsi > 70 else '中性区'}
MACD柱: {macd_hist:+.0f} {'看涨' if macd_hist > 0 else '看跌'}
布林带: {bb_signal} (位置:{bb_position:.0%})

━━━ 成交量 ━━━
量比: {volume_ratio:.1f}x {'📊放量' if volume_ratio > 1.5 else '正常'}
趋势: {volume_trend}

━━━ 综合评分 ━━━
信号强度: {signal_strength}/100

━━━ 请分析 ━━━
基于以上数据，判断是否应该交易。
考虑：信号确认度、风险收益比、市场环境。"""
        
        return prompt
    
    def _get_performance_summary(self) -> str:
        """获取近期表现总结"""
        if not self.trade_results:
            return "无历史记录"
        
        recent = self.trade_results[-10:]
        wins = len([t for t in recent if t['pnl'] > 0])
        total_pnl = sum(t['pnl'] for t in recent)
        
        summary = f"\n最近10笔: {wins}胜{len(recent)-wins}负"
        summary += f"\n累计盈亏: ${total_pnl:+.2f}"
        
        if wins < 4:
            summary += "\n⚠️ 胜率偏低，建议更谨慎"
        elif wins >= 7:
            summary += "\n✅ 状态良好，保持策略"
        
        return summary
