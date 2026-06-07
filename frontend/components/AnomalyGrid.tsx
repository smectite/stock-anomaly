'use client';

import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type SortingState,
} from '@tanstack/react-table';
import { useState } from 'react';
import type { AnomalyRow } from '@/lib/types';

const columnHelper = createColumnHelper<AnomalyRow>();

const money = (n: number) =>
  n.toLocaleString('en-US', { style: 'currency', currency: 'USD' });

const columns = [
  columnHelper.accessor('symbol', { header: 'Ticker' }),
  columnHelper.accessor('company_name', { header: 'Company' }),
  columnHelper.accessor('today_close', {
    header: "Today's Close",
    cell: (c) => money(c.getValue()),
  }),
  columnHelper.accessor('prev_close', {
    header: "Yesterday's Close",
    cell: (c) => money(c.getValue()),
  }),
  columnHelper.accessor('pct_change', {
    header: '% Change',
    cell: (c) => {
      const v = c.getValue();
      const cls = v >= 0 ? 'text-green-700' : 'text-red-700';
      const sign = v > 0 ? '+' : '';
      return <span className={`font-semibold ${cls}`}>{sign}{v.toFixed(2)}%</span>;
    },
  }),
];

export function AnomalyGrid({ data }: { data: AnomalyRow[] }) {
  const [sorting, setSorting] = useState<SortingState>([
    { id: 'pct_change', desc: true },
  ]);

  const table = useReactTable({
    data,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  if (data.length === 0) {
    return (
      <div className="rounded-lg border border-dashed border-gray-300 p-10 text-center text-gray-500">
        No anomalies detected. Click Refresh to fetch the latest prices.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 bg-white shadow-sm">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-100">
          {table.getHeaderGroups().map((hg) => (
            <tr key={hg.id}>
              {hg.headers.map((header) => (
                <th
                  key={header.id}
                  onClick={header.column.getToggleSortingHandler()}
                  className="cursor-pointer select-none px-4 py-3 text-left text-sm font-medium text-gray-700"
                >
                  {flexRender(header.column.columnDef.header, header.getContext())}
                  {{ asc: ' ▲', desc: ' ▼' }[header.column.getIsSorted() as string] ?? ''}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody className="divide-y divide-gray-100">
          {table.getRowModel().rows.map((row) => (
            <tr key={row.id} className="hover:bg-gray-50">
              {row.getVisibleCells().map((cell) => (
                <td key={cell.id} className="px-4 py-3 text-sm">
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
