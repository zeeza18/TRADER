import React from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts';

interface ChartData {
  date: string;
  price: number;
  volume?: number;
}

interface StockChartProps {
  data: ChartData[];
  color?: 'green' | 'red' | 'blue';
  height?: number;
  showGrid?: boolean;
  showAxis?: boolean;
}

const StockChart: React.FC<StockChartProps> = ({
  data,
  color = 'green',
  height = 300,
  showGrid = true,
  showAxis = true,
}) => {
  const colors = {
    green: { stroke: '#00d09c', fill: 'url(#greenGradient)' },
    red: { stroke: '#ef4444', fill: 'url(#redGradient)' },
    blue: { stroke: '#5367ff', fill: 'url(#blueGradient)' },
  };

  const currentColor = colors[color];

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-white shadow-lg rounded-lg p-3 border border-gray-100">
          <p className="text-xs text-gray-500">{label}</p>
          <p className="text-sm font-semibold text-gray-900">
            ₹{payload[0].value.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
          </p>
        </div>
      );
    }
    return null;
  };

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="greenGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#00d09c" stopOpacity={0.3} />
            <stop offset="100%" stopColor="#00d09c" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="redGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#ef4444" stopOpacity={0.3} />
            <stop offset="100%" stopColor="#ef4444" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="blueGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#5367ff" stopOpacity={0.3} />
            <stop offset="100%" stopColor="#5367ff" stopOpacity={0} />
          </linearGradient>
        </defs>
        {showGrid && (
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" vertical={false} />
        )}
        {showAxis && (
          <>
            <XAxis
              dataKey="date"
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 11, fill: '#9ca3af' }}
              dy={10}
            />
            <YAxis
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 11, fill: '#9ca3af' }}
              dx={-10}
              tickFormatter={(value) => `₹${value.toLocaleString('en-IN')}`}
              domain={['auto', 'auto']}
            />
          </>
        )}
        <Tooltip content={<CustomTooltip />} />
        <Area
          type="monotone"
          dataKey="price"
          stroke={currentColor.stroke}
          strokeWidth={2}
          fill={currentColor.fill}
          animationDuration={1000}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
};

export default StockChart;
