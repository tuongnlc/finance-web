import { useState } from 'react'
import type { DateRange } from '../../types/filters'

type DateRangeFilterProps = {
  value: DateRange // khoảng ngày đang áp dụng (prefill 2 ô input)
  onApply: (range: DateRange) => void // bấm "Áp dụng" -> phát range ra cho page
  loading?: boolean
  label?: string
}

function DateRangeFilter({
  value,
  onApply,
  loading = false,
}: DateRangeFilterProps) {
  const [draftDate, setDraftDate] = useState<DateRange>(value)

  return (
    <div className="inline-flex flex-wrap items-end gap-3 rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-900">
      {/* <span className="text-sm font-medium text-slate-700 dark:text-slate-200">{label}</span> */}
      <label className="flex flex-col gap-1 text-xs text-slate-500 dark:text-slate-400">
        Từ ngày
        <input
          type="date"
          value={draftDate.dateFrom}
          onChange={(e) => setDraftDate((d) => ({ ...d, dateFrom: e.target.value }))}
          className="rounded-md border border-slate-300 bg-white px-2 py-1 text-sm text-slate-900 dark:border-slate-600 dark:bg-slate-800 dark:text-white"
        />
      </label>
      <label className="flex flex-col gap-1 text-xs text-slate-500 dark:text-slate-400">
        Tới ngày
        <input
          type="date"
          value={draftDate.dateTo}
          onChange={(e) => setDraftDate((d) => ({ ...d, dateTo: e.target.value }))}
          className="rounded-md border border-slate-300 bg-white px-2 py-1 text-sm text-slate-900 dark:border-slate-600 dark:bg-slate-800 dark:text-white"
        />
      </label>
      <button
        type="button"
        onClick={() => onApply(draftDate)}
        disabled={loading}
        className="rounded-md bg-violet-600 px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-50"
      >
        Áp dụng
      </button>
    </div>
  )
}

export default DateRangeFilter
