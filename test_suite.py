
#!/usr/bin/env python3
"""
Comprehensive Test Suite for AI Stock Agent Analysis System
Tests all components, performance, and integration
"""

import unittest
import time
import json
import os
from datetime import datetime
from ai_stock_agent_analysis import (
    agent_alchemy_screen,
    agent_tepper_valuation,
    agent_value_score,
    agent_ricci_peers,
    agent_deltalag,
    agent_magnet_confirmation,
    agent_mshgfn_timing,
    agent_dynamic_ml_vote,
    agent_finrs_risk,
    agent_batch_sentiment_analysis,
    DataCache,
    run_avengers_pipeline,
    CONFIG
)

class TestDataCache(unittest.TestCase):
    """Test data caching performance"""
    
    def test_cache_initialization(self):
        """Test cache can be initialized"""
        cache = DataCache()
        self.assertIsNotNone(cache)
        self.assertEqual(len(cache.stock_info), 0)
    
    def test_cache_prefetch(self):
        """Test batch data prefetching"""
        cache = DataCache()
        test_tickers = ['AAPL', 'MSFT', 'GOOGL']
        
        start = time.time()
        cache.prefetch(test_tickers, verbose=False)
        duration = time.time() - start
        
        self.assertTrue(cache._prefetched)
        self.assertGreater(len(cache.stock_info), 0)
        print(f"\n✓ Cache prefetch: {len(test_tickers)} stocks in {duration:.2f}s")
    
    def test_cache_correlation_matrix(self):
        """Test correlation matrix generation"""
        cache = DataCache()
        cache.prefetch(['AAPL', 'MSFT', 'GOOGL'], verbose=False)
        
        if cache.correlation_matrix is not None:
            self.assertGreater(len(cache.correlation_matrix), 0)
            print(f"✓ Correlation matrix: {cache.correlation_matrix.shape}")

class TestAgentPerformance(unittest.TestCase):
    """Test individual agent performance"""
    
    @classmethod
    def setUpClass(cls):
        """Set up cache once for all tests"""
        cls.cache = DataCache()
        cls.test_tickers = ['AAPL', 'MSFT', 'NVDA', 'GOOGL', 'TSLA']
        cls.cache.prefetch(cls.test_tickers, verbose=False)
    
    def test_alchemy_screening(self):
        """Test Alchemy screening speed"""
        start = time.time()
        candidates, data = agent_alchemy_screen(
            self.test_tickers, 
            cache=self.cache, 
            verbose=False
        )
        duration = time.time() - start
        
        self.assertIsInstance(candidates, list)
        print(f"\n✓ Alchemy: {len(self.test_tickers)} stocks in {duration:.2f}s")
    
    def test_tepper_valuation(self):
        """Test Tepper valuation speed"""
        start = time.time()
        passed, growth = agent_tepper_valuation(
            'AAPL', 
            cache=self.cache, 
            verbose=False
        )
        duration = time.time() - start
        
        self.assertIsInstance(passed, bool)
        print(f"✓ Tepper: 1 stock in {duration:.2f}s")
    
    def test_value_score(self):
        """Test value scoring speed"""
        start = time.time()
        score, metrics = agent_value_score(
            'AAPL', 
            cache=self.cache, 
            verbose=False
        )
        duration = time.time() - start
        
        self.assertIsInstance(score, (int, float))
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)
        print(f"✓ Value Score: 1 stock in {duration:.2f}s (score: {score})")
    
    def test_ricci_peers(self):
        """Test Ricci peer detection speed"""
        start = time.time()
        peers = agent_ricci_peers(
            'AAPL', 
            self.test_tickers, 
            cache=self.cache, 
            verbose=False
        )
        duration = time.time() - start
        
        self.assertIsInstance(peers, list)
        print(f"✓ Ricci: 1 stock in {duration:.2f}s ({len(peers)} peers)")
    
    def test_mshgfn_timing(self):
        """Test MS-HGFN timing analysis speed"""
        start = time.time()
        passed, trend = agent_mshgfn_timing(
            'AAPL', 
            cache=self.cache, 
            verbose=False
        )
        duration = time.time() - start
        
        self.assertIsInstance(passed, bool)
        self.assertIsInstance(trend, dict)
        print(f"✓ MS-HGFN: 1 stock in {duration:.2f}s")
    
    def test_ml_vote(self):
        """Test ML voting speed"""
        start = time.time()
        passed, conf = agent_dynamic_ml_vote(
            'AAPL', 
            cache=self.cache, 
            verbose=False
        )
        duration = time.time() - start
        
        self.assertIsInstance(passed, bool)
        self.assertIsInstance(conf, float)
        print(f"✓ ML Vote: 1 stock in {duration:.2f}s (conf: {conf:.2%})")

