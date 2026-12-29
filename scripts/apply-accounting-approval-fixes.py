from pathlib import Path
import re

project = next(Path("extracted").rglob("package.json")).parent
pages = project / "src/pages"

# Contraloría releases only submitted payroll periods through a narrow database RPC.
nomina = pages / "Nomina.tsx"
source = nomina.read_text(encoding="utf-8")
source = source.replace(
    "const {usuario,isGerencia}=useAuth()",
    "const {usuario,isGerencia,isContraloria}=useAuth()"
)
if "async function release(" not in source:
    anchor = " async function status(id:string,next:string){"
    release = """ async function release(id:string){
  setSaving(true);setError('')
  const {error:e}=await supabase.rpc('release_payroll_period',{p_period_id:id})
  if(e)setError(e.message);else await load()
  setSaving(false)
 }
"""
    if anchor not in source:
        raise SystemExit("Payroll status handler anchor not found.")
    source = source.replace(anchor, release + anchor)
if "Liberar nómina" not in source:
    anchor = "{p.status==='submitted'&&<button onClick={()=>void status(p.id,'approved')} className=\"rounded bg-slate-100 px-3 py-1 text-xs\">Aprobar</button>}"
    addition = anchor + "{(isContraloria||isGerencia)&&p.status==='submitted'&&<button disabled={saving} onClick={()=>void release(p.id)} className=\"rounded bg-[#0B1F3A] px-3 py-1 text-xs text-white\">Liberar nómina</button>}"
    if anchor not in source:
        raise SystemExit("Submitted payroll action anchor not found.")
    source = source.replace(anchor, addition)
# Contraloría may release a submitted payroll, but only Gerencia may create,
# edit, submit, approve or mark payroll as paid.
source = source.replace(
    "{isGerencia&&<div className=\"flex flex-wrap gap-2\">",
    "{(isGerencia||isContraloria)&&<div className=\"flex flex-wrap gap-2\">",
    1
)
source = source.replace(
    "{p.status==='draft'&&<button",
    "{isGerencia&&p.status==='draft'&&<button",
    1
)
source = source.replace(
    "{p.status==='submitted'&&<button",
    "{isGerencia&&p.status==='submitted'&&<button",
    1
)
source = source.replace(
    "{p.status==='approved'&&<button",
    "{isGerencia&&p.status==='approved'&&<button",
    1
)
nomina.write_text(source, encoding="utf-8")

# Make the cash/protection split explicit in accounting without treating protected funds as operating profit.
accounting = pages / "Contabilidad.tsx"
source = accounting.read_text(encoding="utf-8")
if "cashInflow:" not in source:
    source = source.replace(
        "protection: payments.reduce((s,r)=>s+Number(r.protection_component||0),0),",
        "protection: payments.reduce((s,r)=>s+Number(r.protection_component||0),0),\n    cashInflow: payments.reduce((s,r)=>s+Number(r.amount||0)+Number(r.protection_component||0),0),"
    )
    source = source.replace(
        "const net = sums.income - sums.expense",
        "const net = sums.income - sums.expense\n  const cashAfterExpenses = sums.cashInflow - sums.expense"
    )
    source = source.replace(
        "{tile('Cobranza registrada',sums.income)}{tile('Gastos registrados',sums.expense)}{tile('Recuperación de capital',sums.capital)}{tile('Utilidad registrada',sums.profit)}{tile('Fondo de protección',sums.protection)}{tile('Flujo neto de caja',net)}",
        "{tile('Cobranza operativa',sums.income)}{tile('Gastos registrados',sums.expense)}{tile('Recuperación de capital',sums.capital)}{tile('Utilidad cobrada',sums.profit)}{tile('Fondo de protección',sums.protection)}{tile('Efectivo total recibido',sums.cashInflow)}{tile('Disponible operativo',net)}{tile('Efectivo menos gastos',cashAfterExpenses)}"
    )
