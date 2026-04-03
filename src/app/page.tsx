"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  BarChart3,
  ChevronDown,
  ChevronUp,
  Clock,
  Gauge,
  Layers,
  RefreshCw,
  Shield,
  Signal,
  TrendingDown,
  TrendingUp,
  WifiOff,
  X,
  Zap,
  Volume2,
  Target,
  ArrowLeftRight,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useToast } from "@/hooks/use-toast";
import { OptionsTrading } from "@/components/OptionsTrading";

// ── Types ──

interface SignalResponse {
  signal: string;
  score: number;
  confidence: number;
  reasons: string[];
  price: PriceInfo;
  indicators: IndicatorInfo;
  volume_analysis: VolumeAnalysis;
  symbol: string;
  data_points: number;
}

interface PriceInfo {
  current: number;
  change_percent: number;
  support: number;
  resistance: number;
  position: string;
}

interface IndicatorInfo {
  rsi: number;
  ema_short: number;
  ema_long: number;
  ema_signal: string;
}

interface VolumeAnalysis {
  volume_spike: boolean;
  volume_ratio: number;
  avg_volume: number;
  current_volume: number;
  volume_trend: string;
  obv_trend: string;
  obv_divergence: string;
  vwap: number;
  price_vs_vwap_pct: number;
  vwap_signal: string;
  mfi: number;
  mfi_signal: string;
  ad_trend: string;
  vpt_trend: string;
  volume_signals: string[];
}

type ScanAllResponse = Record<string, SignalResponse>;

// ── Constants ──

const SYMBOLS = [
  "NIFTY", "BANKNIFTY", "RELIANCE", "TCS", "INFY",
  "HDFCBANK", "ICICIBANK", "SBIN", "TATAMOTORS", "ITC",
  "HINDUNILVR", "BAJFINANCE",
];

const SYMBOL_LABELS: Record<string, string> = {
  NIFTY: "Nifty 50",
  BANKNIFTY: "Bank Nifty",
  RELIANCE: "Reliance",
  TCS: "TCS",
  INFY: "Infosys",
  HDFCBANK: "HDFC Bank",
  ICICIBANK: "ICICI Bank",
  SBIN: "SBI",
  TATAMOTORS: "Tata Motors",
  ITC: "ITC",
  HINDUNILVR: "Hind Unilever",
  BAJFINANCE: "Bajaj Finance",
};

const API = "/api/signal-proxy";

const SIGNAL_COLORS: Record<string, { bg: string; text: string; border: string; glow: string; icon: React.ReactNode }> = {
  STRONG_BUY: {
    bg: "bg-emerald-500/20",
    text: "text-emerald-400",
    border: "border-emerald-500/40",
    glow: "shadow-emerald-500/10 shadow-lg",
    icon: <TrendingUp className="w-4 h-4" />,
  },
  BUY: {
    bg: "bg-emerald-500/15",
    text: "text-emerald-400",
    border: "border-emerald-500/30",
    glow: "shadow-emerald-500/5 shadow-md",
    icon: <TrendingUp className="w-4 h-4" />,
  },
  HOLD: {
    bg: "bg-yellow-500/15",
    text: "text-yellow-400",
    border: "border-yellow-500/30",
    glow: "",
    icon: <Activity className="w-4 h-4" />,
  },
  SELL: {
    bg: "bg-red-500/15",
    text: "text-red-400",
    border: "border-red-500/30",
    glow: "shadow-red-500/5 shadow-md",
    icon: <TrendingDown className="w-4 h-4" />,
  },
  STRONG_SELL: {
    bg: "bg-red-500/20",
    text: "text-red-400",
    border: "border-red-500/40",
    glow: "shadow-red-500/10 shadow-lg",
    icon: <TrendingDown className="w-4 h-4" />,
  },
};

// ── Utility Functions ──

function formatVolume(v: number): string {
  if (v >= 10000000) return (v / 10000000).toFixed(2) + " Cr";
  if (v >= 100000) return (v / 100000).toFixed(2) + " L";
  if (v >= 1000) return (v / 1000).toFixed(1) + " K";
  return v.toString();
}

function formatPrice(p: number | null | undefined): string {
  if (!p && p !== 0) return "--";
  return p.toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

function getTrendColor(trend: string): string {
  const t = trend.toLowerCase();
  if (t.includes("bull") || t.includes("rising") || t.includes("accumul")) return "text-emerald-400";
  if (t.includes("bear") || t.includes("fall") || t.includes("distribut")) return "text-red-400";
  return "text-yellow-400";
}

function getTrendBg(trend: string): string {
  const t = trend.toLowerCase();
  if (t.includes("bull") || t.includes("rising") || t.includes("accumul")) return "bg-emerald-500/10 border-emerald-500/20 text-emerald-400";
  if (t.includes("bear") || t.includes("fall") || t.includes("distribut")) return "bg-red-500/10 border-red-500/20 text-red-400";
  return "bg-yellow-500/10 border-yellow-500/20 text-yellow-400";
}

function getSignalColor(signal: string): { bar: string; text: string } {
  const s = signal.toLowerCase();
  if (s.includes("strong_buy")) return { bar: "bg-emerald-500", text: "text-emerald-400" };
  if (s.includes("buy")) return { bar: "bg-emerald-500", text: "text-emerald-400" };
  if (s.includes("strong_sell")) return { bar: "bg-red-500", text: "text-red-400" };
  if (s.includes("sell")) return { bar: "bg-red-500", text: "text-red-400" };
  return { bar: "bg-yellow-500", text: "text-yellow-400" };
}

// ── Sub-Components ──

function PulseDot({ color }: { color: string }) {
  return (
    <span className="relative flex h-2.5 w-2.5">
      <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${color}`} />
      <span className={`relative inline-flex rounded-full h-2.5 w-2.5 ${color}`} />
    </span>
  );
}

function SignalBadgeLarge({ signal }: { signal: string }) {
  const cfg = SIGNAL_COLORS[signal] || SIGNAL_COLORS.HOLD;
  return (
    <div className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl border ${cfg.bg} ${cfg.text} ${cfg.border} ${cfg.glow} transition-all`}>
      {cfg.icon}
      <span className="text-lg font-bold tracking-wide">{signal.replace("_", " ")}</span>
    </div>
  );
}

