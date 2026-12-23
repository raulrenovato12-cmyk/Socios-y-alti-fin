from pathlib import Path

project = next(Path("extracted").rglob("package.json")).parent
pages = project / "src/pages"
app = project / "src/App.tsx"
layout = project / "src/components/Layout.tsx"
dashboard = pages / "Dashboard.tsx"

(pages / "Analisis.tsx").write_text(r'''import { useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../contexts/AuthContext'
import { formatMoney } from '../lib/utils'
import { Card, KPICard, Spinner } from '../components/ui'
import { BarChart3, TrendingUp, Wallet, Users, AlertTriangle, RefreshCw } from 'lucide-react'

type Payment = { id:string; amount:number|string; capital_component:number|string|null; profit_component:number|string|null; paid_on:string }
type Expense = { id:string; amount:number|string; expense_date:string }
type Loan = { id:string; principal:number|string; status:string }

export default function Analisis() {
  const { usuario, isAsesor, carteraActiva } = useAuth()
  const [clients,setClients]=useState(0)
  const [loans,setLoans]=useState<Loan[]>([])
  const [payments,setPayments]=useState<Payment[]>([])
  const [expenses,setExpenses]=useState<Expense[]>([])
  const [loading,setLoading]=useState(true)
  const [error,setError]=useState('')
  const [refresh,setRefresh]=useState(0)
  useEffect(()=>{
    let live=true
    async function load(){
      setLoading(true);setError('')
      try {
        let cq=supabase.from('clients').select('id',{count:'exact',head:true})
        let lq=supabase.from('loans').select('id,principal,status')
        let pq=supabase.from('payments').select('id,amount,capital_component,profit_component,paid_on').order('paid_on',{ascending:false}).limit(3000)
        let eq=supabase.from('expenses').select('id,amount,expense_date').order('expense_date',{ascending:false}).limit(3000)
        if(isAsesor && usuario){
          const {data:mine,error:me}=await supabase.from('clients').select('id').eq('portfolio_id','alianta_nueva').eq('assigned_to',usuario.id)
          if(me)throw me
          const ids=(mine??[]).map(x=>x.id)
          cq=cq.eq('portfolio_id','alianta_nueva').eq('assigned_to',usuario.id)
          lq=lq.eq('portfolio_id','alianta_nueva').in('client_id',ids.length?ids:['00000000-0000-0000-0000-000000000000'])
          if(ids.length){
            const {data:loanRows,error:loanErr}=await supabase.from('loans').select('id').eq('portfolio_id','alianta_nueva').in('client_id',ids)
            if(loanErr)throw loanErr
            const loanIds=(loanRows??[]).map(x=>x.id)
            pq=loanIds.length?pq.in('loan_id',loanIds):pq.eq('loan_id','00000000-0000-0000-0000-000000000000')
          } else { pq=pq.eq('loan_id','00000000-0000-0000-0000-000000000000') }
          eq=eq.eq('portfolio_id','alianta_nueva').eq('created_by',usuario.id)
        } else if(carteraActiva!=='consolidado'){
          cq=cq.eq('portfolio_id',carteraActiva);lq=lq.eq('portfolio_id',carteraActiva);pq=pq.eq('portfolio_id',carteraActiva);eq=eq.eq('portfolio_id',carteraActiva)
        }
        const [cr,lr,pr,er]=await Promise.all([cq,lq,pq,eq])
        if(cr.error||lr.error||pr.error||er.error)throw cr.error||lr.error||pr.error||er.error
        if(live){setClients(cr.count??0);setLoans((lr.data??[]) as Loan[]);setPayments((pr.data??[]) as Payment[]);setExpenses((er.data??[]) as Expense[])}
      } catch(e) { if(live)setError(e instanceof Error?e.message:'No se pudieron cargar los indicadores.') }
      finally { if(live)setLoading(false) }
    }
    void load();return()=>{live=false}
  },[usuario?.id,isAsesor,carteraActiva,refresh])

  const data=useMemo(()=>{
    const today=new Date();today.setHours(23,59,59,999)
    const start=new Date();start.setDate(start.getDate()-29);start.setHours(0,0,0,0)
    const inRange=(v:string)=>{const d=new Date(v+'T12:00:00');return d>=start&&d<=today}
    const recentPayments=payments.filter(p=>inRange(p.paid_on))
    const recentExpenses=expenses.filter(e=>inRange(e.expense_date))
    const collected=recentPayments.reduce((s,p)=>s+Number(p.amount||0),0)
    const capital=recentPayments.reduce((s,p)=>s+Number(p.capital_component||0),0)
    const profit=recentPayments.reduce((s,p)=>s+Number(p.profit_component||0),0)
    const spent=recentExpenses.reduce((s,e)=>s+Number(e.amount||0),0)
    const active=loans.filter(l=>l.status==='active')
    const pending=loans.filter(l=>l.status==='pending_approval')
    const bars=Array.from({length:7},(_,i)=>{
      const d=new Date();d.setDate(d.getDate()-(6-i));const key=d.toLocaleDateString('en-CA')
      const total=payments.filter(p=>p.paid_on===key).reduce((s,p)=>s+Number(p.amount||0),0)
      return {label:d.toLocaleDateString('es-MX',{weekday:'short'}),total}
    })
    return {collected,capital,profit,spent,net:collected-spent,active:active.length,principal:active.reduce((s,l)=>s+Number(l.principal||0),0),pending:pending.length,bars,max:Math.max(1,...bars.map(x=>x.total))}
  },[payments,expenses,loans])
  const name=carteraActiva==='socios_mas'?'Socios Más':carteraActiva==='consolidado'?'Consolidado':'ALIANTA Nueva'
  return <div className="px-4 py-5 space-y-4">
    <div className="flex items-center justify-between gap-3"><div><p className="text-xs uppercase tracking-wide text-slate-500">Tablero ejecutivo</p><h1 className="text-xl font-bold text-[#0B1F3A]">Análisis y KPIs</h1><p className="text-xs text-slate-500 mt-1">{name} · últimos 30 días</p></div><button onClick={()=>setRefresh(x=>x+1)} className="rounded-lg border bg-white p-2 text-[#0B1F3A]" aria-label="Actualizar"><RefreshCw size={18}/></button></div>
    {loading?<div className="flex justify-center py-12"><Spinner/></div>:<>
      {error&&<p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      <div className="grid grid-cols-2 gap-3">
        <KPICard title="Clientes" value={String(clients)} subtitle="Registros visibles" accent/>
        <KPICard title="Créditos activos" value={String(data.active)} subtitle="Operaciones vigentes"/>
        <KPICard title="Capital colocado" value={formatMoney(data.principal)} subtitle="Créditos activos"/>
        <KPICard title="Cobranza 30 días" value={formatMoney(data.collected)} subtitle="Pagos registrados"/>
        <KPICard title="Capital recuperado" value={formatMoney(data.capital)} subtitle="En últimos 30 días"/>
        <KPICard title="Utilidad cobrada" value={formatMoney(data.profit)} subtitle="Componente registrado"/>
        <KPICard title="Gastos 30 días" value={formatMoney(data.spent)} subtitle="Gastos capturados"/>
        <KPICard title="Flujo neto" value={formatMoney(data.net)} subtitle="Cobranza menos gastos"/>
      </div>
      <Card className="p-4 space-y-3"><div className="flex items-center gap-2"><BarChart3 size={18} className="text-[#C8A24A]"/><h2 className="font-semibold text-sm text-[#0B1F3A]">Cobranza diaria · 7 días</h2></div><div className="flex items-end gap-2 h-36">{data.bars.map((b,i)=><div key={i} className="flex-1 flex flex-col items-center justify-end gap-1 h-full"><span className="text-[9px] text-slate-500">{b.total?formatMoney(b.total):'$0'}</span><div className="w-full rounded-t-md bg-[#C8A24A]" style={{height:(b.total/data.max*100)+'%',minHeight:b.total?4:1}}/><span className="text-[10px] text-slate-500 capitalize">{b.label}</span></div>)}</div></Card>
      <div className="grid grid-cols-2 gap-3"><Card className="p-3"><div className="flex items-center gap-2 text-slate-500"><AlertTriangle size={16}/><span className="text-xs">Solicitudes pendientes</span></div><p className="text-2xl font-bold text-[#0B1F3A] mt-2">{data.pending}</p></Card><Card className="p-3"><div className="flex items-center gap-2 text-slate-500"><TrendingUp size={16}/><span className="text-xs">Cobranza promedio diaria</span></div><p className="text-lg font-bold text-[#0B1F3A] mt-2">{formatMoney(data.collected/30)}</p></Card></div>
      <p className="text-[11px] text-slate-500">Indicadores calculados con registros disponibles en Supabase. El flujo neto no equivale a utilidad contable; no incluye operaciones no capturadas ni proyecciones.</p>
    </>}
  </div>
}
''', encoding='utf-8')

