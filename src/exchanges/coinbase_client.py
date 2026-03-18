"""Coinbase交易所客户端"""
import json
import time
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging

try:
    from coinbase.rest import RESTClient
except ImportError:
    from coinbase import RESTClient

logger = logging.getLogger(__name__)

class CoinbaseClient:
    """Coinbase交易所客户端"""
    
    def __init__(self, api_key_name: str, private_key: str):
        self.api_key_name = api_key_name
        self.private_key = private_key
        self.client = None
        self._connect()
    
    def _connect(self):
        """建立连接"""
        try:
            self.client = RESTClient(
                api_key=self.api_key_name,
                api_secret=self.private_key
            )
            logger.info("✅ Coinbase客户端连接成功")
        except Exception as e:
            logger.error(f"❌ Coinbase连接失败: {e}")
            raise
    
    def get_account_balance(self) -> Dict[str, float]:
        """获取账户余额"""
        try:
            accounts = self.client.get_accounts()
            balances = {}
            
            if hasattr(accounts, 'accounts'):
                account_list = accounts.accounts
            elif isinstance(accounts, dict) and 'accounts' in accounts:
                account_list = accounts['accounts']
            else:
                account_list = accounts if isinstance(accounts, list) else []
            
            for account in account_list:
                if hasattr(account, 'currency'):
                    currency = account.currency
                    available = float(account.available_balance.value)
                elif isinstance(account, dict):
                    currency = account.get('currency', '')
                    available = float(account.get('available_balance', {}).get('value', 0))
                else:
                    continue
                
                if available > 0:
                    balances[currency] = available
            
            logger.info(f"账户余额: {balances}")
            return balances
        except Exception as e:
            logger.error(f"获取余额失败: {e}")
            return {}
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """获取当前价格"""
        try:
            product = self.client.get_product(symbol)
            
            if hasattr(product, 'price'):
                price = float(product.price)
            elif isinstance(product, dict):
                price = float(product.get('price', 0))
            else:
                return None
            
            logger.debug(f"{symbol} 当前价格: ${price:,.2f}")
            return price
        except Exception as e:
            logger.error(f"获取价格失败 {symbol}: {e}")
            return None
    
    def get_candles(self, symbol: str, granularity: str = "FIVE_MINUTE", limit: int = 100) -> List[Dict]:
        """获取K线数据"""
        try:
            # 计算时间范围
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=24)  # 获取24小时数据
            
            # 转换为Unix时间戳
            start_unix = int(start_time.timestamp())
            end_unix = int(end_time.timestamp())
            
            # 调用API（添加start和end参数）
            try:
                candles = self.client.get_candles(
                    product_id=symbol,
                    start=start_unix,
                    end=end_unix,
                    granularity=granularity
                )
            except TypeError:
                # 如果上面的方法不行，尝试不带start/end
                logger.warning("尝试不带时间参数获取K线")
                candles = self.client.get_product_candles(
                    product_id=symbol,
                    granularity=granularity
                )
            
            result = []
            
            if hasattr(candles, 'candles'):
                candle_list = candles.candles
            elif isinstance(candles, dict) and 'candles' in candles:
                candle_list = candles['candles']
            else:
                candle_list = candles if isinstance(candles, list) else []
            
            for candle in candle_list[:limit]:  # 限制数量
                if hasattr(candle, 'start'):
                    result.append({
                        'timestamp': candle.start,
                        'open': float(candle.open),
                        'high': float(candle.high),
                        'low': float(candle.low),
                        'close': float(candle.close),
                        'volume': float(candle.volume)
                    })
                elif isinstance(candle, dict):
                    result.append({
                        'timestamp': candle.get('start', ''),
                        'open': float(candle.get('open', 0)),
                        'high': float(candle.get('high', 0)),
                        'low': float(candle.get('low', 0)),
                        'close': float(candle.get('close', 0)),
                        'volume': float(candle.get('volume', 0))
                    })
                elif isinstance(candle, (list, tuple)) and len(candle) >= 5:
                    # 有些API返回数组格式 [timestamp, low, high, open, close, volume]
                    result.append({
                        'timestamp': candle[0],
                        'low': float(candle[1]),
                        'high': float(candle[2]),
                        'open': float(candle[3]),
                        'close': float(candle[4]),
                        'volume': float(candle[5]) if len(candle) > 5 else 0
                    })
            
            logger.debug(f"获取到 {len(result)} 条K线数据")
            return result
        except Exception as e:
            logger.error(f"获取K线失败 {symbol}: {e}")
            # 返回空列表而不是失败，让程序继续运行
            return []
    
    def place_market_order(self, symbol: str, side: str, size: float, test_mode: bool = False) -> Optional[Dict]:
        """下市价单"""
        if test_mode:
            logger.info(f"[测试模式] {side} {symbol} ${size:.2f}")
            return {
                'order_id': f"TEST_{int(time.time())}",
                'symbol': symbol,
                'side': side,
                'size': size,
                'status': 'filled',
                'test_mode': True
            }
        
        try:
            price = self.get_current_price(symbol)
            if not price:
                logger.error("无法获取当前价格")
                return None
            
            base_size = size / price
            
            if side == "BUY":
                order = self.client.market_order_buy(
                    product_id=symbol,
                    quote_size=str(size)
                )
            else:
                order = self.client.market_order_sell(
                    product_id=symbol,
                    base_size=str(base_size)
                )
            
            if hasattr(order, 'order_id'):
                order_id = order.order_id
                status = order.status if hasattr(order, 'status') else 'submitted'
            elif isinstance(order, dict):
                order_id = order.get('order_id', 'unknown')
                status = order.get('status', 'submitted')
            else:
                logger.error("订单响应格式不正确")
                return None
            
            logger.info(f"✅ 订单已提交: {side} {symbol} ${size:.2f}")
            
            return {
                'order_id': order_id,
                'symbol': symbol,
                'side': side,
                'size': size,
                'status': status,
                'test_mode': False
            }
        except Exception as e:
            logger.error(f"❌ 下单失败: {e}")
            return None
