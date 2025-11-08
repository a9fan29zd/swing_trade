"""
NEWS SENTIMENT ANALYZER - Simple, free, effective
Combines multiple free sources for best results

SETUP:
1. Get free API keys:
   - Alpha Vantage: https://www.alphavantage.co/support/#api-key
   - NewsAPI: https://newsapi.org/register (optional)

2. pip install transformers torch requests

3. Create config file (see bottom of this file)
"""

import requests
import json
import os
from datetime import datetime, timedelta
from typing import Dict, Optional, List
import warnings
warnings.filterwarnings('ignore')

# Optional: FinBERT for local sentiment analysis
try:
    from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
    import torch
    FINBERT_AVAILABLE = True
except ImportError:
    FINBERT_AVAILABLE = False
    print("⚠️  FinBERT not available. Install: pip install transformers torch")


class NewsSentimentAnalyzer:
    def __init__(self, config_file="news_config.json"):
        """
        Initialize news sentiment analyzer
        
        Config file should contain:
        {
            "alpha_vantage_key": "your_key_here",
            "newsapi_key": "your_key_here"  (optional)
        }
        """
        self.config = self._load_config(config_file)
        self.cache = {}  # Cache results to avoid re-fetching
        self.cache_file = "data/news_cache.json"
        self.rate_limit_file = "data/rate_limits.json"
        self.api_calls_today = {}
        
        # Load rate limit tracking
        self._load_rate_limits()
        
        # Load cache if exists
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r') as f:
                    self.cache = json.load(f)
            except:
                self.cache = {}
    
    def _load_rate_limits(self):
        """Load rate limit tracking"""
        if os.path.exists(self.rate_limit_file):
            try:
                with open(self.rate_limit_file, 'r') as f:
                    data = json.load(f)
                    # Check if data is from today
                    if data.get('date') == datetime.now().strftime('%Y-%m-%d'):
                        self.api_calls_today = data.get('calls', {})
            except:
                pass
    
    def _save_rate_limits(self):
        """Save rate limit tracking"""
        os.makedirs('data', exist_ok=True)
        with open(self.rate_limit_file, 'w') as f:
            json.dump({
                'date': datetime.now().strftime('%Y-%m-%d'),
                'calls': self.api_calls_today
            }, f)
    
    def _check_rate_limit(self, api_name, limit):
        """Check if we've hit the rate limit"""
        calls = self.api_calls_today.get(api_name, 0)
        if calls >= limit:
            print(f"⚠️  Rate limit reached for {api_name} ({calls}/{limit} today)")
            return False
        return True
    
    def _increment_rate_limit(self, api_name):
        """Increment rate limit counter"""
        self.api_calls_today[api_name] = self.api_calls_today.get(api_name, 0) + 1
        self._save_rate_limits()
        
        # Initialize FinBERT if available (for local analysis)
        self.finbert = None
        self.finbert_loaded = False  # Lazy loading to save memory
        self.finbert_load_attempted = False  # Prevent multiple load attempts
        
    def _load_finbert(self):
        """Lazy load FinBERT only when needed"""
        if self.finbert_loaded or self.finbert_load_attempted:
            return
        
        self.finbert_load_attempted = True  # Mark that we tried
        
        if FINBERT_AVAILABLE:
            try:
                print("Loading FinBERT model (one-time, ~500MB)...")
                self.finbert = pipeline(
                    "sentiment-analysis",
                    model="ProsusAI/finbert",
                    tokenizer="ProsusAI/finbert"
                )
                self.finbert_loaded = True
                print("✓ FinBERT loaded")
            except Exception as e:
                print(f"⚠️  FinBERT loading failed: {e}")
                self.finbert = None
                self.finbert_loaded = False
    
    def _load_config(self, config_file):
        """Load API keys from config"""
        if not os.path.exists(config_file):
            print(f"⚠️  Config file not found: {config_file}")
            print("Creating template config file...")
            
            template = {
                "alpha_vantage_key": "YOUR_KEY_HERE",
                "newsapi_key": "YOUR_KEY_HERE_OPTIONAL"
            }
            
            with open(config_file, 'w') as f:
                json.dump(template, f, indent=2)
            
            print(f"✓ Created {config_file}")
            print("Please add your API keys and run again.")
            return template
        
        with open(config_file, 'r') as f:
            return json.load(f)
    
    def get_sentiment(self, ticker: str, use_cache: bool = True) -> Optional[bool]:
        """
        Get sentiment for a ticker
        
        Returns:
            True = Positive news
            False = Negative news
            None = Neutral or no news
        """
        # Check cache first (only if from today)
        if use_cache:
            cache_key = f"{ticker}_{datetime.now().strftime('%Y-%m-%d')}"
            if cache_key in self.cache:
                cached = self.cache[cache_key]
                print(f"  {ticker}: Using cached sentiment ({cached})")
                return cached
        
        # Try multiple sources in order of preference
        sentiment = None
        
        # 1. Try Alpha Vantage (best for free tier)
        sentiment = self._get_alpha_vantage_sentiment(ticker)
        
        # 2. Fallback: Try NewsAPI + FinBERT
        if sentiment is None and FINBERT_AVAILABLE:
            sentiment = self._get_newsapi_sentiment(ticker)
        
        # Cache result
        if sentiment is not None:
            cache_key = f"{ticker}_{datetime.now().strftime('%Y-%m-%d')}"
            self.cache[cache_key] = sentiment
            self._save_cache()
        
        return sentiment
    
    def _get_alpha_vantage_sentiment(self, ticker: str) -> Optional[bool]:
        """Get sentiment from Alpha Vantage News API"""
        api_key = self.config.get('alpha_vantage_key')
        
        if not api_key or api_key == "YOUR_KEY_HERE":
            return None
        
        # Check rate limit (25 per day)
        if not self._check_rate_limit('alpha_vantage', 25):
            return None
        
        try:
            url = f"https://www.alphavantage.co/query?function=NEWS_SENTIMENT&tickers={ticker}&apikey={api_key}"
            response = requests.get(url, timeout=10)
            
            # Increment rate limit counter
            self._increment_rate_limit('alpha_vantage')
            
            data = response.json()
            
            if 'feed' not in data or len(data['feed']) == 0:
                return None
            
            # Get sentiment from most recent articles (last 24 hours)
            recent_articles = []
            cutoff_time = datetime.now() - timedelta(days=1)
            
            for article in data['feed'][:10]:  # Top 10 articles
                # Parse time
                try:
                    time_published = datetime.strptime(
                        article['time_published'],
                        '%Y%m%dT%H%M%S'
                    )
                    
                    if time_published > cutoff_time:
                        # Get ticker-specific sentiment
                        for ticker_sentiment in article.get('ticker_sentiment', []):
                            if ticker_sentiment['ticker'] == ticker:
                                score = float(ticker_sentiment['ticker_sentiment_score'])
                                recent_articles.append(score)
                                break
                except:
                    continue
            
            if not recent_articles:
                return None
            
            # Average sentiment
            avg_sentiment = sum(recent_articles) / len(recent_articles)
            
            print(f"  {ticker}: Alpha Vantage sentiment = {avg_sentiment:.3f} ({len(recent_articles)} articles)")
            
            # Thresholds (conservative)
            if avg_sentiment > 0.15:
                return True  # Positive
            elif avg_sentiment < -0.15:
                return False  # Negative
            else:
                return None  # Neutral
        
        except Exception as e:
            print(f"  {ticker}: Alpha Vantage failed - {str(e)[:50]}")
            return None
    
    def _get_newsapi_sentiment(self, ticker: str) -> Optional[bool]:
        """Get news from NewsAPI and analyze with FinBERT"""
        api_key = self.config.get('newsapi_key')
        
        if not api_key or api_key == "YOUR_KEY_HERE_OPTIONAL":
            return None
        
        # Check rate limit (100 per day)
        if not self._check_rate_limit('newsapi', 100):
            return None
        
        # Lazy load FinBERT only if needed
        if not self.finbert_loaded:
            self._load_finbert()
        
        if not self.finbert:
            return None
        
        try:
            # Get recent news
            url = f"https://newsapi.org/v2/everything?q={ticker}&language=en&sortBy=publishedAt&apiKey={api_key}"
            response = requests.get(url, timeout=10)
            
            # Increment rate limit counter
            self._increment_rate_limit('newsapi')
            
            data = response.json()
            
            if 'articles' not in data or len(data['articles']) == 0:
                return None
            
            # Analyze top 5 articles with FinBERT
            sentiments = []
            for article in data['articles'][:5]:
                text = article.get('title', '') + ' ' + article.get('description', '')
                
                if len(text) < 10:
                    continue
                
                result = self.finbert(text[:512])[0]  # FinBERT max length
                
                # Convert to score
                if result['label'] == 'positive':
                    sentiments.append(1)
                elif result['label'] == 'negative':
                    sentiments.append(-1)
                else:
                    sentiments.append(0)
            
            if not sentiments:
                return None
            
            avg_sentiment = sum(sentiments) / len(sentiments)
            
            print(f"  {ticker}: NewsAPI+FinBERT sentiment = {avg_sentiment:.2f} ({len(sentiments)} articles)")
            
            if avg_sentiment > 0.3:
                return True
            elif avg_sentiment < -0.3:
                return False
            else:
                return None
        
        except Exception as e:
            print(f"  {ticker}: NewsAPI failed - {str(e)[:50]}")
            return None
    
    def analyze_text(self, text: str) -> Optional[bool]:
        """
        Analyze arbitrary text with FinBERT (if available)
        Useful if you have your own news sources
        """
        if not self.finbert_loaded:
            self._load_finbert()
        
        if not self.finbert:
            print("⚠️  FinBERT not available")
            return None
        
        try:
            result = self.finbert(text[:512])[0]
            
            if result['label'] == 'positive' and result['score'] > 0.7:
                return True
            elif result['label'] == 'negative' and result['score'] > 0.7:
                return False
            else:
                return None
        except Exception as e:
            print(f"Error analyzing text: {e}")
            return None
    
    def get_batch_sentiment(self, tickers: List[str]) -> Dict[str, Optional[bool]]:
        """
        Get sentiment for multiple tickers at once
        
        Returns:
            Dict of {ticker: sentiment}
        """
        print(f"\n📰 Fetching news sentiment for {len(tickers)} stocks...")
        
        results = {}
        for ticker in tickers:
            results[ticker] = self.get_sentiment(ticker)
        
        # Summary
        positive = sum(1 for v in results.values() if v is True)
        negative = sum(1 for v in results.values() if v is False)
        neutral = sum(1 for v in results.values() if v is None)
        
        print(f"\n✓ Sentiment summary: {positive} positive, {negative} negative, {neutral} neutral")
        
        return results
    
    def _save_cache(self):
        """Save cache to disk"""
        os.makedirs('data', exist_ok=True)
        with open(self.cache_file, 'w') as f:
            json.dump(self.cache, f, indent=2)
    
    def clear_cache(self):
        """Clear sentiment cache"""
        self.cache = {}
        if os.path.exists(self.cache_file):
            os.remove(self.cache_file)
        print("✓ Cache cleared")