class TestFullPipeline(unittest.TestCase):
    """Test complete pipeline integration"""
    
    def test_mini_pipeline(self):
        """Test full pipeline on small universe"""
        test_universe = ['AAPL', 'MSFT', 'NVDA', 'GOOGL', 'META']
        
        print(f"\n{'='*70}")
        print("RUNNING MINI PIPELINE TEST")
        print('='*70)
        
        start = time.time()
        results = run_avengers_pipeline(
            universe=test_universe,
            save_results=False,
            verbose=True
        )
        duration = time.time() - start
        
        # Validate results structure
        self.assertIn('buy_signals', results)
        self.assertIn('watchlist', results)
        self.assertIn('rejected', results)
        self.assertIn('market_conditions', results)
        
        total_analyzed = (
            len(results['buy_signals']) + 
            len(results['watchlist']) + 
            len(results['rejected'])
        )
        
        print(f"\n{'='*70}")
        print("PIPELINE TEST RESULTS")
        print('='*70)
        print(f"Duration: {duration:.2f}s")
        print(f"Speed: {duration/len(test_universe):.2f}s per stock")
        print(f"Buy Signals: {len(results['buy_signals'])}")
        print(f"Watchlist: {len(results['watchlist'])}")
        print(f"Rejected: {len(results['rejected'])}")
        print(f"Total Analyzed: {total_analyzed}/{len(test_universe)}")
        print('='*70)
        
        self.assertGreater(total_analyzed, 0)
        self.assertLessEqual(duration, 120)  # Should complete in under 2 minutes

class TestFinRSIntegration(unittest.TestCase):
    """Test FinRS Portfolio Manager integration"""
    
    def test_portfolio_initialization(self):
        """Test portfolio manager can be initialized"""
        from finrs_portfolio_manager import FinRSPortfolioManager
        
        manager = FinRSPortfolioManager(initial_cash=100000)
        self.assertEqual(manager.portfolio['cash'], 100000)
        print("\n✓ Portfolio Manager: Initialized successfully")
    
    def test_position_sizing(self):
        """Test risk-sensitive position sizing"""
        from finrs_portfolio_manager import FinRSPortfolioManager
        
        manager = FinRSPortfolioManager(initial_cash=100000)
        shares = manager.calculate_position_size('AAPL', 150.0, signal_strength=1.0)
        
        self.assertGreater(shares, 0)
        print(f"✓ Position Sizing: {shares} shares calculated")

class TestPerformanceMetrics(unittest.TestCase):
    """Test performance benchmarks"""
    
    def test_config_optimization(self):
        """Verify optimized configuration"""
        self.assertEqual(CONFIG['scanner']['rate_limit_delay'], 1)
        self.assertEqual(CONFIG['scanner']['ml_n_estimators'], 30)
        self.assertEqual(CONFIG['scanner']['max_stocks_per_scan'], 25)
        self.assertTrue(CONFIG['performance']['parallel_downloads'])
        print("\n✓ Configuration: Optimized settings verified")
    
    def test_cache_vs_nocache(self):
        """Compare performance with and without cache"""
        test_tickers = ['AAPL', 'MSFT', 'GOOGL']
        
        # Without cache
        start = time.time()
        for ticker in test_tickers:
            agent_mshgfn_timing(ticker, cache=None, verbose=False)
        no_cache_time = time.time() - start
        
        # With cache
        cache = DataCache()
        cache.prefetch(test_tickers, verbose=False)
        
        start = time.time()
        for ticker in test_tickers:
            agent_mshgfn_timing(ticker, cache=cache, verbose=False)
        cache_time = time.time() - start
        
        speedup = no_cache_time / cache_time if cache_time > 0 else 1
        
        print(f"\n✓ Cache Performance:")
        print(f"  Without cache: {no_cache_time:.2f}s")
        print(f"  With cache: {cache_time:.2f}s")
        print(f"  Speedup: {speedup:.2f}x")
        
        self.assertLess(cache_time, no_cache_time)

def run_all_tests():
    """Run all tests and generate report"""
    print("\n" + "="*70)
    print("AI STOCK AGENT ANALYSIS - COMPREHENSIVE TEST SUITE")
    print("="*70)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestDataCache))
    suite.addTests(loader.loadTestsFromTestCase(TestAgentPerformance))
    suite.addTests(loader.loadTestsFromTestCase(TestFullPipeline))
    suite.addTests(loader.loadTestsFromTestCase(TestFinRSIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestPerformanceMetrics))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Generate summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Tests Run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.wasSuccessful():
        print("\n✅ ALL TESTS PASSED!")
    else:
        print("\n❌ SOME TESTS FAILED")
    
    print("="*70)
    
    return result

if __name__ == "__main__":
    run_all_tests()
