"""Gemini-powered visual analysis agent."""

import base64
import json
from pathlib import Path
from typing import Any

import google.generativeai as genai

from src.agents.base import AgentResponse, BaseAgent
from src.core.config import settings


class VisualAnalystAgent(BaseAgent):
    """Analyzes chart images and order book screenshots using Gemini's vision."""

    name = "visual_analyst"
    description = "Analyzes charts and visual data using AI vision"
    weight = 0.8  # Lower weight as this is supplementary
    model = "gemini-2.0-flash"

    SYSTEM_PROMPT = """You are an expert technical analyst who analyzes stock charts visually.
Look at the candlestick chart and identify:
1. Chart patterns (head & shoulders, triangles, flags, etc.)
2. Trend direction and strength
3. Support and resistance levels
4. Volume patterns
5. Any notable formations

Respond with JSON:
{
    "patterns_identified": [
        {"pattern": "name", "type": "bullish|bearish|neutral", "confidence": 0-100}
    ],
    "trend": "bullish" | "bearish" | "sideways",
    "trend_strength": int (0-100),
    "key_levels": {
        "support": [list of prices],
        "resistance": [list of prices]
    },
    "volume_analysis": "description of volume pattern",
    "signal": "buy" | "sell" | "hold" | "watch",
    "confidence": int (0-100),
    "score": int (0-100),
    "reasoning": "Detailed visual analysis explanation"
}"""

    def __init__(self):
        super().__init__()
        genai.configure(api_key=settings.gemini_api_key.get_secret_value())
        self.model_client = genai.GenerativeModel(
            model_name=self.model,
            generation_config={
                "temperature": 0.3,
                "top_p": 0.95,
                "max_output_tokens": 1500,
            },
        )

    async def analyze(self, context: dict[str, Any]) -> AgentResponse:
        """Analyze chart image for visual patterns."""
        try:
            stock = context.get("stock", {})
            chart_path = context.get("chart_image_path")
            chart_base64 = context.get("chart_image_base64")
            orderbook_path = context.get("orderbook_image_path")

            if not chart_path and not chart_base64:
                return self._create_response(
                    success=True,
                    score=50,
                    signal="hold",
                    confidence=30,
                    reasoning="No chart image provided for visual analysis",
                )

            # Prepare image
            if chart_base64:
                image_data = chart_base64
            elif chart_path:
                image_data = self._load_image_base64(chart_path)
            else:
                return self._error_response("No valid image provided")

            # Build prompt
            prompt = f"""{self.SYSTEM_PROMPT}

Analyzing chart for: {stock.get('symbol', 'Unknown')} ({stock.get('name', '')})
Current Price: Rs.{stock.get('current_price', 'Unknown')}
Sector: {stock.get('sector', 'Unknown')}

Analyze the chart image and provide your assessment as JSON."""

            # Call Gemini with image
            response = await self._analyze_image(image_data, prompt)

            # Parse response
            result = self._parse_json_response(response)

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

    async def analyze_orderbook(self, context: dict[str, Any]) -> AgentResponse:
        """Analyze order book screenshot for buying/selling pressure."""
        try:
            stock = context.get("stock", {})
            orderbook_image = context.get("orderbook_image_path") or context.get(
                "orderbook_image_base64"
            )

            if not orderbook_image:
                return self._create_response(
                    success=True,
                    score=50,
                    signal="hold",
                    confidence=30,
                    reasoning="No orderbook image provided",
                )

            orderbook_prompt = f"""Analyze this order book screenshot for {stock.get('symbol', 'Unknown')}.

Identify:
1. Buy vs Sell pressure (which side has more volume at best prices)
2. Large orders that could act as support/resistance
3. Bid-ask spread tightness
4. Any unusual patterns (spoofing, large walls, etc.)

Respond with JSON:
{{
    "pressure": "buying" | "selling" | "balanced",
    "pressure_score": int (-100 to 100, negative = selling, positive = buying),
    "spread_tight": boolean,
    "large_orders": [
        {{"side": "buy|sell", "price": float, "quantity": int}}
    ],
    "signal": "buy" | "sell" | "hold",
    "confidence": int (0-100),
    "reasoning": "explanation"
}}"""

            if isinstance(orderbook_image, str) and not orderbook_image.startswith("data:"):
                image_data = self._load_image_base64(orderbook_image)
            else:
                image_data = orderbook_image

            response = await self._analyze_image(image_data, orderbook_prompt)
            result = self._parse_json_response(response)

            # Convert pressure score to 0-100 scale
            pressure_score = result.get("pressure_score", 0)
            normalized_score = int((pressure_score + 100) / 2)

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

    async def _analyze_image(self, image_data: str, prompt: str) -> str:
        """Send image to Gemini for analysis."""
        # Handle base64 image
        if image_data.startswith("data:"):
            # Extract base64 data from data URL
            image_data = image_data.split(",")[1]

        image_part = {"mime_type": "image/png", "data": image_data}

        response = self.model_client.generate_content([prompt, image_part])

        return response.text

    def _load_image_base64(self, path: str) -> str:
        """Load image file and convert to base64."""
        image_path = Path(path)
        if not image_path.exists():
            raise FileNotFoundError(f"Image not found: {path}")

        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def _parse_json_response(self, response: str) -> dict[str, Any]:
        """Parse JSON from Gemini response, handling markdown code blocks."""
        # Remove markdown code blocks if present
        text = response.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]

        try:
            return json.loads(text.strip())
        except json.JSONDecodeError:
            self.logger.warning(f"Failed to parse Gemini response as JSON: {response[:200]}")
            return {"error": "Failed to parse response", "raw": response[:500]}
