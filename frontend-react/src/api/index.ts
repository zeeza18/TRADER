import axios from 'axios';
import { Stock, ETF, Crypto, Commodity, Bond, Index, Sector, Stats, StockPrice, ApiResponse } from '../types';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 10000,
});

// Stats
export const getStats = async (): Promise<Stats> => {
  const { data } = await api.get('/stats');
  return data;
};

// Stocks
export const getStocks = async (params?: {
  limit?: number;
  offset?: number;
  nifty50_only?: boolean;
  fno_only?: boolean;
  search?: string;
  sector?: string;
}): Promise<ApiResponse<Stock>> => {
  const { data } = await api.get('/stocks', { params });
  return data;
};

export const getStock = async (symbol: string): Promise<Stock> => {
  const { data } = await api.get(`/stocks/${symbol}`);
  return data;
};

export const getStockPrices = async (symbol: string, days?: number): Promise<StockPrice[]> => {
  const { data } = await api.get(`/stocks/${symbol}/prices`, { params: { days } });
  return data;
};

// ETFs
export const getETFs = async (params?: {
  limit?: number;
  offset?: number;
  search?: string;
}): Promise<ApiResponse<ETF>> => {
  const { data } = await api.get('/etfs', { params });
  return data;
};

// Indices
export const getIndices = async (params?: {
  limit?: number;
  offset?: number;
}): Promise<ApiResponse<Index>> => {
  const { data } = await api.get('/indices', { params });
  return data;
};

// Crypto
export const getCrypto = async (params?: {
  limit?: number;
  offset?: number;
}): Promise<ApiResponse<Crypto>> => {
  const { data } = await api.get('/crypto', { params });
  return data;
};

// Commodities
export const getCommodities = async (): Promise<ApiResponse<Commodity>> => {
  const { data } = await api.get('/commodities');
  return data;
};

// Bonds
export const getBonds = async (): Promise<ApiResponse<Bond>> => {
  const { data } = await api.get('/bonds');
  return data;
};

// Sectors
export const getSectors = async (): Promise<{ sectors: Sector[] }> => {
  const { data } = await api.get('/sectors');
  return data;
};

// Trending
export const getTrending = async (): Promise<{
  nifty50: { symbol: string; name: string }[];
  crypto: { symbol: string; name: string; rank: number }[];
  news: { title: string; source: string; published: string }[];
}> => {
  const { data } = await api.get('/trending');
  return data;
};

export default api;