function ScoreBar({ score }: { score: number }) {
  const pct = ((score + 100) / 200) * 100;
  const isPositive = score >= 0;
  const barColor = isPositive
    ? score > 50 ? "bg-emerald-400" : "bg-emerald-500/60"
    : score < -50 ? "bg-red-400" : "bg-red-500/60";

  return (
    <div className="relative w-full h-3 rounded-full bg-gray-800 overflow-hidden">
      {/* Center line */}
      <div className="absolute left-1/2 top-0 bottom-0 w-px bg-gray-600 z-10" />
      {/* Fill bar */}
      <div
        className={`absolute top-0 bottom-0 rounded-full transition-all duration-500 ${barColor} ${isPositive ? "left-1/2" : "right-1/2"}`}
        style={{ width: `${Math.abs(score) / 2}%` }}
      />
      {/* Labels */}
      <div className="absolute inset-0 flex items-center justify-between px-1.5 text-[9px] font-medium text-gray-500">
        <span>-100</span>
        <span className={`font-bold ${isPositive ? "text-emerald-400" : "text-red-400"}`}>
          {score > 0 ? "+" : ""}{score}
        </span>
        <span>+100</span>
      </div>
    </div>
  );
}

function ConfidenceRing({ confidence }: { confidence: number }) {
  const radius = 28;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (confidence / 100) * circumference;
  const color = confidence > 70 ? "#22c55e" : confidence > 40 ? "#f59e0b" : "#6b7280";

  return (
    <div className="relative flex items-center justify-center">
      <svg className="w-16 h-16 -rotate-90" viewBox="0 0 64 64">
        <circle cx="32" cy="32" r={radius} fill="none" stroke="rgba(55,65,81,0.5)" strokeWidth="4" />
        <circle
          cx="32" cy="32" r={radius} fill="none"
          stroke={color} strokeWidth="4" strokeLinecap="round"
          strokeDasharray={circumference} strokeDashoffset={offset}
          className="transition-all duration-700"
        />
      </svg>
      <div className="absolute text-center">
        <span className="text-sm font-bold font-mono" style={{ color }}>{confidence}%</span>
      </div>
    </div>
  );
}

function RsiGauge({ value }: { value: number }) {
  const angle = ((value - 0) / 100) * 180;
  const color =
    value > 70 ? "#ef4444" : value < 30 ? "#22c55e" : value > 55 ? "#f59e0b" : value < 45 ? "#f97316" : "#6b7280";
  const zone = value > 70 ? "Overbought" : value < 30 ? "Oversold" : "Neutral";

  return (
    <div className="flex flex-col items-center gap-1">
      <div className="relative w-28 h-14 overflow-hidden">
        <svg viewBox="0 0 100 55" className="w-full h-full">
          <defs>
            <linearGradient id="rsiGrad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#22c55e" />
              <stop offset="35%" stopColor="#f59e0b" />
              <stop offset="65%" stopColor="#f59e0b" />
              <stop offset="100%" stopColor="#ef4444" />
            </linearGradient>
          </defs>
          {/* Background arc */}
          <path d="M 5 50 A 45 45 0 0 1 95 50" fill="none" stroke="rgba(55,65,81,0.4)" strokeWidth="8" strokeLinecap="round" />
          {/* Active arc */}
          <path d="M 5 50 A 45 45 0 0 1 95 50" fill="none" stroke="url(#rsiGrad)" strokeWidth="8" strokeLinecap="round"
            strokeDasharray="141.4" strokeDashoffset={141.4 - (angle / 180) * 141.4}
            className="transition-all duration-700" />
          {/* Zone markers */}
          <line x1="35" y1="4" x2="35" y2="12" stroke="#22c55e" strokeWidth="1.5" opacity="0.6" />
          <line x1="65" y1="4" x2="65" y2="12" stroke="#ef4444" strokeWidth="1.5" opacity="0.6" />
        </svg>
      </div>
      <div className="flex items-center gap-1.5">
        <span className="text-xl font-bold font-mono" style={{ color }}>{value.toFixed(1)}</span>
        <span className="text-[10px] text-muted-foreground">({zone})</span>
      </div>
    </div>
  );
}

function MfiGauge({ value }: { value: number }) {
  const angle = ((value - 0) / 100) * 180;
  const color =
    value > 80 ? "#ef4444" : value < 20 ? "#22c55e" : value > 60 ? "#f59e0b" : value < 40 ? "#f97316" : "#6b7280";

  return (
    <div className="flex flex-col items-center gap-1">
      <div className="relative w-24 h-12 overflow-hidden">
        <svg viewBox="0 0 100 55" className="w-full h-full">
          <defs>
            <linearGradient id="mfiGrad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#22c55e" />
              <stop offset="40%" stopColor="#f97316" />
              <stop offset="80%" stopColor="#ef4444" />
            </linearGradient>
          </defs>
          <path d="M 5 50 A 45 45 0 0 1 95 50" fill="none" stroke="rgba(55,65,81,0.4)" strokeWidth="6" strokeLinecap="round" />
          <path d="M 5 50 A 45 45 0 0 1 95 50" fill="none" stroke="url(#mfiGrad)" strokeWidth="6" strokeLinecap="round"
            strokeDasharray="141.4" strokeDashoffset={141.4 - (angle / 180) * 141.4}
            className="transition-all duration-700" />
        </svg>
      </div>
      <span className="text-lg font-bold font-mono" style={{ color }}>{value.toFixed(1)}</span>
      <span className="text-[10px] text-muted-foreground">MFI</span>
    </div>
  );
}

