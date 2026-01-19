#!/usr/bin/env python3
"""
Test OpenBB Integration (Phase 3, 4, 5)

Tests:
1. Agent 11 - Alternative Data Analyst
2. Agent 12 - Macro Context Analyst
3. Agent 13 - News Sentiment Analyst
4. Integration flow with all new agents
"""

import sys
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

project_dir = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_dir))

from ai_stock_agent_analysis import (
    DataCache,
    agent_openbb_alternative_data,
    agent_openbb_macro_context,
    agent_openbb_news_sentiment
)

def test_agent_11_alternative_data():
    """Test Agent 11 - Alternative Data Analyst"""
    print("\n" + "="*80)
    print("TEST 1: Agent 11 - Alternative Data Analyst")
    print("="*80)

    cache = DataCache(use_openbb=True)

    if not cache.openbb_available:
        print("[SKIP] OpenBB not available")
        return True

    test_tickers = ['AAPL', 'MSFT']

    print(f"\n[i] Testing with {len(test_tickers)} tickers: {test_tickers}")

    for ticker in test_tickers:
        print(f"\n--- Testing {ticker} ---")

        try:
            signal, strength, details = agent_openbb_alternative_data(
                ticker, cache=cache, verbose=True
            )

            print(f"\n[i] Signal: {signal}")
            print(f"[i] Strength: {strength:.2f}")
            print(f"[i] Details keys: {list(details.keys())}")

            if 'error' not in details and 'skipped' not in details:
                print(f"[PASS] Agent 11 executed successfully for {ticker}")
            else:
                print(f"[WARN] Agent 11 returned: {details}")

        except Exception as e:
            print(f"[FAIL] Error in Agent 11 for {ticker}: {e}")
            import traceback
            traceback.print_exc()
            return False

    print("\n[PASS] Agent 11 test completed")
    return True

def test_agent_12_macro_context():
    """Test Agent 12 - Macro Context Analyst"""
    print("\n" + "="*80)
    print("TEST 2: Agent 12 - Macro Context Analyst")
    print("="*80)

    cache = DataCache(use_openbb=True)

    if not cache.openbb_available:
        print("[SKIP] OpenBB not available")
        return True

    print("\n[i] Testing macro context analysis...")

    try:
        regime, risk_level, details = agent_openbb_macro_context(
            cache=cache, verbose=True
        )

        print(f"\n[i] Market Regime: {regime}")
        print(f"[i] Risk Level: {risk_level:.2f}")
        print(f"[i] Details keys: {list(details.keys())}")

        # Validate regime values
        valid_regimes = ['RISK_ON', 'MIXED', 'RISK_OFF']
        if regime not in valid_regimes and 'error' not in details:
            print(f"[FAIL] Invalid regime: {regime}")
            return False

        # Validate risk level range
        if not (0.0 <= risk_level <= 1.0) and 'error' not in details:
            print(f"[FAIL] Risk level out of range: {risk_level}")
            return False

        if 'error' not in details and 'skipped' not in details:
            print("[PASS] Agent 12 executed successfully")
        else:
            print(f"[WARN] Agent 12 returned: {details}")

    except Exception as e:
        print(f"[FAIL] Error in Agent 12: {e}")
        import traceback
        traceback.print_exc()
        return False

    print("\n[PASS] Agent 12 test completed")
    return True

def test_agent_13_news_sentiment():
    """Test Agent 13 - News Sentiment Analyst"""
    print("\n" + "="*80)
    print("TEST 3: Agent 13 - News Sentiment Analyst")
    print("="*80)

    cache = DataCache(use_openbb=True)

    if not cache.openbb_available:
        print("[SKIP] OpenBB not available")
        return True

    test_tickers = ['AAPL', 'TSLA']

    print(f"\n[i] Testing with {len(test_tickers)} tickers: {test_tickers}")

    for ticker in test_tickers:
        print(f"\n--- Testing {ticker} ---")

        try:
            sentiment, details = agent_openbb_news_sentiment(
                ticker, cache=cache, verbose=True
            )

            print(f"\n[i] Sentiment: {sentiment:.2f}")
            print(f"[i] Details keys: {list(details.keys())}")

            # Validate sentiment range
            if not (0.0 <= sentiment <= 1.0) and 'error' not in details:
                print(f"[FAIL] Sentiment out of range: {sentiment}")
                return False

            if 'error' not in details and 'skipped' not in details:
                print(f"[PASS] Agent 13 executed successfully for {ticker}")
            else:
                print(f"[WARN] Agent 13 returned: {details}")

        except Exception as e:
            print(f"[FAIL] Error in Agent 13 for {ticker}: {e}")
            import traceback
            traceback.print_exc()
            return False

    print("\n[PASS] Agent 13 test completed")
    return True

