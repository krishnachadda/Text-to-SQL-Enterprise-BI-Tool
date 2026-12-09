import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';

export default function DataChart({ data }: { data: any[] }) {
  if (!data || data.length === 0) return null;

  const keys = Object.keys(data[0]);
  
  // 1. Smarter X-Axis Detection: Look for columns with "name" or "title" first
  const xAxisKey = keys.find(key => key.toLowerCase().includes('name') || key.toLowerCase().includes('title')) 
    || keys.find(key => typeof data[0][key] === 'string') 
    || keys[0];
  
  const numericKeys = keys.filter(key => typeof data[0][key] === 'number');

  if (numericKeys.length === 0) return null;

  const colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"];

  return (
    // Increased height (h-96) to make room for the tilted text at the bottom
    <div className="h-96 w-full mb-8">
      <ResponsiveContainer width="100%" height="100%">
        {/* Increased bottom margin to 80px so long company names don't get cut off */}
        <BarChart data={data} margin={{ top: 20, right: 30, left: 20, bottom: 80 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e7eb" />
          
          <XAxis 
            dataKey={xAxisKey} 
            tick={{ fill: '#6b7280', fontSize: 12 }}
            tickLine={false}
            interval={0}           /* Force Recharts to render EVERY tick mark */
            angle={-45}            /* Tilt the text at a 45-degree angle */
            textAnchor="end"       /* Align the text to the end of the tick */
          />
          
          <YAxis 
            tick={{ fill: '#6b7280', fontSize: 12 }}
            tickLine={false}
            axisLine={false}
            /* Format big numbers (e.g., 104361 turns into 104K) */
            tickFormatter={(value) => new Intl.NumberFormat('en-US', { notation: "compact" }).format(value)}
          />
          
          <Tooltip 
            contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
            cursor={{ fill: '#f3f4f6' }}
            formatter={(value) => typeof value === 'number' ? new Intl.NumberFormat('en-US').format(value) : String(value ?? '')}
          />
          
          <Legend verticalAlign="top" wrapperStyle={{ paddingBottom: '20px' }}/>
          
          {numericKeys.map((key, index) => (
            <Bar 
              key={key} 
              dataKey={key} 
              name={key.replace(/_/g, ' ').toUpperCase()} 
              fill={colors[index % colors.length]} 
              radius={[4, 4, 0, 0]}
              maxBarSize={50} /* Prevents bars from looking comically wide if there is only 1 or 2 results */
            />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}