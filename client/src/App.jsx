import React, { useState, useEffect, useMemo } from 'react';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, Legend, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line
} from 'recharts';
import { 
  TrendingUp, Activity, Shield, Zap, Search, BarChart2, Tag, Play, RefreshCw, 
  DollarSign, AlertTriangle, Clock, CheckCircle, XCircle, Info, X, Brain,
  GitBranch, Network, Target, LineChart as LineChartIcon, Bot, Lightbulb, Filter
} from 'lucide-react';
import './index.css';

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884d8', '#82ca9d', '#ffc658'];

const getSourceColor = (source) => {
  switch (source) {
    case 'growth': return 'bg-purple-100 text-purple-800';
    case 'value': return 'bg-blue-100 text-blue-800';
    case 'tech': return 'bg-indigo-100 text-indigo-800';
    case 'consumer': return 'bg-pink-100 text-pink-800';
    case 'healthcare': return 'bg-emerald-100 text-emerald-800';
    default: return 'bg-slate-100 text-slate-800';
  }
};

const getAssessmentColor = (assessment) => {
  switch (assessment) {
    case 'UNDERVALUED': return 'text-emerald-600';
    case 'FAIR VALUE': return 'text-blue-600';
    case 'OVERVALUED': return 'text-rose-600';
    default: return 'text-slate-600';
  }
};

const Card = ({ children, className = "" }) => (
  <div className={`bg-white rounded-lg shadow-md p-4 border border-slate-100 ${className}`}>
    {children}
  </div>
);

const Badge = ({ children, color = "blue", className = "" }) => {
  const styles = {
    blue: "bg-blue-100 text-blue-800",
    green: "bg-emerald-100 text-emerald-800",
    red: "bg-rose-100 text-rose-800",
    yellow: "bg-amber-100 text-amber-800",
    purple: "bg-purple-100 text-purple-800",
  };
  return (
    <span className={`px-2 py-1 rounded-full text-xs font-semibold ${styles[color] || styles.blue} ${className}`}>
      {children}
    </span>
  );
};

