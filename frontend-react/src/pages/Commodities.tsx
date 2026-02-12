import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { TrendingUp, TrendingDown, Gem } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { getCommodities } from '../api';
import { Commodity } from '../types';

const generatePriceData = (basePrice: number) => {
  const data = [];
  let price = basePrice;
  for (let i = 30; i >= 0; i--) {
    const date = new Date();
    date.setDate(date.getDate() - i);
    price += (Math.random() - 0.5) * (price * 0.02);
    data.push({ date: date.toLocaleDateString('en-IN', { month: 'short', day: 'numeric' }), price: parseFloat(price.toFixed(2)) });
  }
  return data;
};

const CommoditiesPage: React.FC = () => {
  const [commodities, setCommodities] = useState<Commodity[]>([]);
  const [selected, setSelected] = useState<Commodity | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await getCommodities();
        setCommodities(response.data);
        if (response.data.length > 0) setSelected(response.data[0]);
      } catch (error) {
        console.error('Error:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const selectedPrice = selected?.current_price ?? 0;
  const priceData = generatePriceData(selectedPrice || 1000);
  const change = selected?.change_percent ?? 0;
  const isUp = change >= 0;

  return (
    <div className="w-full min-h-screen bg-gradient-to-br from-amber-50 via-white to-yellow-50 px-6 lg:px-12 py-8">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <div className="flex items-center gap-3 mb-2">
          <motion.div
            whileHover={{ scale: 1.1, rotate: 5 }}
            className="w-12 h-12 bg-gradient-to-br from-amber-500 to-yellow-500 rounded-xl flex items-center justify-center shadow-lg shadow-amber-500/30"
          >
            <Gem className="w-6 h-6 text-white" />
          </motion.div>
          <h1 className="text-3xl lg:text-4xl font-bold text-gray-900">Commodities</h1>
        </div>
        <p className="text-gray-500 text-lg">Track {commodities.length} commodities on MCX</p>
      </motion.div>

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Chart */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="lg:col-span-2 bg-white rounded-2xl border border-gray-100 p-6 shadow-sm"
        >
          {loading ? (
            <div className="h-80 skeleton rounded-xl" />
          ) : selected && (
            <>
              <div className="flex justify-between items-start mb-6">
                <div>
                  <motion.h2
                    key={selected.id}
                    initial={{ opacity: 0, y: -10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="text-2xl font-bold text-gray-900"
                  >
                    {selected.name}
                  </motion.h2>
                  <p className="text-gray-500 text-lg">{selected.symbol} • {selected.exchange}</p>
                </div>
                <div className="text-right">
                  <motion.p
                    key={selectedPrice}
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    className="text-3xl font-bold text-gray-900"
                  >
                    ₹{selectedPrice.toLocaleString()}
                  </motion.p>
                  <p className={`flex items-center justify-end gap-1 font-semibold ${isUp ? 'text-emerald-500' : 'text-red-500'}`}>
                    {isUp ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                    {isUp ? '+' : ''}{change.toFixed(2)}%
                  </p>
                </div>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={priceData}>
                    <defs>
                      <linearGradient id="commodityGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#f59e0b" stopOpacity={0.3} />
                        <stop offset="100%" stopColor="#f59e0b" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <XAxis dataKey="date" axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                    <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: '#94a3b8' }} tickFormatter={(v) => `₹${v.toLocaleString()}`} domain={['auto', 'auto']} />
                    <Tooltip contentStyle={{ borderRadius: '12px', border: '1px solid #e2e8f0', boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1)' }} />
                    <Area type="monotone" dataKey="price" stroke="#f59e0b" strokeWidth={2} fill="url(#commodityGrad)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>

              {/* Buy/Sell Buttons */}
              <div className="flex gap-4 mt-6">
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className="flex-1 py-3 bg-gradient-to-r from-emerald-500 to-green-500 text-white rounded-xl font-semibold shadow-lg shadow-emerald-500/30 hover:shadow-emerald-500/50 transition-all"
                >
                  Buy
                </motion.button>
                <motion.button
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                  className="flex-1 py-3 bg-gradient-to-r from-red-500 to-rose-500 text-white rounded-xl font-semibold shadow-lg shadow-red-500/30 hover:shadow-red-500/50 transition-all"
                >
                  Sell
                </motion.button>
              </div>
            </>
          )}
        </motion.div>

        {/* List */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.2 }}
          className="bg-white rounded-2xl border border-gray-100 p-4 max-h-[500px] overflow-y-auto shadow-sm"
        >
          <h3 className="font-semibold text-gray-900 mb-4">All Commodities</h3>
          <div className="space-y-2">
            {loading
              ? Array(6).fill(0).map((_, i) => (
                  <div key={i} className="h-16 skeleton rounded-lg" />
                ))
              : commodities.map((c, index) => {
                  const price = c.current_price;
                  const chg = c.change_percent ?? 0;
                  return (
                    <motion.button
                      key={c.id}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.1 + index * 0.03 }}
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => setSelected(c)}
                      className={`w-full text-left p-3 rounded-xl transition-all ${selected?.id === c.id ? 'bg-amber-50 border-2 border-amber-300 shadow-md' : 'hover:bg-gray-50 border border-transparent'}`}
                    >
                      <div className="flex justify-between items-center">
                        <div>
                          <p className="font-semibold text-gray-900 text-base">{c.name}</p>
                          <p className="text-sm text-gray-400">{c.symbol}</p>
                        </div>
                        <div className="text-right">
                          <p className="font-semibold text-gray-900 text-base">{price ? `₹${price.toLocaleString()}` : '-'}</p>
                          <p className={`text-sm font-medium ${chg >= 0 ? 'text-emerald-500' : 'text-red-500'}`}>{chg >= 0 ? '+' : ''}{chg.toFixed(2)}%</p>
                        </div>
                      </div>
                    </motion.button>
                  );
                })
            }
          </div>
        </motion.div>
      </div>
    </div>
  );
};

export default CommoditiesPage;
