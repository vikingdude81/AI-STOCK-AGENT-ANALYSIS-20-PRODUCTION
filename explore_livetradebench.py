
#!/usr/bin/env python3
"""
LiveTradeBench Exploration Script
Test and understand the framework's capabilities
"""

import os
from datetime import datetime

def explore_livetradebench_api():
    """Explore LiveTradeBench's API and capabilities"""
    print("\n" + "="*70)
    print(">>> LIVETRADEBENCH EXPLORATION <<<")
    print("="*70)
    
    try:
        # Import LiveTradeBench modules
        print("\n[1/5] Importing LiveTradeBench...")
        import live_trade_bench as ltb
        print(f"✅ Successfully imported live-trade-bench v{ltb.__version__ if hasattr(ltb, '__version__') else 'unknown'}")
        
        # List available modules/classes
        print("\n[2/5] Available modules:")
        modules = [attr for attr in dir(ltb) if not attr.startswith('_')]
        for module in modules:
            print(f"  • {module}")
        
        # Check environment support
        print("\n[3/5] Environment support:")
        try:
            from live_trade_bench import StockEnv, PolymarketEnv
            print("✅ StockEnv available")
            print("✅ PolymarketEnv available")
        except ImportError as e:
            print(f"⚠️  Environment import: {e}")
        
        # Check agent framework
        print("\n[4/5] Agent framework:")
        try:
            from live_trade_bench import LLMAgent, ReActAgent
            print("✅ LLMAgent available")
            print("✅ ReActAgent available")
        except ImportError as e:
            print(f"⚠️  Agent import: {e}")
        
        # Check data streaming
        print("\n[5/5] Data streaming:")
        try:
            from live_trade_bench import MarketDataStream
            print("✅ MarketDataStream available")
        except ImportError as e:
            print(f"⚠️  Data stream import: {e}")
        
        print("\n" + "="*70)
        print(">>> EXPLORATION COMPLETE <<<")
        print("="*70)
        
        return True
        
    except ImportError as e:
        print(f"\n❌ Failed to import live-trade-bench: {e}")
        print("\nTroubleshooting:")
        print("1. Check package installation")
        print("2. Try: pip install live-trade-bench")
        print("3. Check Python version compatibility")
        return False


