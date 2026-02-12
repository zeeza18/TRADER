import React from 'react';
import { Outlet } from 'react-router-dom';
import { motion } from 'framer-motion';
import Navbar from './Navbar';
import { TrendingUp, Twitter, Github, Linkedin, Mail } from 'lucide-react';

const Layout: React.FC = () => {
  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="pt-20">
        <Outlet />
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200">
        <div className="w-full px-6 lg:px-12 py-12">
          <div>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-8 mb-8">
              {/* Brand */}
              <div className="md:col-span-2">
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  className="flex items-center gap-3 mb-4"
                >
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-cyan-500 to-teal-500 flex items-center justify-center shadow-lg shadow-cyan-500/30">
                    <TrendingUp className="w-6 h-6 text-white" />
                  </div>
                  <span className="text-2xl font-bold text-gray-900">
                    Trade<span className="text-cyan-500">Zee</span>
                  </span>
                </motion.div>
                <p className="text-gray-500 text-sm max-w-sm mb-4">
                  Your gateway to smart investing. Access stocks, crypto, commodities, and bonds all in one place.
                </p>
                <div className="flex gap-3">
                  {[Twitter, Github, Linkedin, Mail].map((Icon, i) => (
                    <motion.a
                      key={i}
                      href="#"
                      whileHover={{ scale: 1.1, y: -2 }}
                      whileTap={{ scale: 0.95 }}
                      className="w-10 h-10 rounded-lg bg-gray-100 border border-gray-200 hover:bg-cyan-50 hover:border-cyan-300 flex items-center justify-center text-gray-500 hover:text-cyan-600 transition-all"
                    >
                      <Icon className="w-5 h-5" />
                    </motion.a>
                  ))}
                </div>
              </div>

              {/* Quick Links */}
              <div>
                <h4 className="font-semibold text-gray-900 mb-4">Markets</h4>
                <ul className="space-y-2">
                  {['Stocks', 'Crypto', 'Commodities', 'Bonds', 'ETFs'].map((link) => (
                    <li key={link}>
                      <a href={`/${link.toLowerCase()}`} className="text-gray-500 hover:text-cyan-600 text-sm transition-colors">
                        {link}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Company */}
              <div>
                <h4 className="font-semibold text-gray-900 mb-4">Company</h4>
                <ul className="space-y-2">
                  {['About', 'Careers', 'Blog', 'Press', 'Contact'].map((link) => (
                    <li key={link}>
                      <a href="#" className="text-gray-500 hover:text-cyan-600 text-sm transition-colors">
                        {link}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Bottom Bar */}
            <div className="pt-8 border-t border-gray-200 flex flex-col md:flex-row justify-between items-center gap-4">
              <p className="text-gray-400 text-sm">
                &copy; 2026 TradeZee. All rights reserved.
              </p>
              <div className="flex gap-6">
                {['Privacy Policy', 'Terms of Service', 'Cookie Policy'].map((link) => (
                  <a key={link} href="#" className="text-gray-400 hover:text-gray-600 text-sm transition-colors">
                    {link}
                  </a>
                ))}
              </div>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default Layout;
