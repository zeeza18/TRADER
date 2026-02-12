"""OpenAI-powered agents for news analysis, technical analysis, and risk management."""

import json
from typing import Any

from openai import AsyncOpenAI

from src.agents.base import AgentResponse, BaseAgent
from src.core.config import settings


class OpenAIAgent(BaseAgent):
    """Base class for OpenAI-powered agents."""

    model: str = "gpt-4o-mini"

    def __init__(self):
        super().__init__()
        self.client = AsyncOpenAI(api_key=settings.openai_api_key.get_secret_value())

    async def _call_openai(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 1000,
    ) -> dict[str, Any]:
        """Make a call to OpenAI API and parse JSON response."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            return json.loads(content) if content else {}

        except Exception as e:
            self.logger.error(f"OpenAI API error: {e}")
            raise


class NewsAnalystAgent(OpenAIAgent):
    """Analyzes news articles for trading signals."""

    name = "news_analyst"
    description = "Analyzes news for catalysts and trading signals"
    weight = 1.2  # Slightly higher weight for news-driven strategies

    SYSTEM_PROMPT = """You are an expert financial news analyst specializing in Indian stock markets.
Analyze the provided news articles and determine their impact on the given stock.

You must respond with a JSON object containing:
{
    "sentiment": "bullish" | "bearish" | "neutral",
    "sentiment_score": float (-1.0 to 1.0),
    "impact_score": int (0-100, how much this will move the stock),
    "urgency": "critical" | "high" | "medium" | "low",
    "signal": "buy" | "sell" | "hold" | "watch",
    "confidence": int (0-100),
    "catalysts": [list of identified catalysts],
    "risks": [list of identified risks],
    "price_impact": {
        "direction": "up" | "down" | "neutral",
        "magnitude_pct": float (expected % move),
        "timeframe": "immediate" | "short_term" | "medium_term"
    },
    "reasoning": "Brief explanation of analysis"
}

Focus on:
- Earnings surprises and guidance changes
- Policy/regulatory changes (RBI, SEBI, govt)
- Sector-wide trends
- Management changes or corporate actions
- Global factors affecting Indian markets"""

    async def analyze(self, context: dict[str, Any]) -> AgentResponse:
        """Analyze news articles for a stock."""
        try:
            stock = context.get("stock", {})
            news_articles = context.get("news", [])

            if not news_articles:
                return self._create_response(
                    success=True,
                    score=50,
                    signal="hold",
                    confidence=30,
                    reasoning="No recent news to analyze",
                )

            # Format news for analysis
            news_text = "\n\n".join(
                [
                    f"**{article.get('title', 'No title')}**\n"
                    f"Source: {article.get('source', 'Unknown')} | "
                    f"Date: {article.get('published_at', 'Unknown')}\n"
                    f"{article.get('content', article.get('summary', 'No content'))[:500]}"
                    for article in news_articles[:10]  # Limit to 10 articles
                ]
            )

            user_prompt = f"""Analyze the following news for {stock.get('symbol', 'Unknown')} ({stock.get('name', '')}):

Sector: {stock.get('sector', 'Unknown')}
Current Price: Rs.{stock.get('current_price', 'Unknown')}

NEWS ARTICLES:
{news_text}

Provide your analysis as JSON."""

            result = await self._call_openai(self.SYSTEM_PROMPT, user_prompt)

            # Convert to normalized score (0-100)
            sentiment_score = result.get("sentiment_score", 0)
            impact_score = result.get("impact_score", 50)
            normalized_score = int(((sentiment_score + 1) / 2) * impact_score)

            return self._create_response(
                success=True,
                score=normalized_score,
                signal=result.get("signal", "hold"),
                confidence=result.get("confidence", 50),
                reasoning=result.get("reasoning", ""),
                data=result,
            )

        except Exception as e:
            return self._error_response(str(e))


class TechnicalAgent(OpenAIAgent):
    """Analyzes technical indicators for trading signals."""

    name = "technical_analyst"
    description = "Analyzes technical indicators and chart patterns"
    weight = 1.0

    SYSTEM_PROMPT = """You are an expert technical analyst specializing in Indian stock markets.
Analyze the provided technical indicators and determine trading signals.

You must respond with a JSON object containing:
{
    "trend": "bullish" | "bearish" | "sideways",
    "trend_strength": int (0-100),
    "signal": "buy" | "sell" | "hold" | "watch",
    "confidence": int (0-100),
    "score": int (0-100),
    "support_levels": [list of key support prices],
    "resistance_levels": [list of key resistance prices],
    "patterns_identified": [list of chart patterns seen],
    "indicator_confluence": {
        "bullish_indicators": [list],
        "bearish_indicators": [list],
        "neutral_indicators": [list]
    },
    "entry_zone": {"low": float, "high": float},
    "stop_loss": float,
    "targets": [float, float, float],
    "reasoning": "Brief explanation of technical setup"
}

Key indicators to consider:
- Moving Averages (20, 50, 200 EMA/SMA)
- RSI (overbought >70, oversold <30)
- MACD (signal line crossovers)
- Bollinger Bands (squeeze, breakout)
- Volume patterns
- Support/Resistance levels"""

    async def analyze(self, context: dict[str, Any]) -> AgentResponse:
        """Analyze technical indicators."""
        try:
            stock = context.get("stock", {})
            indicators = context.get("technical_indicators", {})
            price_data = context.get("price_data", [])

            if not indicators:
                return self._create_response(
                    success=True,
                    score=50,
                    signal="hold",
                    confidence=30,
                    reasoning="Insufficient technical data",
                )

            # Format indicators for analysis
            user_prompt = f"""Analyze technical indicators for {stock.get('symbol', 'Unknown')}:

