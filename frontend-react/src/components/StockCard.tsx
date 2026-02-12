import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { TrendingUp, TrendingDown, Star } from 'lucide-react';
import MiniChart from './charts/MiniChart';
import { Stock } from '../types';

interface StockCardProps {
  stock: Stock;
  index?: number;
}

const generateMockData = (trend: 'up' | 'down' = 'up'): number[] => {
  const data: number[] = [];
  let value = 100;
  for (let i = 0; i < 20; i++) {
    const change = (Math.random() - (trend === 'up' ? 0.4 : 0.6)) * 5;
    value = Math.max(80, Math.min(120, value + change));
    data.push(value);
  }
  return data;
};

const StockCard: React.FC<StockCardProps> = ({ stock, index = 0 }) => {
  const changePercent = stock.change_percent;
  const currentPrice = stock.current_price;
  const isPositive = (changePercent ?? 0) >= 0;
  const sparklineData = generateMockData(isPositive ? 'up' : 'down');

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05, duration: 0.3 }}
    >
      <Link
        to={`/stocks/${stock.symbol}`}
        className="block bg-white rounded-2xl p-5 border border-gray-100 hover:border-cyan-300 hover:shadow-xl hover:shadow-cyan-500/10 transition-all duration-300"
      >
        <div className="flex items-start justify-between mb-3">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <h3 className="font-bold text-gray-900 text-lg truncate">{stock.symbol}</h3>
              {stock.in_nifty50 && (
                <span className="px-2 py-0.5 bg-amber-100 text-amber-600 text-[10px] font-medium rounded border border-amber-200">
                  NIFTY 50
                </span>
              )}
            </div>
            <p className="text-sm text-gray-500 truncate mt-0.5">{stock.name}</p>
          </div>
          <motion.button
            whileHover={{ scale: 1.1 }}
            whileTap={{ scale: 0.9 }}
            className="p-1.5 text-gray-300 hover:text-amber-400 transition-colors"
          >
            <Star className="w-4 h-4" />
          </motion.button>
        </div>

        <div className="flex items-end justify-between">
          <div>
            <p className="text-2xl font-bold text-gray-900">
              {currentPrice ? `₹${currentPrice.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : '-'}
            </p>
            {changePercent !== null && changePercent !== undefined ? (
              <div className={`flex items-center gap-1 mt-1 ${isPositive ? 'text-emerald-500' : 'text-red-500'}`}>
                {isPositive ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                <span className="font-semibold">
                  {isPositive ? '+' : ''}{changePercent.toFixed(2)}%
                </span>
              </div>
            ) : <div className="mt-1 text-gray-400">-</div>}
          </div>
          {currentPrice && <MiniChart data={sparklineData} color={isPositive ? 'green' : 'red'} />}
        </div>

        {stock.sector && (
          <div className="mt-3 pt-3 border-t border-gray-100">
            <span className="text-xs text-gray-400">{stock.sector}</span>
          </div>
        )}
      </Link>
    </motion.div>
  );
};

export default StockCard;