function VolumeRatioBar({ ratio }: { ratio: number }) {
  const maxRatio = 3;
  const pct = Math.min((ratio / maxRatio) * 100, 100);
  const isHigh = ratio >= 1.5;
  const isVeryHigh = ratio >= 2.5;

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between">
        <span className="text-xs text-gray-400">Volume Ratio</span>
        <span className={`text-sm font-bold font-mono ${isVeryHigh ? "text-red-400" : isHigh ? "text-yellow-400" : "text-gray-300"}`}>
          {ratio.toFixed(2)}x
        </span>
      </div>
      <div className="relative h-4 rounded-full bg-gray-800 overflow-hidden">
        {/* Threshold markers */}
        <div className="absolute left-[50%] top-0 bottom-0 w-px bg-gray-600 z-10" />
        <div className="absolute left-[83%] top-0 bottom-0 w-px bg-red-500/30 z-10" />
        {/* Fill */}
        <div
          className={`absolute left-0 top-0 bottom-0 rounded-full transition-all duration-500 ${
            isVeryHigh ? "bg-linear-to-r from-red-500 to-red-400" : isHigh ? "bg-linear-to-r from-yellow-600 to-yellow-400" : "bg-linear-to-r from-gray-600 to-gray-500"
          }`}
          style={{ width: `${pct}%` }}
        />
        <div className="absolute inset-0 flex items-center justify-between px-2 text-[8px] font-medium text-gray-600">
          <span>0x</span>
          <span>1.5x</span>
          <span>3x</span>
        </div>
      </div>
    </div>
  );
}

function VwapComparison({ priceVsVwapPct, vwap, currentPrice }: { priceVsVwapPct: number | null; vwap: number | null; currentPrice: number }) {
  // Handle null values
  if (priceVsVwapPct === null || vwap === null) {
    return (
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-xs text-gray-400">Price vs VWAP</span>
          <span className="text-sm font-bold font-mono text-gray-500">--</span>
        </div>
        <div className="relative h-6 rounded-full bg-gray-800 overflow-hidden flex items-center justify-center">
          <span className="text-xs text-gray-500">No Data</span>
        </div>
      </div>
    );
  }

  const isAbove = priceVsVwapPct >= 0;

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-xs text-gray-400">Price vs VWAP</span>
        <span className={`text-sm font-bold font-mono ${isAbove ? "text-emerald-400" : "text-red-400"}`}>
          {isAbove ? "+" : ""}{priceVsVwapPct.toFixed(2)}%
        </span>
      </div>
      <div className="relative h-6 rounded-full bg-gray-800 overflow-hidden">
        <div className="absolute left-1/2 top-0 bottom-0 w-0.5 bg-yellow-500 z-10" />
        <div className="absolute left-0 top-0 bottom-0 w-1/2 bg-linear-to-r from-red-500/20 to-transparent" />
        <div className="absolute right-0 top-0 bottom-0 w-1/2 bg-linear-to-l from-emerald-500/20 to-transparent" />
        <div
          className={`absolute top-0.5 bottom-0.5 w-3 rounded-full transition-all duration-500 ${isAbove ? "bg-emerald-400" : "bg-red-400"}`}
          style={{ left: `${Math.min(Math.max(50 + priceVsVwapPct, 5), 95)}%`, transform: "translateX(-50%)" }}
        />
        <div className="absolute inset-0 flex items-center justify-between px-2 text-[8px] font-medium text-gray-500">
          <span>VWAP</span>
          <span>VWAP</span>
        </div>
      </div>
      <div className="flex justify-between text-[10px]">
        <span className="text-gray-500">VWAP: {formatPrice(vwap)}</span>
        <span className="text-gray-400">Price: {formatPrice(currentPrice)}</span>
      </div>
    </div>
  );
}

function TrendBadge({ label, value, trend }: { label: string; value: string; trend: string }) {
  return (
    <div className={`flex items-center justify-between p-2.5 rounded-lg border ${getTrendBg(trend)}`}>
      <span className="text-xs font-medium">{label}</span>
      <span className="text-sm font-bold font-mono capitalize">{value}</span>
    </div>
  );
}

// ── Signal Card (Grid Item) ──

