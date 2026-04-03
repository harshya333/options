/**
 * Configuration module for the Algo Trading Signal System.
 * All settings loaded from environment variables with sensible defaults.
 */

function loadEnvFile() {
  try {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const fs = require("fs");
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const path = require("path");
    const envPath = path.resolve(__dirname, ".env");
    const content = fs.readFileSync(envPath, "utf-8");
    for (const line of content.split("\n")) {
      const stripped = line.trim();
      if (!stripped || stripped.startsWith("#")) continue;
      const eqIdx = stripped.indexOf("=");
      if (eqIdx === -1) continue;
      const key = stripped.slice(0, eqIdx).trim();
      const value = stripped.slice(eqIdx + 1).trim().replace(/^["']|["']$/g, "");
      if (key && !(key in process.env)) process.env[key] = value;
    }
  } catch {
    // .env file not found, use defaults
  }
}

loadEnvFile();

export const config = {
  APP_NAME: "Algo Trading Signal System",
  VERSION: "1.0.0",

  default: {
    DEFAULT_SYMBOL: process.env.DEFAULT_SYMBOL || "NIFTY",
    DEFAULT_EXCHANGE: process.env.DEFAULT_EXCHANGE || "NSE",
    CANDLE_INTERVAL: process.env.CANDLE_INTERVAL || "5minute",
  },

  strategy: {
    RSI_PERIOD: parseInt(process.env.RSI_PERIOD || "14"),
    RSI_OVERBOUGHT: parseFloat(process.env.RSI_OVERBOUGHT || "70"),
    RSI_OVERSOLD: parseFloat(process.env.RSI_OVERSOLD || "30"),
    RSI_BUY_THRESHOLD: parseFloat(process.env.RSI_BUY_THRESHOLD || "55"),
    RSI_SELL_THRESHOLD: parseFloat(process.env.RSI_SELL_THRESHOLD || "45"),
    EMA_SHORT_PERIOD: parseInt(process.env.EMA_SHORT_PERIOD || "20"),
    EMA_LONG_PERIOD: parseInt(process.env.EMA_LONG_PERIOD || "50"),
    SR_LOOKBACK: parseInt(process.env.SR_LOOKBACK || "20"),
    VOL_AVG_PERIOD: parseInt(process.env.VOL_AVG_PERIOD || "20"),
    VOL_SPIKE_MULTIPLIER: parseFloat(process.env.VOL_SPIKE_MULTIPLIER || "1.5"),
    MIN_CANDLES: 50,
  },

  angelOne: {
    API_KEY: process.env.ANGEL_ONE_API_KEY || "",
    CLIENT_CODE: process.env.ANGEL_ONE_CLIENT_CODE || "",
    PASSWORD: process.env.ANGEL_ONE_PASSWORD || "",
    TOTP_SECRET: process.env.ANGEL_ONE_TOTP_SECRET || "",
    ENABLED: process.env.ANGEL_ONE_ENABLED?.toLowerCase() === "true",
  },

  telegram: {
    BOT_TOKEN: process.env.TELEGRAM_BOT_TOKEN || "",
    CHAT_ID: process.env.TELEGRAM_CHAT_ID || "",
    ENABLED: process.env.TELEGRAM_ENABLED?.toLowerCase() === "true",
  },

  server: {
    HOST: process.env.SERVER_HOST || "0.0.0.0",
    PORT: 8000,
    LOG_LEVEL: process.env.LOG_LEVEL || "info",
    ANALYSIS_INTERVAL: parseInt(process.env.ANALYSIS_INTERVAL || "5"),
  },
};
