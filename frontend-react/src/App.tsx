import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Home from './pages/Home';
import Stocks from './pages/Stocks';
import StockDetail from './pages/StockDetail';
import Crypto from './pages/Crypto';
import CryptoDetail from './pages/CryptoDetail';
import Commodities from './pages/Commodities';
import Bonds from './pages/Bonds';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="stocks" element={<Stocks />} />
          <Route path="stocks/:symbol" element={<StockDetail />} />
          <Route path="crypto" element={<Crypto />} />
          <Route path="crypto/:symbol" element={<CryptoDetail />} />
          <Route path="commodities" element={<Commodities />} />
          <Route path="bonds" element={<Bonds />} />
          <Route path="etfs" element={<Stocks />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
