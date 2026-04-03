/**
 * FastAPI-compatible TypeScript/Bun HTTP Server for the Algo Trading Signal System.
 *
 * API Endpoints:
 *   GET /            -> API info
 *   GET /signal      -> Latest trading signal with indicators
 *   GET /data        -> Historical candlestick data
 *   GET /status      -> System health and running status
 *   GET /history     -> Signal generation history
 *   GET /alert-stats -> Telegram alert statistics
 */

import { config } from "./config";
import { strategyEngine } from "./strategy";
import { dataFetcher } from "./data-fetch";
import { telegramAlert } from "./alert";

// ── Application State ──
const startTime = Date.now();
let latestSignal: any = null;
let analysisCount = 0;

// ── Analysis Engine ──
function runAnalysis() {
  try {
    const priceData = dataFetcher.getLivePrice();
    const candles = dataFetcher.getHistoricalCandles(100);
    const signal = strategyEngine.generateSignal(candles);
    (signal as any).live_price = priceData;
    telegramAlert.sendAlert(signal as any);

    latestSignal = signal;
    analysisCount++;

    console.log(
      `[Analysis #${analysisCount}] ${signal.signal} @ ₹${signal.price.toFixed(2)} | RSI=${signal.indicators.rsi.toFixed(1)}`
    );
    return signal;
  } catch (e) {
    console.error(`[Analysis] Error: ${e}`);
    return null;
  }
}

// ── JSON Response Helper ──
function jsonResponse(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json",
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "GET, OPTIONS",
      "Access-Control-Allow-Headers": "*",
    },
  });
}

// ── Uptime Formatting ──
function formatUptime(ms: number): string {
  const seconds = Math.floor(ms / 1000);
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  return `${h}h ${m}m ${s}s`;
}

// ── Request Router ──
async function handleRequest(req: Request): Promise<Response> {
  const url = new URL(req.url);
  const path = url.pathname;

  // CORS preflight
  if (req.method === "OPTIONS") {
    return new Response(null, {
      headers: {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, OPTIONS",
        "Access-Control-Allow-Headers": "*",
        "Access-Control-Max-Age": "86400",
      },
    });
  }

  if (req.method !== "GET") {
    return jsonResponse({ error: "Method not allowed" }, 405);
  }

  // Route handling
  switch (path) {
    case "/": {
      return jsonResponse({
        name: config.APP_NAME,
        version: config.VERSION,
        docs: "/docs",
        data_source: "Simulation / Angel One SmartAPI",
        endpoints: ["/signal", "/data", "/status", "/history", "/alert-stats"],
      });
    }

    case "/signal": {
      if (!latestSignal) runAnalysis();
      if (!latestSignal) return jsonResponse({ error: "Signal data not yet available" }, 503);
      return jsonResponse(latestSignal);
    }

    case "/data": {
      const countParam = url.searchParams.get("count");
      let count = parseInt(countParam || "100");
      count = Math.max(10, Math.min(count, 200));

      const candles = dataFetcher.getHistoricalCandles(count);
      const closes = candles.map((c) => c.close);
      const volumes = candles.map((c) => c.volume);
      const rsiSeries = strategyEngine.calculateRSI(closes, config.strategy.RSI_PERIOD);
      const emaShortSeries = strategyEngine.calculateEMA(closes, config.strategy.EMA_SHORT_PERIOD);
      const emaLongSeries = strategyEngine.calculateEMA(closes, config.strategy.EMA_LONG_PERIOD);

      const enriched = candles.map((c, i) => ({
        ...c,
        rsi: i < rsiSeries.length ? Math.round(rsiSeries[i] * 100) / 100 : null,
        ema_short: i < emaShortSeries.length ? Math.round(emaShortSeries[i] * 100) / 100 : null,
        ema_long: i < emaLongSeries.length ? Math.round(emaLongSeries[i] * 100) / 100 : null,
      }));

      return jsonResponse({
        symbol: config.default.DEFAULT_SYMBOL,
        exchange: config.default.DEFAULT_EXCHANGE,
        interval: config.default.CANDLE_INTERVAL,
        count: enriched.length,
        candles: enriched,
      });
    }

    case "/status": {
      const uptimeMs = Date.now() - startTime;
      return jsonResponse({
        status: "running",
        uptime: formatUptime(uptimeMs),
        uptime_seconds: Math.round(uptimeMs / 1000),
        version: config.VERSION,
        analysis_count: analysisCount,
        last_signal: latestSignal?.signal || "N/A",
        last_price: latestSignal?.price || null,
        last_analysis: latestSignal?.time || null,
        configuration: {
          symbol: config.default.DEFAULT_SYMBOL,
          exchange: config.default.DEFAULT_EXCHANGE,
          rsi_period: config.strategy.RSI_PERIOD,
          ema_short: config.strategy.EMA_SHORT_PERIOD,
          ema_long: config.strategy.EMA_LONG_PERIOD,
          analysis_interval: config.server.ANALYSIS_INTERVAL,
          telegram_enabled: config.telegram.ENABLED,
        },
      });
    }

    case "/history": {
      const history = strategyEngine.getSignalHistory();
      return jsonResponse({ total: history.length, signals: history });
    }

    case "/alert-stats": {
      return jsonResponse(telegramAlert.getStats());
    }

    default:
      return jsonResponse({ error: "Not found" }, 404);
  }
}

// ── Start Server ──
const PORT = config.server.PORT;
const HOST = config.server.HOST;

console.log("=".repeat(50));
console.log(`  ${config.APP_NAME} v${config.VERSION}`);
console.log(`  Symbol: ${config.default.DEFAULT_SYMBOL}`);
console.log(`  Strategy: RSI(${config.strategy.RSI_PERIOD}) + EMA(${config.strategy.EMA_SHORT_PERIOD}/${config.strategy.EMA_LONG_PERIOD})`);
console.log(`  Telegram: ${config.telegram.ENABLED ? "Enabled" : "Disabled"}`);
console.log("=".repeat(50));

// Initial analysis
runAnalysis();
console.log("[Startup] Initial analysis complete");

// Background analysis loop
setInterval(() => {
  try {
    runAnalysis();
  } catch (e) {
    console.error("[Analysis Loop] Error:", e);
  }
}, config.server.ANALYSIS_INTERVAL * 1000);

console.log(`[Server] Starting on http://${HOST}:${PORT}`);

const server = Bun.serve({
  port: PORT,
  hostname: HOST,
  fetch: handleRequest,
});

console.log(`[Server] ✅ Running on port ${server.port}`);
