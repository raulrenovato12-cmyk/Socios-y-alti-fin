from pathlib import Path

project = next(Path("extracted").rglob("package.json")).parent
pages = project / "src/pages"
pages.mkdir(parents=True, exist_ok=True)

(pages / "Contabilidad.tsx").write_text(r'''import { useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../contexts/AuthContext'
import { formatMoney } from '../lib/utils'

export default function Contabilidad() {
  const { carteraActiva } = useAuth()
  const [payments, setPayments] = useState<any[]>([])
  const [expenses, setExpenses] = useState<any[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    let live = true
    async function load() {
      setLoading(true); setError('')
      let p = supabase.from('payments').select('id,portfolio_id,paid_on,amount,capital_component,protection_component,profit_component').order('paid_on',{ascending:false}).limit(1000)
      let e = supabase.from('expenses').select('id,portfolio_id,expense_date,amount,concept').order('expense_date',{ascending:false}).limit(1000)
      if (carteraActiva !== 'consolidado') { p=p.eq('portfolio_id',carteraActiva); e=e.eq('portfolio_id',carteraActiva) }
      const [pr, er] = await Promise.all([p,e])
      if (!live) return
      if (pr.error || er.error) setError(pr.error?.message || er.error?.message || 'Error de consulta')
      setPayments(pr.data ?? []); setExpenses(er.data ?? []); setLoading(false)
    }
    void load(); return () => { live=false }
  }, [carteraActiva])
  const sums = useMemo(() => ({
    income: payments.reduce((s,r)=>s+Number(r.amount||0),0),
    capital: payments.reduce((s,r)=>s+Number(r.capital_component||0),0),
    profit: payments.reduce((s,r)=>s+Number(r.profit_component||0),0),
    protection: payments.reduce((s,r)=>s+Number(r.protection_component||0),0),
    expense: expenses.reduce((s,r)=>s+Number(r.amount||0),0),
  }), [payments,expenses])
  const net = sums.income - sums.expense
  const tile = (label:string,value:number) => <div className="rounded-xl border bg-white p-3"><p className="text-xs text-slate-500">{label}</p><p className="text-lg font-bold text-[#0B1F3A]">{formatMoney(value)}</p></div>
  return <div className="px-4 py-5 space-y-4"><h1 className="text-xl font-bold text-[#0B1F3A]">Contabilidad operativa</h1><p className="text-xs text-slate-500">Cifras derivadas de pagos y gastos reales registrados. No sustituye estados financieros formales.</p>{error&&<p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}{loading?<p className="text-sm text-slate-500">Cargando movimientos…</p>:<><div className="grid grid-cols-2 gap-2">{tile('Cobranza registrada',sums.income)}{tile('Gastos registrados',sums.expense)}{tile('Recuperación de capital',sums.capital)}{tile('Utilidad registrada',sums.profit)}{tile('Fondo de protección',sums.protection)}{tile('Flujo neto de caja',net)}</div><div className="rounded-xl border bg-white p-3"><p className="font-semibold text-sm">Movimientos recientes</p>{[...payments.map(r=>({...r,kind:'Pago',date:r.paid_on})),...expenses.map(r=>({...r,kind:'Gasto',date:r.expense_date}))].sort((a,b)=>String(b.date).localeCompare(String(a.date))).slice(0,30).map(r=><div key={r.kind+r.id} className="flex justify-between gap-3 border-t py-2 text-xs"><span>{r.date} · {r.kind} · {r.concept || (r.portfolio_id==='socios_mas'?'Socios Más':'ALIANTA')}</span><b>{r.kind==='Gasto'?'-':''}{formatMoney(Number(r.amount||0))}</b></div>)}</div></>}</div>
}
''', encoding='utf-8')