Current Price: Rs.{stock.get('current_price', 'Unknown')}

TECHNICAL INDICATORS:
- RSI(14): {indicators.get('rsi', 'N/A')}
- MACD: {indicators.get('macd', 'N/A')} | Signal: {indicators.get('macd_signal', 'N/A')}
- 20 EMA: Rs.{indicators.get('ema_20', 'N/A')}
- 50 EMA: Rs.{indicators.get('ema_50', 'N/A')}
- 200 SMA: Rs.{indicators.get('sma_200', 'N/A')}
- Bollinger Upper: Rs.{indicators.get('bb_upper', 'N/A')}
- Bollinger Lower: Rs.{indicators.get('bb_lower', 'N/A')}
- ATR(14): {indicators.get('atr', 'N/A')}
- Volume vs Avg: {indicators.get('volume_ratio', 'N/A')}x
- 52-Week High: Rs.{indicators.get('high_52w', 'N/A')}
- 52-Week Low: Rs.{indicators.get('low_52w', 'N/A')}

RECENT PRICE ACTION (last 5 days):
{self._format_price_data(price_data[-5:] if price_data else [])}

Provide your technical analysis as JSON."""

            result = await self._call_openai(self.SYSTEM_PROMPT, user_prompt)

            return self._create_response(
                success=True,
                score=result.get("score", 50),
                signal=result.get("signal", "hold"),
                confidence=result.get("confidence", 50),
                reasoning=result.get("reasoning", ""),
                data=result,
            )

        except Exception as e:
            return self._error_response(str(e))

    def _format_price_data(self, price_data: list) -> str:
        """Format price data for prompt."""
        if not price_data:
            return "No recent price data available"

        return "\n".join(
            [
                f"- {p.get('date', 'N/A')}: O={p.get('open')} H={p.get('high')} "
                f"L={p.get('low')} C={p.get('close')} V={p.get('volume')}"
                for p in price_data
            ]
        )


class RiskManagerAgent(OpenAIAgent):
    """Evaluates trade risk and calculates position sizing."""

    name = "risk_manager"
    description = "Evaluates risk and determines position sizing"
    weight = 1.5  # High weight - risk management is critical

    SYSTEM_PROMPT = """You are an expert risk manager for an algorithmic trading system.
Evaluate the proposed trade and determine if it meets risk criteria.

Portfolio Rules:
- Maximum 2% risk per trade
- Maximum 15% position size
- Maximum 7 open positions
- Maximum 30% in any single sector
- Correlation limit: 0.7 between positions

You must respond with a JSON object containing:
{
    "approved": boolean,
    "risk_score": int (0-100, higher = more risky),
    "position_size_pct": float (recommended position as % of capital),
    "position_shares": int (number of shares to buy),
    "stop_loss_price": float,
    "stop_loss_pct": float (distance from entry),
    "risk_amount": float (amount at risk in INR),
    "risk_reward_ratio": float,
    "concerns": [list of risk concerns],
    "portfolio_impact": {
        "new_sector_exposure": float (% after this trade),
        "correlation_with_existing": float,
        "positions_after": int
    },
    "reasoning": "Explanation of risk assessment"
}

Be conservative. When in doubt, reduce position size or reject."""

    async def analyze(self, context: dict[str, Any]) -> AgentResponse:
        """Evaluate trade risk."""
        try:
            stock = context.get("stock", {})
            proposed_trade = context.get("proposed_trade", {})
            portfolio = context.get("portfolio", {})
            signal_data = context.get("signal_data", {})

            user_prompt = f"""Evaluate this proposed trade:

STOCK: {stock.get('symbol')} ({stock.get('name')})
Sector: {stock.get('sector')}
Current Price: Rs.{stock.get('current_price')}

PROPOSED TRADE:
- Signal: {proposed_trade.get('signal', 'buy')}
- Entry Price: Rs.{proposed_trade.get('entry_price')}
- Suggested Stop Loss: Rs.{proposed_trade.get('stop_loss')}
- Target 1: Rs.{proposed_trade.get('target_1')}
- Target 2: Rs.{proposed_trade.get('target_2')}
- Conviction: {signal_data.get('conviction', 50)}%

CURRENT PORTFOLIO:
- Total Capital: Rs.{portfolio.get('total_capital', 500000)}
- Cash Available: Rs.{portfolio.get('cash_available', 500000)}
- Open Positions: {portfolio.get('open_positions', 0)}/{settings.max_positions}
- Sector Exposure: {json.dumps(portfolio.get('sector_exposure', {}))}

RISK SETTINGS:
- Max Risk Per Trade: {settings.max_risk_per_trade_pct * 100}%
- Max Position Size: {settings.max_position_pct * 100}%
- Max Sector Exposure: {settings.max_sector_pct * 100}%

Evaluate and provide risk assessment as JSON."""

            result = await self._call_openai(self.SYSTEM_PROMPT, user_prompt, temperature=0.1)

            # Risk score inverted for final score (low risk = high score)
            risk_score = result.get("risk_score", 50)
            approval_score = 100 - risk_score if result.get("approved", False) else 0

            return self._create_response(
                success=True,
                score=approval_score,
                signal="buy" if result.get("approved", False) else "hold",
                confidence=100 - risk_score,
                reasoning=result.get("reasoning", ""),
                data=result,
            )

        except Exception as e:
            return self._error_response(str(e))


# Import json for RiskManagerAgent prompt
import json
