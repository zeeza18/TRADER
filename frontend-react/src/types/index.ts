export interface Stock {
  id: number;
  symbol: string;
  name: string;
  sector: string | null;
  industry: string | null;
  exchange: string;
  is_fno: boolean;
  in_nifty50: boolean;
  current_price?: number;
  change_percent?: number;
  market_cap?: number;
  pe_ratio?: number;
  high_52w?: number;
  low_52w?: number;
  volume?: number;
}

export interface StockPrice {
  id: number;
  stock_id: number;
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface ETF {
  id: number;
  symbol: string;
  name: string;
  isin: string | null;
  underlying_index: string | null;
}

export interface Crypto {
  id: number;
  symbol: string;
  name: string;
  rank: number;
  current_price?: number;
  change_24h?: number;
  market_cap?: number;
}

export interface Commodity {
  id: number;
  symbol: string;
  name: string;
  category: string;
  unit: string;
  exchange: string;
  current_price?: number;
  change_percent?: number;
}

export interface Bond {
  id: number;
  isin: string;
  name: string;
  bond_type: string;
  issuer: string;
  coupon_rate: number | null;
}

export interface Index {
  id: number;
  symbol: string;
  name: string;
  is_tradeable: boolean;
}

export interface Sector {
  name: string;
  count: number;
}

export interface Stats {
  stocks: number;
  etfs: number;
  indices: number;
  crypto: number;
  commodities: number;
  mutual_funds: number;
  bonds: number;
  total_instruments: number;
  nifty50_stocks: number;
  fno_stocks: number;
}

export interface ApiResponse<T> {
  total: number;
  data: T[];
}
