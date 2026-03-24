"use client";

interface DataPreviewProps {
  columns: string[];
  rows: Record<string, unknown>[];
}

export default function DataPreview({ columns, rows }: DataPreviewProps) {
  const displayRows = rows.slice(0, 10);

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="border-b border-gray-700">
            {columns.map((col) => (
              <th
                key={col}
                className="text-left py-2 px-3 font-medium text-gray-400 whitespace-nowrap"
              >
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {displayRows.map((row, i) => (
            <tr
              key={i}
              className={`border-b border-gray-800 ${
                i % 2 === 0 ? "bg-gray-900" : "bg-gray-950"
              }`}
            >
              {columns.map((col) => {
                const val = row[col];
                return (
                  <td key={col} className="py-1.5 px-3 text-gray-300 whitespace-nowrap">
                    {val === null || val === undefined ? (
                      <span className="text-gray-600">—</span>
                    ) : (
                      String(val)
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length > 10 && (
        <p className="text-xs text-gray-500 px-3 py-2">
          Showing 10 of {rows.length} rows
        </p>
      )}
    </div>
  );
}
