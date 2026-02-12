import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion, useMotionValue, useTransform, animate } from 'framer-motion';
import {
  TrendingUp,
  BarChart3,
  Coins,
  Gem,
  Landmark,
  ArrowRight,
  ChevronRight,
  Zap,
  Shield,
  Clock,
  Users,
  Play,
  Sparkles,
  Activity,
  LineChart,
} from 'lucide-react';
import { getStats, getStocks, getCrypto } from '../api';
import { Stats, Stock, Crypto } from '../types';
import StockCard from '../components/StockCard';

// Animated counter
const AnimatedCounter = ({ target, duration = 2 }: { target: number; duration?: number }) => {
  const count = useMotionValue(0);
  const rounded = useTransform(count, (latest) => Math.floor(latest).toLocaleString());
  const [displayValue, setDisplayValue] = useState("0");

  useEffect(() => {
    const controls = animate(count, target, { duration });
    const unsubscribe = rounded.on("change", (v) => setDisplayValue(v));
    return () => {
      controls.stop();
      unsubscribe();
    };
  }, [target, duration, count, rounded]);

  return <span>{displayValue}</span>;
};

// Price ticker with animation
const PriceTicker = ({ items }: { items: { symbol: string; price: string; change: number }[] }) => (
  <div className="flex gap-6 overflow-hidden">
    <motion.div
      className="flex gap-6"
      animate={{ x: [0, -1000] }}
      transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
    >
      {[...items, ...items].map((item, i) => (
        <div key={i} className="flex items-center gap-3 whitespace-nowrap">
          <span className="text-gray-700 font-semibold">{item.symbol}</span>
          <span className="text-gray-500">{item.price}</span>
          <span className={item.change >= 0 ? 'text-emerald-500' : 'text-red-500'}>
            {item.change >= 0 ? '↑' : '↓'} {Math.abs(item.change)}%
          </span>
        </div>
      ))}
    </motion.div>
  </div>
);