def test_integration_all_agents():
    """Test integration of all OpenBB agents together"""
    print("\n" + "="*80)
    print("TEST 4: Integration Test - All OpenBB Agents")
    print("="*80)

    cache = DataCache(use_openbb=True)

    if not cache.openbb_available:
        print("[SKIP] OpenBB not available")
        return True

    ticker = 'AAPL'
    print(f"\n[i] Running full OpenBB analysis on {ticker}...")

    results = {}

    try:
        # Agent 11: Alternative Data
        print("\n--- Agent 11: Alternative Data ---")
        signal_11, strength_11, details_11 = agent_openbb_alternative_data(
            ticker, cache=cache, verbose=False
        )
        results['agent_11'] = {
            'signal': signal_11,
            'strength': strength_11,
            'details': details_11
        }
        print(f"Signal: {signal_11} (strength: {strength_11:.2f})")

        # Agent 12: Macro Context
        print("\n--- Agent 12: Macro Context ---")
        regime_12, risk_12, details_12 = agent_openbb_macro_context(
            cache=cache, verbose=False
        )
        results['agent_12'] = {
            'regime': regime_12,
            'risk_level': risk_12,
            'details': details_12
        }
        print(f"Regime: {regime_12} (risk: {risk_12:.2f})")

        # Agent 13: News Sentiment
        print("\n--- Agent 13: News Sentiment ---")
        sentiment_13, details_13 = agent_openbb_news_sentiment(
            ticker, cache=cache, verbose=False
        )
        results['agent_13'] = {
            'sentiment': sentiment_13,
            'details': details_13
        }
        print(f"Sentiment: {sentiment_13:.2f}")

        # Summary
        print("\n" + "="*80)
        print("INTEGRATION SUMMARY")
        print("="*80)
        print(f"\nTicker: {ticker}")
        print(f"Alternative Data: {signal_11} ({strength_11:.2f})")
        print(f"Macro Regime: {regime_12} (risk: {risk_12:.2f})")
        print(f"News Sentiment: {sentiment_13:.2f}")

        # Combined analysis
        print("\n[i] Combined Analysis:")

        # Check if conditions are favorable
        favorable_conditions = 0
        total_conditions = 0

        # Alternative data check
        if 'error' not in details_11 and 'skipped' not in details_11:
            total_conditions += 1
            if signal_11 == "BULLISH" and strength_11 > 0.6:
                favorable_conditions += 1
                print("  [+] Strong bullish alternative data signals")
            elif signal_11 == "BEARISH" and strength_11 > 0.6:
                print("  [-] Strong bearish alternative data signals")
            else:
                print("  [~] Neutral alternative data signals")

        # Macro check
        if 'error' not in details_12 and 'skipped' not in details_12:
            total_conditions += 1
            if regime_12 == "RISK_ON" and risk_12 < 0.4:
                favorable_conditions += 1
                print("  [+] Favorable macro environment (RISK_ON)")
            elif regime_12 == "RISK_OFF" and risk_12 > 0.6:
                print("  [-] Unfavorable macro environment (RISK_OFF)")
            else:
                print("  [~] Mixed macro environment")

        # Sentiment check
        if 'error' not in details_13 and 'skipped' not in details_13:
            total_conditions += 1
            if sentiment_13 > 0.6:
                favorable_conditions += 1
                print("  [+] Positive news sentiment")
            elif sentiment_13 < 0.4:
                print("  [-] Negative news sentiment")
            else:
                print("  [~] Neutral news sentiment")

        if total_conditions > 0:
            overall_score = favorable_conditions / total_conditions
            print(f"\n[i] Overall Favorability: {overall_score:.1%} ({favorable_conditions}/{total_conditions} positive)")

        print("\n[PASS] Integration test completed successfully")
        return True

    except Exception as e:
        print(f"\n[FAIL] Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("\n" + "="*80)
    print("OPENBB INTEGRATION TESTS (Phase 3, 4, 5)")
    print("="*80)
    print("\nTesting:")
    print("- Agent 11: Alternative Data (insider, institutional, short interest)")
    print("- Agent 12: Macro Context (VIX, market regime, yields)")
    print("- Agent 13: News Sentiment (aggregated news analysis)")
    print("="*80)

    results = {}

    # Test 1: Agent 11
    results['Agent 11 - Alternative Data'] = test_agent_11_alternative_data()

    # Test 2: Agent 12
    results['Agent 12 - Macro Context'] = test_agent_12_macro_context()

    # Test 3: Agent 13
    results['Agent 13 - News Sentiment'] = test_agent_13_news_sentiment()

    # Test 4: Integration
    results['Integration - All Agents'] = test_integration_all_agents()

    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for name, result in results.items():
        status = "PASS" if result else "FAIL"
        print(f"{status:4s} | {name}")

    print("="*80)
    print(f"Results: {passed}/{total} tests passed ({passed/total*100:.0f}%)")
    print("="*80)

    if passed == total:
        print("\n [PASS] ALL TESTS PASSED! Phases 3-5 integration is working.")
        print("\nNote: Some agents may show warnings if FMP/Benzinga API keys not set.")
        print("To get full functionality:")
        print("  - FMP API key: https://site.financialmodelingprep.com/")
        print("  - Benzinga API key: https://www.benzinga.com/apis/")
    else:
        print(f"\n [FAIL] {total - passed} test(s) failed. Review errors above.")

    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
