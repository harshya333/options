'use client';

import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { AlertCircle, TrendingUp, TrendingDown, Target, ChevronDown, ChevronUp, Check, X } from 'lucide-react';

interface Option {
  strike: number;
  bid: number;
  ask: number;
  ltp: number;
  iv: number;
  volume: number;
  oi: number;
  delta: number;
  gamma: number;
  vega: number;
  theta: number;
  symbol: string;
}

interface OptionChain {
  symbol: string;
  current_price: number;
  atm_strike: number;
  expiry: string;
  calls: Option[];
  puts: Option[];
  generated_at: string;
}

interface TradingRecommendation {
  symbol: string;
  current_price: number;
  atm_strike: number;
  recommendation: 'BUY_CALL' | 'BUY_PUT';
  entry_strike: number;
  entry_price: number;
  target_price: number;
  stop_loss: number;
  risk: number;
  reward: number;
  risk_reward_ratio: number;
  expected_move_points: number;
  sell_conditions: string;
  reasoning: string;
  trend_status: string;
  confidence: 'HIGH' | 'MEDIUM' | 'LOW';
  technical_indicators: {
    rsi: number;
    macd: number;
    sma_20: number;
    sma_50: number;
    volatility_percent: number;
  };
  expiry: string;
  generated_at: string;
}

