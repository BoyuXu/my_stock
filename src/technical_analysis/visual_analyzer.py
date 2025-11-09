"""Analyze stock charts using LLM vision capabilities."""

import base64
from pathlib import Path
from typing import Dict, List

from src.utils.logging import LoggerMixin


class VisualAnalyzer(LoggerMixin):
    """Analyze K-line charts using LLM vision."""

    def __init__(self, llm_provider):
        """
        Initialize visual analyzer.

        Args:
            llm_provider: LLM provider with image support (OpenAI GPT-4V or similar)
        """
        self.llm_provider = llm_provider

    async def analyze_chart(
        self, chart_path: Path, indicators: Dict, ticker: str
    ) -> Dict:
        """
        Analyze K-line chart using LLM vision.

        Args:
            chart_path: Path to the chart image
            indicators: Technical indicator data
            ticker: Stock ticker symbol

        Returns:
            {
                'visual_analysis': str,
                'buy_signals': List[str],
                'sell_signals': List[str],
                'technical_score': int (0-100),
            }
        """
        # Read and encode image
        image_base64 = self._encode_image(chart_path)

        # Build analysis prompt
        prompt = self._build_analysis_prompt(ticker, indicators)

        # Call LLM with image
        try:
            response = await self._call_vision_llm(prompt, image_base64)
            return self._parse_response(response)

        except Exception as e:
            self.logger.error(f"Visual analysis failed for {ticker}: {e}")
            # Return fallback response
            return {
                "visual_analysis": f"图表分析不可用: {str(e)}",
                "buy_signals": [],
                "sell_signals": [],
                "technical_score": 50,
            }

    def _encode_image(self, image_path: Path) -> str:
        """Encode image to base64 string."""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def _build_analysis_prompt(self, ticker: str, indicators: Dict) -> str:
        """Build analysis prompt with indicator context."""
        trend_desc = {
            "strong_uptrend": "强势上升趋势",
            "uptrend": "上升趋势",
            "downtrend": "下降趋势",
            "sideways": "横盘震荡",
        }

        prompt = f"""
请以专业技术分析师的角度分析{ticker}的K线图。

## 当前技术指标数据

**价格信息：**
- 当前价格: ¥{indicators['current_price']}
- MA5: ¥{indicators['ma5']}
- MA20 (白线/持股线): ¥{indicators['ma20']} (价格{indicators['price_vs_ma20']})
- MA60 (黄线/大哥线): ¥{indicators['ma60']} (价格{indicators['price_vs_ma60']})

**动量指标：**
- RSI(14): {indicators['rsi']} {'(超买)' if indicators['rsi'] > 70 else '(超卖)' if indicators['rsi'] < 30 else '(正常)'}
- MACD DIF: {indicators['macd']['dif']}
- MACD DEA: {indicators['macd']['dea']}
- MACD 柱状线: {indicators['macd']['histogram']}

**趋势判断：**
- 当前趋势: {trend_desc.get(indicators['trend'], indicators['trend'])}

**成交量分析：**
- 近5日平均: {indicators['volume_analysis']['recent_avg']:,}
- 整体平均: {indicators['volume_analysis']['overall_avg']:,}
- 量能状态: {indicators['volume_analysis']['status']}

**均线信号：**
- {indicators['ma_signals']['description'] if indicators['ma_signals']['description'] else '无明显交叉信号'}

## 分析要求

请从以下角度综合分析K线图：

1. **趋势分析**
   - 观察K线整体走势（上升/下降/横盘）
   - 均线系统排列（多头/空头/混乱）
   - 趋势的强弱和持续性

2. **形态识别**
   - 是否出现经典K线形态（锤子线、吞没、启明星等）
   - 是否处于突破/回调/反转阶段
   - 支撑位和阻力位位置

3. **量价关系**
   - 价格上涨时的成交量变化
   - 是否出现价量背离
   - 量能是否配合趋势

4. **关键信号**
   - 金叉/死叉信号
   - 回踩支撑线的机会
   - 突破重要阻力的信号
   - 顶部/底部形态

5. **风险提示**
   - 潜在的回调风险
   - 止损位建议
   - 不确定性因素

## 输出格式

请按以下JSON格式输出分析结果：

```json
{{
  "visual_analysis": "详细的图表分析文字（200-300字）",
  "buy_signals": ["买入信号1", "买入信号2", ...],
  "sell_signals": ["卖出信号1", "卖出信号2", ...],
  "technical_score": 75,
  "confidence": "高/中/低"
}}
```

**评分标准（technical_score）：**
- 90-100: 强烈买入，多项技术指标共振
- 75-89: 买入，趋势向好但有小瑕疵
- 60-74: 观望，信号不明确
- 40-59: 偏空，存在技术性风险
- 0-39: 卖出/观望，技术面走坏

请确保分析客观、专业，基于图表和指标数据做出判断。
"""
        return prompt

    async def _call_vision_llm(self, prompt: str, image_base64: str) -> str:
        """
        Call LLM with vision capability.

        Note: This is a placeholder. The actual implementation depends on
        the LLM provider's API for image input.
        """
        # For OpenAI GPT-4 Vision
        if hasattr(self.llm_provider, "client"):
            try:
                from openai import AsyncOpenAI

                if isinstance(self.llm_provider.client, AsyncOpenAI):
                    response = await self.llm_provider.client.chat.completions.create(
                        model="gpt-4-vision-preview",
                        messages=[
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt},
                                    {
                                        "type": "image_url",
                                        "image_url": {
                                            "url": f"data:image/png;base64,{image_base64}"
                                        },
                                    },
                                ],
                            }
                        ],
                        max_tokens=1500,
                        temperature=0.3,
                    )
                    return response.choices[0].message.content

            except Exception as e:
                self.logger.error(f"OpenAI Vision API call failed: {e}")
                raise

        # Fallback: Use text-only analysis with indicator data
        self.logger.warning(
            "LLM provider doesn't support vision, using text-only analysis"
        )
        return await self.llm_provider.score_stock(
            prompt, temperature=0.3
        )

    def _parse_response(self, response: str) -> Dict:
        """
        Parse LLM response into structured format.

        Args:
            response: LLM's analysis text

        Returns:
            Structured analysis dictionary
        """
        import json
        import re

        # Try to extract JSON from response
        json_match = re.search(r"```json\s*(\{.*?\})\s*```", response, re.DOTALL)

        if json_match:
            try:
                result = json.loads(json_match.group(1))
                return {
                    "visual_analysis": result.get("visual_analysis", response),
                    "buy_signals": result.get("buy_signals", []),
                    "sell_signals": result.get("sell_signals", []),
                    "technical_score": result.get("technical_score", 50),
                }
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse JSON from LLM response")

        # Fallback: Extract from text
        return {
            "visual_analysis": response,
            "buy_signals": self._extract_signals(response, "买入"),
            "sell_signals": self._extract_signals(response, "卖出"),
            "technical_score": self._extract_score(response),
        }

    def _extract_signals(self, text: str, signal_type: str) -> List[str]:
        """Extract buy/sell signals from text."""
        signals = []

        # Look for bullet points or numbered lists mentioning the signal type
        pattern = rf"[•\-\d\.]\s*([^。\n]+{signal_type}[^。\n]+)"
        matches = re.findall(pattern, text)

        for match in matches[:3]:  # Limit to top 3
            signals.append(match.strip())

        return signals

    def _extract_score(self, text: str) -> int:
        """Extract technical score from text."""
        # Look for patterns like "评分: 75" or "technical_score: 75"
        score_match = re.search(r"(?:评分|score)[:：\s]+(\d+)", text, re.IGNORECASE)

        if score_match:
            try:
                score = int(score_match.group(1))
                return max(0, min(100, score))  # Clamp to 0-100
            except ValueError:
                pass

        # Default to neutral score
        return 50
