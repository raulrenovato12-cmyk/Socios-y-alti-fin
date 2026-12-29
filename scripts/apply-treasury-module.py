from pathlib import Path
import re

project = next(Path("extracted").rglob("package.json")).parent
page = r"""import { useEffect, useMemo, useState } from 'react'
import { CalendarDays, ChevronDown, ChevronUp, RefreshCw, Search, Wallet } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { supabase } from '../lib/supabase'
import { formatMoney } from '../lib/utils'

type HistoryRow = {
  id: string
  portfolio_id: string
  loan_id: string
  installment_id: string
  effective_date: string
  amount: number | string
  verification_status: string
  loan: {
    id: string
    client_id: string
    principal: number | string
    opened_on: string | null
    first_payment_on: string | null
    status: string
    client: { id: string; full_name: string; phone: string | null }
  }
}

const portfolioNames: Record<string, string> = {
  alianta_nueva: 'ALIANTA Nueva',
  socios_mas: 'Socios Más',
}

function dateLabel(value: string) {
  return new Date(value + 'T12:00:00').toLocaleDateString('es-MX', {
    day: '2-digit', month: 'short', year: 'numeric',
  })
}

export default function Tesoreria() {
  const { carteraActiva } = useAuth()
  const [rows, setRows] = useState<HistoryRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [search, setSearch] = useState('')
  const [expanded, setExpanded] = useState<string | null>(null)
  const [expandedDay, setExpandedDay] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    async function load() {
      setLoading(true)
      setError('')
      let query = supabase.from('payment_history_reconstruction')
        .select('id,portfolio_id,loan_id,installment_id,effective_date,amount,verification_status,loan:loans!inner(id,client_id,principal,opened_on,first_payment_on,status,client:clients!inner(id,full_name,phone))')
        .order('effective_date', { ascending: false })
      if (carteraActiva !== 'consolidado') query = query.eq('portfolio_id', carteraActiva)
      const result = await query
      if (!active) return
      if (result.error) setError(result.error.message || 'No fue posible consultar el historial de cobranza.')
      setRows((result.data ?? []) as unknown as HistoryRow[])
      setLoading(false)
    }
    void load()
    return () => { active = false }
  }, [carteraActiva, refreshKey])

  const filtered = useMemo(() => {
    const term = search.trim().toLocaleLowerCase('es-MX')
    if (!term) return rows
    return rows.filter(row =>
      row.loan?.client?.full_name?.toLocaleLowerCase('es-MX').includes(term) ||
      (row.loan?.client?.phone ?? '').includes(term)
    )
  }, [rows, search])

  const total = filtered.reduce((sum, row) => sum + Number(row.amount || 0), 0)
  const groupedDays = useMemo(() => {
    const map = new Map<string, { date: string; amount: number; count: number }>()
    for (const row of filtered) {
      const current = map.get(row.effective_date) ?? { date: row.effective_date, amount: 0, count: 0 }
      current.amount += Number(row.amount || 0)
      current.count += 1
      map.set(row.effective_date, current)
    }
    return [...map.values()].sort((a, b) => b.date.localeCompare(a.date))
  }, [filtered])

  const clientGroups = useMemo(() => {
    const map = new Map<string, { key: string; name: string; phone: string | null; portfolio: string; loans: Map<string, { loan: HistoryRow['loan']; rows: HistoryRow[] }> }>()
    for (const row of filtered) {
      const client = row.loan?.client
      if (!client) continue
      const key = client.id + ':' + row.portfolio_id
      let group = map.get(key)
      if (!group) {
        group = { key, name: client.full_name, phone: client.phone, portfolio: row.portfolio_id, loans: new Map() }
        map.set(key, group)
      }
      let loanGroup = group.loans.get(row.loan_id)
      if (!loanGroup) {
        loanGroup = { loan: row.loan, rows: [] }
        group.loans.set(row.loan_id, loanGroup)
      }
      loanGroup.rows.push(row)
    }
    return [...map.values()].sort((a, b) => a.name.localeCompare(b.name, 'es'))
  }, [filtered])

  return (
    <main className="px-4 py-5 space-y-4">
      <header className="flex items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#0B1F3A]">Tesorería</h1>
          <p className="text-xs text-slate-500">{carteraActiva === 'consolidado' ? 'Vista consolidada · carteras identificadas por separado' : portfolioNames[carteraActiva] || carteraActiva}</p>
        </div>
        <button onClick={() => setRefreshKey(v => v + 1)} className="rounded-xl border border-slate-200 bg-white p-2" aria-label="Actualizar historial"><RefreshCw size={18}/></button>
      </header>

      <section className="rounded-2xl bg-[#0B1F3A] p-4 text-white space-y-2">
        <div className="flex items-center gap-2 text-sm text-slate-200"><Wallet size={17}/> Cobranza histórica reconstruida</div>
        <p className="text-3xl font-bold">{formatMoney(total)}</p>
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-300">
          <span>{filtered.length} cuotas reconstruidas</span>
          <span>{groupedDays.length} días con cuotas</span>
          <span>{clientGroups.length} clientes</span>
        </div>
      </section>

      <section className="rounded-2xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
        Este historial fue reconstruido con autorización de Gerencia a partir de las fechas e importes programados. No equivale a recibos individuales verificados ni genera movimientos de caja.
      </section>

      {error && <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}
      <label className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2">
        <Search size={17} className="text-slate-400"/>
        <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Buscar cliente o teléfono" className="w-full bg-transparent text-sm outline-none"/>
      </label>

      {loading ? <div className="py-12 text-center text-sm text-slate-500">Cargando historial…</div> : <>
        <section className="space-y-2">
          <h2 className="font-semibold text-[#0B1F3A] flex items-center gap-2"><CalendarDays size={18}/> Cobranza por día</h2>
          {groupedDays.length === 0 ? <div className="rounded-xl border border-slate-200 p-4 text-sm text-slate-500">No hay cuotas reconstruidas para esta cartera o búsqueda.</div> : groupedDays.map(day => {
            const isOpen = expandedDay === day.date
            const dayRows = filtered.filter(row => row.effective_date === day.date).sort((a,b) => a.loan.client.full_name.localeCompare(b.loan.client.full_name, 'es'))
            return <article key={day.date} className="rounded-xl border border-slate-200 bg-white overflow-hidden">
              <button onClick={() => setExpandedDay(isOpen ? null : day.date)} aria-expanded={isOpen} className="w-full p-3 flex items-center justify-between gap-3 text-left">
                <div><p className="font-semibold text-sm text-[#0B1F3A]">{dateLabel(day.date)}</p><p className="text-xs text-slate-500">{day.count} cuotas · Toca para ver el detalle</p></div>
                <div className="text-right"><p className="font-bold text-[#0B1F3A]">{formatMoney(day.amount)}</p>{isOpen ? <ChevronUp size={17} className="ml-auto text-slate-500"/> : <ChevronDown size={17} className="ml-auto text-slate-500"/>}</div>
              </button>
              {isOpen && <div className="border-t border-slate-100 p-3 space-y-2">
                {dayRows.map(item => <div key={item.id} className="flex items-center justify-between gap-3 border-b border-slate-100 pb-2 last:border-0 last:pb-0">
                  <div className="min-w-0"><p className="font-medium text-xs text-[#0B1F3A]">{item.loan.client.full_name}</p><p className="text-[11px] text-slate-500">{item.loan.client.phone || 'Sin teléfono'} · Crédito {item.loan.id.slice(0,8)}</p><p className="text-[10px] text-amber-700">Historial reconstruido · no es recibo verificado</p></div>
                  <p className="font-semibold text-xs text-[#0B1F3A] shrink-0">{formatMoney(Number(item.amount))}</p>
                </div>)}
              </div>}
            </article>
          })}
        </section>

        <section className="space-y-2">
          <h2 className="font-semibold text-[#0B1F3A]">Detalle por cliente</h2>
          {clientGroups.length === 0 ? <div className="rounded-xl border border-slate-200 p-4 text-sm text-slate-500">No se encontraron clientes.</div> : clientGroups.map(group => {
            const amount = [...group.loans.values()].flatMap(x => x.rows).reduce((sum, row) => sum + Number(row.amount || 0), 0)
            const isOpen = expanded === group.key
            return <article key={group.key} className="rounded-xl border border-slate-200 bg-white overflow-hidden">
              <button onClick={() => setExpanded(isOpen ? null : group.key)} className="w-full p-3 flex items-center justify-between gap-3 text-left">
                <div className="min-w-0"><p className="font-semibold text-sm text-[#0B1F3A] truncate">{group.name}</p><p className="text-xs text-slate-500">{group.phone || 'Sin teléfono'} · {portfolioNames[group.portfolio] || group.portfolio}</p><p className="text-xs text-slate-500">{group.loans.size} crédito(s)</p></div>
                <div className="text-right shrink-0"><p className="font-bold text-sm text-[#0B1F3A]">{formatMoney(amount)}</p>{isOpen ? <ChevronUp size={17} className="ml-auto text-slate-500"/> : <ChevronDown size={17} className="ml-auto text-slate-500"/>}</div>
              </button>
              {isOpen && <div className="border-t border-slate-100 p-3 space-y-3">
                {[...group.loans.entries()].map(([loanId, loanGroup]) => {
                  const loanTotal = loanGroup.rows.reduce((sum, row) => sum + Number(row.amount || 0), 0)
                  return <div key={loanId} className="space-y-2">
                    <div className="flex justify-between gap-3 text-xs"><span className="text-slate-600">Crédito · {loanGroup.loan.opened_on || loanGroup.loan.first_payment_on || 'Fecha no disponible'} · Capital {formatMoney(Number(loanGroup.loan.principal))}</span><b>{formatMoney(loanTotal)}</b></div>
                    {loanGroup.rows.sort((a,b) => a.effective_date.localeCompare(b.effective_date)).map(item => (
                      <div key={item.id} className="flex justify-between gap-3 border-t border-slate-100 pt-2 text-xs"><span className="text-slate-600">{dateLabel(item.effective_date)}</span><span className="font-medium text-[#0B1F3A]">{formatMoney(Number(item.amount))}</span></div>
                    ))}
                  </div>
                })}
              </div>}
            </article>
          })}
        </section>
      </>}
      <p className="text-[11px] text-slate-400">Los pagos reales, recibos y movimientos de caja se mantienen separados de esta reconstrucción histórica.</p>
    </main>
  )
}
"""
target = project / "src/pages/Tesoreria.tsx"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(page, encoding="utf-8")

app = project / "src/App.tsx"
if not app.exists():
    raise SystemExit("src/App.tsx not found; refusing to guess route structure.")
source = app.read_text(encoding="utf-8")
if "import Tesoreria from './pages/Tesoreria'" not in source:
    anchor = "import Respaldo from './pages/Respaldo'"
    if anchor not in source:
        raise SystemExit("Respaldo import anchor not found; route integration needs review.")
    source = source.replace(anchor, anchor + "\nimport Tesoreria from './pages/Tesoreria'")
if 'path="tesoreria"' not in source:
    route = '<Route path="nomina" element={<Placeholder module="nomina" />} />'
    if route not in source:
        raise SystemExit("Nomina route anchor not found; refusing to append route blindly.")
    source = source.replace(route, route + '\n        <Route path="tesoreria" element={<Tesoreria />} />')
app.write_text(source, encoding="utf-8")

print("Tesorería collection history screen installed.")
