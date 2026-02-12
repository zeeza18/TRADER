import React, { useEffect, useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, TrendingUp, TrendingDown, ChevronDown, BarChart3 } from 'lucide-react';
import { getStocks, getSectors } from '../api';
import { Stock, Sector } from '../types';

const Stocks: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [stocks, setStocks] = useState<Stock[]>([]);
  const [sectors, setSectors] = useState<Sector[]>([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState(searchParams.get('filter') || 'all');
  const [sector, setSector] = useState('');

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const [stocksData, sectorsData] = await Promise.all([
          getStocks({
            limit: 24,
            offset,
            nifty50_only: filter === 'nifty50',
            fno_only: filter === 'fno',
            search: search || undefined,
            sector: sector || undefined,
          }),
          getSectors(),
        ]);
        setStocks(stocksData.data);
        setTotal(stocksData.total);
        setSectors(sectorsData.sectors);
      } catch (error) {
        console.error('Error:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [offset, filter, search, sector]);

  return (
    <div className="w-full min-h-screen bg-gradient-to-br from-cyan-50 via-white to-teal-50 px-6 lg:px-12 py-8">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <div className="flex items-center gap-3 mb-2">
          <motion.div
            whileHover={{ scale: 1.1, rotate: 5 }}
            className="w-12 h-12 bg-gradient-to-br from-cyan-500 to-teal-500 rounded-xl flex items-center justify-center shadow-lg shadow-cyan-500/30"
          >
            <BarChart3 className="w-6 h-6 text-white" />
          </motion.div>
          <h1 className="text-3xl lg:text-4xl font-bold text-gray-900">Stocks</h1>
        </div>
        <p className="text-gray-500 text-lg">Explore {total.toLocaleString()} stocks across NSE & BSE</p>
      </motion.div>

      {/* Filters */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="bg-white rounded-2xl border border-gray-100 shadow-sm p-4 mb-6 flex flex-wrap gap-4 items-center"
      >
        <div className="relative flex-1 min-w-[200px] max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
          <input
            type="text"
            placeholder="Search stocks..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setOffset(0); }}
            className="w-full pl-10 pr-4 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-cyan-500/50 focus:border-cyan-500 transition-all"
          />
        </div>

        <div className="flex gap-2">
          {['all', 'nifty50', 'fno'].map((f) => (
            <motion.button
              key={f}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => { setFilter(f); setOffset(0); }}
              className={`px-4 py-2 rounded-xl text-sm font-medium transition-all ${filter === f ? 'bg-gradient-to-r from-cyan-500 to-teal-500 text-white shadow-lg shadow-cyan-500/30' : 'bg-gray-100 text-gray-600 hover:bg-gray-200 border border-gray-200'}`}
            >
              {f === 'all' ? 'All' : f === 'nifty50' ? 'Nifty 50' : 'F&O'}
            </motion.button>
          ))}
        </div>

        <div className="relative">
          <select
            value={sector}
            onChange={(e) => { setSector(e.target.value); setOffset(0); }}
            className="appearance-none pl-4 pr-10 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-gray-600 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500/50 focus:border-cyan-500 transition-all"
          >
            <option value="">All Sectors</option>
            {sectors.map((s) => (
              <option key={s.name} value={s.name}>{s.name} ({s.count})</option>
            ))}
          </select>
          <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 pointer-events-none" />
        </div>
      </motion.div>

      {/* Stock Table */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden"
      >
        <table className="w-full">
          <thead className="bg-gray-50 border-b border-gray-100">
            <tr>
              <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Symbol</th>
              <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Name</th>
              <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Price</th>
              <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Change</th>
              <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Sector</th>
            </tr>
          </thead>
          <tbody>
            <AnimatePresence>
              {loading
                ? Array(10).fill(0).map((_, i) => (
                    <tr key={`skeleton-${i}`} className="border-b border-gray-50">
                      <td className="py-4 px-5"><div className="h-5 w-16 bg-gray-100 rounded animate-pulse" /></td>
                      <td className="py-4 px-5"><div className="h-5 w-32 bg-gray-100 rounded animate-pulse" /></td>
                      <td className="py-4 px-5"><div className="h-5 w-20 bg-gray-100 rounded animate-pulse" /></td>
                      <td className="py-4 px-5"><div className="h-5 w-16 bg-gray-100 rounded animate-pulse" /></td>
                      <td className="py-4 px-5"><div className="h-5 w-24 bg-gray-100 rounded animate-pulse" /></td>
                    </tr>
                  ))
                : stocks.map((stock, index) => {
                    const price = stock.current_price;
                    const change = stock.change_percent;
                    const isUp = (change ?? 0) >= 0;
                    return (
                      <motion.tr
                        key={stock.id}
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: 20 }}
                        transition={{ delay: index * 0.02 }}
                        onClick={() => navigate(`/stocks/${stock.symbol}`)}
                        className="border-b border-gray-50 hover:bg-cyan-50/50 transition-colors cursor-pointer"
                      >
                        <td className="py-4 px-5">
                          <span className="font-bold text-gray-900 text-base">{stock.symbol}</span>
                          {stock.in_nifty50 && <span className="ml-2 px-2 py-0.5 bg-amber-100 text-amber-600 text-xs rounded border border-amber-200">N50</span>}
                        </td>
                        <td className="py-4 px-5 text-gray-600">{stock.name}</td>
                        <td className="py-4 px-5 font-bold text-gray-900 text-base">{price ? `₹${price.toFixed(2)}` : '-'}</td>
                        <td className="py-4 px-5">
                          {change !== null && change !== undefined ? (
                            <span className={`flex items-center gap-1 font-semibold ${isUp ? 'text-emerald-500' : 'text-red-500'}`}>
                              {isUp ? <TrendingUp className="w-5 h-5" /> : <TrendingDown className="w-5 h-5" />}
                              {isUp ? '+' : ''}{change.toFixed(2)}%
                            </span>
                          ) : '-'}
                        </td>
                        <td className="py-4 px-5 text-gray-500">{stock.sector || '-'}</td>
                      </motion.tr>
                    );
                  })
              }
            </AnimatePresence>
          </tbody>
        </table>
      </motion.div>

      {/* Load More */}
      {!loading && stocks.length > 0 && offset + 24 < total && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="mt-6 text-center"
        >
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => setOffset(offset + 24)}
            className="px-6 py-2.5 bg-white border border-gray-200 rounded-xl text-gray-600 font-medium hover:bg-gray-50 hover:border-cyan-300 transition-colors"
          >
            Load More
          </motion.button>
          <p className="mt-2 text-sm text-gray-400">Showing {Math.min(offset + 24, total)} of {total}</p>
        </motion.div>
      )}
    </div>
  );
};

export default Stocks;
