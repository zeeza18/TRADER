"""Meta-Coordinator agent that synthesizes all agent outputs."""

import json
from typing import Any

from openai import AsyncOpenAI

from src.agents.base import AgentResponse, BaseAgent
from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class MetaCoordinator(BaseAgent):
    """
    The executive decision-maker that synthesizes all agent outputs
    and makes final trading decisions.
    """

    name = "meta_coordinator"
    description = "Synthesizes all agent outputs and makes final decisions"
    model = "gpt-4o"  # Using more capable model for coordination

    SYSTEM_PROMPT = """You are the Chief Investment Officer of an algorithmic trading system.
You receive analysis from multiple specialized AI agents and must make the final trading decision.

Your agents are:
1. News Analyst - Analyzes news and catalysts
2. Technical Analyst - Analyzes technical indicators and patterns
3. Visual Analyst - Analyzes chart patterns visually
4. Risk Manager - Evaluates position sizing and portfolio risk

Your job is to:
1. Weigh each agent's analysis based on the strategy being used
2. Identify consensus or conflicts between agents
3. Make the final BUY/SELL/HOLD decision with a conviction score
4. Set exact entry, stop-loss, and target prices

Respond with JSON:
{
    "decision": "buy" | "sell" | "hold" | "watch",
    "conviction": int (0-100),
    "final_score": int (0-100),
    "strategy": "news_momentum" | "institutional" | "sector_rotation" | "earnings" | "contrarian",
    "agent_agreement": {
        "consensus": boolean,
        "agreeing_agents": [list],
        "disagreeing_agents": [list]
    },
    "trade_params": {
        "entry_price": float,
        "stop_loss": float,
        "target_1": float,
        "target_2": float,
        "target_3": float,
        "position_size_pct": float
    },
    "timing": "immediate" | "wait_pullback" | "wait_breakout" | "not_now",
    "key_factors": [top 3 factors driving this decision],
    "risks": [top 3 risks to monitor],
    "reasoning": "Detailed explanation of the decision"
}

Decision Guidelines:
- BUY only if conviction >= 75 AND risk manager approved
- SELL existing positions if conviction drops below 40 OR stop loss hit
- HOLD if conviction is 40-75 (not strong enough signal)
- WATCH if setup is developing but not ready

Be decisive but conservative. Protecting capital is priority #1."""

    def __init__(self):
        super().__init__()
        self.client = AsyncOpenAI(api_key=settings.openai_api_key.get_secret_value())

    async def analyze(self, context: dict[str, Any]) -> AgentResponse:
        """Synthesize all agent outputs and make final decision."""
        try:
            stock = context.get("stock", {})
            agent_outputs = context.get("agent_outputs", {})
            portfolio = context.get("portfolio", {})
            strategy = context.get("strategy", "news_momentum")

            if not agent_outputs:
                return self._create_response(
                    success=True,
                    score=0,
                    signal="hold",
                    confidence=0,
                    reasoning="No agent outputs to synthesize",
                )

            # Format agent outputs
            formatted_outputs = self._format_agent_outputs(agent_outputs)

            user_prompt = f"""Make a trading decision for {stock.get('symbol')} ({stock.get('name')}):

STOCK INFO:
- Current Price: Rs.{stock.get('current_price')}
- Sector: {stock.get('sector')}
- Market Cap: {stock.get('market_cap')}

STRATEGY: {strategy}

AGENT ANALYSES:
{formatted_outputs}

PORTFOLIO CONTEXT:
- Total Capital: Rs.{portfolio.get('total_capital', settings.initial_capital)}
- Cash Available: Rs.{portfolio.get('cash_available', settings.initial_capital)}
- Open Positions: {portfolio.get('open_positions', 0)}/{settings.max_positions}
- Daily P&L: {portfolio.get('daily_pnl', 0)}%
- Weekly P&L: {portfolio.get('weekly_pnl', 0)}%

Based on all inputs, make your final decision as JSON."""

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,  # Low temperature for consistent decisions
                max_tokens=1500,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            result = json.loads(content) if content else {}

            # Log the decision
            logger.info(
                "Trading decision made",
                stock=stock.get("symbol"),
                decision=result.get("decision"),
                conviction=result.get("conviction"),
                strategy=strategy,
            )

            return self._create_response(
                success=True,
                score=result.get("final_score", 50),
                signal=result.get("decision", "hold"),
                confidence=result.get("conviction", 50),
                reasoning=result.get("reasoning", ""),
                data=result,
            )

        except Exception as e:
            return self._error_response(str(e))

    def _format_agent_outputs(self, agent_outputs: dict[str, AgentResponse]) -> str:
        """Format agent outputs for the prompt."""
        formatted = []

        for agent_name, response in agent_outputs.items():
            if isinstance(response, AgentResponse):
                formatted.append(
                    f"""
**{agent_name.upper()}**
- Signal: {response.signal}
- Score: {response.score}/100
- Confidence: {response.confidence}%
- Reasoning: {response.reasoning}
- Key Data: {json.dumps(response.data, indent=2)[:500]}
"""
                )
            elif isinstance(response, dict):
                formatted.append(
                    f"""
**{agent_name.upper()}**
- Signal: {response.get('signal', 'N/A')}
- Score: {response.get('score', 'N/A')}/100
- Confidence: {response.get('confidence', 'N/A')}%
- Reasoning: {response.get('reasoning', 'N/A')}
"""
                )

        return "\n".join(formatted)

    async def synthesize(
        self,
        stock: dict[str, Any],
        news_response: AgentResponse | None,
        technical_response: AgentResponse | None,
        visual_response: AgentResponse | None,
        risk_response: AgentResponse | None,
        portfolio: dict[str, Any],
        strategy: str = "news_momentum",
    ) -> AgentResponse:
        """
        Convenience method to synthesize specific agent responses.

        This is the main entry point for the trading pipeline.
        """
        agent_outputs = {}

        if news_response:
            agent_outputs["news_analyst"] = news_response
        if technical_response:
            agent_outputs["technical_analyst"] = technical_response
        if visual_response:
            agent_outputs["visual_analyst"] = visual_response
        if risk_response:
            agent_outputs["risk_manager"] = risk_response

        context = {
            "stock": stock,
            "agent_outputs": agent_outputs,
            "portfolio": portfolio,
            "strategy": strategy,
        }

        return await self.analyze(context)
