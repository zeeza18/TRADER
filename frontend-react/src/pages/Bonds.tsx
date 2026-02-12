import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Landmark, TrendingUp, Percent, Building2 } from 'lucide-react';
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from 'recharts';
import { getBonds } from '../api';
import { Bond } from '../types';

const bondTypeColors: Record<string, { bg: string; text: string }> = {
  gsec: { bg: 'bg-blue-100', text: 'text-blue-700' },
  sgb: { bg: 'bg-amber-100', text: 'text-amber-700' },
  tbill: { bg: 'bg-green-100', text: 'text-green-700' },
  sdl: { bg: 'bg-purple-100', text: 'text-purple-700' },
};

const bondTypeLabels: Record<string, string> = {
  gsec: 'G-Sec', sgb: 'SGB', tbill: 'T-Bill', sdl: 'SDL',
};

const COLORS = ['#06b6d4', '#f59e0b', '#10b981', '#8b5cf6'];

const BondsPage: React.FC = () => {
  const [bonds, setBonds] = useState<Bond[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await getBonds();
        setBonds(response.data);
      } catch (error) {
        console.error('Error:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const bondsByType = bonds.reduce((acc, b) => {
    const type = b.bond_type || 'other';
    if (!acc[type]) acc[type] = [];
    acc[type].push(b);
    return acc;
  }, {} as Record<string, Bond[]>);

  const pieData = Object.entries(bondsByType).map(([type, items]) => ({ name: bondTypeLabels[type] || type, value: items.length, type }));
  const filtered = filter === 'all' ? bonds : bonds.filter((b) => b.bond_type === filter);
  const avgCoupon = bonds.reduce((sum, b) => sum + (b.coupon_rate || 0), 0) / bonds.length || 0;

  return (
    <div className="w-full min-h-screen bg-gradient-to-br from-purple-50 via-white to-indigo-50 px-6 lg:px-12 py-8">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <div className="flex items-center gap-3 mb-2">
          <motion.div
            whileHover={{ scale: 1.1, rotate: 5 }}
            className="w-12 h-12 bg-gradient-to-br from-purple-500 to-indigo-500 rounded-xl flex items-center justify-center shadow-lg shadow-purple-500/30"
          >
            <Landmark className="w-6 h-6 text-white" />
          </motion.div>
          <h1 className="text-3xl lg:text-4xl font-bold text-gray-900">Bonds & Securities</h1>
        </div>
        <p className="text-gray-500 text-lg">Explore {bonds.length} government bonds and securities</p>
      </motion.div>

      {/* Stats */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8"
      >
        <motion.div
          whileHover={{ scale: 1.02, y: -2 }}
          className="bg-gradient-to-br from-cyan-500 to-teal-500 rounded-2xl p-5 text-white shadow-lg shadow-cyan-500/30"
        >
          <div className="flex items-center gap-2 mb-2"><Landmark className="w-5 h-5 opacity-70" /><span className="text-cyan-100 text-sm">Total Bonds</span></div>
          <p className="text-3xl font-bold">{bonds.length}</p>
        </motion.div>
        <motion.div
          whileHover={{ scale: 1.02, y: -2 }}
          className="bg-white rounded-2xl p-5 border border-gray-100 shadow-sm"
        >
          <div className="flex items-center gap-2 mb-2"><Percent className="w-5 h-5 text-gray-400" /><span className="text-gray-500 text-sm">Avg. Coupon</span></div>
          <p className="text-3xl font-bold text-emerald-500">{avgCoupon.toFixed(2)}%</p>
        </motion.div>
        <motion.div
          whileHover={{ scale: 1.02, y: -2 }}
          className="bg-white rounded-2xl p-5 border border-gray-100 shadow-sm"
        >
          <div className="flex items-center gap-2 mb-2"><TrendingUp className="w-5 h-5 text-gray-400" /><span className="text-gray-500 text-sm">Avg. Yield</span></div>
          <p className="text-3xl font-bold text-gray-900">{(avgCoupon + 0.5).toFixed(2)}%</p>
        </motion.div>
        <motion.div
          whileHover={{ scale: 1.02, y: -2 }}
          className="bg-white rounded-2xl p-5 border border-gray-100 shadow-sm"
        >
          <div className="flex items-center gap-2 mb-2"><Building2 className="w-5 h-5 text-gray-400" /><span className="text-gray-500 text-sm">Bond Types</span></div>
          <p className="text-3xl font-bold text-gray-900">{Object.keys(bondsByType).length}</p>
        </motion.div>
      </motion.div>

      <div className="grid lg:grid-cols-4 gap-6 mb-8">
        {/* Pie Chart */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.2 }}
          className="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm"
        >
          <h3 className="font-semibold text-gray-900 mb-4">Distribution</h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={50} outerRadius={70} paddingAngle={5} dataKey="value">
                  {pieData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip contentStyle={{ borderRadius: '12px', border: '1px solid #e2e8f0' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-2 mt-4">
            {pieData.map((item, i) => (
              <motion.div
                key={item.type}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.3 + i * 0.05 }}
                className="flex justify-between text-sm"
              >
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                  <span className="text-gray-600">{item.name}</span>
                </div>
                <span className="font-medium text-gray-900">{item.value}</span>
              </motion.div>
            ))}
          </div>
        </motion.div>

        {/* Filters & Table */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.3 }}
          className="lg:col-span-3"
        >
          <div className="flex gap-2 mb-4 flex-wrap">
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => setFilter('all')}
              className={`px-4 py-2 rounded-xl text-sm font-medium transition-all ${filter === 'all' ? 'bg-gradient-to-r from-cyan-500 to-teal-500 text-white shadow-lg shadow-cyan-500/30' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
            >
              All ({bonds.length})
            </motion.button>
            {Object.entries(bondsByType).map(([type, items]) => (
              <motion.button
                key={type}
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => setFilter(type)}
                className={`px-4 py-2 rounded-xl text-sm font-medium transition-all ${filter === type ? 'bg-gradient-to-r from-cyan-500 to-teal-500 text-white shadow-lg shadow-cyan-500/30' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
              >
                {bondTypeLabels[type] || type} ({items.length})
              </motion.button>
            ))}
          </div>

          <div className="bg-white rounded-2xl border border-gray-100 overflow-hidden shadow-sm">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-100">
                <tr>
                  <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Bond</th>
                  <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Type</th>
                  <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Coupon</th>
                  <th className="text-left py-4 px-5 text-sm font-semibold text-gray-500 uppercase">Issuer</th>
                </tr>
              </thead>
              <tbody>
                <AnimatePresence mode="wait">
                  {loading
                    ? Array(5).fill(0).map((_, i) => (
                        <tr key={`skeleton-${i}`} className="border-b border-gray-50">
                          <td className="py-4 px-4"><div className="h-5 w-48 skeleton rounded" /></td>
                          <td className="py-4 px-4"><div className="h-5 w-16 skeleton rounded" /></td>
                          <td className="py-4 px-4"><div className="h-5 w-16 skeleton rounded" /></td>
                          <td className="py-4 px-4"><div className="h-5 w-32 skeleton rounded" /></td>
                        </tr>
                      ))
                    : filtered.map((bond, index) => {
                        const colors = bondTypeColors[bond.bond_type || ''] || { bg: 'bg-gray-100', text: 'text-gray-700' };
                        return (
                          <motion.tr
                            key={bond.id}
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: 20 }}
                            transition={{ delay: index * 0.02 }}
                            className="border-b border-gray-50 hover:bg-purple-50/50 transition-colors cursor-pointer"
                          >
                            <td className="py-4 px-5">
                              <p className="font-semibold text-gray-900 text-base">{bond.name}</p>
                              <p className="text-sm text-gray-400">{bond.isin}</p>
                            </td>
                            <td className="py-4 px-5">
                              <span className={`px-3 py-1 rounded-lg text-sm font-medium uppercase ${colors.bg} ${colors.text}`}>{bond.bond_type}</span>
                            </td>
                            <td className="py-4 px-5 font-semibold text-emerald-500 text-base">{(bond.coupon_rate || 0).toFixed(2)}%</td>
                            <td className="py-4 px-5 text-gray-500">{bond.issuer}</td>
                          </motion.tr>
                        );
                      })
                  }
                </AnimatePresence>
              </tbody>
            </table>
          </div>
        </motion.div>
      </div>
    </div>
  );
};

export default BondsPage;