export function OptionsTrading() {
  const [niftyChain, setNiftyChain] = useState<OptionChain | null>(null);
  const [bankniftyChain, setBankniftyChain] = useState<OptionChain | null>(null);
  const [niftyRecommendation, setNiftyRecommendation] = useState<TradingRecommendation | null>(null);
  const [bankniftyRecommendation, setBankniftyRecommendation] = useState<TradingRecommendation | null>(null);
  const [expandedStrike, setExpandedStrike] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const [niftyChainRes, bankniftyChainRes, niftyRecRes, bankniftyRecRes] = await Promise.all([
        fetch('http://localhost:8000/option-chain/NIFTY').catch(() => null),
        fetch('http://localhost:8000/option-chain/BANKNIFTY').catch(() => null),
        fetch('http://localhost:8000/trading-recommendation/NIFTY').catch(() => null),
        fetch('http://localhost:8000/trading-recommendation/BANKNIFTY').catch(() => null),
      ]);

      if (niftyChainRes?.ok) {
        setNiftyChain(await niftyChainRes.json());
      }
      if (bankniftyChainRes?.ok) {
        setBankniftyChain(await bankniftyChainRes.json());
      }
      if (niftyRecRes?.ok) {
        setNiftyRecommendation(await niftyRecRes.json());
      }
      if (bankniftyRecRes?.ok) {
        setBankniftyRecommendation(await bankniftyRecRes.json());
      }
    } catch (err) {
      console.error('Error fetching data:', err);
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000); // Refresh every 10 seconds
    return () => clearInterval(interval);
  }, []);

  const TradingRecommendationCard = ({ rec }: { rec: TradingRecommendation }) => {
    const isBullish = rec.recommendation === 'BUY_CALL';
    const bgColor = isBullish ? 'from-green-900/40 to-green-800/20 border-green-600' : 'from-red-900/40 to-red-800/20 border-red-600';
    const textColor = isBullish ? 'text-green-400' : 'text-red-400';
    const buttonColor = isBullish ? 'bg-green-600 hover:bg-green-700' : 'bg-red-600 hover:bg-red-700';
    
    return (
      <Card className={`bg-gradient-to-br ${bgColor} border-2`}>
        <CardHeader>
          <div className="flex justify-between items-start">
            <div>
              <CardTitle className="text-3xl mb-2">{rec.symbol}</CardTitle>
              <p className="text-sm text-gray-300">Current Price: <span className="font-bold text-lg">₹{rec.current_price}</span></p>
              {rec.trading_style && <p className="text-xs text-yellow-400 font-bold mt-1">{rec.trading_style}</p>}
            </div>
            <div className={`text-right px-4 py-3 rounded border-2 animate-pulse ${isBullish ? 'border-green-500 bg-green-900/50' : 'border-red-500 bg-red-900/50'}`}>
              <div className={`text-4xl font-black ${textColor}`}>
                {isBullish ? '📈 BUY CALL' : '📉 BUY PUT'}
              </div>
              <p className={`text-sm ${textColor} font-bold`}>{rec.confidence} | SCALP</p>
            </div>
          </div>
        </CardHeader>

        <CardContent className="space-y-4">
          {/* Trend Status and Reasoning */}
          <div className={`p-3 rounded ${isBullish ? 'bg-green-900/30 border border-green-700' : 'bg-red-900/30 border border-red-700'}`}>
            <p className={`font-bold text-lg mb-1 ${textColor}`}>{rec.trend_status}</p>
            <p className="text-sm text-gray-200">{rec.reasoning}</p>
          </div>

          {/* Entry, Target, Stop Loss Grid */}
          <div className="grid grid-cols-3 gap-3">
            {/* ENTRY */}
            <div className={`p-4 rounded border-2 ${isBullish ? 'bg-green-900/20 border-green-600' : 'bg-red-900/20 border-red-600'}`}>
              <p className="text-xs text-gray-400 uppercase font-bold mb-1">💚 BUY NOW</p>
              <p className="text-3xl font-bold text-white">₹{rec.entry_price}</p>
              <p className="text-xs text-gray-500 mt-2">Strike: {rec.entry_strike}</p>
            </div>

            {/* TARGET */}
            <div className="p-4 rounded border-2 bg-yellow-900/20 border-yellow-600 animate-bounce">
              <p className="text-xs text-yellow-400 uppercase font-bold mb-1">⚡ SELL QUICK</p>
              <p className="text-3xl font-bold text-yellow-300">₹{rec.target_price}</p>
              <p className="text-xs text-green-400 mt-2">Profit: +₹{rec.reward.toFixed(2)}</p>
            </div>

            {/* STOP LOSS */}
            <div className="p-4 rounded border-2 bg-red-900/20 border-red-600">
              <p className="text-xs text-red-400 uppercase font-bold mb-1">🛑 Stop Loss</p>
              <p className="text-3xl font-bold text-red-300">₹{rec.stop_loss}</p>
              <p className="text-xs text-red-400 mt-2">Max Loss: -₹{rec.risk.toFixed(2)}</p>
            </div>
          </div>

          {/* Risk/Reward Ratio */}
          <div className="grid grid-cols-2 gap-3">
            <div className="p-3 rounded bg-blue-900/30 border border-blue-700">
              <p className="text-xs text-blue-400 uppercase font-bold mb-1">Risk/Reward Ratio</p>
              <p className="text-2xl font-bold text-blue-300">{rec.risk_reward_ratio.toFixed(2)}:1</p>
              <p className="text-xs text-gray-400 mt-1">{rec.risk_reward_ratio > 2 ? '✅ Good' : rec.risk_reward_ratio > 1 ? '⚠️ Okay' : '❌ Poor'}</p>
            </div>

            <div className="p-3 rounded bg-purple-900/30 border border-purple-700">
              <p className="text-xs text-purple-400 uppercase font-bold mb-1">Expected Move</p>
              <p className="text-2xl font-bold text-purple-300">±{rec.expected_move_points} pts</p>
              <p className="text-xs text-gray-400 mt-1">Vol: {rec.technical_indicators.volatility_percent.toFixed(1)}%</p>
            </div>
          </div>

          {/* Technical Indicators */}
          <div className="grid grid-cols-4 gap-2 p-3 bg-gray-900/50 rounded border border-gray-700">
            <div>
              <p className="text-xs text-gray-400 uppercase font-bold">RSI</p>
              <p className={`text-lg font-bold ${rec.technical_indicators.rsi > 70 ? 'text-red-400' : rec.technical_indicators.rsi > 50 ? 'text-green-400' : 'text-orange-400'}`}>
                {rec.technical_indicators.rsi.toFixed(1)}
              </p>
            </div>
            <div>
              <p className="text-xs text-gray-400 uppercase font-bold">MACD</p>
              <p className={`text-lg font-bold ${rec.technical_indicators.macd > 0 ? 'text-green-400' : 'text-red-400'}`}>
                {rec.technical_indicators.macd.toFixed(4)}
              </p>
            </div>
            <div>
              <p className="text-xs text-gray-400 uppercase font-bold">SMA20</p>
              <p className="text-lg font-bold text-blue-400">₹{rec.technical_indicators.sma_20.toFixed(0)}</p>
            </div>
            <div>
              <p className="text-xs text-gray-400 uppercase font-bold">SMA50</p>
              <p className="text-lg font-bold text-purple-400">₹{rec.technical_indicators.sma_50.toFixed(0)}</p>
            </div>
          </div>

          {/* When to Sell */}
          <div className="p-4 rounded bg-orange-900/40 border-2 border-orange-600 animate-pulse">
            <p className="text-sm font-bold text-orange-300 mb-2">⚡ SCALPER EXIT STRATEGY:</p>
            <p className="text-sm font-mono text-white whitespace-pre-wrap bg-black/30 p-2 rounded">{rec.sell_conditions}</p>
            <p className="text-xs text-orange-300 mt-2 font-bold">💡 Don't be greedy - Take profits fast in 1-5 minutes! Cut losses quick at stop!</p>
          </div>

          {/* Action Buttons */}
          <div className="flex gap-2">
            <button className={`flex-1 py-3 rounded font-bold text-white text-lg ${buttonColor} transition transform hover:scale-105 animate-pulse`}>
              {isBullish ? '⚡ SCALP CALL NOW' : '⚡ SCALP PUT NOW'}
            </button>
            <button className="flex-1 py-2 rounded font-semibold text-gray-200 bg-gray-700 hover:bg-gray-600 transition">
              Add to Watchlist
            </button>
          </div>
        </CardContent>
      </Card>
    );
  };

  const getSignalColor = (signal: string) => {
    if (signal === 'BUY_CALL') return 'from-green-900 to-green-800 border-green-600';
    if (signal === 'BUY_PUT') return 'from-red-900 to-red-800 border-red-600';
    return 'from-gray-800 to-gray-700 border-gray-600';
  };

  const OptionRow = ({ option, type }: { option: Option; type: 'call' | 'put' }) => {
    const isExpanded = expandedStrike === option.strike;
    const isOTM = type === 'call' ? option.strike > (niftyChain?.current_price || 0) : option.strike < (niftyChain?.current_price || 0);
    const isATM = Math.abs(option.strike - (niftyChain?.current_price || 0)) < 100;

    return (
      <div key={`${type}-${option.strike}`} className="border-b border-gray-700 last:border-b-0">
        <button
          onClick={() => setExpandedStrike(isExpanded ? null : option.strike)}
          className={`w-full px-4 py-3 flex items-center justify-between hover:bg-gray-800/50 transition ${isATM ? 'bg-gray-800/30' : ''}`}
        >
          <div className="flex items-center gap-4 flex-1">
            <div className="w-20 text-right">
              <div className="font-bold text-lg">{option.strike}</div>
              <div className="text-xs text-gray-500">Strike</div>
            </div>
            <div className={`px-3 py-1 rounded text-sm font-bold ${type === 'call' ? 'bg-green-900/50 text-green-400' : 'bg-red-900/50 text-red-400'}`}>
              {type.toUpperCase()}
            </div>
            {isATM && <span className="text-xs bg-yellow-900/50 text-yellow-400 px-2 py-1 rounded">ATM</span>}
          </div>

          <div className="flex items-center gap-6">
            <div className="text-right">
              <div className="text-xs text-gray-400">LTP</div>
              <div className="text-lg font-bold">₹{option.ltp.toFixed(2)}</div>
            </div>
            <div className="text-right">
              <div className="text-xs text-gray-400">IV</div>
              <div className="text-lg font-bold text-blue-400">{option.iv.toFixed(1)}%</div>
            </div>
            <div className="text-right">
              <div className="text-xs text-gray-400">Vol</div>
              <div className="text-lg font-bold">{option.volume}</div>
            </div>
            {isExpanded ? <ChevronUp className="w-5 h-5 text-gray-400" /> : <ChevronDown className="w-5 h-5 text-gray-400" />}
          </div>
        </button>

        {isExpanded && (
          <div className="bg-gray-800/50 px-4 py-3 border-t border-gray-700 grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="bg-gray-900 p-2 rounded">
              <div className="text-xs text-gray-400">Bid</div>
              <div className="font-bold">₹{option.bid.toFixed(2)}</div>
            </div>
            <div className="bg-gray-900 p-2 rounded">
              <div className="text-xs text-gray-400">Ask</div>
              <div className="font-bold">₹{option.ask.toFixed(2)}</div>
            </div>
            <div className="bg-gray-900 p-2 rounded">
              <div className="text-xs text-gray-400">OI</div>
              <div className="font-bold">{option.oi}</div>
            </div>
            <div className="bg-gray-900 p-2 rounded">
              <div className="text-xs text-gray-400">Spread</div>
              <div className="font-bold">₹{(option.ask - option.bid).toFixed(2)}</div>
            </div>

            {/* Greeks */}
            <div className="bg-blue-900/20 p-2 rounded border border-blue-700/50">
              <div className="text-xs text-gray-400">Δ Delta</div>
              <div className="font-bold text-blue-400">{option.delta.toFixed(2)}</div>
            </div>
            <div className="bg-blue-900/20 p-2 rounded border border-blue-700/50">
              <div className="text-xs text-gray-400">Γ Gamma</div>
              <div className="font-bold text-blue-400">{option.gamma.toFixed(4)}</div>
            </div>
            <div className="bg-purple-900/20 p-2 rounded border border-purple-700/50">
              <div className="text-xs text-gray-400">Ν Vega</div>
              <div className="font-bold text-purple-400">{option.vega.toFixed(2)}</div>
            </div>
            <div className="bg-orange-900/20 p-2 rounded border border-orange-700/50">
              <div className="text-xs text-gray-400">Θ Theta</div>
              <div className="font-bold text-orange-400">{option.theta.toFixed(2)}</div>
            </div>
          </div>
        )}
      </div>
    );
  };

  const OptionChainView = ({ chain, onRefresh }: { chain: OptionChain; onRefresh: () => void }) => {
    return (
      <Card className="bg-linear-to-br from-slate-900 to-slate-800 border-slate-700">
        <CardHeader>
          <div className="flex justify-between items-center">
            <div>
              <CardTitle className="text-2xl">{chain.symbol}</CardTitle>
              <p className="text-sm text-gray-400">
                Current Price: ₹{chain.current_price.toFixed(2)} | ATM: {chain.atm_strike} | Expiry: {chain.expiry}
              </p>
            </div>
            <button
              onClick={onRefresh}
              className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm"
            >
              🔄
            </button>
          </div>
        </CardHeader>

        <CardContent>
          <div className="grid grid-cols-2 gap-4">
            {/* CALLS */}
            <div className="border border-green-700/50 rounded overflow-hidden">
              <div className="bg-green-900/30 px-3 py-2 font-bold text-green-400 border-b border-green-700/50">
                📈 CALL OPTIONS
              </div>
              <div className="bg-slate-800/50 divide-y divide-gray-700 h-96 overflow-y-auto">
                {chain.calls.map(call => (
                  <OptionRow key={`call-${call.strike}`} option={call} type="call" />
                ))}
              </div>
            </div>

            {/* PUTS */}
            <div className="border border-red-700/50 rounded overflow-hidden">
              <div className="bg-red-900/30 px-3 py-2 font-bold text-red-400 border-b border-red-700/50">
                📉 PUT OPTIONS
              </div>
              <div className="bg-slate-800/50 divide-y divide-gray-700 h-96 overflow-y-auto">
                {chain.puts.map(put => (
                  <OptionRow key={`put-${put.strike}`} option={put} type="put" />
                ))}
              </div>
            </div>
          </div>

          {/* Legend */}
          <div className="mt-4 text-xs text-gray-400 pt-3 border-t border-gray-700">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
              <div><span className="text-green-400">●</span> CE = Call options (buy if price goes UP)</div>
              <div><span className="text-red-400">●</span> PE = Put options (buy if price goes DOWN)</div>
              <div><span className="text-yellow-400">●</span> ATM = At The Money (closest to current price)</div>
              <div><span className="text-blue-400">●</span> Greeks = Risk indicators for the option</div>
            </div>
          </div>
        </CardContent>
      </Card>
    );
  };

  return (
    <div className="w-full space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-4xl font-black text-white">🎯 OPTIONS TRADING - LIVE RECOMMENDATIONS</h2>
        <button
          onClick={fetchData}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded font-semibold text-sm"
        >
          🔄 Refresh
        </button>
      </div>

      {error && (
        <div className="bg-red-900/30 border border-red-700 text-red-300 p-4 rounded">
          ❌ Error: {error}
        </div>
      )}

      {loading && !niftyRecommendation && !bankniftyRecommendation ? (
        <div className="grid grid-cols-1 gap-4">
          <div className="bg-slate-800 rounded h-96 animate-pulse" />
          <div className="bg-slate-800 rounded h-96 animate-pulse" />
        </div>
      ) : (
        <>
          {/* Trading Recommendations */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {niftyRecommendation && <TradingRecommendationCard rec={niftyRecommendation} />}
            {bankniftyRecommendation && <TradingRecommendationCard rec={bankniftyRecommendation} />}
          </div>
        </>
      )}

      {/* Info */}
      <Card className="bg-slate-900 border-slate-700">
        <CardHeader>
          <CardTitle className="text-lg">⚡ SCALPER'S QUICK PROFIT GUIDE</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-slate-300 space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="bg-green-900/30 p-3 rounded border-2 border-green-600">
              <p className="font-bold text-green-400">📈 BUY CALL (Bullish 1-5 min)</p>
              <p className="text-xs">Price momentum UP. Buy at entry, SELL FAST at target (4% quick profit). Exit hard stop if it drops.</p>
            </div>
            <div className="bg-red-900/30 p-3 rounded border-2 border-red-600">
              <p className="font-bold text-red-400">📉 BUY PUT (Bearish 1-5 min)</p>
              <p className="text-xs">Price momentum DOWN. Buy at entry, SELL FAST at target (4% quick profit). Exit hard stop if it rises.</p>
            </div>
            <div className="bg-orange-900/30 p-3 rounded border-2 border-orange-600">
              <p className="font-bold text-orange-400">⏱️ TIMING = EVERYTHING</p>
              <p className="text-xs font-bold">Watch the chart! Enter ONLY when entry price is hit. Exit at target within 1-5 minutes. Don't wait!</p>
            </div>
            <div className="bg-yellow-900/30 p-3 rounded border-2 border-yellow-600">
              <p className="font-bold text-yellow-400">🛑 HARD STOP LOSS</p>
              <p className="text-xs font-bold">Cut losses immediately at stop price! Don't hope it bounces. Scalpers don't hold losses. 1% loss = exit!</p>
            </div>
          </div>
          <div className="bg-red-900/40 p-4 rounded border-2 border-red-500">
            <p className="font-bold text-red-300 mb-2">🔥 SCALPER RULES (Non-negotiable):</p>
            <ul className="text-xs text-red-200 space-y-1 ml-4">
              <li>✅ Target hit? EXIT IMMEDIATELY - Don't be greedy!</li>
              <li>✅ Stop hit? EXIT IMMEDIATELY - Cut the loss!</li>
              <li>✅ 5 minutes passed? EXIT - Scalp time is over! Move to next trade.</li>
              <li>✅ No movement? EXIT - Don't waste time, find better setups.</li>
              <li>❌ Never hold more than 5 minutes - Scalp and move!</li>
              <li>❌ Never chase the price - Wait for entry price!</li>
              <li>❌ Never add to losing positions - Get out!</li>
            </ul>
          </div>
          <div className="bg-blue-900/30 p-3 rounded border-2 border-blue-600">
            <p className="font-bold text-blue-400 mb-1">💡 Pro Scalper Tips:</p>
            <p className="text-xs">• Focus on liquidity (ATM options only) ✓</p>
            <p className="text-xs">• Watch bid-ask spread (tight = better for scalps) ✓</p>
            <p className="text-xs">• Trade 10-15 seconds after market trend confirms ✓</p>
            <p className="text-xs">• 4-5 small wins = better than 1 big loss ✓</p>
            <p className="text-xs">• Discipline over Greed. Exit profit, exit loss, then NEXT TRADE! ✓</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

