import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowLeft, TrendingUp, TrendingDown, Star, Share2, Bell } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { getStocks } from '../api';
import { Stock } from '../types';

const generatePriceData = (days: number, basePrice: number) => {
  const data = [];
  let price = basePrice;
  for (let i = days; i >= 0; i--) {
    const date = new Date();
    date.setDate(date.getDate() - i);
    price += (Math.random() - 0.48) * (price * 0.02);
    data.push({
      date: date.toLocaleDateString('en-IN', { month: 'short', day: 'numeric' }),
      price: parseFloat(price.toFixed(2)),
      volume: Math.floor(Math.random() * 5000000 + 1000000),
    });
  }
  return data;
};

const StockDetail: React.FC = () => {
  const { symbol } = useParams<{ symbol: string }>();
  const [stock, setStock] = useState<Stock | null>(null);
  const [loading, setLoading] = useState(true);
  const [range, setRange] = useState<'1W' | '1M' | '3M' | '1Y'>('1M');

  const days = { '1W': 7, '1M': 30, '3M': 90, '1Y': 365 };

  useEffect(() => {
    const fetchStock = async () => {
      setLoading(true);
      try {
        const response = await getStocks({ search: symbol, limit: 1 });
        if (response.data.length > 0) {
          setStock(response.data[0]);
        }
      } catch (error) {
        console.error('Error:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchStock();
  }, [symbol]);

  if (loading) {
    return (
      <div className="w-full min-h-screen bg-gradient-to-br from-cyan-50 via-white to-teal-50 px-6 lg:px-12 py-8">
        <div className="h-8 w-20 skeleton rounded mb-6" />
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 h-96 skeleton rounded-xl" />
          <div className="space-y-4">
            <div className="h-64 skeleton rounded-xl" />
            <div className="h-12 skeleton rounded-xl" />
            <div className="h-12 skeleton rounded-xl" />
          </div>
        </div>
      </div>
    );
  }

  if (!stock) {
    return (
      <div className="w-full min-h-screen bg-gradient-to-br from-cyan-50 via-white to-teal-50 px-6 lg:px-12 py-8 text-center">
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="bg-white rounded-2xl p-12 max-w-md mx-auto shadow-lg border border-gray-100"
        >
          <p className="text-xl text-gray-600 mb-4">Stock not found</p>
          <Link to="/stocks" className="text-cyan-600 hover:text-cyan-700 font-medium">
            Back to Stocks
          </Link>
        </motion.div>
      </div>
    );
  }

  const priceData = generatePriceData(days[range], stock.current_price || 1000);
  const isUp = (stock.change_percent || 0) >= 0;
  const chartColor = isUp ? '#10b981' : '#ef4444';

  return (
    <div className="w-full min-h-screen bg-gradient-to-br from-cyan-50 via-white to-teal-50 px-6 lg:px-12 py-8">
      <motion.div
        initial={{ opacity: 0, x: -20 }}
        animate={{ opacity: 1, x: 0 }}
      >
        <Link to="/stocks" className="inline-flex items-center gap-2 text-gray-500 hover:text-cyan-600 mb-6 transition-colors font-medium">
          <ArrowLeft className="w-4 h-4" /> Back to Stocks
        </Link>
      </motion.div>

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Main Chart */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="lg:col-span-2 bg-white rounded-2xl border border-gray-100 p-6 shadow-sm"
        >
          <div className="flex justify-between items-start mb-6">
            <div>
              <div className="flex items-center gap-3">
                <h1 className="text-2xl lg:text-3xl font-bold text-gray-900">{stock.symbol}</h1>
                {stock.in_nifty50 && (
                  <span className="px-2 py-1 bg-amber-100 text-amber-700 text-xs font-medium rounded-lg">
                    NIFTY 50
                  </span>
                )}
                {stock.is_fno && (
                  <span className="px-2 py-1 bg-purple-100 text-purple-700 text-xs font-medium rounded-lg">
                    F&O
                  </span>
                )}
              </div>
              <p className="text-gray-500">{stock.name}</p>
            </div>
            <div className="text-right">
              <motion.p
                key={stock.current_price}
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                className="text-3xl font-bold text-gray-900"
              >
                ₹{(stock.current_price || 0).toFixed(2)}
              </motion.p>
              <p className={`flex items-center justify-end gap-1 text-lg font-semibold ${isUp ? 'text-emerald-500' : 'text-red-500'}`}>
                {isUp ? <TrendingUp className="w-5 h-5" /> : <TrendingDown className="w-5 h-5" />}
                {isUp ? '+' : ''}{(stock.change_percent || 0).toFixed(2)}%
              </p>
            </div>
          </div>

          {/* Time Range Selector */}
          <div className="flex gap-2 mb-4">
            {(['1W', '1M', '3M', '1Y'] as const).map((r) => (
              <motion.button
                key={r}
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                onClick={() => setRange(r)}
                className={`px-4 py-2 rounded-xl text-sm font-medium transition-all ${range === r ? 'bg-gradient-to-r from-cyan-500 to-teal-500 text-white shadow-lg shadow-cyan-500/30' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
              >
                {r}
              </motion.button>
            ))}
          </div>

          {/* Price Chart */}
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={priceData}>
                <defs>
                  <linearGradient id="colorPrice" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={chartColor} stopOpacity={0.3} />
                    <stop offset="100%" stopColor={chartColor} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="date" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: '#94a3b8' }} />
                <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: '#94a3b8' }} tickFormatter={(v) => `₹${v}`} domain={['auto', 'auto']} />
                <Tooltip contentStyle={{ borderRadius: '12px', border: '1px solid #e2e8f0', boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1)' }} />
                <Area type="monotone" dataKey="price" stroke={chartColor} strokeWidth={2} fill="url(#colorPrice)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* Volume Chart */}
          <h3 className="text-lg font-semibold text-gray-900 mt-6 mb-4">Volume</h3>
          <div className="h-32">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={priceData.slice(-14)}>
                <XAxis dataKey="date" axisLine={false} tickLine={false} tick={{ fontSize: 10, fill: '#94a3b8' }} />
                <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 10, fill: '#94a3b8' }} tickFormatter={(v) => `${(v / 1e6).toFixed(1)}M`} />
                <Tooltip contentStyle={{ borderRadius: '8px', border: '1px solid #e2e8f0' }} />
                <Bar dataKey="volume" fill="#06b6d4" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        {/* Sidebar */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.2 }}
          className="space-y-6"
        >
          {/* Actions */}
          <div className="bg-white rounded-2xl border border-gray-100 p-4 shadow-sm">
            <div className="flex gap-2">
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className="flex-1 p-2 rounded-xl border border-gray-200 hover:bg-cyan-50 hover:border-cyan-300 transition-colors"
              >
                <Star className="w-5 h-5 mx-auto text-gray-400" />
              </motion.button>
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className="flex-1 p-2 rounded-xl border border-gray-200 hover:bg-cyan-50 hover:border-cyan-300 transition-colors"
              >
                <Bell className="w-5 h-5 mx-auto text-gray-400" />
              </motion.button>
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className="flex-1 p-2 rounded-xl border border-gray-200 hover:bg-cyan-50 hover:border-cyan-300 transition-colors"
              >
                <Share2 className="w-5 h-5 mx-auto text-gray-400" />
              </motion.button>
            </div>
          </div>

          {/* Key Stats */}
          <div className="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm">
            <h3 className="font-semibold text-gray-900 mb-4">Key Stats</h3>
            <div className="space-y-3">
              {[
                ['Open', `₹${((stock.current_price || 0) * 0.99).toFixed(2)}`],
                ['High', `₹${((stock.current_price || 0) * 1.02).toFixed(2)}`],
                ['Low', `₹${((stock.current_price || 0) * 0.98).toFixed(2)}`],
                ['52W High', `₹${((stock.current_price || 0) * 1.3).toFixed(2)}`],
                ['52W Low', `₹${((stock.current_price || 0) * 0.7).toFixed(2)}`],
                ['Sector', stock.sector || 'N/A'],
                ['Exchange', stock.exchange],
              ].map(([label, value], index) => (
                <motion.div
                  key={label}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.3 + index * 0.05 }}
                  className="flex justify-between py-2 border-b border-gray-100 last:border-0"
                >
                  <span className="text-gray-500 text-sm">{label}</span>
                  <span className="font-medium text-gray-900 text-sm">{value}</span>
                </motion.div>
              ))}
            </div>
          </div>

          {/* Buy/Sell Buttons */}
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className="w-full py-3 bg-gradient-to-r from-emerald-500 to-green-500 text-white rounded-xl font-semibold shadow-lg shadow-emerald-500/30 hover:shadow-emerald-500/50 transition-all"
          >
            Buy
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className="w-full py-3 bg-gradient-to-r from-red-500 to-rose-500 text-white rounded-xl font-semibold shadow-lg shadow-red-500/30 hover:shadow-red-500/50 transition-all"
          >
            Sell
          </motion.button>
        </motion.div>
      </div>
    </div>
  );
};

export default StockDetail;