s=app.read_text(encoding='utf-8')
if "import Analisis from './pages/Analisis'" not in s:
    s=s.replace("import Dashboard from './pages/Dashboard'", "import Dashboard from './pages/Dashboard'\nimport Analisis from './pages/Analisis'")
if '<Route path="analisis"' not in s:
    s=s.replace('<Route index element={<Dashboard />} />','<Route index element={<Dashboard />} />\n        <Route path="analisis" element={<Analisis />} />')
app.write_text(s,encoding='utf-8')

s=layout.read_text(encoding='utf-8')
if "to: '/analisis'" not in s:
    s=s.replace("{ to: '/', icon: LayoutDashboard, label: 'Dashboard' },","{ to: '/', icon: LayoutDashboard, label: 'Dashboard' },\n  { to: '/analisis', icon: BarChart3, label: 'Análisis' },")
if "  BarChart3," not in s:
    s=s.replace("  LayoutDashboard,\n","  LayoutDashboard,\n  BarChart3,\n")
layout.write_text(s,encoding='utf-8')

s=dashboard.read_text(encoding='utf-8')
s=s.replace("import { TrendingUp, Users, Wallet, Shield, Clock, AlertTriangle } from 'lucide-react'","import { TrendingUp, Users, Wallet, Shield, Clock, AlertTriangle, BarChart3 } from 'lucide-react'")
s=s.replace("[['Autorizaciones','/autorizaciones',AlertTriangle],['Clientes','/clientes',Users],['Gastos','/gastos',Wallet],['Respaldo','/respaldo',Shield]]","[['Análisis y KPIs','/analisis',BarChart3],['Autorizaciones','/autorizaciones',AlertTriangle],['Clientes','/clientes',Users],['Gastos','/gastos',Wallet],['Respaldo','/respaldo',Shield]]")
dashboard.write_text(s,encoding='utf-8')
print('Added executive analysis dashboard, KPI cards, 7-day collections chart, route and navigation.')

# Trigger build with the workflow step that installs this dashboard.
