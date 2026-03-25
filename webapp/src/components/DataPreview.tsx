"use client";

interface DataPreviewProps {
  columns: string[];
  rows: Record<string, unknown>[];
}

export default function DataPreview({ columns, rows }: DataPreviewProps) {
  const displayRows = rows.slice(0, 10);

  return (
    <div className="data-table-wrap" style={{ borderRadius: 0, border: "none" }}>
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((col) => (
              <th key={col}>{col}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {displayRows.map((row, i) => (
            <tr key={i}>
              {columns.map((col) => {
                const val = row[col];
                return (
                  <td key={col}>
                    {val === null || val === undefined ? (
                      <span style={{ color: "var(--border)" }}>—</span>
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
        <p
          style={{
            fontSize: "0.72rem",
            color: "var(--muted)",
            padding: "0.5rem 0.85rem",
            margin: 0,
          }}
        >
          Showing 10 of {rows.length} rows
        </p>
      )}
    </div>
  );
}
