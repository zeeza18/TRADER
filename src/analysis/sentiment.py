"""Sentiment analysis using FinBERT and transformers."""

from typing import Any

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

from src.core.logging import get_logger

logger = get_logger(__name__)


class SentimentAnalyzer:
    """
    Sentiment analysis using FinBERT model.

    This runs on your local GPU (RTX 4060) for fast, free sentiment analysis.
    """

    MODEL_NAME = "ProsusAI/finbert"

    def __init__(self, device: str | None = None):
        """
        Initialize the sentiment analyzer.

        Args:
            device: Device to run on ('cuda', 'cpu', or None for auto-detect)
        """
        self.logger = logger

        # Auto-detect device
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"

        self.device = device
        self.logger.info(f"Initializing FinBERT on {device}")

        # Load model and tokenizer
        self._load_model()

    def _load_model(self):
        """Load the FinBERT model and tokenizer."""
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(self.MODEL_NAME)
            self.model = AutoModelForSequenceClassification.from_pretrained(self.MODEL_NAME)
            self.model.to(self.device)
            self.model.eval()

            # Create pipeline for easier inference
            self.pipeline = pipeline(
                "sentiment-analysis",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device == "cuda" else -1,
                max_length=512,
                truncation=True,
            )

            self.logger.info("FinBERT model loaded successfully")

        except Exception as e:
            self.logger.error(f"Error loading FinBERT: {e}")
            self.pipeline = None

    def analyze_text(self, text: str) -> dict[str, Any]:
        """
        Analyze sentiment of a single text.

        Args:
            text: Text to analyze

        Returns:
            Dict with label (positive/negative/neutral) and score (-1 to 1)
        """
        if not self.pipeline:
            return {"label": "neutral", "score": 0.0, "error": "Model not loaded"}

        try:
            # Truncate text if too long
            text = text[:1000]

            result = self.pipeline(text)[0]
            label = result["label"].lower()
            confidence = result["score"]

            # Convert to -1 to 1 scale
            if label == "positive":
                score = confidence
            elif label == "negative":
                score = -confidence
            else:
                score = 0.0

            return {
                "label": label,
                "score": round(score, 4),
                "confidence": round(confidence, 4),
            }

        except Exception as e:
            self.logger.error(f"Error analyzing text: {e}")
            return {"label": "neutral", "score": 0.0, "error": str(e)}

    def analyze_batch(self, texts: list[str], batch_size: int = 32) -> list[dict[str, Any]]:
        """
        Analyze sentiment of multiple texts efficiently.

        Args:
            texts: List of texts to analyze
            batch_size: Batch size for processing

        Returns:
            List of sentiment results
        """
        if not self.pipeline:
            return [{"label": "neutral", "score": 0.0, "error": "Model not loaded"}] * len(texts)

        results = []
        try:
            # Truncate texts
            texts = [t[:1000] for t in texts]

            # Process in batches
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                batch_results = self.pipeline(batch)

                for result in batch_results:
                    label = result["label"].lower()
                    confidence = result["score"]

                    if label == "positive":
                        score = confidence
                    elif label == "negative":
                        score = -confidence
                    else:
                        score = 0.0

                    results.append({
                        "label": label,
                        "score": round(score, 4),
                        "confidence": round(confidence, 4),
                    })

            self.logger.info(f"Analyzed {len(texts)} texts")

        except Exception as e:
            self.logger.error(f"Error in batch analysis: {e}")
            # Return neutral for failed items
            results = [{"label": "neutral", "score": 0.0, "error": str(e)}] * len(texts)

        return results

    def analyze_news_articles(
        self,
        articles: list[dict[str, str]],
    ) -> list[dict[str, Any]]:
        """
        Analyze sentiment of news articles.

        Args:
            articles: List of dicts with 'title' and optionally 'content' keys

        Returns:
            List of sentiment results with article info
        """
        # Prepare texts (title + summary/content)
        texts = []
        for article in articles:
            title = article.get("title", "")
            content = article.get("summary", article.get("content", ""))[:500]
            texts.append(f"{title}. {content}")

        # Analyze
        sentiments = self.analyze_batch(texts)

        # Combine with article info
        results = []
        for article, sentiment in zip(articles, sentiments):
            results.append({
                "title": article.get("title"),
                "source": article.get("source"),
                "url": article.get("url"),
                **sentiment,
            })

        return results

    def get_aggregate_sentiment(
        self,
        sentiments: list[dict[str, Any]],
        weighted: bool = True,
    ) -> dict[str, Any]:
        """
        Calculate aggregate sentiment from multiple analyses.

        Args:
            sentiments: List of sentiment results
            weighted: Whether to weight by confidence

        Returns:
            Aggregate sentiment stats
        """
        if not sentiments:
            return {
                "average_score": 0.0,
                "label": "neutral",
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
                "total_count": 0,
            }

        scores = []
        weights = []
        positive_count = 0
        negative_count = 0
        neutral_count = 0

        for s in sentiments:
            score = s.get("score", 0)
            confidence = s.get("confidence", 0.5)

            scores.append(score)
            weights.append(confidence if weighted else 1.0)

            label = s.get("label", "neutral")
            if label == "positive":
                positive_count += 1
            elif label == "negative":
                negative_count += 1
            else:
                neutral_count += 1

        # Weighted average
        if sum(weights) > 0:
            avg_score = sum(s * w for s, w in zip(scores, weights)) / sum(weights)
        else:
            avg_score = 0.0

        # Determine overall label
        if avg_score > 0.1:
            overall_label = "positive"
        elif avg_score < -0.1:
            overall_label = "negative"
        else:
            overall_label = "neutral"

        return {
            "average_score": round(avg_score, 4),
            "label": overall_label,
            "positive_count": positive_count,
            "negative_count": negative_count,
            "neutral_count": neutral_count,
            "total_count": len(sentiments),
            "positive_ratio": round(positive_count / len(sentiments), 2) if sentiments else 0,
        }

    def benchmark_speed(self, num_samples: int = 100) -> dict[str, Any]:
        """
        Benchmark sentiment analysis speed.

        Args:
            num_samples: Number of samples to test

        Returns:
            Benchmark results
        """
        import time

        sample_texts = [
            "The company reported strong quarterly earnings, beating analyst expectations.",
            "Stock prices fell sharply after disappointing guidance from management.",
            "The market remained stable today with mixed trading signals.",
        ] * (num_samples // 3 + 1)

        sample_texts = sample_texts[:num_samples]

        # Warm up
        _ = self.analyze_batch(sample_texts[:5])

        # Benchmark
        start = time.time()
        _ = self.analyze_batch(sample_texts)
        elapsed = time.time() - start

        return {
            "num_samples": num_samples,
            "total_time_seconds": round(elapsed, 2),
            "samples_per_second": round(num_samples / elapsed, 1),
            "device": self.device,
        }