function SignalCard({
  data,
  isSelected,
  onClick,
}: {
  data: SignalResponse;
  isSelected: boolean;
  onClick: () => void;
}) {
  const cfg = SIGNAL_COLORS[data.signal] || SIGNAL_COLORS.HOLD;
  
  // Use default empty values if price data is missing
  const price = data.price || { current: 0, change_percent: 0, support: 0, resistance: 0, position: "unknown" };
  const volume_analysis = data.volume_analysis || { volume_spike: false, obv_divergence: "none", vwap_signal: null, mfi_signal: null };
  const confidence = data.confidence || 0;
  const score = data.score || 0;
  const isPositive = price.change_percent >= 0;

  return (
    <Card
      className={`cursor-pointer transition-all duration-200 border-gray-800 bg-gray-900/80 hover:bg-gray-900 hover:border-gray-700 ${
        isSelected ? "ring-2 ring-emerald-500/50 border-emerald-500/30" : ""
      }`}
      onClick={onClick}
    >
      <CardContent className="p-4 space-y-3">
        {/* Header: Symbol + Signal Badge */}
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-base font-bold text-white">{data.symbol}</h3>
              <Badge className={`text-[10px] px-1.5 py-0 border ${cfg.bg} ${cfg.text} ${cfg.border}`}>
                {cfg.icon}
                <span className="ml-1">{data.signal.replace("_", " ")}</span>
              </Badge>
            </div>
            <p className="text-[11px] text-gray-500 mt-0.5">{SYMBOL_LABELS[data.symbol]}</p>
          </div>
          {isSelected ? (
            <ChevronUp className="w-4 h-4 text-gray-500" />
          ) : (
            <ChevronDown className="w-4 h-4 text-gray-600" />
          )}
        </div>

        {/* Price + Change */}
        <div className="flex items-end justify-between">
          <div>
            <span className="text-2xl font-bold font-mono text-white">₹{formatPrice(price.current)}</span>
          </div>
          <div className={`flex items-center gap-1 text-sm font-mono ${isPositive ? "text-emerald-400" : "text-red-400"}`}>
            {isPositive ? <ArrowUp className="w-3.5 h-3.5" /> : <ArrowDown className="w-3.5 h-3.5" />}
            <span>{Math.abs(price.change_percent).toFixed(2)}%</span>
          </div>
        </div>

        {/* Score Bar */}
        <ScoreBar score={score} />

        {/* Confidence + Volume Signals Row */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-[10px] text-gray-500 uppercase tracking-wider">Confidence</span>
            <span className={`text-sm font-bold font-mono ${
              confidence > 70 ? "text-emerald-400" : confidence > 40 ? "text-yellow-400" : "text-gray-400"
            }`}>
              {confidence}%
            </span>
          </div>
          <div className="flex gap-1">
            {volume_analysis.volume_spike && (
              <Badge className="text-[9px] px-1.5 py-0 h-5 bg-yellow-500/15 text-yellow-400 border-yellow-500/20 border">
                <Zap className="w-2.5 h-2.5 mr-0.5" /> Spike
              </Badge>
            )}
            {volume_analysis.obv_divergence && volume_analysis.obv_divergence !== "none" && (
              <Badge className={`text-[9px] px-1.5 py-0 h-5 border ${
                String(volume_analysis.obv_divergence).toLowerCase().includes("bull")
                  ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
                  : "bg-red-500/10 text-red-400 border-red-500/20"
              }`}>
                OBV
              </Badge>
            )}
            {volume_analysis.vwap_signal && (
              <Badge className={`text-[9px] px-1.5 py-0 h-5 border ${
                String(volume_analysis.vwap_signal).toLowerCase().includes("bull")
                  ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
                  : "bg-red-500/10 text-red-400 border-red-500/20"
              }`}>
                VWAP
              </Badge>
            )}
            {volume_analysis.mfi_signal && (
              <Badge className={`text-[9px] px-1.5 py-0 h-5 border ${
                String(volume_analysis.mfi_signal).toLowerCase().includes("bull")
                  ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
                  : String(volume_analysis.mfi_signal).toLowerCase().includes("bear")
                  ? "bg-red-500/10 text-red-400 border-red-500/20"
                  : "bg-gray-500/10 text-gray-400 border-gray-500/20"
              }`}>
                MFI
              </Badge>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

// ── Signal Card Skeleton ──

function SignalCardSkeleton() {
  return (
    <Card className="border-gray-800 bg-gray-900/80">
      <CardContent className="p-4 space-y-3">
        <div className="flex items-start justify-between">
          <div className="space-y-1.5">
            <Skeleton className="h-5 w-24 bg-gray-800" />
            <Skeleton className="h-3 w-16 bg-gray-800" />
          </div>
          <Skeleton className="h-4 w-4 bg-gray-800" />
        </div>
        <Skeleton className="h-8 w-32 bg-gray-800" />
        <Skeleton className="h-3 w-full bg-gray-800" />
        <div className="flex items-center justify-between">
          <Skeleton className="h-4 w-20 bg-gray-800" />
          <div className="flex gap-1">
            <Skeleton className="h-5 w-10 bg-gray-800" />
            <Skeleton className="h-5 w-10 bg-gray-800" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

// ── Volume Analysis Hero Section ──

function VolumeAnalysisSection({ vol }: { vol: VolumeAnalysis }) {
  return (
    <div className="space-y-5">
      {/* Volume Spike + Ratio */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="p-4 rounded-xl bg-gray-900/50 border border-gray-800 space-y-3">
          <div className="flex items-center gap-2">
            <div className={`p-1.5 rounded-lg ${vol.volume_spike ? "bg-yellow-500/20" : "bg-gray-800"}`}>
              <Zap className={`w-4 h-4 ${vol.volume_spike ? "text-yellow-400" : "text-gray-500"}`} />
            </div>
            <span className="text-xs font-medium text-gray-400 uppercase tracking-wider">Volume Spike</span>
            {vol.volume_spike && (
              <Badge className="ml-auto bg-yellow-500/15 text-yellow-400 border-yellow-500/20 text-[10px]">
                <AlertTriangle className="w-3 h-3 mr-1" /> ACTIVE
              </Badge>
            )}
          </div>
          <VolumeRatioBar ratio={vol.volume_ratio} />
          <div className="grid grid-cols-2 gap-3">
            <div>
              <span className="text-[10px] text-gray-500">Current Volume</span>
              <div className="text-sm font-bold font-mono text-white">{formatVolume(vol.current_volume)}</div>
            </div>
            <div>
              <span className="text-[10px] text-gray-500">Avg Volume</span>
              <div className="text-sm font-bold font-mono text-gray-400">{formatVolume(vol.avg_volume)}</div>
            </div>
          </div>
        </div>

        {/* VWAP Comparison */}
        <div className="p-4 rounded-xl bg-gray-900/50 border border-gray-800 space-y-3">
          <div className="flex items-center gap-2">
            <div className="p-1.5 rounded-lg bg-gray-800">
              <Target className="w-4 h-4 text-gray-400" />
            </div>
            <span className="text-xs font-medium text-gray-400 uppercase tracking-wider">VWAP Analysis</span>
          </div>
          <VwapComparison
            priceVsVwapPct={vol.price_vs_vwap_pct}
            vwap={vol.vwap}
            currentPrice={0}
          />
          <Badge className={`text-[10px] border ${getTrendBg(vol.vwap_signal)}`}>
            {vol.vwap_signal.toUpperCase()} SIGNAL
          </Badge>
        </div>
      </div>

      {/* OBV + Volume Trend + MFI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <TrendBadge label="OBV Trend" value={vol.obv_trend} trend={vol.obv_trend} />
        <TrendBadge label="OBV Divergence" value={vol.obv_divergence} trend={vol.obv_divergence} />
        <TrendBadge label="Volume Trend" value={vol.volume_trend} trend={vol.volume_trend} />
      </div>

      {/* MFI Gauge + A/D + VPT Row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="p-4 rounded-xl bg-gray-900/50 border border-gray-800 flex flex-col items-center justify-center">
          <span className="text-[10px] text-gray-500 uppercase tracking-wider mb-2">Money Flow Index</span>
          <MfiGauge value={vol.mfi} />
          <Badge className={`mt-2 text-[10px] border ${getTrendBg(vol.mfi_signal)}`}>
            {vol.mfi_signal.toUpperCase()}
          </Badge>
        </div>
        <TrendBadge label="Accumulation / Distribution" value={vol.ad_trend} trend={vol.ad_trend} />
        <TrendBadge label="Volume Price Trend" value={vol.vpt_trend} trend={vol.vpt_trend} />
      </div>

      {/* Volume Signals */}
      {vol.volume_signals && vol.volume_signals.length > 0 && (
        <div className="p-4 rounded-xl bg-gray-900/50 border border-gray-800">
          <div className="flex items-center gap-2 mb-3">
            <Volume2 className="w-4 h-4 text-gray-400" />
            <span className="text-xs font-medium text-gray-400 uppercase tracking-wider">Volume Signals Detected</span>
            <Badge variant="secondary" className="text-[10px] ml-auto">{vol.volume_signals.length}</Badge>
          </div>
          <div className="flex flex-wrap gap-2">
            {vol.volume_signals.map((sig, i) => {
              const isBull = sig.toLowerCase().includes("bull") || sig.toLowerCase().includes("accumulation");
              const isBear = sig.toLowerCase().includes("bear") || sig.toLowerCase().includes("distribution") || sig.toLowerCase().includes("below") || sig.toLowerCase().includes("selling");
              return (
                <Badge
                  key={i}
                  className={`text-[11px] px-2.5 py-1 border ${
                    isBull
                      ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
                      : isBear
                      ? "bg-red-500/10 text-red-400 border-red-500/20"
                      : "bg-gray-500/10 text-gray-300 border-gray-500/20"
                  }`}
                >
                  {isBull ? <ArrowUp className="w-3 h-3 mr-1" /> : isBear ? <ArrowDown className="w-3 h-3 mr-1" /> : <Activity className="w-3 h-3 mr-1" />}
                  {sig.replace(/_/g, " ")}
                </Badge>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

// ── Signal Details Panel ──

function SignalDetailsPanel({
  data,
  onClose,
}: {
  data: SignalResponse;
  onClose: () => void;
}) {
  // Handle missing data
  if (!data || data.error || !data.price || !data.indicators) {
    return (
      <Card className="border-gray-800 bg-gray-900/80">
        <CardContent className="p-4">
          <p className="text-center text-gray-400">Unable to load signal details</p>
        </CardContent>
      </Card>
    );
  }

  const cfg = SIGNAL_COLORS[data.signal] || SIGNAL_COLORS.HOLD;
  const priceRange = data.price.resistance - data.price.support;
  const pricePosition = priceRange > 0
    ? ((data.price.current - data.price.support) / priceRange) * 100
    : 50;
  const isPositive = data.price.change_percent >= 0;

  return (
    <Card className="border-gray-800 bg-gray-900/80">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className={`p-2 rounded-xl ${cfg.bg}`}>
              {cfg.icon && <div className={cfg.text}>{cfg.icon}</div>}
            </div>
            <div>
              <CardTitle className="text-lg text-white flex items-center gap-3">
                {data.symbol}
                <SignalBadgeLarge signal={data.signal} />
              </CardTitle>
              <p className="text-sm text-gray-400 mt-0.5">
                {SYMBOL_LABELS[data.symbol]} • {data.data_points} data points
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="text-right">
              <div className="text-2xl font-bold font-mono text-white">₹{formatPrice(data.price.current)}</div>
              <div className={`flex items-center gap-1 text-sm font-mono justify-end ${isPositive ? "text-emerald-400" : "text-red-400"}`}>
                {isPositive ? <ArrowUp className="w-3.5 h-3.5" /> : <ArrowDown className="w-3.5 h-3.5" />}
                {Math.abs(data.price.change_percent).toFixed(2)}%
              </div>
            </div>
            <button
              onClick={onClose}
              className="p-2 rounded-lg hover:bg-gray-800 transition-colors text-gray-500 hover:text-gray-300"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Score + Confidence Row */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="p-4 rounded-xl bg-gray-800/50 border border-gray-800">
            <span className="text-[10px] text-gray-500 uppercase tracking-wider">Signal Score</span>
            <div className="mt-2 flex items-center gap-4">
              <div className="flex-1">
                <ScoreBar score={data.score} />
              </div>
              <span className={`text-2xl font-bold font-mono ${
                data.score > 0 ? "text-emerald-400" : data.score < 0 ? "text-red-400" : "text-yellow-400"
              }`}>
                {data.score > 0 ? "+" : ""}{data.score}
              </span>
            </div>
          </div>
          <div className="p-4 rounded-xl bg-gray-800/50 border border-gray-800 flex items-center gap-4">
            <ConfidenceRing confidence={data.confidence} />
            <div>
              <span className="text-[10px] text-gray-500 uppercase tracking-wider">Confidence</span>
              <div className={`text-lg font-bold ${
                data.confidence > 70 ? "text-emerald-400" : data.confidence > 40 ? "text-yellow-400" : "text-gray-400"
              }`}>
                {data.confidence > 70 ? "High" : data.confidence > 40 ? "Medium" : "Low"} Confidence
              </div>
            </div>
          </div>
        </div>

        <Separator className="bg-gray-800" />

        {/* Tabs: Price | Indicators | Volume */}
        <Tabs defaultValue="volume" className="w-full">
          <TabsList className="bg-gray-800 border-gray-700 w-full sm:w-auto">
            <TabsTrigger value="price" className="data-[state=active]:bg-gray-900 data-[state=active]:text-white">
              <Shield className="w-3.5 h-3.5 mr-1.5" /> Price Levels
            </TabsTrigger>
            <TabsTrigger value="indicators" className="data-[state=active]:bg-gray-900 data-[state=active]:text-white">
              <Gauge className="w-3.5 h-3.5 mr-1.5" /> Indicators
            </TabsTrigger>
            <TabsTrigger value="volume" className="data-[state=active]:bg-gray-900 data-[state=active]:text-white">
              <BarChart3 className="w-3.5 h-3.5 mr-1.5" /> Volume Analysis
            </TabsTrigger>
          </TabsList>

          {/* Price Analysis Tab */}
          <TabsContent value="price" className="mt-4 space-y-4">
            <div className="p-4 rounded-xl bg-gray-900/50 border border-gray-800 space-y-4">
              <span className="text-[10px] text-gray-500 uppercase tracking-wider">Support / Resistance Levels</span>

              {/* Visual Price Range Bar */}
              <div className="relative">
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-emerald-400 font-medium">Support: ₹{formatPrice(data.price.support)}</span>
                  <span className="text-gray-400">Position: {data.price.position.replace("_", " ")}</span>
                  <span className="text-red-400 font-medium">Resistance: ₹{formatPrice(data.price.resistance)}</span>
                </div>
                <div className="relative h-8 rounded-full bg-gray-800 overflow-hidden">
                  {/* Gradient fill */}
                  <div className="absolute inset-0 bg-linear-to-r from-emerald-500/10 via-yellow-500/5 to-red-500/10" />
                  {/* Support zone */}
                  <div className="absolute left-0 top-0 bottom-0 w-[15%] bg-emerald-500/15 rounded-l-full" />
                  {/* Resistance zone */}
                  <div className="absolute right-0 top-0 bottom-0 w-[15%] bg-red-500/15 rounded-r-full" />
                  {/* Current price marker */}
                  <div
                    className="absolute top-0.5 bottom-0.5 w-3 bg-white rounded-full shadow-lg shadow-white/20 z-10 transition-all duration-500"
                    style={{ left: `${Math.min(Math.max(pricePosition, 5), 95)}%`, transform: "translateX(-50%)" }}
                  />
                  {/* Center line */}
                  <div className="absolute left-1/2 top-0 bottom-0 w-px bg-gray-600 z-5" />
                </div>
                <div className="text-center mt-1">
                  <span className="text-xs font-mono text-white">₹{formatPrice(data.price.current)}</span>
                </div>
              </div>

              {/* Level Details */}
              <div className="grid grid-cols-3 gap-3">
                <div className="text-center p-3 rounded-lg bg-emerald-500/5 border border-emerald-500/15">
                  <span className="text-[10px] text-emerald-400/70 uppercase tracking-wider">Support</span>
                  <div className="text-lg font-bold font-mono text-emerald-400 mt-0.5">₹{formatPrice(data.price.support)}</div>
                </div>
                <div className="text-center p-3 rounded-lg bg-gray-800/50 border border-gray-700/50">
                  <span className="text-[10px] text-gray-500 uppercase tracking-wider">Current</span>
                  <div className="text-lg font-bold font-mono text-white mt-0.5">₹{formatPrice(data.price.current)}</div>
                </div>
                <div className="text-center p-3 rounded-lg bg-red-500/5 border border-red-500/15">
                  <span className="text-[10px] text-red-400/70 uppercase tracking-wider">Resistance</span>
                  <div className="text-lg font-bold font-mono text-red-400 mt-0.5">₹{formatPrice(data.price.resistance)}</div>
                </div>
              </div>
            </div>

            {/* Signal Reasons */}
            {data.reasons && data.reasons.length > 0 && (
              <div className="p-4 rounded-xl bg-gray-900/50 border border-gray-800">
                <div className="flex items-center gap-2 mb-3">
                  <Signal className="w-4 h-4 text-gray-400" />
                  <span className="text-[10px] text-gray-500 uppercase tracking-wider">Signal Reasons</span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {data.reasons.map((reason, i) => {
                    const isBull = reason.toLowerCase().includes("bull") || reason.toLowerCase().includes("support") || reason.toLowerCase().includes("oversold") || reason.toLowerCase().includes("above");
                    const isBear = reason.toLowerCase().includes("bear") || reason.toLowerCase().includes("resistance") || reason.toLowerCase().includes("overbought") || reason.toLowerCase().includes("below");
                    return (
                      <Badge
                        key={i}
                        className={`text-[11px] px-3 py-1.5 ${
                          isBull
                            ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                            : isBear
                            ? "bg-red-500/10 text-red-400 border border-red-500/20"
                            : "bg-gray-800 text-gray-300 border border-gray-700"
                        }`}
                      >
                        {isBull ? <ArrowUp className="w-3 h-3 mr-1" /> : isBear ? <ArrowDown className="w-3 h-3 mr-1" /> : <Activity className="w-3 h-3 mr-1" />}
                        {reason}
                      </Badge>
                    );
                  })}
                </div>
              </div>
            )}
          </TabsContent>

          {/* Technical Indicators Tab */}
          <TabsContent value="indicators" className="mt-4 space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {/* RSI */}
              <div className="p-4 rounded-xl bg-gray-900/50 border border-gray-800">
                <span className="text-[10px] text-gray-500 uppercase tracking-wider">RSI (14)</span>
                <div className="mt-2 flex items-center gap-3">
                  <RsiGauge value={data.indicators.rsi} />
                  <div className="space-y-1">
                    <div className="flex items-center gap-1.5">
                      <div className={`w-2 h-2 rounded-full ${data.indicators.rsi > 70 ? "bg-red-500" : data.indicators.rsi < 30 ? "bg-emerald-500" : "bg-yellow-500"}`} />
                      <span className="text-xs text-gray-400">
                        {data.indicators.rsi > 70 ? "Overbought Zone" : data.indicators.rsi < 30 ? "Oversold Zone" : "Neutral Zone"}
                      </span>
                    </div>
                    <div className="text-[10px] text-gray-500">14-period Relative Strength Index</div>
                  </div>
                </div>
              </div>

              {/* EMA Crossover */}
              <div className="p-4 rounded-xl bg-gray-900/50 border border-gray-800 space-y-3">
                <span className="text-[10px] text-gray-500 uppercase tracking-wider">EMA Crossover</span>
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-2.5 rounded-lg bg-amber-500/5 border border-amber-500/10">
                    <div className="text-[10px] text-amber-400/70">Short EMA</div>
                    <div className="text-base font-bold font-mono text-amber-400">₹{formatPrice(data.indicators.ema_short)}</div>
                  </div>
                  <div className="p-2.5 rounded-lg bg-violet-500/5 border border-violet-500/10">
                    <div className="text-[10px] text-violet-400/70">Long EMA</div>
                    <div className="text-base font-bold font-mono text-violet-400">₹{formatPrice(data.indicators.ema_long)}</div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <ArrowLeftRight className="w-4 h-4 text-gray-500" />
                  <Badge className={`text-[11px] border ${getTrendBg(data.indicators.ema_signal)}`}>
                    {data.indicators.ema_signal.toUpperCase()}
                  </Badge>
                </div>
              </div>
            </div>
          </TabsContent>

          {/* Volume Analysis Tab (HERO FEATURE) */}
          <TabsContent value="volume" className="mt-4">
            <div className="p-4 rounded-xl bg-linear-to-br from-gray-900 to-gray-900/80 border border-gray-800">
              <div className="flex items-center gap-2 mb-5">
                <div className="p-1.5 rounded-lg bg-linear-to-br from-cyan-500/20 to-blue-500/20">
                  <Volume2 className="w-5 h-5 text-cyan-400" />
                </div>
                <div>
                  <span className="text-sm font-semibold text-white">Volume Analysis</span>
                  <p className="text-[10px] text-gray-500">Comprehensive volume-based technical analysis</p>
                </div>
              </div>
              <VolumeAnalysisSection vol={data.volume_analysis} />
            </div>
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  );
}

// ── Signal Details Skeleton ──

function SignalDetailsSkeleton() {
  return (
    <Card className="border-gray-800 bg-gray-900/80">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Skeleton className="w-10 h-10 rounded-xl bg-gray-800" />
            <div className="space-y-2">
              <Skeleton className="h-6 w-48 bg-gray-800" />
              <Skeleton className="h-4 w-32 bg-gray-800" />
            </div>
          </div>
          <Skeleton className="h-8 w-24 bg-gray-800" />
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Skeleton className="h-24 rounded-xl bg-gray-800" />
          <Skeleton className="h-24 rounded-xl bg-gray-800" />
        </div>
        <Skeleton className="h-12 bg-gray-800" />
        <Skeleton className="h-64 rounded-xl bg-gray-800" />
      </CardContent>
    </Card>
  );
}

// ── Main Page ──

export default function StockSignalDashboard() {
  const { toast } = useToast();

  const [signals, setSignals] = useState<ScanAllResponse>({});
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
  const [selectedData, setSelectedData] = useState<SignalResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [connected, setConnected] = useState(true);
  const [countdown, setCountdown] = useState(3);
  const [lastUpdated, setLastUpdated] = useState<string>("--:--:--");

  // Global error handler
  if (typeof window !== "undefined") {
    window.onerror = (msg, url, lineNo, columnNo, error) => {
      console.error("🔥 GLOBAL ERROR:", msg, error);
      return false;
    };
  }

  // Fetch all signals
  const fetchScanAll = useCallback(async (showError = true) => {
    try {
      console.log('🔄 fetchScanAll: START');
      localStorage.setItem('log', (parseInt(localStorage.getItem('log') || '0', 10) + 1).toString());
      
      const url = `${API}/scan-all`;
      console.log('📡 Fetching:', url, 'API=', API);
      
      const res = await fetch(url);
      console.log('📊 Response status:', res.status);
      
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      
      const raw = await res.json();
      console.log('✅ Response data:', raw);
      
      const data = raw.results || raw;
      const count = Object.keys(data).length;
      console.log('✨ Instruments:', count);
      
      setSignals(data);
      setConnected(true);
      setLastUpdated(new Date().toLocaleTimeString("en-IN", { hour12: false }));
      setLoading(false);
      console.log('🎉 State updated');
    } catch (err) {
      console.error('❌ Error:', err);
      setConnected(false);
      setLoading(false);
      if (showError) {
        toast({
          title: "Connection Error",
          description: err instanceof Error ? err.message : "Unable to reach backend on port 8000",
          variant: "destructive",
        });
      }
    }
  }, [toast]);

  // Fetch single signal detail
  const fetchSignalDetail = useCallback(async (symbol: string) => {
    setDetailLoading(true);
    try {
      const res = await fetch(`${API}/signal/${symbol}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: SignalResponse = await res.json();
      setSelectedData(data);
      setDetailLoading(false);
    } catch (err) {
      setDetailLoading(false);
      toast({
        title: "Fetch Error",
        description: `Failed to fetch signal details for ${symbol}.`,
        variant: "destructive",
      });
    }
  }, [toast]);

  // Initial fetch + auto-refresh
  useEffect(() => {
    console.log('🚀 useEffect: MOUNTED, API=', API);
    console.log('🔍 Signals state:', Object.keys(signals));
    
    fetchScanAll();
    
    const interval = setInterval(() => {
      fetchScanAll(false);
    }, 3000);

    return () => clearInterval(interval);
  }, []);

  // Countdown timer
  useEffect(() => {
    if (loading) return;
    const timer = setInterval(() => {
      setCountdown((prev) => (prev <= 1 ? 3 : prev - 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [loading]);

  // Handle card click
  const handleCardClick = useCallback((symbol: string) => {
    if (selectedSymbol === symbol) {
      setSelectedSymbol(null);
      setSelectedData(null);
      return;
    }
    setSelectedSymbol(symbol);
    setSelectedData(signals[symbol] || null);
    fetchSignalDetail(symbol);
  }, [selectedSymbol, signals, fetchSignalDetail]);

  // Refetch handler
  const handleRefresh = useCallback(() => {
    setLoading(true);
    fetchScanAll();
    setCountdown(3);
  }, [fetchScanAll]);

  // Compute summary stats
  const signalList = Object.values(signals);
  const buyCount = signalList.filter((s) => s.signal.includes("BUY")).length;
  const sellCount = signalList.filter((s) => s.signal.includes("SELL")).length;
  const holdCount = signalList.filter((s) => s.signal === "HOLD").length;

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">
      {/* ── Header ── */}
      <header className="sticky top-0 z-50 border-b border-gray-800 bg-gray-950/90 backdrop-blur-xl">
        <div className="max-w-360 mx-auto px-4 sm:px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-linear-to-br from-emerald-500 to-cyan-600 flex items-center justify-center shadow-lg shadow-emerald-500/20">
              <Activity className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight leading-none text-white">Stock Signal Dashboard</h1>
              <p className="text-[10px] text-gray-500 leading-none mt-0.5">
                NSE Instruments • Real-time Trading Signals
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3 sm:gap-4">
            {/* Summary Badges */}
            <div className="hidden md:flex items-center gap-2">
              {buyCount > 0 && (
                <Badge className="bg-emerald-500/15 text-emerald-400 border-emerald-500/20 text-[10px]">
                  <ArrowUp className="w-3 h-3 mr-0.5" /> {buyCount} Buy
                </Badge>
              )}
              {sellCount > 0 && (
                <Badge className="bg-red-500/15 text-red-400 border-red-500/20 text-[10px]">
                  <ArrowDown className="w-3 h-3 mr-0.5" /> {sellCount} Sell
                </Badge>
              )}
              {holdCount > 0 && (
                <Badge className="bg-yellow-500/15 text-yellow-400 border-yellow-500/20 text-[10px]">
                  <Clock className="w-3 h-3 mr-0.5" /> {holdCount} Hold
                </Badge>
              )}
            </div>
            {/* Connection Status */}
            <div className={`flex items-center gap-1.5 text-xs ${connected ? "text-emerald-400" : "text-red-400"}`}>
              {connected ? <PulseDot color="bg-emerald-500" /> : <WifiOff className="w-3.5 h-3.5" />}
              <span className="hidden sm:inline">{connected ? "Connected" : "Disconnected"}</span>
            </div>
            {/* Last Update */}
            <div className="text-[11px] text-gray-500 hidden lg:block font-mono">
              {lastUpdated}
            </div>
            {/* Countdown */}
            <div className="text-[11px] text-gray-500 hidden sm:block font-mono">
              <RefreshCw className={`w-3 h-3 inline mr-1 ${countdown <= 10 ? "animate-spin" : ""}`} />
              {countdown}s
            </div>
            {/* Refresh Button */}
            <button
              onClick={handleRefresh}
              className="p-2 rounded-lg hover:bg-gray-800 transition-colors text-gray-400 hover:text-white border border-gray-800 hover:border-gray-700"
              title="Refresh all signals"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>
        </div>
      </header>

      {/* ── Main Content ── */}
      <main className="max-w-360 mx-auto px-4 sm:px-6 py-5 space-y-5">
        {/* Market Overview Section */}
        <section>
          <div className="flex items-center gap-2 mb-4">
            <Layers className="w-4 h-4 text-gray-500" />
            <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider">Market Overview</h2>
            <Badge variant="secondary" className="text-[10px] ml-2">{signalList.length} instruments</Badge>
          </div>

          {loading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {Array.from({ length: 12 }).map((_, i) => (
                <SignalCardSkeleton key={i} />
              ))}
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {SYMBOLS.map((symbol) => {
                const data = signals[symbol];
                // Skip rendering if data is missing
                if (!data) return null;
                return (
                  <SignalCard
                    key={symbol}
                    data={data}
                    isSelected={selectedSymbol === symbol}
                    onClick={() => handleCardClick(symbol)}
                  />
                );
              })}
            </div>
          )}
        </section>

        {/* OPTIONS TRADING SECTION */}
        <section className="border-t border-gray-800 pt-8">
          <OptionsTrading />
        </section>

        {/* Signal Details Panel */}
        {selectedSymbol && (
          <section className="space-y-4">
            <div className="flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-gray-500" />
              <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider">
                Signal Details — {selectedSymbol}
              </h2>
            </div>

            {detailLoading && !selectedData ? (
              <SignalDetailsSkeleton />
            ) : selectedData ? (
              <SignalDetailsPanel
                data={selectedData}
                onClose={() => {
                  setSelectedSymbol(null);
                  setSelectedData(null);
                }}
              />
            ) : null}
          </section>
        )}

        {/* Footer Info */}
        <div className="pt-4 pb-8 text-center">
          <div className="flex items-center justify-center gap-2 text-[11px] text-gray-600">
            <Signal className="w-3.5 h-3.5" />
            <span>Signal-Only Dashboard • Not Financial Advice • Auto-refreshes every 60s</span>
          </div>
        </div>
      </main>
    </div>
  );
}
