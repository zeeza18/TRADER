import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, TrendingUp, TrendingDown, Coins } from 'lucide-react';
import { getCrypto } from '../api';
import { Crypto } from '../types';

const CryptoPage: React.FC = () => {
  const navigate = useNavigate();
  const [cryptos, setCryptos] = useState<Crypto[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await getCrypto({ limit: 100 });
        setCryptos(response.data);
      } catch (error) {
        console.error('Error:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const filtered = cryptos.filter((c) =>
    c.name.toLowerCase().includes(search.toLowerCase()) ||
    c.symbol.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="w-full min-h-screen bg-gradient-to-br from-amber-50 via-white to-orange-50 px-6 lg:px-12 py-8">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <div className="flex items-center gap-3 mb-2">
          <motion.div
            whileHover={{ scale: 1.1, rotate: 5 }}
            className="w-12 h-12 bg-gradient-to-br from-orange-500 to-amber-500 rounded-xl flex items-center justify-center shadow-lg shadow-orange-500/30"
          >
            <Coins className="w-6 h-6 text-white" />
          </motion.div>
          <h1 className="text-3xl lg:text-4xl font-bold text-gray-900">Cryptocurrencies</h1>
        </div>
        <p className="text-gray-500 text-lg">Track {cryptos.length} cryptocurrencies in real-time</p>
      </motion.div>

      {/* Search */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="relative max-w-md mb-6"
      >
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
        <input
          type="text"
          placeholder="Search crypto..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full pl-10 pr-4 py-2.5 bg-white border border-gray-200 rounded-xl text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-orange-500/50 focus:border-orange-500 transition-all shadow-sm"
        />
      </motion.div>

      {/* Table */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden"
      >
        <table className="w-full">
          <thead className="bg-gray-50 border-b border-gray-100">
            <tr>
              <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">#</th>
              <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Name</th>
              <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Price</th>
              <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">24h Change</th>
              <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Market Cap</th>
            </tr>
          </thead>
          <tbody>
            <AnimatePresence>
              {loading
                ? Array(10).fill(0).map((_, i) => (
                    <tr key={`skeleton-${i}`} className="border-b border-gray-50">
                      <td className="py-4 px-5"><div className="h-5 w-8 bg-gray-100 rounded animate-pulse" /></td>
                      <td className="py-4 px-5"><div className="h-5 w-32 bg-gray-100 rounded animate-pulse" /></td>
                      <td className="py-4 px-5"><div className="h-5 w-24 bg-gray-100 rounded animate-pulse" /></td>
                      <td className="py-4 px-5"><div className="h-5 w-16 bg-gray-100 rounded animate-pulse" /></td>
                      <td className="py-4 px-5"><div className="h-5 w-28 bg-gray-100 rounded animate-pulse" /></td>
                    </tr>
                  ))
                : filtered.map((crypto, index) => {
                    const price = crypto.current_price;
                    const change = crypto.change_24h;
                    const mcap = crypto.market_cap;
                    const isUp = (change ?? 0) >= 0;

                    return (
                      <motion.tr
                        key={crypto.id}
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: 20 }}
                        transition={{ delay: index * 0.02 }}
                        onClick={() => navigate(`/crypto/${crypto.symbol}`)}
                        className="border-b border-gray-50 hover:bg-orange-50/50 transition-colors cursor-pointer"
                      >
                        <td className="py-4 px-5 text-gray-500 font-medium text-base">{crypto.rank}</td>
                        <td className="py-4 px-5">
                          <div className="flex items-center gap-3">
                            <motion.div
                              whileHover={{ scale: 1.1, rotate: 5 }}
                              className="w-12 h-12 bg-gradient-to-br from-orange-400 to-amber-500 rounded-xl flex items-center justify-center text-white font-bold shadow-lg"
                            >
                              {crypto.symbol.substring(0, 2).toUpperCase()}
                            </motion.div>
                            <div>
                              <p className="font-bold text-gray-900 text-base">{crypto.name}</p>
                              <p className="text-sm text-gray-400 uppercase">{crypto.symbol}</p>
                            </div>
                          </div>
                        </td>
                        <td className="py-4 px-5 font-bold text-gray-900 text-base">{price ? `$${price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : '-'}</td>
                        <td className="py-4 px-5">
                          {change !== null && change !== undefined ? (
                            <span className={`flex items-center gap-1 font-semibold ${isUp ? 'text-emerald-500' : 'text-red-500'}`}>
                              {isUp ? <TrendingUp className="w-5 h-5" /> : <TrendingDown className="w-5 h-5" />}
                              {isUp ? '+' : ''}{change.toFixed(2)}%
                            </span>
                          ) : '-'}
                        </td>
                        <td className="py-4 px-5 text-gray-600 font-semibold text-base">{mcap ? `$${(mcap / 1e9).toFixed(2)}B` : '-'}</td>
                      </motion.tr>
                    );
                  })
              }
            </AnimatePresence>
          </tbody>
        </table>
      </motion.div>
    </div>
  );
};

export default CryptoPage;