accounting.write_text(source, encoding="utf-8")

# Give Contraloría access to review-only navigation entries.
layout = project / "src/components/Layout.tsx"
ui = layout.read_text(encoding="utf-8")
match = re.search(r"const navContraloria = \[.*?\n\s*\]", ui, re.S)
if not match:
    raise SystemExit("Contraloría navigation block not found.")
block = match.group(0)
items = []
if "to: '/nomina'" not in block:
    items.append("  { to: '/nomina', icon: User, label: 'Nómina' },")
if "to: '/cierre'" not in block:
    items.append("  { to: '/cierre', icon: ClipboardCheck, label: 'Cierre' },")
for item in [
    ("to: '/tesoreria'", "  { to: '/tesoreria', icon: Banknote, label: 'Tesorería' },"),
    ("to: '/contabilidad'", "  { to: '/contabilidad', icon: BookOpen, label: 'Contabilidad' },"),
    ("to: '/riesgo'", "  { to: '/riesgo', icon: ShieldAlert, label: 'Riesgo' },"),
    ("to: '/analisis'", "  { to: '/analisis', icon: BarChart3, label: 'Análisis' },"),
]:
    if item[0] not in block:
        items.append(item[1])
if items:
    block = block[:-1].rstrip() + "\n" + "\n".join(items) + "\n]"
    ui = ui[:match.start()] + block + ui[match.end():]