const Home: React.FC = () => {
  const [stats, setStats] = useState<Stats | null>(null);
  const [topStocks, setTopStocks] = useState<Stock[]>([]);
  const [topCrypto, setTopCrypto] = useState<Crypto[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsData, stocksData, cryptoData] = await Promise.all([
          getStats(),
          getStocks({ limit: 8, nifty50_only: true }),
          getCrypto({ limit: 6 }),
        ]);
        setStats(statsData);
        setTopStocks(stocksData.data);
        setTopCrypto(cryptoData.data);
      } catch (error) {
        console.error('Error fetching data:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const assetCategories = [
    { icon: BarChart3, label: 'Stocks', count: stats?.stocks || 0, path: '/stocks', color: 'bg-cyan-500', gradient: 'from-cyan-500 to-teal-500' },
    { icon: Coins, label: 'Crypto', count: stats?.crypto || 0, path: '/crypto', color: 'bg-orange-500', gradient: 'from-orange-500 to-amber-500' },
    { icon: TrendingUp, label: 'ETFs', count: stats?.etfs || 0, path: '/etfs', color: 'bg-emerald-500', gradient: 'from-emerald-500 to-green-500' },
    { icon: Gem, label: 'Commodities', count: stats?.commodities || 0, path: '/commodities', color: 'bg-amber-500', gradient: 'from-amber-500 to-yellow-500' },
    { icon: Landmark, label: 'Bonds', count: stats?.bonds || 0, path: '/bonds', color: 'bg-purple-500', gradient: 'from-purple-500 to-pink-500' },
  ];

  const features = [
    { icon: Zap, title: 'Real-time Data', desc: 'Live market updates with zero delay' },
    { icon: Shield, title: 'Secure Trading', desc: 'Bank-grade security for your investments' },
    { icon: Clock, title: '24/7 Markets', desc: 'Trade crypto anytime, anywhere' },
    { icon: Users, title: '2M+ Investors', desc: 'Join our growing community' },
  ];

  const tickerItems = [
    { symbol: 'BTC', price: '$47,250', change: 2.4 },
    { symbol: 'ETH', price: '$2,840', change: 1.8 },
    { symbol: 'NIFTY', price: '22,010', change: 0.82 },
    { symbol: 'GOLD', price: '₹62,450', change: 0.45 },
    { symbol: 'RELIANCE', price: '₹2,890', change: 1.2 },
    { symbol: 'TCS', price: '₹4,120', change: -0.68 },
  ];

  return (
    <div className="w-full">
      {/* HERO SECTION - Light Cyan Theme with Centered Layout */}
      <section className="relative min-h-screen overflow-hidden bg-gradient-to-br from-cyan-50 via-white to-teal-50">
        {/* Animated background elements */}
        <div className="absolute inset-0">
          {/* Gradient orbs */}
          <motion.div
            className="absolute w-[600px] h-[600px] rounded-full blur-[100px]"
            style={{ background: 'radial-gradient(circle, rgba(6,182,212,0.2) 0%, transparent 70%)', left: '-10%', top: '-20%' }}
            animate={{ scale: [1, 1.2, 1], x: [0, 50, 0] }}
            transition={{ duration: 15, repeat: Infinity, ease: "easeInOut" }}
          />
          <motion.div
            className="absolute w-[500px] h-[500px] rounded-full blur-[80px]"
            style={{ background: 'radial-gradient(circle, rgba(20,184,166,0.15) 0%, transparent 70%)', right: '-5%', bottom: '-10%' }}
            animate={{ scale: [1, 1.3, 1], y: [0, -30, 0] }}
            transition={{ duration: 18, repeat: Infinity, ease: "easeInOut" }}
          />
          <motion.div
            className="absolute w-[400px] h-[400px] rounded-full blur-[60px]"
            style={{ background: 'radial-gradient(circle, rgba(6,182,212,0.1) 0%, transparent 70%)', left: '40%', top: '30%' }}
            animate={{ scale: [1, 1.15, 1] }}
            transition={{ duration: 12, repeat: Infinity, ease: "easeInOut" }}
          />

          {/* Subtle grid pattern */}
          <div className="absolute inset-0 opacity-[0.02]" style={{
            backgroundImage: `linear-gradient(rgba(6,182,212,0.5) 1px, transparent 1px), linear-gradient(90deg, rgba(6,182,212,0.5) 1px, transparent 1px)`,
            backgroundSize: '80px 80px'
          }} />
        </div>

        {/* Main content - CENTERED */}
        <div className="relative z-10 min-h-screen flex flex-col">
          {/* Top ticker bar */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="w-full py-3 px-6 bg-white/60 backdrop-blur-sm border-b border-cyan-100"
          >
            <PriceTicker items={tickerItems} />
          </motion.div>

          {/* Hero content - CENTERED */}
          <div className="flex-1 flex items-center justify-center px-6 lg:px-12 py-12">
            <div className="text-center max-w-5xl mx-auto">
              {/* Badge */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.2 }}
                className="inline-flex items-center gap-3 px-5 py-2.5 bg-white rounded-full border border-cyan-200 shadow-lg shadow-cyan-500/10 mb-8"
              >
                <motion.div
                  className="w-2 h-2 bg-cyan-500 rounded-full"
                  animate={{ scale: [1, 1.5, 1], opacity: [1, 0.5, 1] }}
                  transition={{ duration: 1.5, repeat: Infinity }}
                />
                <span className="text-cyan-600 font-medium text-sm">Markets are LIVE</span>
                <span className="text-gray-300">•</span>
                <span className="text-gray-600 text-sm">{stats?.total_instruments?.toLocaleString() || '2,700'}+ instruments</span>
              </motion.div>

              {/* Main headline */}
              <motion.div
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="mb-6"
              >
                <h1 className="text-5xl md:text-6xl lg:text-7xl xl:text-8xl font-bold leading-[1.1] tracking-tight">
                  <span className="text-gray-900">Trade </span>
                  <span className="bg-gradient-to-r from-cyan-500 via-teal-500 to-emerald-500 bg-clip-text text-transparent">
                    Without Limits
                  </span>
                </h1>
              </motion.div>

              {/* Subtitle */}
              <motion.p
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.5 }}
                className="text-lg lg:text-xl text-gray-600 max-w-2xl mx-auto mb-10 leading-relaxed"
              >
                Stocks, Crypto, Commodities, Bonds — all in one powerful platform.
                <span className="text-gray-900 font-semibold"> Zero brokerage. Infinite possibilities.</span>
              </motion.p>

              {/* CTA buttons */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.6 }}
                className="flex flex-wrap justify-center gap-4 mb-12"
              >
                <motion.div whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.97 }}>
                  <Link
                    to="/stocks"
                    className="group inline-flex items-center gap-3 px-8 py-4 bg-gradient-to-r from-cyan-500 to-teal-500 rounded-xl font-semibold text-white shadow-xl shadow-cyan-500/30 hover:shadow-cyan-500/50 transition-all"
                  >
                    <Sparkles className="w-5 h-5" />
                    Start Trading Free
                    <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                  </Link>
                </motion.div>
                <motion.div whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.97 }}>
                  <button className="inline-flex items-center gap-3 px-8 py-4 bg-white border-2 border-gray-200 rounded-xl font-semibold text-gray-700 hover:border-cyan-300 hover:bg-cyan-50 transition-all shadow-lg">
                    <Play className="w-5 h-5" fill="currentColor" />
                    Watch Demo
                  </button>
                </motion.div>
              </motion.div>

              {/* Stats row */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.8 }}
                className="flex justify-center gap-12 lg:gap-16"
              >
                {[
                  { value: stats?.stocks || 2148, label: 'Stocks', suffix: '+' },
                  { value: stats?.crypto || 100, label: 'Cryptos', suffix: '+' },
                  { value: 0, label: 'Brokerage', prefix: '₹' },
                ].map((stat) => (
                  <div key={stat.label} className="text-center">
                    <p className="text-4xl lg:text-5xl font-bold bg-gradient-to-r from-cyan-600 to-teal-600 bg-clip-text text-transparent">
                      {stat.prefix}<AnimatedCounter target={stat.value} />{stat.suffix}
                    </p>
                    <p className="text-gray-500 text-sm mt-1 font-medium">{stat.label}</p>
                  </div>
                ))}
              </motion.div>

              {/* Professional animated chart visual */}
              <motion.div
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 1, duration: 0.6 }}
                className="mt-16 flex justify-center gap-4"
              >
                {/* Animated trend lines */}
                <div className="flex items-end gap-1">
                  {[40, 55, 45, 70, 60, 85, 75, 95, 80, 100].map((height, i) => (
                    <motion.div
                      key={i}
                      initial={{ height: 0 }}
                      animate={{ height: `${height}%` }}
                      transition={{ delay: 1.2 + i * 0.08, duration: 0.5, ease: "easeOut" }}
                      className="w-3 bg-gradient-to-t from-cyan-500 to-teal-400 rounded-t-sm"
                      style={{ maxHeight: 60 }}
                    />
                  ))}
                </div>

                <motion.div
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: 1.5 }}
                  className="flex items-center gap-3 px-5 py-3 bg-white rounded-xl border border-cyan-200 shadow-lg"
                >
                  <motion.div
                    animate={{ y: [0, -3, 0] }}
                    transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
                  >
                    <Activity className="w-6 h-6 text-cyan-500" />
                  </motion.div>
                  <div className="text-left">
                    <p className="text-xs text-gray-500 font-medium">Market Trend</p>
                    <p className="text-emerald-500 font-bold text-sm flex items-center gap-1">
                      <TrendingUp className="w-4 h-4" /> +2.4%
                    </p>
                  </div>
                </motion.div>

                <div className="flex items-end gap-1">
                  {[60, 75, 65, 90, 70, 80, 95, 85, 100, 90].map((height, i) => (
                    <motion.div
                      key={i}
                      initial={{ height: 0 }}
                      animate={{ height: `${height}%` }}
                      transition={{ delay: 1.3 + i * 0.08, duration: 0.5, ease: "easeOut" }}
                      className="w-3 bg-gradient-to-t from-teal-500 to-emerald-400 rounded-t-sm"
                      style={{ maxHeight: 60 }}
                    />
                  ))}
                </div>
              </motion.div>
            </div>
          </div>
        </div>
      </section>

      {/* Asset Categories */}
      <section className="w-full px-6 lg:px-12 py-20 bg-white">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-12"
        >
          <h2 className="text-3xl lg:text-5xl font-bold text-gray-900 mb-4">Explore All Markets</h2>
          <p className="text-gray-500 text-lg max-w-2xl mx-auto">One platform, endless opportunities. Trade across every asset class.</p>
        </motion.div>

        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4 lg:gap-6">
          {assetCategories.map((category, index) => {
            const Icon = category.icon;
            return (
              <motion.div
                key={category.label}
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
              >
                <Link to={category.path}>
                  <motion.div
                    whileHover={{ y: -8, scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    className="bg-white rounded-2xl p-6 text-center border border-gray-100 hover:border-cyan-200 hover:shadow-2xl hover:shadow-cyan-500/10 transition-all group"
                  >
                    <motion.div
                      whileHover={{ rotate: [0, -10, 10, 0] }}
                      className={`w-16 h-16 bg-gradient-to-br ${category.gradient} rounded-2xl flex items-center justify-center mx-auto mb-4 shadow-lg group-hover:shadow-xl transition-shadow`}
                    >
                      <Icon className="w-8 h-8 text-white" />
                    </motion.div>
                    <h3 className="font-bold text-gray-900 text-lg">{category.label}</h3>
                    <p className="text-gray-500 mt-1">{category.count.toLocaleString()}+</p>
                  </motion.div>
                </Link>
              </motion.div>
            );
          })}
        </div>
      </section>

      {/* Top Stocks */}
      <section className="w-full px-6 lg:px-12 py-20 bg-gradient-to-br from-gray-50 to-cyan-50/30">
        <div className="flex items-center justify-between mb-10">
          <motion.div initial={{ opacity: 0, x: -20 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true }}>
            <h2 className="text-2xl lg:text-4xl font-bold text-gray-900">Nifty 50 Stocks</h2>
            <p className="text-gray-500 text-lg mt-2">India's top 50 companies at your fingertips</p>
          </motion.div>
          <Link to="/stocks?filter=nifty50" className="inline-flex items-center gap-1 text-cyan-600 hover:text-cyan-700 font-semibold text-lg">
            View All <ChevronRight className="w-5 h-5" />
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {loading
            ? Array(8).fill(0).map((_, i) => <div key={i} className="h-44 skeleton rounded-2xl" />)
            : topStocks.map((stock, index) => <StockCard key={stock.id} stock={stock} index={index} />)
          }
        </div>
      </section>

      {/* Top Crypto */}
      <section className="w-full px-6 lg:px-12 py-20 bg-white">
        <div className="flex items-center justify-between mb-10">
          <motion.div initial={{ opacity: 0, x: -20 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true }}>
            <h2 className="text-2xl lg:text-4xl font-bold text-gray-900">Top Cryptocurrencies</h2>
            <p className="text-gray-500 text-lg mt-2">Digital assets leading the market</p>
          </motion.div>
          <Link to="/crypto" className="inline-flex items-center gap-1 text-cyan-600 hover:text-cyan-700 font-semibold text-lg">
            View All <ChevronRight className="w-5 h-5" />
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {topCrypto.map((crypto, index) => {
            const price = crypto.current_price;
            const change = crypto.change_24h ?? 0;
            const isPositive = change >= 0;
            return (
              <motion.div
                key={crypto.id}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
              >
                <Link to={`/crypto/${crypto.symbol}`}>
                  <motion.div
                    whileHover={{ y: -4 }}
                    className="bg-white rounded-2xl p-5 border border-gray-100 hover:border-orange-200 hover:shadow-xl hover:shadow-orange-500/10 transition-all"
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-14 h-14 bg-gradient-to-br from-orange-400 to-amber-500 rounded-xl flex items-center justify-center text-white font-bold text-lg shadow-lg">
                        {crypto.symbol.substring(0, 2).toUpperCase()}
                      </div>
                      <div className="flex-1">
                        <h3 className="font-bold text-gray-900 text-lg">{crypto.name}</h3>
                        <p className="text-gray-400 text-sm uppercase">{crypto.symbol} • Rank #{crypto.rank}</p>
                      </div>
                      <div className="text-right">
                        <p className="font-bold text-gray-900 text-lg">{price ? `$${price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : '-'}</p>
                        <p className={`font-semibold ${isPositive ? 'text-emerald-500' : 'text-red-500'}`}>
                          {isPositive ? '+' : ''}{change.toFixed(2)}%
                        </p>
                      </div>
                    </div>
                  </motion.div>
                </Link>
              </motion.div>
            );
          })}
        </div>
      </section>

      {/* Features */}
      <section className="w-full px-6 lg:px-12 py-20 bg-gradient-to-br from-cyan-500 via-teal-500 to-emerald-500">
        <motion.div initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} className="text-center mb-12">
          <h2 className="text-3xl lg:text-5xl font-bold text-white mb-4">Why TradeZee?</h2>
          <p className="text-cyan-100 text-lg">The smarter way to invest</p>
        </motion.div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {features.map((feature, index) => {
            const Icon = feature.icon;
            return (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                whileHover={{ y: -5 }}
                className="bg-white/10 backdrop-blur-sm rounded-2xl p-6 border border-white/20 hover:bg-white/20 transition-all"
              >
                <div className="w-14 h-14 bg-white/20 rounded-xl flex items-center justify-center mb-4">
                  <Icon className="w-7 h-7 text-white" />
                </div>
                <h3 className="font-bold text-white text-lg mb-2">{feature.title}</h3>
                <p className="text-cyan-100">{feature.desc}</p>
              </motion.div>
            );
          })}
        </div>
      </section>

      {/* CTA */}
      <section className="w-full px-6 lg:px-12 py-24 bg-gradient-to-br from-gray-50 to-cyan-50/50">
        <motion.div initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} className="text-center">
          <h2 className="text-4xl lg:text-6xl font-bold text-gray-900 mb-6">Ready to Start?</h2>
          <p className="text-xl text-gray-500 mb-10 max-w-2xl mx-auto">Join millions of investors who trust TradeZee for their trading journey</p>
          <div className="flex flex-wrap justify-center gap-4">
            <motion.div whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }}>
              <Link to="/stocks" className="inline-flex items-center gap-2 px-10 py-5 bg-gradient-to-r from-cyan-500 to-teal-500 text-white rounded-xl font-bold text-lg shadow-xl shadow-cyan-500/30 hover:shadow-cyan-500/50 transition-all">
                Create Free Account <ArrowRight className="w-5 h-5" />
              </Link>
            </motion.div>
          </div>
        </motion.div>
      </section>
    </div>
  );
};

export default Home;
