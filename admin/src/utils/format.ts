export function statusTone(status?: string): string {
  const s = (status || '').toLowerCase()
  if (['active', 'checkedin', 'checkedout', 'approved'].includes(s)) return 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
  if (['pending', 'late', 'partial'].includes(s)) return 'bg-amber-50 text-amber-700 ring-1 ring-amber-200'
  if (['suspended', 'revoked', 'rejected', 'unauthorized', 'terminated'].includes(s)) return 'bg-rose-50 text-rose-700 ring-1 ring-rose-200'
  return 'bg-slate-100 text-slate-600 ring-1 ring-slate-200'
}

export function shortId(id?: string) {
  if (!id) return '—'
  return id.slice(0, 8)
}

export function fmtDate(value?: string | null) {
  if (!value) return '—'
  try {
    return new Date(value).toLocaleString()
  } catch {
    return value
  }
}