(pages / "Riesgo.tsx").write_text(r'''import { useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../contexts/AuthContext'
import { formatMoney } from '../lib/utils'

export default function Riesgo() {
  const { usuario, isGerencia, carteraActiva } = useAuth()
  const [clients,setClients]=useState<any[]>([])
  const [rows,setRows]=useState<any[]>([])
  const [client,setClient]=useState('')
  const [income,setIncome]=useState('')
  const [expenses,setExpenses]=useState('')
  const [debt,setDebt]=useState('0')
  const [daily,setDaily]=useState('')
  const [notes,setNotes]=useState('')
  const [error,setError]=useState('')
  const [saving,setSaving]=useState(false)
  async function load(){
    let c=supabase.from('clients').select('id,full_name,phone,portfolio_id').order('full_name')
    let r=supabase.from('risk_assessments').select('*').order('created_at',{ascending:false}).limit(50)
    if(carteraActiva!=='consolidado'){c=c.eq('portfolio_id',carteraActiva);r=r.eq('portfolio_id',carteraActiva)}
    const [cr,rr]=await Promise.all([c,r]); if(cr.error||rr.error)setError(cr.error?.message||rr.error?.message||'Error')
    setClients(cr.data??[]);setRows(rr.data??[])
  }
  useEffect(()=>{void load()},[carteraActiva])
  const monthlyIncome=Number(income||0)
  const proposedMonthlyPayment=Number(daily||0)*22
  const available=monthlyIncome-Number(expenses||0)-Number(debt||0)-proposedMonthlyPayment
  const ratio=monthlyIncome>0?(Number(debt||0)+proposedMonthlyPayment)/monthlyIncome*100:0
  const score=Math.max(0,Math.min(100,Math.round(100-ratio*1.15-(available<=0?35:0))))
  const level=score>=75?'bajo':score>=55?'medio':score>=35?'alto':'critico'
  async function save(e:React.FormEvent){
    e.preventDefault();if(!usuario||!client||!isGerencia)return
    setSaving(true);setError('')
    const selected=clients.find(c=>c.id===client)
    const {error:e2}=await supabase.from('risk_assessments').insert({
      portfolio_id:selected.portfolio_id,client_id:client,assessed_by:usuario.id,
      monthly_income:Number(income),monthly_expenses:Number(expenses),existing_debt:Number(debt),
      proposed_daily_payment:Number(daily),available_income:available,debt_to_income:ratio,
      risk_score:score,risk_level:level,
      recommendation:level==='critico'?'no_recomendado':level==='alto'?'requiere_garantia':'continuar_revision',notes
    })
    if(e2)setError(e2.message);else{setIncome('');setExpenses('');setDebt('0');setDaily('');setNotes('');await load()}
    setSaving(false)
  }
  return <div className="px-4 py-5 space-y-4"><h1 className="text-xl font-bold text-[#0B1F3A]">Riesgo crediticio</h1><p className="text-xs text-slate-500">Evaluación preliminar de capacidad de pago. No autoriza ni rechaza automáticamente un crédito.</p>{error&&<p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}{isGerencia&&<form onSubmit={save} className="rounded-xl border bg-white p-4 space-y-3"><label className="block text-sm">Cliente<select required value={client} onChange={e=>setClient(e.target.value)} className="mt-1 w-full rounded-lg border p-2"><option value="">Seleccionar cliente</option>{clients.map(c=><option key={c.id} value={c.id}>{c.full_name} · {c.phone||''}</option>)}</select></label>{[['Ingreso mensual','income',income,setIncome],['Gastos mensuales','expenses',expenses,setExpenses],['Deuda mensual existente','debt',debt,setDebt],['Cuota diaria propuesta','daily',daily,setDaily]].map(([label,name,value,setter]:any)=><label key={name} className="block text-sm">{label}<input type="number" min="0" step="0.01" required={name!=='debt'} value={value} onChange={e=>setter(e.target.value)} className="mt-1 w-full rounded-lg border p-2"/></label>)}<div className="rounded-lg bg-slate-50 p-3 text-sm">Pago propuesto mensual (22 días hábiles): <b>{formatMoney(proposedMonthlyPayment)}</b><br/>Disponible después de gastos, deuda y nueva cuota: <b>{formatMoney(available)}</b><br/>Deuda mensual total / ingreso: <b>{ratio.toFixed(1)}%</b><br/>Puntaje preliminar: <b>{score}/100 · {level.toUpperCase()}</b></div><textarea value={notes} onChange={e=>setNotes(e.target.value)} placeholder="Notas y documentación pendiente" className="w-full rounded-lg border p-2 text-sm"/><button disabled={saving} className="w-full rounded-xl bg-[#0B1F3A] p-3 font-semibold text-white">{saving?'Guardando…':'Guardar evaluación'}</button></form>}<div className="rounded-xl border bg-white p-3"><h2 className="font-semibold">Evaluaciones recientes</h2>{rows.map(r=><div key={r.id} className="border-t py-2 text-sm"><b>{r.risk_level.toUpperCase()} · {r.risk_score}/100</b><p className="text-xs text-slate-500">{new Date(r.created_at).toLocaleString('es-MX')} · DTI {Number(r.debt_to_income).toFixed(1)}%</p></div>)}</div></div>
}
''', encoding='utf-8')