const Metric = ({ label, value, subtext, icon: Icon, trend }) => (
  <div className="flex items-start space-x-3">
    <div className="p-2 bg-slate-100 rounded-lg">
      {Icon && <Icon className="w-5 h-5 text-slate-600" />}
    </div>
    <div>
      <p className="text-sm text-slate-500 font-medium">{label}</p>
      <div className="flex items-baseline space-x-2">
        <h4 className="text-xl font-bold text-slate-900">{value}</h4>
        {trend !== undefined && (
          <span className={`text-xs font-medium ${trend > 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
            {trend > 0 ? '+' : ''}{trend}%
          </span>
        )}
      </div>
      {subtext && <p className="text-xs text-slate-400 mt-1">{subtext}</p>}
    </div>
  </div>
);

const LoadingSpinner = () => (
  <div className="flex items-center justify-center p-8">
    <RefreshCw className="w-8 h-8 text-blue-500 animate-spin" />
  </div>
);

const StockRow = ({ stock, onClick, isSelected }) => {
  const trendQuality = stock.agents?.mshgfn?.trend_data?.trend_quality || 'N/A';
  const confidence = stock.agents?.dynamic_ml?.confidence || 0;
  const assessment = stock.agents?.value_score?.metrics?.assessment || 'N/A';
  const shortReturn = stock.agents?.mshgfn?.trend_data?.short_return || 0;
  
  return (
    <tr 
      onClick={() => onClick(stock)}
      className={`cursor-pointer hover:bg-slate-50 transition-colors ${isSelected ? 'bg-blue-50' : ''}`}
    >
      <td className="px-4 py-3">
        <div className="flex items-center space-x-2">
          <span className="font-bold text-slate-800">{stock.ticker}</span>
          {stock.signal === 'BUY' && <Badge color="green">BUY</Badge>}
        </div>
      </td>
      <td className="px-4 py-3">
        <span className={`px-2 py-1 rounded text-xs font-medium ${getSourceColor(stock.source)}`}>
          {stock.source || 'unknown'}
        </span>
      </td>
      <td className="px-4 py-3 text-sm text-slate-600">{stock.screening_data?.sector || 'N/A'}</td>
      <td className="px-4 py-3">
        <span className={`text-sm font-medium ${getAssessmentColor(assessment)}`}>
          {assessment}
        </span>
      </td>
      <td className="px-4 py-3">
        <span className={`text-sm ${shortReturn >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
          {shortReturn >= 0 ? '+' : ''}{shortReturn.toFixed(2)}%
        </span>
      </td>
      <td className="px-4 py-3 text-sm text-slate-600">{trendQuality}</td>
      <td className="px-4 py-3">
        <div className="flex items-center">
          <div className="w-16 h-2 bg-slate-200 rounded-full overflow-hidden">
            <div 
              className="h-full bg-blue-500 rounded-full" 
              style={{ width: `${confidence * 100}%` }}
            />
          </div>
          <span className="ml-2 text-xs text-slate-500">{(confidence * 100).toFixed(0)}%</span>
        </div>
      </td>
    </tr>
  );
};

const AGENT_INFO = [
  {
    id: 'alchemy',
    name: 'Alchemy Screener',
    icon: Search,
    color: 'bg-amber-100 text-amber-700',
    description: 'Filters for small/mid cap stocks with high free cash flow yield and efficient growth metrics.',
    metrics: ['FCF Yield', 'Growth Efficiency', 'Market Cap Filter']
  },
  {
    id: 'tepper',
    name: 'Tepper Valuation',
    icon: DollarSign,
    color: 'bg-emerald-100 text-emerald-700',
    description: 'Uses reverse DCF analysis to calculate implied growth rate and determine if stock is undervalued.',
    metrics: ['Implied Growth Rate', 'DCF Analysis', 'Value Assessment']
  },
  {
    id: 'ricci',
    name: 'Ricci Flow',
    icon: GitBranch,
    color: 'bg-purple-100 text-purple-700',
    description: 'Detects peer groups using geometric curvature analysis from network topology research.',
    metrics: ['Cluster Members', 'Curvature Score', 'Peer Similarity']
  },
  {
    id: 'magnet',
    name: 'MaGNet Confirmation',
    icon: Network,
    color: 'bg-blue-100 text-blue-700',
    description: 'Validates stock momentum using network effect analysis and cluster return comparison.',
    metrics: ['Cluster Return', 'Network Score', 'Pass/Fail']
  },
  {
    id: 'deltalag',
    name: 'DeltaLag Signal',
    icon: Activity,
    color: 'bg-rose-100 text-rose-700',
    description: 'Detects lead-lag relationships between stocks to identify momentum leaders.',
    metrics: ['Signal Strength', 'Stability Bonus', 'Lead Score']
  },
  {
    id: 'mshgfn',
    name: 'MS-HGFN Timing',
    icon: LineChartIcon,
    color: 'bg-indigo-100 text-indigo-700',
    description: 'Multi-scale trend alignment using hierarchical graph networks for optimal timing.',
    metrics: ['Trend Quality', 'Trend Strength', 'Alignment Score']
  },
  {
    id: 'dynamic_ml',
    name: 'Dynamic ML Vote',
    icon: Bot,
    color: 'bg-cyan-100 text-cyan-700',
    description: 'Machine learning model that provides final confirmation vote with confidence score.',
    metrics: ['Confidence %', 'Pass/Fail', 'Model Score']
  },
  {
    id: 'value_score',
    name: 'Value Assessment',
    icon: Target,
    color: 'bg-orange-100 text-orange-700',
    description: 'Comprehensive valuation scoring combining multiple fundamental metrics.',
    metrics: ['Total Score', 'Assessment', 'Value Rank']
  }
];

const AgentsInfoModal = ({ isOpen, onClose }) => {
  if (!isOpen) return null;
  
  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
        <div className="sticky top-0 bg-white border-b px-6 py-4 flex justify-between items-center">
          <div className="flex items-center space-x-3">
            <Brain className="w-6 h-6 text-blue-500" />
            <h2 className="text-xl font-bold">The 8 Analysis Agents</h2>
          </div>
          <button onClick={onClose} className="p-2 hover:bg-slate-100 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="p-6">
          <p className="text-slate-600 mb-6">
            This system uses 8 specialized AI agents based on 2025 academic research to analyze stocks 
            from different perspectives. Each agent focuses on a specific aspect of stock analysis.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {AGENT_INFO.map(agent => (
              <div key={agent.id} className="border rounded-lg p-4 hover:shadow-md transition-shadow">
                <div className="flex items-center space-x-3 mb-2">
                  <div className={`p-2 rounded-lg ${agent.color}`}>
                    <agent.icon className="w-5 h-5" />
                  </div>
                  <h3 className="font-bold">{agent.name}</h3>
                </div>
                <p className="text-sm text-slate-600 mb-3">{agent.description}</p>
                <div className="flex flex-wrap gap-1">
                  {agent.metrics.map(m => (
                    <span key={m} className="px-2 py-0.5 bg-slate-100 text-slate-600 text-xs rounded">
                      {m}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

const ExpandableAgentCard = ({ title, icon: Icon, color, borderColor, pass, children, expandedContent, isExpanded, onToggle }) => (
  <div 
    className={`p-3 rounded-lg border ${color} ${borderColor} cursor-pointer transition-all hover:shadow-md ${isExpanded ? 'ring-2 ring-offset-1 ring-blue-400' : ''}`}
    onClick={onToggle}
  >
    <div className="flex items-center justify-between mb-2">
      <div className="flex items-center space-x-2">
        <Icon className={`w-4 h-4 ${borderColor.replace('border-', 'text-').replace('-200', '-600')}`} />
        <span className="font-medium text-sm">{title}</span>
      </div>
      <div className="flex items-center space-x-2">
        {pass !== undefined && (
          <span className={`text-xs px-2 py-0.5 rounded ${pass ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
            {pass ? 'PASS' : 'FAIL'}
          </span>
        )}
        <span className="text-xs text-slate-400">{isExpanded ? '▼' : '▶'}</span>
      </div>
    </div>
    <div className="space-y-1 text-xs">
      {children}
    </div>
    {isExpanded && expandedContent && (
      <div className="mt-3 pt-3 border-t border-slate-200 text-xs space-y-2 bg-white/50 p-2 rounded">
        {expandedContent}
      </div>
    )}
  </div>
);

const AgentBreakdown = ({ agents, screening, technicalScore, signal }) => {
  const [expandedAgent, setExpandedAgent] = useState(null);
  
  if (!agents) return null;
  
  const screeningData = screening || {};
  const tepperPass = agents.tepper?.pass;
  const magnetPass = agents.magnet?.pass;
  const mshgfnPass = agents.mshgfn?.pass;
  const mlPass = agents.dynamic_ml?.pass;
  
  const coreAgentsPassing = [tepperPass, magnetPass, mshgfnPass].filter(Boolean).length;
  const scoreLabel = `${coreAgentsPassing}/3`;
  
  const trend = agents.mshgfn?.trend_data || {};
  const trendQuality = trend.trend_quality || 'UNKNOWN';
  
  const toggleAgent = (agentId) => {
    setExpandedAgent(expandedAgent === agentId ? null : agentId);
  };
  
  const getQualityColor = (quality) => {
    switch(quality) {
      case 'STRONG': return 'bg-emerald-100 text-emerald-700';
      case 'DEVELOPING': return 'bg-amber-100 text-amber-700';
      case 'WEAK': return 'bg-rose-100 text-rose-700';
      default: return 'bg-slate-100 text-slate-600';
    }
  };
  
  const getSignalColor = (sig) => {
    switch(sig) {
      case 'BUY': return 'bg-emerald-500 text-white';
      case 'WATCHLIST': return 'bg-amber-500 text-white';
      default: return 'bg-slate-400 text-white';
    }
  };

  return (
    <div className="mt-4 space-y-4">
      <div className="bg-slate-800 text-white p-4 rounded-lg">
        <div className="flex items-center justify-between mb-3">
          <h4 className="font-bold text-lg flex items-center">
            <Brain className="w-5 h-5 mr-2" />
            Agent Score: {scoreLabel}
          </h4>
          <div className="flex items-center space-x-2">
            <span className={`px-3 py-1 rounded-full text-sm font-medium ${getQualityColor(trendQuality)}`}>
              {trendQuality}
            </span>
            <span className={`px-3 py-1 rounded-full text-sm font-bold ${getSignalColor(signal)}`}>
              {signal || 'ANALYZING'}
            </span>
          </div>
        </div>
        
        <div className="grid grid-cols-3 gap-2 text-center text-sm">
          <div className={`p-2 rounded ${tepperPass ? 'bg-emerald-600' : 'bg-slate-600'}`}>
            <DollarSign className="w-4 h-4 mx-auto mb-1" />
            Tepper {tepperPass ? '✓' : '✗'}
          </div>
          <div className={`p-2 rounded ${magnetPass ? 'bg-emerald-600' : 'bg-slate-600'}`}>
            <Network className="w-4 h-4 mx-auto mb-1" />
            MaGNet {magnetPass ? '✓' : '✗'}
          </div>
          <div className={`p-2 rounded ${mshgfnPass ? 'bg-emerald-600' : 'bg-slate-600'}`}>
            <LineChartIcon className="w-4 h-4 mx-auto mb-1" />
            MS-HGFN {mshgfnPass ? '✓' : '✗'}
          </div>
        </div>
      </div>
      
      <p className="text-xs text-slate-500 text-center">Click any agent panel below for detailed analysis</p>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
        <ExpandableAgentCard
          title="1. Alchemy Screener"
          icon={Filter}
          color="bg-amber-50"
          borderColor="border-amber-200"
          isExpanded={expandedAgent === 'alchemy'}
          onToggle={() => toggleAgent('alchemy')}
          expandedContent={
            (() => {
              const mcap = screeningData.market_cap || 0;
              const fcf = screeningData.fcf_yield || 0;
              const revGrowth = screeningData.revenue_growth || 0;
              const profitMargin = screeningData.profit_margin || 0;
              const debtEquity = screeningData.debt_to_equity || 0;
              
              const mcapPass = mcap >= 300e6 && mcap <= 50e9;
              const fcfPass = fcf > 0.03;
              const growthPass = revGrowth > 0.10;
              const checksPass = [mcapPass, fcfPass, growthPass].filter(Boolean).length;
              
              return (
                <>
                  <p className="font-semibold text-amber-800">What it does:</p>
                  <p className="text-slate-600 mb-2">Filters stocks by market cap ($300M-$50B), FCF yield (&gt;3%), and revenue growth. Identifies efficient small/mid-cap growth companies.</p>
                  
                  <div className="bg-white rounded p-2 mb-2 border-l-4 border-amber-500">
                    <p className="text-xs font-bold text-amber-800 mb-1">Screening Criteria ({checksPass}/3 passed)</p>
                    <div className="space-y-1 text-xs">
                      <div className="flex items-center justify-between">
                        <span>Market Cap $300M-$50B</span>
                        <span className={mcapPass ? 'text-emerald-600 font-bold' : 'text-rose-600'}>
                          ${(mcap / 1e9).toFixed(2)}B {mcapPass ? '✓' : '✗'}
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>FCF Yield &gt;3%</span>
                        <span className={fcfPass ? 'text-emerald-600 font-bold' : 'text-rose-600'}>
                          {(fcf * 100).toFixed(1)}% {fcfPass ? '✓' : '✗'}
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Revenue Growth &gt;10%</span>
                        <span className={growthPass ? 'text-emerald-600 font-bold' : 'text-rose-600'}>
                          {(revGrowth * 100).toFixed(0)}% {growthPass ? '✓' : '✗'}
                        </span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="mt-2 p-2 bg-amber-100 rounded">
                    <p className="font-semibold text-xs mb-1">Additional Metrics:</p>
                    <div className="grid grid-cols-2 gap-1 text-xs">
                      <div className="flex justify-between">
                        <span className="text-slate-500">Profit Margin:</span>
                        <span className={profitMargin > 0 ? 'text-emerald-600' : 'text-rose-600'}>{(profitMargin * 100).toFixed(1)}%</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-500">Debt/Equity:</span>
                        <span className={debtEquity < 1 ? 'text-emerald-600' : 'text-amber-600'}>{debtEquity.toFixed(2)}</span>
                      </div>
                    </div>
                  </div>
                </>
              );
            })()
          }
        >
          <div className="flex justify-between">
            <span className="text-slate-500">Market Cap:</span>
            <span className="font-medium">${((screeningData.market_cap || 0) / 1e9).toFixed(1)}B</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">FCF Yield:</span>
            <span className="font-medium">{((screeningData.fcf_yield || 0) * 100).toFixed(1)}%</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Rev Growth:</span>
            <span className={`font-medium ${(screeningData.revenue_growth || 0) > 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
              {((screeningData.revenue_growth || 0) * 100).toFixed(0)}%
            </span>
          </div>
        </ExpandableAgentCard>

        <ExpandableAgentCard
          title="2. Tepper Valuation"
          icon={DollarSign}
          color="bg-emerald-50"
          borderColor="border-emerald-200"
          pass={tepperPass}
          isExpanded={expandedAgent === 'tepper'}
          onToggle={() => toggleAgent('tepper')}
          expandedContent={
            (() => {
              const impliedGrowth = agents.tepper?.implied_growth || 0;
              const currentPrice = agents.tepper?.current_price || 0;
              const fairValue = agents.value_score?.metrics?.fair_value || currentPrice;
              const assessment = agents.value_score?.metrics?.assessment || 'N/A';
              const peRatio = screeningData.pe_ratio || 0;
              const pbRatio = screeningData.pb_ratio || 0;
              const upside = fairValue > 0 ? ((fairValue - currentPrice) / currentPrice * 100) : 0;
              
              return (
                <>
                  <p className="font-semibold text-emerald-800">What it does:</p>
                  <p className="text-slate-600 mb-2">Runs reverse DCF to find the implied growth rate priced into the stock. Compares to sustainable growth expectations.</p>
                  
                  <div className="bg-white rounded p-2 mb-2 border-l-4 border-emerald-500">
                    <p className="text-xs font-bold text-emerald-800 mb-1">DCF Analysis</p>
                    <div className="space-y-1 text-xs">
                      <div className="flex items-center justify-between">
                        <span>Implied Growth Rate:</span>
                        <span className={impliedGrowth < 0.25 ? 'text-emerald-600 font-bold' : 'text-rose-600 font-bold'}>
                          {(impliedGrowth * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Current Price:</span>
                        <span className="font-medium">${currentPrice.toFixed(2)}</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Fair Value Estimate:</span>
                        <span className="font-medium">${fairValue.toFixed ? fairValue.toFixed(2) : fairValue}</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Upside/Downside:</span>
                        <span className={upside > 0 ? 'text-emerald-600 font-bold' : 'text-rose-600 font-bold'}>
                          {upside > 0 ? '+' : ''}{upside.toFixed(1)}%
                        </span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="mt-2 p-2 bg-emerald-100 rounded">
                    <p className="font-semibold text-xs mb-1">Valuation Multiples:</p>
                    <div className="grid grid-cols-2 gap-1 text-xs">
                      <div className="flex justify-between">
                        <span className="text-slate-500">P/E Ratio:</span>
                        <span className={peRatio > 0 && peRatio < 25 ? 'text-emerald-600' : 'text-amber-600'}>{peRatio > 0 ? peRatio.toFixed(1) : 'N/A'}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-500">P/B Ratio:</span>
                        <span className={pbRatio > 0 && pbRatio < 3 ? 'text-emerald-600' : 'text-amber-600'}>{pbRatio > 0 ? pbRatio.toFixed(1) : 'N/A'}</span>
                      </div>
                    </div>
                    <div className="mt-2 pt-1 border-t border-emerald-200">
                      <span className={`text-xs px-2 py-0.5 rounded ${assessment === 'UNDERVALUED' ? 'bg-emerald-200 text-emerald-800' : assessment === 'OVERVALUED' ? 'bg-rose-200 text-rose-800' : 'bg-amber-200 text-amber-800'}`}>
                        {assessment}
                      </span>
                      <span className="text-xs ml-2 text-slate-600">{tepperPass ? 'Valuation looks reasonable' : 'May be overpriced'}</span>
                    </div>
                  </div>
                </>
              );
            })()
          }
        >
          <div className="flex justify-between">
            <span className="text-slate-500">Implied Growth:</span>
            <span className="font-medium">{agents.tepper?.implied_growth ? `${(agents.tepper.implied_growth * 100).toFixed(1)}%` : 'N/A'}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Assessment:</span>
            <span className={`font-medium ${agents.value_score?.metrics?.assessment === 'UNDERVALUED' ? 'text-emerald-600' : 'text-rose-600'}`}>
              {agents.value_score?.metrics?.assessment || 'N/A'}
            </span>
          </div>
        </ExpandableAgentCard>

        <ExpandableAgentCard
          title="3. Coarse Grain"
          icon={BarChart2}
          color="bg-orange-50"
          borderColor="border-orange-200"
          isExpanded={expandedAgent === 'coarse'}
          onToggle={() => toggleAgent('coarse')}
          expandedContent={
            (() => {
              const sector = screeningData.sector || 'Unknown';
              const industry = screeningData.industry || 'Unknown';
              const sectorStrength = agents.coarse?.sector_momentum || 0;
              
              return (
                <>
                  <p className="font-semibold text-orange-800">What it does:</p>
                  <p className="text-slate-600 mb-2">Sector-level correlation analysis based on arXiv:2511.05463. Groups stocks by sector behavior patterns to identify sector-wide trends.</p>
                  
                  <div className="bg-white rounded p-2 mb-2 border-l-4 border-orange-500">
                    <p className="text-xs font-bold text-orange-800 mb-1">Sector Classification</p>
                    <div className="space-y-1 text-xs">
                      <div className="flex items-center justify-between">
                        <span>Sector:</span>
                        <span className="font-bold text-orange-700">{sector}</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Industry:</span>
                        <span className="font-medium">{industry}</span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="mt-2 p-2 bg-orange-100 rounded">
                    <p className="font-semibold text-xs mb-1">Sector Analysis:</p>
                    <p className="text-xs text-slate-700">Stocks in the {sector} sector tend to move together. This agent uses sector correlations to identify whether the broader sector is supporting or hindering this stock's momentum.</p>
                    <div className="mt-2 pt-1 border-t border-orange-200">
                      <span className="text-xs px-2 py-0.5 rounded bg-orange-200 text-orange-800">
                        Sector context applied to peer analysis
                      </span>
                    </div>
                  </div>
                </>
              );
            })()
          }
        >
          <div className="flex justify-between">
            <span className="text-slate-500">Sector:</span>
            <span className="font-medium">{screeningData.sector || 'N/A'}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Industry:</span>
            <span className="font-medium text-xs">{(screeningData.industry || 'N/A').slice(0, 20)}</span>
          </div>
        </ExpandableAgentCard>

        <ExpandableAgentCard
          title="4. Ricci Flow"
          icon={GitBranch}
          color="bg-purple-50"
          borderColor="border-purple-200"
          isExpanded={expandedAgent === 'ricci'}
          onToggle={() => toggleAgent('ricci')}
          expandedContent={
            (() => {
              const cluster = agents.ricci?.cluster || [];
              const clusterSize = cluster.length;
              const hasCluster = clusterSize > 0;
              
              return (
                <>
                  <p className="font-semibold text-purple-800">What it does:</p>
                  <p className="text-slate-600 mb-2">Uses geometric curvature (Ricci flow) on correlation graphs to detect natural peer groups beyond simple sector classification.</p>
                  
                  <div className="bg-white rounded p-2 mb-2 border-l-4 border-purple-500">
                    <p className="text-xs font-bold text-purple-800 mb-1">Detected Peer Cluster</p>
                    <div className="space-y-1 text-xs">
                      <div className="flex items-center justify-between">
                        <span>Cluster Size:</span>
                        <span className={`font-bold ${clusterSize >= 3 ? 'text-emerald-600' : 'text-amber-600'}`}>
                          {clusterSize} peers {clusterSize >= 3 ? '(Strong)' : '(Weak)'}
                        </span>
                      </div>
                      {hasCluster && (
                        <div className="mt-1">
                          <span className="text-slate-500">Peer stocks:</span>
                          <div className="flex flex-wrap gap-1 mt-1">
                            {cluster.slice(0, 6).map((peer, i) => (
                              <span key={i} className="px-1.5 py-0.5 bg-purple-100 text-purple-700 rounded text-xs">{peer}</span>
                            ))}
                            {cluster.length > 6 && <span className="text-slate-500 text-xs">+{cluster.length - 6} more</span>}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                  
                  <div className="mt-2 p-2 bg-purple-100 rounded">
                    <p className="font-semibold text-xs mb-1">How it works:</p>
                    <p className="text-xs text-slate-700">Ricci curvature measures how "connected" stocks are in the correlation network. Stocks with similar curvature patterns form natural peer groups that move together.</p>
                    <div className="mt-2 pt-1 border-t border-purple-200">
                      <span className={`text-xs px-2 py-0.5 rounded ${hasCluster ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'}`}>
                        {hasCluster ? 'Peer cluster detected' : 'No strong peer cluster'}
                      </span>
                    </div>
                  </div>
                </>
              );
            })()
          }
        >
          <div className="flex justify-between">
            <span className="text-slate-500">Cluster Size:</span>
            <span className="font-medium">{(agents.ricci?.cluster || []).length} peers</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Peers:</span>
            <span className="font-medium">{(agents.ricci?.cluster || []).slice(0, 2).join(', ') || 'None'}</span>
          </div>
        </ExpandableAgentCard>

        <ExpandableAgentCard
          title="5. MaGNet"
          icon={Network}
          color="bg-blue-50"
          borderColor="border-blue-200"
          pass={magnetPass}
          isExpanded={expandedAgent === 'magnet'}
          onToggle={() => toggleAgent('magnet')}
          expandedContent={
            (() => {
              const clusterReturn = agents.magnet?.cluster_return || 0;
              const clusterSize = (agents.ricci?.cluster || []).length;
              
              return (
                <>
                  <p className="font-semibold text-blue-800">What it does:</p>
                  <p className="text-slate-600 mb-2">Validates momentum using network effects. If the peer cluster shows positive returns, it confirms the signal strength.</p>
                  
                  <div className="bg-white rounded p-2 mb-2 border-l-4 border-blue-500">
                    <p className="text-xs font-bold text-blue-800 mb-1">Network Momentum Analysis</p>
                    <div className="space-y-1 text-xs">
                      <div className="flex items-center justify-between">
                        <span>Peer Cluster Return:</span>
                        <span className={`font-bold ${clusterReturn > 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                          {clusterReturn > 0 ? '+' : ''}{(clusterReturn * 100).toFixed(2)}%
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Peers in cluster:</span>
                        <span className="font-medium">{clusterSize}</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Network Confirmation:</span>
                        <span className={`font-bold ${magnetPass ? 'text-emerald-600' : 'text-rose-600'}`}>
                          {magnetPass ? 'CONFIRMED' : 'WEAK'}
                        </span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="mt-2 p-2 bg-blue-100 rounded">
                    <p className="font-semibold text-xs mb-1">Interpretation:</p>
                    <p className="text-xs text-slate-700">
                      {magnetPass 
                        ? 'The peer group is showing positive momentum, which validates that the stock is riding a broader trend rather than moving in isolation.' 
                        : 'Peer group momentum is weak or negative. The stock may be moving against its natural peer group, which is a warning sign.'}
                    </p>
                    <div className="mt-2 pt-1 border-t border-blue-200">
                      <span className={`text-xs px-2 py-0.5 rounded ${magnetPass ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
                        {magnetPass ? 'Network effect: Bullish' : 'Network effect: Caution'}
                      </span>
                    </div>
                  </div>
                </>
              );
            })()
          }
        >
          <div className="flex justify-between">
            <span className="text-slate-500">Cluster Return:</span>
            <span className={`font-medium ${(agents.magnet?.cluster_return || 0) > 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
              {((agents.magnet?.cluster_return || 0) * 100).toFixed(2)}%
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Network Effect:</span>
            <span className="font-medium">{magnetPass ? 'Confirmed' : 'Weak'}</span>
          </div>
        </ExpandableAgentCard>

        <ExpandableAgentCard
          title="6. DeltaLag"
          icon={Activity}
          color="bg-rose-50"
          borderColor="border-rose-200"
          isExpanded={expandedAgent === 'deltalag'}
          onToggle={() => toggleAgent('deltalag')}
          expandedContent={
            (() => {
              const signal = agents.deltalag?.signal || 0;
              const stability = agents.deltalag?.stability_bonus || 0;
              const isLeader = signal > 0.001;
              const isLagger = signal < -0.001;
              
              return (
                <>
                  <p className="font-semibold text-rose-800">What it does:</p>
                  <p className="text-slate-600 mb-2">Detects lead-lag relationships between stocks. Identifies if this stock tends to lead or follow market movements.</p>
                  
                  <div className="bg-white rounded p-2 mb-2 border-l-4 border-rose-500">
                    <p className="text-xs font-bold text-rose-800 mb-1">Lead-Lag Analysis</p>
                    <div className="space-y-1 text-xs">
                      <div className="flex items-center justify-between">
                        <span>Lead-Lag Signal:</span>
                        <span className={`font-bold ${signal > 0 ? 'text-emerald-600' : signal < 0 ? 'text-rose-600' : 'text-slate-600'}`}>
                          {signal.toFixed(4)}
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Stability Bonus:</span>
                        <span className={`font-medium ${stability > 0 ? 'text-emerald-600' : 'text-slate-600'}`}>
                          +{stability}
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span>Position:</span>
                        <span className={`font-bold ${isLeader ? 'text-emerald-600' : isLagger ? 'text-rose-600' : 'text-amber-600'}`}>
                          {isLeader ? 'LEADER' : isLagger ? 'LAGGER' : 'NEUTRAL'}
                        </span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="mt-2 p-2 bg-rose-100 rounded">
                    <p className="font-semibold text-xs mb-1">Interpretation:</p>
                    <p className="text-xs text-slate-700">
                      {isLeader 
                        ? 'This stock tends to LEAD market movements. Price changes here may predict similar moves in peer stocks.' 
                        : isLagger 
                          ? 'This stock LAGS behind peers. It may be following trends started by other stocks.'
                          : 'Neutral position - no clear lead or lag relationship detected.'}
                    </p>
                    <div className="mt-2 pt-1 border-t border-rose-200">
                      <span className={`text-xs px-2 py-0.5 rounded ${isLeader ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'}`}>
                        {isLeader ? 'Leading indicator' : 'Not a leading indicator'}
                      </span>
                    </div>
                  </div>
                </>
              );
            })()
          }
        >
          <div className="flex justify-between">
            <span className="text-slate-500">Signal:</span>
            <span className={`font-medium ${(agents.deltalag?.signal || 0) > 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
              {(agents.deltalag?.signal || 0).toFixed(4)}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Stability:</span>
            <span className="font-medium">+{agents.deltalag?.stability_bonus || 0}</span>
          </div>
        </ExpandableAgentCard>

        <ExpandableAgentCard
          title="7. MS-HGFN"
          icon={LineChartIcon}
          color="bg-indigo-50"
          borderColor="border-indigo-200"
          pass={mshgfnPass}
          isExpanded={expandedAgent === 'mshgfn'}
          onToggle={() => toggleAgent('mshgfn')}
          expandedContent={
            (() => {
              const shortRet = trend.short_return || 0;
              const midRet = trend.mid_return || 0;
              const longRet = trend.long_return || 0;
              const shortTrend = trend.short_trend;
              const midTrend = trend.mid_trend;
              const longTrend = trend.long_trend;
              const aligned = trend.trends_aligned || 0;
              const strength = trend.trend_strength || 0;
              
              return (
                <>
                  <p className="font-semibold text-indigo-800">What it does:</p>
                  <p className="text-slate-600 mb-2">Multi-scale trend alignment. Checks if short (5d), mid (20d), and long (60d) term trends are aligned for strong momentum.</p>
                  
                  <div className="bg-white rounded p-2 mb-2 border-l-4 border-indigo-500">
                    <p className="text-xs font-bold text-indigo-800 mb-1">Trend Alignment ({aligned}/3)</p>
                    <div className="space-y-2 text-xs">
                      <div className="flex items-center justify-between p-1 rounded" style={{backgroundColor: shortTrend ? '#d1fae5' : '#fee2e2'}}>
                        <span>Short-term (5d):</span>
                        <span className={`font-bold ${shortRet >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                          {shortRet >= 0 ? '+' : ''}{shortRet.toFixed(1)}% {shortTrend ? '▲' : '▼'}
                        </span>
                      </div>
                      <div className="flex items-center justify-between p-1 rounded" style={{backgroundColor: midTrend ? '#d1fae5' : '#fee2e2'}}>
                        <span>Mid-term (20d):</span>
                        <span className={`font-bold ${midRet >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                          {midRet >= 0 ? '+' : ''}{midRet.toFixed(1)}% {midTrend ? '▲' : '▼'}
                        </span>
                      </div>
                      <div className="flex items-center justify-between p-1 rounded" style={{backgroundColor: longTrend ? '#d1fae5' : '#fee2e2'}}>
                        <span>Long-term (60d):</span>
                        <span className={`font-bold ${longRet >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                          {longRet >= 0 ? '+' : ''}{longRet.toFixed(1)}% {longTrend ? '▲' : '▼'}
                        </span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="mt-2 p-2 bg-indigo-100 rounded">
                    <div className="flex justify-between text-xs mb-1">
                      <span className="font-semibold">Trend Strength:</span>
                      <span className={`font-bold ${strength > 0.5 ? 'text-emerald-600' : 'text-amber-600'}`}>{strength.toFixed(2)}</span>
                    </div>
                    <p className="text-xs text-slate-700">
                      {mshgfnPass 
                        ? 'All timeframes are aligned in the same direction - this is a strong trend confirmation signal.' 
                        : 'Mixed signals across timeframes. Short and long-term trends are not aligned, suggesting uncertainty.'}
                    </p>
                    <div className="mt-2 pt-1 border-t border-indigo-200">
                      <span className={`text-xs px-2 py-0.5 rounded ${mshgfnPass ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'}`}>
                        {trendQuality} trend
                      </span>
                    </div>
                  </div>
                </>
              );
            })()
          }
        >
          <div className="flex justify-between">
            <span className="text-slate-500">Quality:</span>
            <span className={`font-medium ${trendQuality === 'STRONG' ? 'text-emerald-600' : trendQuality === 'DEVELOPING' ? 'text-amber-600' : 'text-rose-600'}`}>
              {trendQuality}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Aligned:</span>
            <span className="font-medium">{trend.trends_aligned || 0}/3</span>
          </div>
        </ExpandableAgentCard>

        <ExpandableAgentCard
          title="8. Dynamic ML"
          icon={Bot}
          color="bg-cyan-50"
          borderColor="border-cyan-200"
          pass={mlPass}
          isExpanded={expandedAgent === 'ml'}
          onToggle={() => toggleAgent('ml')}
          expandedContent={
            (() => {
              const breakdown = agents.dynamic_ml?.breakdown || {};
              const signalContributions = breakdown.signal_contributions || {};
              const featureValues = breakdown.feature_values || {};
              const validation = breakdown.validation || {};
              const momentum5d = breakdown.momentum_5d || 0;
              const momentum20d = breakdown.momentum_20d || 0;
              const volRatio = breakdown.volatility_ratio || 1;
              const rsi = breakdown.rsi || 50;
              const topFeature = breakdown.top_feature || 'N/A';
              const confidence = (agents.dynamic_ml?.confidence || 0) * 100;
              const bullishTotal = breakdown.bullish_total || 0;
              const bearishTotal = breakdown.bearish_total || 0;
              
              const featureLabels = {
                'Lag1': 'Yesterday',
                'Lag2': '2 Days Ago',
                'Lag3': '3 Days Ago',
                'Vol_Chg': 'Volume'
              };
              
              const hasBreakdown = Object.keys(signalContributions).length > 0;
              const hasValidation = validation.n_folds > 0;
              
              return (
                <>
                  <p className="font-semibold text-cyan-800">What it does:</p>
                  <p className="text-slate-600">ML model with walk-forward validation - tests predictions on held-out data before scoring.</p>
                  
                  <div className="mt-2 p-2 bg-cyan-100 rounded">
                    <div className="flex items-center justify-between mb-2">
                      <p className="font-semibold">Calibrated Score: {confidence.toFixed(0)}%</p>
                      <span className={`text-xs px-2 py-0.5 rounded ${confidence >= 55 ? 'bg-emerald-200 text-emerald-800' : 'bg-amber-200 text-amber-800'}`}>
                        {confidence >= 55 ? 'BUY' : 'HOLD'}
                      </span>
                    </div>
                    
                    {hasValidation && (
                      <div className="bg-white rounded p-2 mb-3 border-l-4 border-cyan-500">
                        <p className="text-xs font-bold text-cyan-800 mb-1">Model Validation</p>
                        <div className="grid grid-cols-2 gap-1 text-xs">
                          <div className="flex justify-between">
                            <span className="text-slate-500">Folds tested:</span>
                            <span className="font-medium">{validation.n_folds}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-slate-500">Out-of-sample accuracy:</span>
                            <span className={`font-medium ${(validation.overall_accuracy || 0) > 0.52 ? 'text-emerald-600' : 'text-amber-600'}`}>
                              {((validation.overall_accuracy || 0) * 100).toFixed(1)}%
                            </span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-slate-500">Base rate:</span>
                            <span className="font-medium">{((breakdown.base_rate || 0.5) * 100).toFixed(1)}%</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-slate-500">Skill score:</span>
                            <span className={`font-medium ${(validation.skill_score || 0) > 0.05 ? 'text-emerald-600' : 'text-rose-600'}`}>
                              {((validation.skill_score || 0) * 100).toFixed(1)}%
                            </span>
                          </div>
                        </div>
                        <div className="mt-1 pt-1 border-t border-cyan-200">
                          <span className={`text-xs px-2 py-0.5 rounded ${validation.model_reliable ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
                            {validation.model_reliable ? 'VALIDATED - Model beats random' : 'UNRELIABLE - No edge detected'}
                          </span>
                        </div>
                      </div>
                    )}
                    
                    {hasBreakdown ? (
                      <>
                        <p className="text-xs font-medium text-slate-700 mb-2">Signal Breakdown:</p>
                        <div className="space-y-2 mb-3">
                          {Object.entries(signalContributions)
                            .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
                            .map(([feature, contrib]) => {
                              const featureVal = featureValues[feature] || 0;
                              const isPositive = contrib >= 0;
                              return (
                                <div key={feature} className="bg-white rounded p-2">
                                  <div className="flex items-center justify-between">
                                    <span className="text-xs font-medium">{featureLabels[feature] || feature}</span>
                                    <span className={`text-xs font-bold ${isPositive ? 'text-emerald-600' : 'text-rose-600'}`}>
                                      {isPositive ? '+' : ''}{contrib.toFixed(2)} pts
                                    </span>
                                  </div>
                                  <div className="flex items-center mt-1">
                                    <span className="text-xs text-slate-500 w-16">
                                      {feature === 'Vol_Chg' ? 'Change:' : 'Return:'}
                                    </span>
                                    <span className={`text-xs ${featureVal >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                                      {featureVal >= 0 ? '+' : ''}{(featureVal * 100).toFixed(2)}%
                                    </span>
                                    <span className="text-xs text-slate-400 ml-2">
                                      {isPositive ? '(bullish)' : '(bearish)'}
                                    </span>
                                  </div>
                                </div>
                              );
                            })}
                        </div>
                        
                        <div className="border-t border-cyan-200 pt-2 flex justify-between text-xs">
                          <div>
                            <span className="text-slate-500">Bullish: </span>
                            <span className="text-emerald-600 font-bold">+{bullishTotal.toFixed(2)}</span>
                          </div>
                          <div>
                            <span className="text-slate-500">Bearish: </span>
                            <span className="text-rose-600 font-bold">{bearishTotal.toFixed(2)}</span>
                          </div>
                        </div>
                      </>
                    ) : (
                      <p className="text-xs text-slate-500 italic">Run a new scan to see detailed breakdown</p>
                    )}
                    
                    <div className="border-t border-cyan-200 pt-2 mt-2">
                      <p className="text-xs font-medium text-slate-700 mb-1">Context:</p>
                      <div className="grid grid-cols-2 gap-2 text-xs">
                        <div className="flex justify-between">
                          <span className="text-slate-500">5d Mom:</span>
                          <span className={momentum5d >= 0 ? 'text-emerald-600' : 'text-rose-600'}>
                            {momentum5d >= 0 ? '+' : ''}{(momentum5d * 100).toFixed(1)}%
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-500">20d Mom:</span>
                          <span className={momentum20d >= 0 ? 'text-emerald-600' : 'text-rose-600'}>
                            {momentum20d >= 0 ? '+' : ''}{(momentum20d * 100).toFixed(1)}%
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-500">Volatility:</span>
                          <span className={volRatio > 1.2 ? 'text-amber-600' : 'text-slate-700'}>
                            {volRatio.toFixed(2)}x
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-slate-500">RSI:</span>
                          <span className={rsi > 70 ? 'text-rose-600' : rsi < 30 ? 'text-emerald-600' : 'text-slate-700'}>
                            {rsi.toFixed(0)} {rsi > 70 ? '(overbought)' : rsi < 30 ? '(oversold)' : ''}
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </>
              );
            })()
          }
        >
          <div className="flex justify-between">
            <span className="text-slate-500">Confidence:</span>
            <span className={`font-medium ${(agents.dynamic_ml?.confidence || 0) > 0.5 ? 'text-emerald-600' : 'text-amber-600'}`}>
              {((agents.dynamic_ml?.confidence || 0) * 100).toFixed(0)}%
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">Vote:</span>
            <span className="font-medium">{mlPass ? 'BUY' : 'HOLD'}</span>
          </div>
        </ExpandableAgentCard>
      </div>
    </div>
  );
};

const StockDetail = ({ stock }) => {
  if (!stock) return null;
  
  const agents = stock.agents || {};
  const screening = stock.screening_data || {};
  const trendData = agents.mshgfn?.trend_data || {};
  
  return (
    <Card className="mt-4">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h3 className="text-2xl font-bold text-slate-900">{stock.ticker}</h3>
          <p className="text-slate-500">{screening.industry || 'Industry N/A'}</p>
        </div>
        {stock.signal === 'BUY' && (
          <Badge color="green" className="text-lg px-4 py-2">BUY SIGNAL</Badge>
        )}
      </div>
      
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
        <div className="bg-slate-50 p-3 rounded">
          <p className="text-xs text-slate-500">Market Cap</p>
          <p className="font-bold">${((screening.market_cap || 0) / 1e9).toFixed(1)}B</p>
        </div>
        <div className="bg-slate-50 p-3 rounded">
          <p className="text-xs text-slate-500">Sector</p>
          <p className="font-bold">{screening.sector || 'N/A'}</p>
        </div>
        <div className="bg-slate-50 p-3 rounded">
          <p className="text-xs text-slate-500">Trend Strength</p>
          <p className="font-bold">{trendData.trend_strength?.toFixed(2) || 'N/A'}</p>
        </div>
        <div className="bg-slate-50 p-3 rounded">
          <p className="text-xs text-slate-500">ML Confidence</p>
          <p className="font-bold">{((agents.dynamic_ml?.confidence || 0) * 100).toFixed(0)}%</p>
        </div>
      </div>
      
      <div className="grid grid-cols-3 gap-4 mb-4">
        <div className="text-center p-3 bg-emerald-50 rounded">
          <p className="text-xs text-slate-500">Short Return</p>
          <p className={`font-bold ${(trendData.short_return || 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
            {(trendData.short_return || 0) >= 0 ? '+' : ''}{(trendData.short_return || 0).toFixed(2)}%
          </p>
        </div>
        <div className="text-center p-3 bg-blue-50 rounded">
          <p className="text-xs text-slate-500">Mid Return</p>
          <p className={`font-bold ${(trendData.mid_return || 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
            {(trendData.mid_return || 0) >= 0 ? '+' : ''}{(trendData.mid_return || 0).toFixed(2)}%
          </p>
        </div>
        <div className="text-center p-3 bg-purple-50 rounded">
          <p className="text-xs text-slate-500">Long Return</p>
          <p className={`font-bold ${(trendData.long_return || 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
            {(trendData.long_return || 0) >= 0 ? '+' : ''}{(trendData.long_return || 0).toFixed(2)}%
          </p>
        </div>
      </div>
      
      <AgentBreakdown agents={agents} screening={screening} technicalScore={stock.technical_score} signal={stock.signal} />
    </Card>
  );
};

const WorkflowControls = ({ onRunScan, isLoading, lastRun, progress }) => {
  const scanTypes = [
    { id: 'growth', name: 'Growth Stocks', icon: TrendingUp },
    { id: 'value', name: 'Value Stocks', icon: DollarSign },
    { id: 'tech', name: 'Tech Sector', icon: Zap },
    { id: 'consumer', name: 'Consumer', icon: Tag },
    { id: 'healthcare', name: 'Healthcare', icon: Shield },
  ];
  
  return (
    <Card className="mb-6">
      <h3 className="text-lg font-semibold mb-4 flex items-center">
        <Play className="w-5 h-5 mr-2 text-blue-500" />
        Run Market Scan
      </h3>
      <div className="flex flex-wrap gap-2">
        {scanTypes.map(({ id, name, icon: Icon }) => (
          <button
            key={id}
            onClick={() => onRunScan(id)}
            disabled={isLoading}
            className={`flex items-center px-4 py-2 rounded-lg font-medium transition-all
              ${isLoading 
                ? 'bg-slate-100 text-slate-400 cursor-not-allowed' 
                : 'bg-blue-500 text-white hover:bg-blue-600 active:bg-blue-700'}`}
          >
            <Icon className="w-4 h-4 mr-2" />
            {name}
          </button>
        ))}
        <button
          onClick={() => onRunScan('all')}
          disabled={isLoading}
          className={`flex items-center px-4 py-2 rounded-lg font-medium transition-all
            ${isLoading 
              ? 'bg-slate-100 text-slate-400 cursor-not-allowed' 
              : 'bg-emerald-600 text-white hover:bg-emerald-700 active:bg-emerald-800'}`}
        >
          <BarChart2 className="w-4 h-4 mr-2" />
          Scan All Sectors
        </button>
      </div>
      
      {isLoading && progress && (
        <div className="mt-4 p-3 bg-blue-50 rounded-lg border border-blue-200">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium text-blue-700 flex items-center">
              <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
              Scanning: <span className="ml-1 font-bold">{progress.ticker}</span>
            </span>
            <span className="text-sm text-blue-600">
              {progress.current} / {progress.total} tickers
            </span>
          </div>
          <div className="w-full bg-blue-200 rounded-full h-2.5">
            <div 
              className="bg-blue-600 h-2.5 rounded-full transition-all duration-500"
              style={{ width: `${progress.percent || 0}%` }}
            ></div>
          </div>
        </div>
      )}
      
      {lastRun && !isLoading && (
        <p className="text-xs text-slate-400 mt-3 flex items-center">
          <Clock className="w-3 h-3 mr-1" />
          Last scan: {new Date(lastRun).toLocaleString()}
        </p>
      )}
    </Card>
  );
};

const App = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedStock, setSelectedStock] = useState(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [activeTab, setActiveTab] = useState('overview');
  const [isRunning, setIsRunning] = useState(false);
  const [portfolio, setPortfolio] = useState(null);
  const [signalHistory, setSignalHistory] = useState({ signals_history: [], signal_chains: {}, missed_signals: [] });
  const [showAgentsInfo, setShowAgentsInfo] = useState(false);
  const [selectedValuation, setSelectedValuation] = useState(null);
  
  const fetchData = async () => {
    setLoading(true);
    try {
      const [allSignalsRes, portfolioRes, signalsRes] = await Promise.all([
        fetch('/api/all-signals'),
        fetch('/api/portfolio'),
        fetch('/api/signal-history')
      ]);
      
      let allSignalsData = { buy_signals: [], watchlist: [], timestamp: null };
      let portfolioData = { positions: [], cash: 10000, total_value: 10000, trade_history: [], performance: {} };
      let signalsData = { signals_history: [], signal_chains: {}, missed_signals: [] };
      
      if (allSignalsRes.ok) {
        allSignalsData = await allSignalsRes.json();
        if (allSignalsData.error) {
          allSignalsData = { buy_signals: [], watchlist: [], timestamp: null };
        }
      }
      
      if (portfolioRes.ok) {
        portfolioData = await portfolioRes.json();
      }
      
      if (signalsRes.ok) {
        signalsData = await signalsRes.json();
      }
      
      setData(allSignalsData);
      setPortfolio(portfolioData);
      setSignalHistory(signalsData);
      
      if (allSignalsData.buy_signals?.length > 0) {
        setSelectedStock(allSignalsData.buy_signals[0]);
      } else if (allSignalsData.watchlist?.length > 0) {
        setSelectedStock(allSignalsData.watchlist[0]);
      }
    } catch (error) {
      console.error('Error fetching data:', error);
      setData({ buy_signals: [], watchlist: [], timestamp: null });
      setPortfolio({ positions: [], cash: 10000, total_value: 10000, trade_history: [], performance: {} });
      setSignalHistory({ signals_history: [], signal_chains: {}, missed_signals: [] });
    } finally {
      setLoading(false);
    }
  };
  
  useEffect(() => {
    fetchData();
  }, []);
  
  const [scanProgress, setScanProgress] = useState(null);
  
  const handleRunScan = async (scanType) => {
    setIsRunning(true);
    setScanProgress({ current: 0, total: 10, ticker: 'Starting...', percent: 0 });
    try {
      const res = await fetch('/api/run-scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ type: scanType })
      });
      const result = await res.json();
      
      const checkStatus = async () => {
        const statusRes = await fetch(`/api/workflow-status/${result.workflow_id}`);
        const status = await statusRes.json();
        
        if (status.status === 'completed') {
          setIsRunning(false);
          setScanProgress(null);
          fetchData();
        } else if (status.status === 'running') {
          setScanProgress({
            current: status.current_index || 0,
            total: status.total_tickers || 10,
            ticker: status.current_ticker || 'Scanning...',
            percent: status.progress || 0
          });
          setTimeout(checkStatus, 1500);
        } else {
          setIsRunning(false);
          setScanProgress(null);
        }
      };
      
      setTimeout(checkStatus, 2000);
    } catch (error) {
      console.error('Error running scan:', error);
      setIsRunning(false);
      setScanProgress(null);
    }
  };
  
  const allStocks = useMemo(() => {
    if (!data) return [];
    return [...(data.buy_signals || []), ...(data.watchlist || [])];
  }, [data]);
  
  const filteredStocks = useMemo(() => {
    return allStocks.filter(s => 
      (s.ticker || '').toLowerCase().includes(searchTerm.toLowerCase()) || 
      (s.screening_data?.sector || '').toLowerCase().includes(searchTerm.toLowerCase()) ||
      (s.source || '').toLowerCase().includes(searchTerm.toLowerCase())
    );
  }, [allStocks, searchTerm]);
  
  const sectorData = useMemo(() => {
    const sectors = {};
    allStocks.forEach(stock => {
      const sector = stock.screening_data?.sector || 'Unknown';
      sectors[sector] = (sectors[sector] || 0) + 1;
    });
    return Object.entries(sectors).map(([name, value]) => ({ name, value }));
  }, [allStocks]);
  
  const assessmentData = useMemo(() => {
    const assessments = { UNDERVALUED: 0, 'FAIR VALUE': 0, OVERVALUED: 0 };
    allStocks.forEach(stock => {
      const assessment = stock.agents?.value_score?.metrics?.assessment;
      if (assessment && assessments.hasOwnProperty(assessment)) {
        assessments[assessment]++;
      }
    });
    return Object.entries(assessments).map(([name, value]) => ({ name, value }));
  }, [allStocks]);
  
  const stocksByValuation = useMemo(() => {
    if (!selectedValuation) return [];
    return allStocks.filter(stock => {
      const assessment = stock.agents?.value_score?.metrics?.assessment;
      return assessment === selectedValuation;
    });
  }, [allStocks, selectedValuation]);
  
  const handleValuationClick = (data) => {
    if (data && data.activePayload && data.activePayload[0]) {
      const clickedCategory = data.activePayload[0].payload.name;
      setSelectedValuation(selectedValuation === clickedCategory ? null : clickedCategory);
    }
  };
  
  if (loading) {
    return (
      <div className="min-h-screen bg-slate-100 flex items-center justify-center">
        <LoadingSpinner />
      </div>
    );
  }
  
  return (
    <div className="min-h-screen bg-slate-100 p-4 md:p-6">
      <div className="max-w-7xl mx-auto">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-6">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">AI Stock Agent Dashboard</h1>
            <p className="text-slate-500">8-Agent Quantitative Analysis System</p>
          </div>
          <div className="flex items-center space-x-3 mt-4 md:mt-0">
            <button
              onClick={() => setShowAgentsInfo(true)}
              className="flex items-center px-4 py-2 bg-indigo-50 border border-indigo-200 rounded-lg hover:bg-indigo-100 text-indigo-700"
            >
              <Brain className="w-4 h-4 mr-2" />
              About Agents
            </button>
            <button
              onClick={fetchData}
              className="flex items-center px-4 py-2 bg-white border border-slate-200 rounded-lg hover:bg-slate-50"
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              Refresh
            </button>
            {data?.timestamp && (
              <span className="text-sm text-slate-500">
                Updated: {new Date(data.timestamp).toLocaleString()}
              </span>
            )}
          </div>
        </div>
        
        <div className="flex space-x-1 mb-6 bg-white rounded-lg p-1 shadow-sm">
          {['overview', 'signals', 'watchlist', 'portfolio'].map(tab => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-4 py-2 rounded-md font-medium transition-colors capitalize
                ${activeTab === tab ? 'bg-blue-500 text-white' : 'text-slate-600 hover:bg-slate-100'}`}
            >
              {tab}
            </button>
          ))}
        </div>
        
        {activeTab === 'overview' && (
          <>
            <WorkflowControls 
              onRunScan={handleRunScan} 
              isLoading={isRunning} 
              lastRun={data?.timestamp}
              progress={scanProgress}
            />
            
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
              <Card>
                <Metric 
                  label="Buy Signals" 
                  value={data?.buy_signals?.length || 0}
                  icon={TrendingUp}
                  subtext="Strong conviction picks"
                />
              </Card>
              <Card>
                <Metric 
                  label="Watchlist" 
                  value={data?.watchlist?.length || 0}
                  icon={Search}
                  subtext="Stocks being monitored"
                />
              </Card>
              <Card>
                <Metric 
                  label="Market Status" 
                  value={data?.market_conditions?.status || 'N/A'}
                  icon={Activity}
                  subtext={`Position size: ${(data?.market_conditions?.position_size || 0) * 100}%`}
                />
              </Card>
              <Card>
                <Metric 
                  label="Risk Regime" 
                  value={data?.distributional_risk?.regime?.replace(/_/g, ' ') || 'N/A'}
                  icon={Shield}
                  subtext={`Kurtosis: ${data?.distributional_risk?.metrics?.kurtosis?.toFixed(2) || 'N/A'}`}
                />
              </Card>
            </div>
            
          </>
        )}
        
        {(activeTab === 'signals' || activeTab === 'watchlist') && (
          <>
            <Card className="mb-6">
              <div className="flex items-center mb-4">
                <Search className="w-5 h-5 text-slate-400 mr-2" />
                <input
                  type="text"
                  placeholder="Search by ticker, sector, or source..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="flex-1 outline-none text-slate-700"
                />
              </div>
            </Card>
            
            <Card>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-slate-200">
                      <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Ticker</th>
                      <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Source</th>
                      <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Sector</th>
                      <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Assessment</th>
                      <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Return</th>
                      <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Trend</th>
                      <th className="text-left px-4 py-3 text-sm font-semibold text-slate-600">Confidence</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(activeTab === 'signals' 
                      ? (data?.buy_signals || []).filter(s => 
                          (s.ticker || '').toLowerCase().includes(searchTerm.toLowerCase()))
                      : filteredStocks.filter(s => !s.signal || s.signal !== 'BUY')
                    ).map(stock => (
                      <StockRow 
                        key={stock.ticker} 
                        stock={stock} 
                        onClick={setSelectedStock}
                        isSelected={selectedStock?.ticker === stock.ticker}
                      />
                    ))}
                  </tbody>
                </table>
              </div>
              {filteredStocks.length === 0 && (
                <p className="text-center py-8 text-slate-400">No stocks match your search</p>
              )}
            </Card>
            
            {selectedStock && <StockDetail stock={selectedStock} />}
          </>
        )}
        
        {activeTab === 'portfolio' && (
          <>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
              <Card>
                <Metric 
                  label="Total Value" 
                  value={`$${(portfolio?.total_value || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}`}
                  icon={DollarSign}
                  trend={portfolio?.total_return}
                />
              </Card>
              <Card>
                <Metric 
                  label="Cash Available" 
                  value={`$${(portfolio?.cash || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}`}
                  icon={Activity}
                />
              </Card>
              <Card>
                <Metric 
                  label="Open Positions" 
                  value={portfolio?.positions?.length || 0}
                  icon={BarChart2}
                  subtext={`$${(portfolio?.total_position_value || 0).toLocaleString(undefined, {maximumFractionDigits: 0})} invested`}
                />
              </Card>
              <Card>
                <Metric 
                  label="Total P&L" 
                  value={`$${(portfolio?.total_pnl || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}`}
                  icon={TrendingUp}
                  trend={portfolio?.total_return}
                />
              </Card>
            </div>
            
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
              <Card>
                <h3 className="text-lg font-semibold mb-4">Performance Metrics</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-slate-50 p-3 rounded">
                    <p className="text-xs text-slate-500">Sharpe Ratio</p>
                    <p className="font-bold text-lg">{(portfolio?.performance?.sharpe_ratio || 0).toFixed(2)}</p>
                  </div>
                  <div className="bg-slate-50 p-3 rounded">
                    <p className="text-xs text-slate-500">Max Drawdown</p>
                    <p className="font-bold text-lg text-rose-600">{((portfolio?.performance?.max_drawdown || 0) * 100).toFixed(1)}%</p>
                  </div>
                  <div className="bg-slate-50 p-3 rounded">
                    <p className="text-xs text-slate-500">Win Rate</p>
                    <p className="font-bold text-lg">{((portfolio?.performance?.win_rate || 0) * 100).toFixed(0)}%</p>
                  </div>
                  <div className="bg-slate-50 p-3 rounded">
                    <p className="text-xs text-slate-500">Total Trades</p>
                    <p className="font-bold text-lg">{portfolio?.performance?.total_trades || 0}</p>
                  </div>
                </div>
                
                {portfolio?.performance?.equity_curve?.length > 1 && (
                  <div className="mt-4">
                    <h4 className="text-sm font-semibold text-slate-600 mb-2">Equity Curve</h4>
                    <ResponsiveContainer width="100%" height={150}>
                      <LineChart data={portfolio.performance.equity_curve}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" tick={{fontSize: 10}} />
                        <YAxis tick={{fontSize: 10}} domain={['dataMin', 'dataMax']} />
                        <RechartsTooltip />
                        <Line type="monotone" dataKey="equity" stroke="#3b82f6" strokeWidth={2} dot={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </Card>
              
              <Card>
                <h3 className="text-lg font-semibold mb-4">Signal Tracking</h3>
                <div className="grid grid-cols-2 gap-4 mb-4">
                  <div className="bg-emerald-50 p-3 rounded">
                    <p className="text-xs text-slate-500">Tracked Signals</p>
                    <p className="font-bold text-lg text-emerald-600">{Object.keys(signalHistory?.signal_chains || {}).length}</p>
                  </div>
                  <div className="bg-amber-50 p-3 rounded">
                    <p className="text-xs text-slate-500">Missed Signals</p>
                    <p className="font-bold text-lg text-amber-600">{(signalHistory?.missed_signals || []).length}</p>
                  </div>
                </div>
                
                <h4 className="text-sm font-semibold text-slate-600 mb-2">Recent Signal History</h4>
                {(signalHistory?.signals_history || []).length > 0 ? (
                  <div className="space-y-2 max-h-48 overflow-y-auto">
                    {(signalHistory?.signals_history || []).slice(-10).reverse().map((signal, i) => (
                      <div key={i} className="flex items-center justify-between p-2 bg-slate-50 rounded text-sm">
                        <div className="flex items-center space-x-2">
                          <span className="font-bold">{signal.ticker}</span>
                          <span className="text-xs text-slate-500">Score: {signal.technical_score}/3</span>
                        </div>
                        <div className="flex items-center space-x-2">
                          {signal.executed ? (
                            <CheckCircle className="w-4 h-4 text-emerald-500" />
                          ) : (
                            <Clock className="w-4 h-4 text-amber-500" />
                          )}
                          <span className="text-xs text-slate-400">{signal.timestamp?.split('T')[0]}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-slate-400 text-center py-4 text-sm">No signal history yet. Run a scan to generate signals.</p>
                )}
              </Card>
            </div>
            
            <Card className="mb-6">
              <h3 className="text-lg font-semibold mb-4">Open Positions</h3>
              {(portfolio?.positions || []).length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-slate-200">
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Ticker</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Shares</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Entry Price</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Current Price</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Value</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">P&L</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Stop Loss</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Target</th>
                      </tr>
                    </thead>
                    <tbody>
                      {portfolio.positions.map((pos, i) => (
                        <tr key={i} className="border-b border-slate-100 hover:bg-slate-50">
                          <td className="px-4 py-3 font-bold">{pos.ticker}</td>
                          <td className="px-4 py-3">{pos.shares?.toFixed(2)}</td>
                          <td className="px-4 py-3">${pos.entry_price?.toFixed(2)}</td>
                          <td className="px-4 py-3">${pos.current_price?.toFixed(2)}</td>
                          <td className="px-4 py-3">${pos.current_value?.toFixed(2)}</td>
                          <td className={`px-4 py-3 font-medium ${pos.pnl >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                            ${pos.pnl?.toFixed(2)} ({pos.pnl_pct?.toFixed(1)}%)
                          </td>
                          <td className="px-4 py-3 text-rose-500">${pos.stop_loss?.toFixed(2)}</td>
                          <td className="px-4 py-3 text-emerald-500">${pos.profit_target?.toFixed(2)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-slate-400 text-center py-8">No open positions. Run a scan and signals will be automatically added to your portfolio.</p>
              )}
            </Card>
            
            <Card>
              <h3 className="text-lg font-semibold mb-4">Trade History</h3>
              {(portfolio?.trade_history || []).length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-slate-200">
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Date</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Ticker</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Action</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Shares</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Price</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">P&L</th>
                        <th className="text-left px-4 py-2 text-sm font-semibold text-slate-600">Reason</th>
                      </tr>
                    </thead>
                    <tbody>
                      {portfolio.trade_history.slice().reverse().map((trade, i) => (
                        <tr key={i} className="border-b border-slate-100 hover:bg-slate-50">
                          <td className="px-4 py-2 text-sm">{trade.date?.split('T')[0]}</td>
                          <td className="px-4 py-2 font-bold">{trade.ticker}</td>
                          <td className="px-4 py-2">
                            <Badge color={trade.action === 'BUY' ? 'green' : 'red'}>{trade.action}</Badge>
                          </td>
                          <td className="px-4 py-2">{trade.shares?.toFixed(2)}</td>
                          <td className="px-4 py-2">${trade.price?.toFixed(2)}</td>
                          <td className={`px-4 py-2 font-medium ${(trade.pnl || 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                            {trade.pnl ? `$${trade.pnl.toFixed(2)}` : '-'}
                          </td>
                          <td className="px-4 py-2 text-xs text-slate-500 max-w-xs truncate">{trade.reason}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-slate-400 text-center py-4">No trade history yet</p>
              )}
            </Card>
          </>
        )}
        
        <footer className="mt-8 text-center text-sm text-slate-400">
          AI Stock Agent Analysis System - Academic Research-Based Multi-Agent Framework
        </footer>
      </div>
      
      <AgentsInfoModal isOpen={showAgentsInfo} onClose={() => setShowAgentsInfo(false)} />
    </div>
  );
};

export default App;