layout.write_text(ui, encoding="utf-8")
# Expand payment audit so the receipt, components, client and actor can be inspected individually.
auditoria = pages / "Auditoria.tsx"
auditoria.write_text(r'''import { useEffect, useState } from 'react'
import { ChevronDown, ChevronUp } from 'lucide-react'
import { Card, Badge, Spinner, EmptyState } from '../components/ui'
import { supabase } from '../lib/supabase'
import { useAuth } from '../contexts/AuthContext'
import { formatMoney } from '../lib/utils'

export default function Auditoria() {
  const { carteraActiva } = useAuth()
  const [rows, setRows] = useState<any[]>([])
  const [actors, setActors] = useState<Record<string, { name: string; role: string }>>({})
  const [expanded, setExpanded] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let live = true
    async function load() {
      setLoading(true)
      setError('')
      let query = supabase.from('payments')
        .select('id,portfolio_id,loan_id,installment_id,paid_on,amount,capital_component,protection_component,profit_component,method,receipt_number,receipt_code,recorded_by,created_at,loan:loans!inner(id,principal,client:clients!inner(id,full_name,phone)),installment:installments(installment_no,due_on)')
        .order('created_at', { ascending: false }).limit(100)
      if (carteraActiva !== 'consolidado') query = query.eq('portfolio_id', carteraActiva)
      const [paymentResult, memberResult] = await Promise.all([
        query,
        supabase.from('team_members').select('auth_user_id,full_name,role'),
      ])
      if (!live) return
      if (paymentResult.error) setError(paymentResult.error.message)
      if (memberResult.error) setError(memberResult.error.message)
      const actorMap: Record<string, { name: string; role: string }> = {}
      for (const member of memberResult.data ?? []) {
        if (member.auth_user_id) actorMap[member.auth_user_id] = { name: member.full_name, role: member.role }
      }
      setActors(actorMap)
      setRows(paymentResult.data ?? [])
      setLoading(false)
    }
    void load()
    return () => { live = false }
  }, [carteraActiva])

  return <div className="px-4 py-5 space-y-4">
    <h1 className="text-xl font-bold">Auditoría de cobranza</h1>
    <p className="text-sm text-slate-500">Últimos 100 pagos registrados. Abre cada registro para consultar su desglose y trazabilidad.</p>
    {error && <p className="text-sm text-red-700">{error}</p>}
    {loading ? <Spinner /> : rows.length === 0 ? <EmptyState title="Sin movimientos" description="No hay pagos para mostrar." /> :
      <div className="space-y-2">
        {rows.map(row => {
          const protection = Number(row.protection_component || 0)
          const amount = Number(row.amount || 0)
          const capital = Number(row.capital_component || 0)
          const profit = Number(row.profit_component || 0)
          const totalReceived = amount + protection
          const splitMatches = Math.abs(capital + profit - amount) < 0.01
          const actor = row.recorded_by ? actors[row.recorded_by] : null
          const installment = Array.isArray(row.installment) ? row.installment[0] : row.installment
          const open = expanded === row.id
          return <Card key={row.id} className="p-3 space-y-2">
            <button onClick={() => setExpanded(open ? null : row.id)} aria-expanded={open} className="w-full text-left">
              <div className="flex items-center justify-between gap-3">
                <b>{row.receipt_number ? `AF-${String(row.receipt_number).padStart(6, '0')}` : 'Pago'}</b>
                <div className="text-right"><Badge color="green">{formatMoney(totalReceived)} recibido</Badge><p className="text-[10px] text-slate-500 mt-1">{open ? 'Cerrar detalle' : 'Ver detalle'}</p></div>
              </div>
              <p className="text-xs text-slate-500 mt-1">{row.paid_on} · {row.portfolio_id === 'socios_mas' ? 'Socios Más' : 'ALIANTA Nueva'} · {row.loan?.client?.full_name || 'Cliente no disponible'}</p>
              <p className="text-[11px] text-slate-400">Cuota: {formatMoney(amount)} · Protección: {formatMoney(protection)}</p>
            </button>
            {open && <div className="border-t pt-3 space-y-2 text-xs">
              <div className="grid grid-cols-2 gap-2">
                <div><p className="text-slate-500">Cliente</p><b>{row.loan?.client?.full_name || 'No disponible'}</b></div>
                <div><p className="text-slate-500">Teléfono</p><b>{row.loan?.client?.phone || 'No registrado'}</b></div>
                <div><p className="text-slate-500">Capital del crédito</p><b>{formatMoney(Number(row.loan?.principal || 0))}</b></div>
                <div><p className="text-slate-500">Cuota</p><b>{installment?.installment_no ? `#${installment.installment_no}` : 'Sin cuota vinculada'}</b></div>
                <div><p className="text-slate-500">Fecha de pago</p><b>{row.paid_on}</b></div>
                <div><p className="text-slate-500">Registrado por</p><b>{actor ? `${actor.name} · ${actor.role}` : 'Usuario no identificado'}</b></div>
              </div>
              <div className="rounded-lg bg-slate-50 p-3 space-y-1">
                <div className="flex justify-between"><span>Recuperación de capital</span><b>{formatMoney(capital)}</b></div>
                <div className="flex justify-between"><span>Utilidad</span><b>{formatMoney(profit)}</b></div>
                <div className="flex justify-between border-t pt-1"><span>Cuota registrada</span><b>{formatMoney(amount)}</b></div>
                <div className="flex justify-between"><span>Fondo de protección separado</span><b>{formatMoney(protection)}</b></div>
                <div className="flex justify-between border-t pt-1 font-bold"><span>Total recibido</span><b>{formatMoney(totalReceived)}</b></div>
              </div>
              {!splitMatches && <p className="rounded bg-amber-50 p-2 text-amber-800">Revisión necesaria: capital más utilidad no coincide con la cuota registrada.</p>}
              <p className="text-slate-500">Método: {row.method || 'No especificado'} · Registro: {new Date(row.created_at).toLocaleString('es-MX')}</p>
              <p className="break-all text-[10px] text-slate-400">ID: {row.id}</p>
              {row.receipt_code && <p className="break-all text-[10px] text-slate-400">Código de recibo: {row.receipt_code}</p>}
            </div>}
          </Card>
        })}
      </div>
    }
  </div>
}
''', encoding='utf-8')

print("Applied accounting cash/protection split and Contraloría payroll-release UI.")