(pages / "Nomina.tsx").write_text(r'''import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../contexts/AuthContext'
import { formatMoney } from '../lib/utils'

export default function Nomina(){
 const {usuario,isGerencia}=useAuth()
 const [periods,setPeriods]=useState<any[]>([]);const [members,setMembers]=useState<any[]>([])
 const [start,setStart]=useState(new Date().toLocaleDateString('en-CA'));const [end,setEnd]=useState(new Date().toLocaleDateString('en-CA'))
 const [period,setPeriod]=useState('');const [member,setMember]=useState('');const [base,setBase]=useState('');const [commission,setCommission]=useState('0');const [bonus,setBonus]=useState('0');const [deductions,setDeductions]=useState('0')
 const [items,setItems]=useState<any[]>([]);const [error,setError]=useState('');const [saving,setSaving]=useState(false);const [canRelease,setCanRelease]=useState(false)
 async function load(){const [p,m]=await Promise.all([supabase.from('payroll_periods').select('*').order('period_start',{ascending:false}),supabase.from('team_members').select('id,full_name,active').eq('active',true).order('full_name')]);if(p.error||m.error)setError(p.error?.message||m.error?.message||'Error');setPeriods(p.data??[]);setMembers(m.data??[])}
 async function loadItems(id:string){const {data,error:e}=await supabase.from('payroll_items').select('*,team_member:team_members(full_name)').eq('period_id',id);if(e)setError(e.message);setItems(data??[])}
 useEffect(()=>{void load()},[])
 useEffect(()=>{let live=true;supabase.rpc('has_app_permission',{p_permission_key:'payroll.release'}).then(({data,error:e})=>{if(live)setCanRelease(!e&&data===true)});return()=>{live=false}},[])
 async function createPeriod(e:React.FormEvent){e.preventDefault();if(!usuario)return;setSaving(true);const {error:e2}=await supabase.from('payroll_periods').insert({period_start:start,period_end:end,created_by:usuario.id});if(e2)setError(e2.message);else await load();setSaving(false)}
 async function addItem(e:React.FormEvent){e.preventDefault();setSaving(true);const {error:e2}=await supabase.from('payroll_items').insert({period_id:period,team_member_id:member,base_amount:Number(base),commission_amount:Number(commission),bonus_amount:Number(bonus),deductions:Number(deductions)});if(e2)setError(e2.message);else{await loadItems(period);setBase('');setCommission('0');setBonus('0');setDeductions('0')}setSaving(false)}
 async function status(id:string,next:string){setSaving(true);setError('');if(next==='approved'){const {error:e}=await supabase.rpc('release_payroll_period',{p_period_id:id});if(e)setError(e.message);else await load();setSaving(false);return}const {error:e}=await supabase.from('payroll_periods').update({status:next}).eq('id',id);if(e)setError(e.message);else await load();setSaving(false)}
 return <div className="px-4 py-5 space-y-4"><h1 className="text-xl font-bold text-[#0B1F3A]">Nómina</h1><p className="text-xs text-slate-500">Control de periodos, percepciones, deducciones y autorización. Los importes requieren validación antes de pago.</p>{error&&<p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}{isGerencia&&<form onSubmit={createPeriod} className="rounded-xl border bg-white p-3 space-y-2"><b className="text-sm">Nuevo periodo</b><label className="block text-xs">Inicio<input type="date" value={start} onChange={e=>setStart(e.target.value)} className="mt-1 w-full rounded-lg border p-2"/></label><label className="block text-xs">Fin<input type="date" value={end} onChange={e=>setEnd(e.target.value)} className="mt-1 w-full rounded-lg border p-2"/></label><button disabled={saving} className="rounded-lg bg-[#0B1F3A] px-4 py-2 text-sm text-white">Crear periodo</button></form>}<div className="space-y-2">{periods.map(p=><div key={p.id} className="rounded-xl border bg-white p-3 space-y-2"><div className="flex justify-between text-sm"><b>{p.period_start} a {p.period_end}</b><span>{p.status}</span></div><button onClick={()=>{setPeriod(p.id);void loadItems(p.id)}} className="text-xs underline">Ver partidas</button>{isGerencia&&<div className="flex flex-wrap gap-2">{p.status==='draft'&&<button onClick={()=>void status(p.id,'submitted')} className="rounded bg-slate-100 px-3 py-1 text-xs">Enviar a revisión</button>}{p.status==='submitted'&&canRelease&&<button disabled={saving} onClick={()=>void status(p.id,'approved')} className="rounded bg-slate-100 px-3 py-1 text-xs">Liberar nómina</button>}{p.status==='approved'&&<button onClick={()=>void status(p.id,'paid')} className="rounded bg-slate-100 px-3 py-1 text-xs">Marcar pagada</button>}</div>}</div>)}</div>{isGerencia&&period&&<form onSubmit={addItem} className="rounded-xl border bg-white p-3 space-y-2"><b className="text-sm">Agregar partida de nómina</b><select required value={member} onChange={e=>setMember(e.target.value)} className="w-full rounded-lg border p-2 text-sm"><option value="">Colaborador</option>{members.map(m=><option key={m.id} value={m.id}>{m.full_name}</option>)}</select>{[['Sueldo base',base,setBase],['Comisión',commission,setCommission],['Bono',bonus,setBonus],['Deducciones',deductions,setDeductions]].map(([label,value,setter]:any)=><label key={label} className="block text-xs">{label}<input type="number" min="0" step="0.01" value={value} onChange={e=>setter(e.target.value)} className="mt-1 w-full rounded-lg border p-2"/></label>)}<button disabled={saving} className="rounded-lg bg-[#0B1F3A] px-4 py-2 text-sm text-white">Guardar partida</button>{items.map(i=><p key={i.id} className="border-t pt-2 text-xs">{i.team_member?.full_name} · Neto: <b>{formatMoney(Number(i.net_amount))}</b></p>)}</form>}</div>
}
''', encoding='utf-8')

