import React from 'react';
import { AreaChart, Area, ResponsiveContainer } from 'recharts';

interface MiniChartProps {
  data: number[];
  color?: 'green' | 'red';
  width?: number;
  height?: number;
}

const MiniChart: React.FC<MiniChartProps> = ({
  data,
  color = 'green',
  width = 80,
  height = 32,
}) => {
  const chartData = data.map((value, index) => ({ value, index }));
  // Updated colors to match cyan theme
  const strokeColor = color === 'green' ? '#06b6d4' : '#ef4444';
  const fillColor = color === 'green' ? '#06b6d420' : '#ef444420';

  // Added minWidth and minHeight to prevent ResponsiveContainer dimension errors
  return (
    <div style={{ width, height, minWidth: width, minHeight: height }}>
      <ResponsiveContainer width="100%" height="100%" minWidth={width} minHeight={height}>
        <AreaChart data={chartData} margin={{ top: 0, right: 0, left: 0, bottom: 0 }}>
          <Area
            type="monotone"
            dataKey="value"
            stroke={strokeColor}
            strokeWidth={1.5}
            fill={fillColor}
            animationDuration={500}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export default MiniChart;
