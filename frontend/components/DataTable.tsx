import React from 'react';

export default function DataTable({ data }: { data: any[] }) {
  if (!data || data.length === 0) {
    return <p className="text-gray-500 italic">No data returned.</p>;
  }

  // Extract column headers from the first object's keys
  const columns = Object.keys(data[0]);

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 shadow-sm">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            {columns.map((col) => (
              <th
                key={col}
                className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider"
              >
                {col.replace(/_/g, ' ')}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-200">
          {data.map((row, rowIndex) => (
            <tr key={rowIndex} className="hover:bg-gray-50 transition-colors">
              {columns.map((col) => (
                <td
                  key={`${rowIndex}-${col}`}
                  className="px-6 py-4 whitespace-nowrap text-sm text-gray-700"
                >
                  {typeof row[col] === 'number' 
                    ? new Intl.NumberFormat('en-US').format(row[col]) 
                    : String(row[col])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}