app = project / "src/App.tsx"
s = app.read_text(encoding='utf-8')
if "import Contabilidad from './pages/Contabilidad'" not in s:
    s=s.replace("import Tesoreria from './pages/Tesoreria'", "import Tesoreria from './pages/Tesoreria'\nimport Contabilidad from './pages/Contabilidad'\nimport Riesgo from './pages/Riesgo'\nimport Nomina from './pages/Nomina'")
s=s.replace('<Route path="nomina" element={<Placeholder module="nomina" />} />','<Route path="nomina" element={<Nomina />} />')
if '<Route path="contabilidad"' not in s:
    s=s.replace('<Route path="tesoreria" element={<Tesoreria />} />','<Route path="tesoreria" element={<Tesoreria />} />\n        <Route path="contabilidad" element={<Contabilidad />} />\n        <Route path="riesgo" element={<Riesgo />} />')
app.write_text(s,encoding='utf-8')

layout=project/'src/components/Layout.tsx'
s=layout.read_text(encoding='utf-8')
s=s.replace('  User,\n', '  User,\n  BookOpen,\n  ShieldAlert,\n')
if "to: '/contabilidad'" not in s:
    s=s.replace("  { to: '/tesoreria', icon: Banknote, label: 'Tesorería' },", "  { to: '/tesoreria', icon: Banknote, label: 'Tesorería' },\n  { to: '/contabilidad', icon: BookOpen, label: 'Contabilidad' },\n  { to: '/riesgo', icon: ShieldAlert, label: 'Riesgo' },")
layout.write_text(s,encoding='utf-8')
print('Installed Contabilidad, Riesgo and Nómina screens and routes.')
