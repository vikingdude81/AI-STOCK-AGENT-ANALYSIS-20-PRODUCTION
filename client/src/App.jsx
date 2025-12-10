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

const AgentBreakdown = ({ agents, screening, technicalScore, signal }) => {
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
      
      <div className="bg-indigo-50 border border-indigo-200 p-4 rounded-lg">
        <h5 className="font-semibold text-indigo-800 mb-3 flex items-center">
          <LineChartIcon className="w-4 h-4 mr-2" />
          Trend Analysis (MS-HGFN)
        </h5>
        <div className="grid grid-cols-3 gap-3 mb-3">
          <div className="text-center">
            <div className={`text-2xl font-bold ${trend.short_return > 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
              {trend.short_return !== undefined ? `${trend.short_return > 0 ? '+' : ''}${trend.short_return.toFixed(1)}%` : 'N/A'}
            </div>
            <div className="text-xs text-slate-500">Short (5d)</div>
            <div className={`text-xs ${trend.short_trend ? 'text-emerald-600' : 'text-rose-600'}`}>
              {trend.short_trend ? '↑ Bullish' : '↓ Bearish'}
            </div>
          </div>
          <div className="text-center">
            <div className={`text-2xl font-bold ${trend.mid_return > 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
              {trend.mid_return !== undefined ? `${trend.mid_return > 0 ? '+' : ''}${trend.mid_return.toFixed(1)}%` : 'N/A'}
            </div>
            <div className="text-xs text-slate-500">Mid (20d)</div>
            <div className={`text-xs ${trend.mid_trend ? 'text-emerald-600' : 'text-rose-600'}`}>
              {trend.mid_trend ? '↑ Bullish' : '↓ Bearish'}
            </div>
          </div>
          <div className="text-center">
            <div className={`text-2xl font-bold ${trend.long_return > 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
              {trend.long_return !== undefined ? `${trend.long_return > 0 ? '+' : ''}${trend.long_return.toFixed(1)}%` : 'N/A'}
            </div>
            <div className="text-xs text-slate-500">Long (60d)</div>
            <div className={`text-xs ${trend.long_trend ? 'text-emerald-600' : 'text-rose-600'}`}>
              {trend.long_trend ? '↑ Bullish' : '↓ Bearish'}
            </div>
          </div>
        </div>
        <div className="flex justify-between text-sm bg-white p-2 rounded">
          <span>Trends Aligned: <strong>{trend.trends_aligned || 0}/3</strong></span>
          <span>Strength: <strong>{trend.trend_strength?.toFixed(2) || 'N/A'}</strong></span>
          <span>Accelerating: <strong className={trend.trend_accelerating ? 'text-emerald-600' : 'text-slate-500'}>{trend.trend_accelerating ? 'Yes' : 'No'}</strong></span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="p-3 rounded-lg border bg-amber-50 border-amber-200">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center space-x-2">
              <Filter className="w-4 h-4 text-amber-600" />
              <span className="font-medium text-sm">1. Alchemy Screener</span>
            </div>
          </div>
          <div className="space-y-1 text-xs">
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
          </div>
        </div>

        <div className="p-3 rounded-lg border bg-emerald-50 border-emerald-200">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center space-x-2">
              <DollarSign className="w-4 h-4 text-emerald-600" />
              <span className="font-medium text-sm">2. Tepper Valuation</span>
            </div>
            <span className={`text-xs px-2 py-0.5 rounded ${tepperPass ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
              {tepperPass ? 'PASS' : 'FAIL'}
            </span>
          </div>
          <div className="space-y-1 text-xs">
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
          </div>
        </div>

        <div className="p-3 rounded-lg border bg-orange-50 border-orange-200">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center space-x-2">
              <BarChart2 className="w-4 h-4 text-orange-600" />
              <span className="font-medium text-sm">3. Coarse Grain</span>
            </div>
          </div>
          <div className="space-y-1 text-xs">
            <div className="flex justify-between">
              <span className="text-slate-500">Sector:</span>
              <span className="font-medium">{screeningData.sector || 'N/A'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Industry:</span>
              <span className="font-medium text-xs">{(screeningData.industry || 'N/A').slice(0, 20)}</span>
            </div>
          </div>
        </div>

        <div className="p-3 rounded-lg border bg-purple-50 border-purple-200">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center space-x-2">
              <GitBranch className="w-4 h-4 text-purple-600" />
              <span className="font-medium text-sm">4. Ricci Flow</span>
            </div>
          </div>
          <div className="space-y-1 text-xs">
            <div className="flex justify-between">
              <span className="text-slate-500">Cluster Size:</span>
              <span className="font-medium">{(agents.ricci?.cluster || []).length} peers</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Peers:</span>
              <span className="font-medium">{(agents.ricci?.cluster || []).slice(0, 2).join(', ') || 'None'}</span>
            </div>
          </div>
        </div>

        <div className="p-3 rounded-lg border bg-blue-50 border-blue-200">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center space-x-2">
              <Network className="w-4 h-4 text-blue-600" />
              <span className="font-medium text-sm">5. MaGNet</span>
            </div>
            <span className={`text-xs px-2 py-0.5 rounded ${magnetPass ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
              {magnetPass ? 'PASS' : 'FAIL'}
            </span>
          </div>
          <div className="space-y-1 text-xs">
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
          </div>
        </div>

        <div className="p-3 rounded-lg border bg-rose-50 border-rose-200">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center space-x-2">
              <Activity className="w-4 h-4 text-rose-600" />
              <span className="font-medium text-sm">6. DeltaLag</span>
            </div>
          </div>
          <div className="space-y-1 text-xs">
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
          </div>
        </div>

        <div className="p-3 rounded-lg border bg-indigo-50 border-indigo-200">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center space-x-2">
              <LineChartIcon className="w-4 h-4 text-indigo-600" />
              <span className="font-medium text-sm">7. MS-HGFN</span>
            </div>
            <span className={`text-xs px-2 py-0.5 rounded ${mshgfnPass ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
              {mshgfnPass ? 'PASS' : 'FAIL'}
            </span>
          </div>
          <div className="space-y-1 text-xs">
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
          </div>
        </div>

        <div className="p-3 rounded-lg border bg-cyan-50 border-cyan-200">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center space-x-2">
              <Bot className="w-4 h-4 text-cyan-600" />
              <span className="font-medium text-sm">8. Dynamic ML</span>
            </div>
            <span className={`text-xs px-2 py-0.5 rounded ${mlPass ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
              {mlPass ? 'PASS' : 'FAIL'}
            </span>
          </div>
          <div className="space-y-1 text-xs">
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
          </div>
        </div>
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

const WorkflowControls = ({ onRunScan, isLoading, lastRun }) => {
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
      {lastRun && (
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
  
  const handleRunScan = async (scanType) => {
    setIsRunning(true);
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
          fetchData();
        } else if (status.status === 'running') {
          setTimeout(checkStatus, 3000);
        } else {
          setIsRunning(false);
        }
      };
      
      setTimeout(checkStatus, 5000);
    } catch (error) {
      console.error('Error running scan:', error);
      setIsRunning(false);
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
            
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
              <Card>
                <h3 className="text-lg font-semibold mb-4">Sector Distribution</h3>
                <ResponsiveContainer width="100%" height={250}>
                  <PieChart>
                    <Pie
                      data={sectorData}
                      cx="50%"
                      cy="50%"
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="value"
                      label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                    >
                      {sectorData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <RechartsTooltip />
                  </PieChart>
                </ResponsiveContainer>
              </Card>
              
              <Card>
                <h3 className="text-lg font-semibold mb-4">Value Assessment</h3>
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={assessmentData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <RechartsTooltip />
                    <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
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
