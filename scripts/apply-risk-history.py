from pathlib import Path

project = next(Path("extracted").rglob("package.json")).parent
page = project / "src/pages/Riesgo.tsx"
page.write_text(r'''import { useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../contexts/AuthContext'
import { formatMoney } from '../lib/utils'

type History = {
  loans: number
  activeLoans: number
  principal: number
  dueInstallments: number
  paidInstallments: number
  onTimePaid: number
  latePaid: number
  overdueInstallments: number
  overdueBalance: number
  payments: number
}

const emptyHistory: History = {
  loans: 0, activeLoans: 0, principal: 0, dueInstallments: 0,
  paidInstallments: 0, onTimePaid: 0, latePaid: 0,
  overdueInstallments: 0, overdueBalance: 0, payments: 0,
}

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
  const [history,setHistory]=useState<History>(emptyHistory)
  const [historyLoading,setHistoryLoading]=useState(false)

  async function load(){
    let c=supabase.from('clients').select('id,full_name,phone,portfolio_id').order('full_name')
    let r=supabase.from('risk_assessments').select('*').order('created_at',{ascending:false}).limit(50)
    if(carteraActiva!=='consolidado'){c=c.eq('portfolio_id',carteraActiva);r=r.eq('portfolio_id',carteraActiva)}
    const [cr,rr]=await Promise.all([c,r])
    if(cr.error||rr.error)setError(cr.error?.message||rr.error?.message||'Error')
    setClients(cr.data??[]);setRows(rr.data??[])
  }

  useEffect(()=>{void load()},[carteraActiva])

  useEffect(()=>{
    let live=true
    async function loadHistory(){
      if(!client){setHistory(emptyHistory);return}
      setHistoryLoading(true)
      setError('')
      const {data:loans,error:loanError}=await supabase
        .from('loans').select('id,principal,status').eq('client_id',client)
      if(loanError){if(live)setError(loanError.message);if(live)setHistoryLoading(false);return}
      const list=loans??[]
      if(!list.length){if(live){setHistory(emptyHistory);setHistoryLoading(false)}return}
      const ids=list.map(l=>l.id)
      const [ir,pr]=await Promise.all([
        supabase.from('installments').select('id,loan_id,due_on,amount_due,amount_paid').in('loan_id',ids),
        supabase.from('payments').select('installment_id,paid_on').in('loan_id',ids),
      ])
      if(ir.error||pr.error){if(live)setError(ir.error?.message||pr.error?.message||'No se pudo consultar el historial');if(live)setHistoryLoading(false);return}
      const today=new Date().toLocaleDateString('en-CA')
      const due=(ir.data??[]).filter(i=>i.due_on<=today)
      const paymentDates=new Map<string,string[]>()
      for(const p of pr.data??[]){
        if(!p.installment_id)continue
        const dates=paymentDates.get(p.installment_id)??[]
        dates.push(p.paid_on)
        paymentDates.set(p.installment_id,dates)
      }
      const paid=due.filter(i=>Number(i.amount_paid)>=Number(i.amount_due))
      const overdue=due.filter(i=>Number(i.amount_paid)<Number(i.amount_due)&&i.due_on<today)
      const onTime=paid.filter(i=>{
        const dates=paymentDates.get(i.id)??[]
        return dates.length>0&&dates.sort().at(-1)!>i.due_on
          ? false
          : dates.length>0
      })
      const late=paid.filter(i=>{
        const dates=paymentDates.get(i.id)??[]
        return dates.length>0&&dates.sort().at(-1)!>i.due_on
      })
      if(live)setHistory({
        loans:list.length,
        activeLoans:list.filter(l=>l.status==='active').length,
        principal:list.reduce((sum,l)=>sum+Number(l.principal||0),0),
        dueInstallments:due.length,
        paidInstallments:paid.length,
        onTimePaid:onTime.length,
        latePaid:late.length,
        overdueInstallments:overdue.length,
        overdueBalance:overdue.reduce((sum,i)=>sum+Math.max(0,Number(i.amount_due)-Number(i.amount_paid)),0),
        payments:(pr.data??[]).length,
      })
      if(live)setHistoryLoading(false)
    }
    void loadHistory()
    return()=>{live=false}
  },[client])

  const monthlyIncome=Number(income||0)
  const proposedMonthlyPayment=Number(daily||0)*22
  const available=monthlyIncome-Number(expenses||0)-Number(debt||0)-proposedMonthlyPayment
  const ratio=monthlyIncome>0?(Number(debt||0)+proposedMonthlyPayment)/monthlyIncome*100:0
  const score=Math.max(0,Math.min(100,Math.round(100-ratio*1.15-(available<=0?35:0))))
  const level=score>=75?'bajo':score>=55?'medio':score>=35?'alto':'critico'
  const onTimeRate=history.paidInstallments>0?history.onTimePaid/history.paidInstallments*100:null
  const selected=clients.find(c=>c.id===client)

  async function save(e:React.FormEvent){
    e.preventDefault();if(!usuario||!client||!isGerencia)return
    setSaving(true);setError('')
    const {error:e2}=await supabase.from('risk_assessments').insert({
      portfolio_id:selected.portfolio_id,client_id:client,assessed_by:usuario.id,
      monthly_income:Number(income),monthly_expenses:Number(expenses),existing_debt:Number(debt),
      proposed_daily_payment:Number(daily),available_income:available,debt_to_income:ratio,
      risk_score:score,risk_level:level,
      recommendation:level==='critico'?'no_recomendado':level==='alto'?'requiere_garantia':'continuar_revision',
      notes
    })
    if(e2)setError(e2.message);else{setIncome('');setExpenses('');setDebt('0');setDaily('');setNotes('');await load()}
    setSaving(false)
  }

  return <div className="px-4 py-5 space-y-4">
    <h1 className="text-xl font-bold text-[#0B1F3A]">Riesgo crediticio</h1>
    <p className="text-xs text-slate-500">Evaluación preliminar. El historial se muestra como evidencia independiente y no autoriza ni rechaza automáticamente un crédito.</p>
    {error&&<p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
    {isGerencia&&<form onSubmit={save} className="rounded-xl border bg-white p-4 space-y-3">
      <label className="block text-sm">Cliente
        <select required value={client} onChange={e=>setClient(e.target.value)} className="mt-1 w-full rounded-lg border p-2">
          <option value="">Seleccionar cliente</option>
          {clients.map(c=><option key={c.id} value={c.id}>{c.full_name} · {c.phone||''}</option>)}
        </select>
      </label>
      {client&&<div className="rounded-lg border bg-slate-50 p-3 space-y-2">
        <b className="text-sm">Historial real de cartera</b>
        {historyLoading?<p className="text-xs text-slate-500">Consultando créditos, cuotas y pagos…</p>:<>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div><span className="text-slate-500">Créditos</span><p className="font-semibold">{history.loans} · Activos {history.activeLoans}</p></div>
            <div><span className="text-slate-500">Capital histórico</span><p className="font-semibold">{formatMoney(history.principal)}</p></div>
            <div><span className="text-slate-500">Cuotas vencidas revisadas</span><p className="font-semibold">{history.dueInstallments}</p></div>
            <div><span className="text-slate-500">Pagos registrados</span><p className="font-semibold">{history.payments}</p></div>
            <div><span className="text-slate-500">Cuotas pagadas</span><p className="font-semibold">{history.paidInstallments}</p></div>
            <div><span className="text-slate-500">Pagadas a tiempo</span><p className="font-semibold">{onTimeRate===null?'Sin datos':onTimeRate.toFixed(1)+'%'}</p></div>
            <div><span className="text-slate-500">Cuotas pagadas tarde</span><p className="font-semibold">{history.latePaid}</p></div>
            <div><span className="text-slate-500">Cuotas vencidas pendientes</span><p className="font-semibold">{history.overdueInstallments}</p></div>
          </div>
          <div className="flex justify-between border-t pt-2 text-xs"><span>Saldo vencido estimado</span><b>{formatMoney(history.overdueBalance)}</b></div>
        </>}
      </div>}
      {[['Ingreso mensual','income',income,setIncome],['Gastos mensuales','expenses',expenses,setExpenses],['Deuda mensual existente','debt',debt,setDebt],['Cuota diaria propuesta','daily',daily,setDaily]].map(([label,name,value,setter]:any)=><label key={name} className="block text-sm">{label}<input type="number" min="0" step="0.01" required={name!=='debt'} value={value} onChange={e=>setter(e.target.value)} className="mt-1 w-full rounded-lg border p-2"/></label>)}
      <div className="rounded-lg bg-slate-50 p-3 text-sm">
        Pago propuesto mensual estimado (22 días de cobro): <b>{formatMoney(proposedMonthlyPayment)}</b><br/>
        Disponible después de gastos, deuda y nueva cuota: <b>{formatMoney(available)}</b><br/>
        Deuda mensual total / ingreso: <b>{ratio.toFixed(1)}%</b><br/>
        Puntaje de capacidad de pago: <b>{score}/100 · {level.toUpperCase()}</b>
        <p className="mt-2 text-xs text-slate-500">El puntaje se calcula con la capacidad mensual declarada. Los indicadores de historial se revisan por separado; no se combinan con una ponderación inventada.</p>
      </div>
      <textarea value={notes} onChange={e=>setNotes(e.target.value)} placeholder="Notas, comprobantes de ingresos y documentación pendiente" className="w-full rounded-lg border p-2 text-sm"/>
      <button disabled={saving||historyLoading} className="w-full rounded-xl bg-[#0B1F3A] p-3 font-semibold text-white">{saving?'Guardando…':'Guardar evaluación preliminar'}</button>
    </form>}
    <div className="rounded-xl border bg-white p-3">
      <h2 className="font-semibold">Evaluaciones recientes</h2>
      {rows.map(r=><div key={r.id} className="border-t py-2 text-sm"><b>{r.risk_level.toUpperCase()} · {r.risk_score}/100</b><p className="text-xs text-slate-500">{new Date(r.created_at).toLocaleString('es-MX')} · DTI {Number(r.debt_to_income).toFixed(1)}%</p></div>)}
    </div>
  </div>
}
''', encoding="utf-8")

print("Added real client loan, installment and payment history to preliminary risk review.")