def test_stock_environment():
    """Test basic stock environment setup"""
    print("\n" + "="*70)
    print(">>> TESTING STOCK ENVIRONMENT <<<")
    print("="*70)
    
    try:
        from live_trade_bench import StockEnv
        
        # Initialize environment with minimal config
        print("\n[1/3] Initializing StockEnv...")
        env = StockEnv(
            tickers=['AAPL', 'MSFT', 'GOOGL'],  # Start small
            initial_cash=100000,
            observation_window=30  # Days of historical data
        )
        print("✅ Environment initialized")
        
        # Get initial observation
        print("\n[2/3] Getting initial observation...")
        obs = env.reset()
        print(f"✅ Observation received")
        print(f"  • Position shape: {obs['position'].shape if hasattr(obs, 'get') else 'N/A'}")
        print(f"  • Price data: {obs.get('price', {}).keys() if isinstance(obs, dict) else 'N/A'}")
        print(f"  • Market context: {len(obs.get('context', [])) if isinstance(obs, dict) else 'N/A'} items")
        
        # Test action space
        print("\n[3/3] Testing action space...")
        action = env.action_space.sample()  # Random allocation
        print(f"✅ Action space: {env.action_space}")
        print(f"  • Sample action: {action}")
        
        print("\n" + "="*70)
        print(">>> STOCK ENVIRONMENT TEST COMPLETE <<<")
        print("="*70)
        
        return env
        
    except Exception as e:
        print(f"\n❌ Stock environment test failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_llm_agent():
    """Test LLM agent configuration"""
    print("\n" + "="*70)
    print(">>> TESTING LLM AGENT <<<")
    print("="*70)
    
    try:
        from live_trade_bench import LLMAgent
        
        # Check API key configuration
        print("\n[1/3] Checking LLM configuration...")
        api_key = os.environ.get('OPENAI_API_KEY')
        if api_key:
            print("✅ OPENAI_API_KEY found in environment")
        else:
            print("⚠️  OPENAI_API_KEY not set (required for LLM agent)")
            print("   → Set in Replit Secrets for production use")
        
        # Show agent initialization
        print("\n[2/3] Agent configuration example:")
        print("""
        agent = LLMAgent(
            model='gpt-4-turbo',
            temperature=0.7,
            tools=['market_data', 'news_search', 'price_history'],
            memory_size=10  # Remember last 10 observations
        )
        """)
        
        print("\n[3/3] ReAct reasoning framework:")
        print("  • Thought: Analyzes market conditions")
        print("  • Action: Fetches data or makes decision")
        print("  • Observation: Processes results")
        print("  • Repeat: Until portfolio allocation decided")
        
        print("\n" + "="*70)
        print(">>> LLM AGENT OVERVIEW COMPLETE <<<")
        print("="*70)
        
        return True
        
    except Exception as e:
        print(f"\n❌ LLM agent test failed: {e}")
        return False


def show_integration_options():
    """Show how LiveTradeBench can integrate with existing system"""
    print("\n" + "="*70)
    print(">>> INTEGRATION OPTIONS WITH YOUR 8-AGENT SYSTEM <<<")
    print("="*70)
    
    print("""
    OPTION A: Data Streaming Only (Minimal Integration)
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    • Use LiveTradeBench JUST for real-time market data
    • Keep your existing 8-agent analysis
    • Feed fresh data to your agents instead of yfinance
    
    Benefits:
      ✅ Real-time price updates (no delays)
      ✅ Integrated news + social signals
      ✅ Minimal code changes
      ✅ No LLM costs
    
    Code Example:
    ```python
    from live_trade_bench import MarketDataStream
    
    stream = MarketDataStream(tickers=['AAPL', 'MSFT'])
    data = stream.get_latest()  # Real-time prices
    
    # Feed to your existing agents
    results = run_avengers_pipeline(universe=tickers, live_data=data)
    ```
    
    
    OPTION B: Hybrid System (Moderate Integration)
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    • Your 8 agents screen and score stocks
    • LiveTradeBench LLM validates top signals
    • FinRS manages positions
    
    Flow:
      Your Agents → Buy Signals → LLM Review → FinRS Execution
    
    Benefits:
      ✅ Keeps your proven screening
      ✅ Adds LLM reasoning for final validation
      ✅ Real-time news integration
      ⚠️  Moderate LLM costs (only for top signals)
    
    Code Example:
    ```python
    # Your agents find candidates
    results = run_avengers_pipeline(source='growth')
    buy_signals = results['buy_signals']
    
    # LLM validates with real-time context
    from live_trade_bench import LLMAgent
    agent = LLMAgent(model='gpt-4-turbo')
    
    for signal in buy_signals:
        validation = agent.validate_signal(
            ticker=signal['ticker'],
            agent_scores=signal['agents'],
            live_news=True
        )
        if validation['approved']:
            finrs_manager.execute_buy(signal['ticker'])
    ```
    
    
    OPTION C: Full Integration (Maximum)
    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    • LiveTradeBench manages entire portfolio
    • LLM makes allocation decisions
    • Your agents provide input as "tools"
    
    Benefits:
      ✅ Fully autonomous trading
      ✅ LLM adapts to market conditions
      ✅ Professional framework
      ⚠️  High LLM costs
      ⚠️  Less control over decisions
    
    Code Example:
    ```python
    from live_trade_bench import StockEnv, LLMAgent
    
    # Your agents as tools for LLM
    def agent_analysis_tool(ticker):
        results = run_avengers_pipeline(universe=[ticker])
        return results['buy_signals']
    
    agent = LLMAgent(
        tools=[agent_analysis_tool, 'market_data', 'news'],
        model='gpt-4-turbo'
    )
    
    env = StockEnv(tickers=get_growth_stocks())
    
    # LLM trades autonomously
    for day in range(365):
        obs = env.get_observation()
        action = agent.decide(obs)
        env.step(action)
    ```
    """)
    
    print("\n" + "="*70)
    print(">>> RECOMMENDATION <<<")
    print("="*70)
    print("""
    START WITH: Option A (Data Streaming)
    
    Why:
    1. Zero risk - your proven system stays intact
    2. Immediate benefit - real-time data vs yfinance delays
    3. Low cost - no LLM API calls
    4. Easy to test - minimal code changes
    
    NEXT STEP: Option B (Hybrid)
    
    After proving Option A works:
    1. Add LLM validation for high-conviction signals
    2. Use LLM to interpret news + technical confluence
    3. Keep human oversight
    
    FUTURE: Option C (Full Integration)
    
    Only if hybrid system proves superior:
    1. LLM demonstrates better decision-making
    2. You're comfortable with autonomous trading
    3. Cost/benefit justifies LLM expenses
    """)


def main():
    """Main exploration workflow"""
    print(f"\n{'#'*70}")
    print(f"### LiveTradeBench Exploration - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ###")
    print('#'*70)
    
    # Step 1: Explore API
    if not explore_livetradebench_api():
        print("\n⚠️  Package not installed. Install with:")
        print("   pip install live-trade-bench")
        return
    
    # Step 2: Test environment
    env = test_stock_environment()
    
    # Step 3: Test agent
    test_llm_agent()
    
    # Step 4: Show integration options
    show_integration_options()
    
    print(f"\n{'#'*70}")
    print("### EXPLORATION COMPLETE - Ready to discuss next steps! ###")
    print('#'*70)


if __name__ == "__main__":
    main()