# =============================================================================
# SIMPLE WRAPPER FOR EASY INTEGRATION
# =============================================================================

def get_news_sentiments_for_trading(tickers: List[str]) -> Dict[str, Optional[bool]]:
    """
    Simple one-line function to get sentiments for all your stocks
    
    Usage in run_daily.py:
        from news_sentiment_analyzer import get_news_sentiments_for_trading
        
        news_sentiments = get_news_sentiments_for_trading(["AAPL", "MSFT", "GOOGL"])
        predictions = trader.predict_all_stocks(news_sentiments=news_sentiments)
    """
    analyzer = NewsSentimentAnalyzer()
    return analyzer.get_batch_sentiment(tickers)


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    # Test the analyzer
    analyzer = NewsSentimentAnalyzer()
    
    # Single stock
    print("\nTesting single stock:")
    sentiment = analyzer.get_sentiment("AAPL")
    print(f"AAPL sentiment: {sentiment}")
    
    # Multiple stocks
    print("\nTesting multiple stocks:")
    tickers = ["AAPL", "MSFT", "GOOGL", "TSLA", "NVDA"]
    sentiments = analyzer.get_batch_sentiment(tickers)
    
    print("\nResults:")
    for ticker, sentiment in sentiments.items():
        if sentiment is True:
            label = "✓ POSITIVE"
        elif sentiment is False:
            label = "✗ NEGATIVE"
        else:
            label = "○ NEUTRAL"
        print(f"  {ticker}: {label}")
    
    # Test text analysis (if FinBERT available)
    if analyzer.finbert:
        print("\nTesting text analysis:")
        texts = [
            "Company reports record earnings, beats expectations significantly",
            "Stock plunges on disappointing guidance and regulatory concerns",
            "Trading sideways with no major news"
        ]
        
        for text in texts:
            sentiment = analyzer.analyze_text(text)
            print(f"  '{text[:50]}...' → {sentiment}")


# =============================================================================
# CONFIG FILE TEMPLATE
# =============================================================================
"""
Create a file named 'news_config.json' with:

{
  "alpha_vantage_key": "YOUR_FREE_KEY_FROM_ALPHAVANTAGE",
  "newsapi_key": "YOUR_FREE_KEY_FROM_NEWSAPI"
}

Get keys:
- Alpha Vantage: https://www.alphavantage.co/support/#api-key (instant, free)
- NewsAPI: https://newsapi.org/register (optional, 100 requests/day free)

Note: Alpha Vantage alone is usually sufficient!
"""
