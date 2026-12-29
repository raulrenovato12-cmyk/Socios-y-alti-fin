import { useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../contexts/AuthContext'
import { Badge, Button, Card, EmptyState, Input, Spinner } from '../components/ui'
import { formatMoney } from '../lib/utils'

type Client={id:string;full_name:string;phone:string|null}
type Account={id:string;client_id:string;reference:string|null;original_amount:number;current_balance:number;overdue_amount:number;status:string}
type Row={id:string;client_id:string;status:string;promised_on?:string;promised_amount?:number;agreed_total?:number;weekly_amount?:number;installments_count?:number;starts_on?:string}
const today=()=>new Date().toLocaleDateString('en-CA')
const cash=(n:number)=>formatMoney(Number(n||0))

export default function PendientesSemanales(){
 const {usuario,isGerencia}=useAuth()
 const [clients,setClients]=useState<Client[]>([]),[accounts,setAccounts]=useState<Account[]>([])
 const [agreements,setAgreements]=useState<Row[]>([]),[payments,setPayments]=useState<any[]>([]),[promises,setPromises]=useState<Row[]>([])
 const [tab,setTab]=useState<'clientes'|'convenios'|'abonos'|'promesas'>('clientes')
 const [loading,setLoading]=useState(true),[saving,setSaving]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('')
 const [show,setShow]=useState(false)
 const [name,setName]=useState(''),[phone,setPhone]=useState(''),[address,setAddress]=useState(''),[creditor,setCreditor]=useState('')
 const [clientId,setClientId]=useState(''),[accountId,setAccountId]=useState(''),[original,setOriginal]=useState(''),[balance,setBalance]=useState(''),[overdue,setOverdue]=useState(''),[reference,setReference]=useState('')
 const [discount,setDiscount]=useState('0'),[weeks,setWeeks]=useState('8'),[weekly,setWeekly]=useState(''),[start,setStart]=useState(today())
 const [amount,setAmount]=useState(''),[paidOn,setPaidOn]=useState(today()),[method,setMethod]=useState('transferencia')
 const [promiseOn,setPromiseOn]=useState(today())
 async function load(){
  setLoading(true);setError('')
  const [c,a,g,p,pr]=await Promise.all([
   supabase.from('weekly_recovery_clients').select('id,full_name,phone').order('full_name'),
   supabase.from('weekly_recovery_accounts').select('id,client_id,reference,original_amount,current_balance,overdue_amount,status').order('created_at',{ascending:false}),
   supabase.from('weekly_recovery_agreements').select('id,client_id,status,agreed_total,weekly_amount,installments_count,starts_on').order('created_at',{ascending:false}),
   supabase.from('weekly_recovery_payments').select('id,client_id,amount,paid_on,method').order('paid_on',{ascending:false}).limit(50),
   supabase.from('weekly_recovery_promises').select('id,client_id,status,promised_on,promised_amount').order('promised_on'),
  ])
  const err=[c.error,a.error,g.error,p.error,pr.error].find(Boolean);if(err)setError(err.message)
  setClients(c.data??[]);setAccounts(a.data??[]);setAgreements(g.data??[]);setPayments(p.data??[]);setPromises(pr.data??[]);setLoading(false)
 }
 useEffect(()=>{void load()},[])
 const total=useMemo(()=>accounts.reduce((s,a)=>s+Number(a.current_balance||0),0),[accounts])
 const overdueTotal=useMemo(()=>accounts.reduce((s,a)=>s+Number(a.overdue_amount||0),0),[accounts])
 const recovered=useMemo(()=>payments.reduce((s,p)=>s+Number(p.amount||0),0),[payments])
 const clientName=(id:string)=>clients.find(c=>c.id===id)?.full_name||'Cliente'
 const begin=(next:string)=>{setShow(show?false:true);setError('');setNotice('');if(next==='client')setTab('clientes');else if(next==='agreement')setTab('convenios');else if(next==='payment')setTab('abonos');else setTab('promesas')}
 async function saveClient(e:React.FormEvent){
  e.preventDefault();if(!usuario)return;setSaving(true);setError('')
  const {error:e2}=await supabase.from('weekly_recovery_clients').insert({full_name:name.trim(),phone:phone.trim()||null,address:address.trim()||null,original_creditor:creditor.trim()||null,assigned_to:usuario.id,created_by:usuario.id})
  if(e2)setError(e2.message);else{setNotice('Cliente registrado.');setName('');setPhone('');setAddress('');setCreditor('');setShow(false);await load()}setSaving(false)
 }
 async function saveAccount(e:React.FormEvent){
  e.preventDefault();if(!usuario||!clientId)return;setSaving(true);setError('')
  const o=Number(original),b=Number(balance),v=Number(overdue||0)
  if(o<0||b<0||b>o||v<0||v>b){setError('Revisa los importes: el saldo no puede superar el adeudo original y la mora no puede superar el saldo.');setSaving(false);return}
  const {error:e2}=await supabase.from('weekly_recovery_accounts').insert({client_id:clientId,reference:reference||null,original_amount:o,current_balance:b,overdue_amount:v,status:v>0?'overdue':'active',created_by:usuario.id,original_terms:{creditor}})
  if(e2)setError(e2.message);else{setNotice('Adeudo guardado.');setShow(false);setOriginal('');setBalance('');setOverdue('');setReference('');await load()}setSaving(false)
 }
 async function saveAgreement(e:React.FormEvent){
  e.preventDefault();if(!usuario||!accountId)return;setSaving(true);setError('')
  const a=accounts.find(x=>x.id===accountId);if(!a){setSaving(false);return}
  const base=Number(a.current_balance),off=Number(discount),count=Math.max(1,Number(weeks)),per=Number(weekly),sum=base-off
  if(off<0||off>base||per<=0||per*count<sum){setError('El descuento debe estar dentro del saldo y los pagos semanales deben cubrir el total convenido.');setSaving(false);return}
  const {data,error:e2}=await supabase.from('weekly_recovery_agreements').insert({account_id:a.id,client_id:a.client_id,agreement_type:'weekly_restructure',base_balance:base,discount_amount:off,agreed_total:sum,weekly_amount:per,installments_count:count,starts_on:start,status:isGerencia?'active':'pending_approval',created_by:usuario.id}).select('id').single()
  if(e2)setError(e2.message);else if(data&&isGerencia){const rows=Array.from({length:count},(_,i)=>{const d=new Date(start+'T12:00:00');d.setDate(d.getDate()+i*7);return{agreement_id:data.id,client_id:a.client_id,due_on:d.toLocaleDateString('en-CA'),amount:i===count-1?sum-per*(count-1):per}});const {error:ie}=await supabase.from('weekly_recovery_installments').insert(rows);if(ie)setError(ie.message)}
  if(!e2){setNotice(isGerencia?'Convenio activo; calendario semanal generado.':'Convenio enviado a autorización de Gerencia.');setShow(false);await load()}setSaving(false)
 }
 async function approve(id:string){
  if(!isGerencia)return;const a=agreements.find(x=>x.id===id);if(!a)return;setSaving(true);setError('')
  const {error:e}=await supabase.from('weekly_recovery_agreements').update({status:'active',approved_by:usuario?.id}).eq('id',id)
  if(e)setError(e.message);else{const count=Number(a.installments_count),sum=Number(a.agreed_total),per=Number(a.weekly_amount);const rows=Array.from({length:count},(_,i)=>{const d=new Date(String(a.starts_on)+'T12:00:00');d.setDate(d.getDate()+i*7);return{agreement_id:id,client_id:a.client_id,due_on:d.toLocaleDateString('en-CA'),amount:i===count-1?sum-per*(count-1):per}});const {error:ie}=await supabase.from('weekly_recovery_installments').insert(rows);if(ie)setError(ie.message);else setNotice('Convenio autorizado y calendario generado.');await load()}setSaving(false)
 }
 async function savePayment(e:React.FormEvent){
  e.preventDefault();if(!usuario||!accountId)return;setSaving(true);setError('')
  const a=accounts.find(x=>x.id===accountId),n=Number(amount);if(!a||n<=0||n>Number(a.current_balance)){setError('El abono debe ser mayor a cero y no superar el saldo.');setSaving(false);return}
  const {error:e2}=await supabase.from('weekly_recovery_payments').insert({client_id:a.client_id,account_id:a.id,paid_on:paidOn,amount:n,method,recorded_by:usuario.id})
  if(e2)setError(e2.message);else{const next=Number(a.current_balance)-n;const {error:ue}=await supabase.from('weekly_recovery_accounts').update({current_balance:next,overdue_amount:Math.min(Number(a.overdue_amount),next),status:next===0?'settled':a.status}).eq('id',a.id);if(ue)setError('Pago guardado; no se pudo actualizar el saldo: '+ue.message);else setNotice('Abono registrado y saldo actualizado.');setShow(false);setAmount('');await load()}setSaving(false)
 }
 async function savePromise(e:React.FormEvent){
  e.preventDefault();if(!usuario||!accountId)return;setSaving(true);setError('');const a=accounts.find(x=>x.id===accountId)
  const {error:e2}=await supabase.from('weekly_recovery_promises').insert({client_id:a?.client_id,account_id:accountId,promised_on:promiseOn,promised_amount:Number(amount),created_by:usuario.id})
  if(e2)setError(e2.message);else{setNotice('Promesa programada.');setShow(false);setAmount('');await load()}setSaving(false)
 }
 const tabs=[['clientes','Clientes'],['convenios','Convenios'],['abonos','Abonos'],['promesas','Promesas']] as const
 return <div className="px-4 py-5 space-y-4">
  <div><p className="text-xs font-semibold uppercase tracking-wide text-[#C8A24A]">Cartera independiente</p><h1 className="text-xl font-bold text-[#0B1F3A]">Pendientes Semanales</h1><p className="text-xs text-slate-500">Recuperación, reestructuras y seguimiento de pagos.</p></div>
  <div className="grid grid-cols-2 gap-2">{[['Clientes',clients.length],['Saldo pendiente',cash(total)],['Adeudo vencido',cash(overdueTotal)],['Recuperado reciente',cash(recovered)]].map(([k,v])=><Card key={String(k)} className="p-3"><p className="text-xs text-slate-500">{k}</p><p className="text-lg font-bold">{v}</p></Card>)}</div>
  <div className="grid grid-cols-4 gap-1 rounded-xl bg-slate-100 p-1">{tabs.map(([k,label])=><button key={k} onClick={()=>{setTab(k);setShow(false);setError('');setNotice('')}} className={`rounded-lg px-1 py-2 text-[11px] font-semibold ${tab===k?'bg-white text-[#0B1F3A] shadow-sm':'text-slate-500'}`}>{label}</button>)}</div>
  {error&&<p className="rounded-xl bg-red-50 p-3 text-xs text-red-700">{error}</p>}{notice&&<p className="rounded-xl bg-emerald-50 p-3 text-xs text-emerald-700">{notice}</p>}
  {loading?<div className="flex justify-center py-12"><Spinner/></div>:<>
   {tab==='clientes'&&<><div className="flex gap-2"><Button size="sm" variant="gold" onClick={()=>begin('client')}>Nuevo cliente</Button><Button size="sm" variant="secondary" onClick={()=>begin('account')}>Agregar adeudo</Button></div>
    {show&&<Card className="p-3"><form onSubmit={name||phone?saveClient:saveAccount} className="space-y-2"><h2 className="font-semibold">{name||phone?'Alta de cliente':'Registrar adeudo'}</h2>{name||phone?<><Input label="Nombre completo" value={name} onChange={e=>setName(e.target.value)} required/><Input label="Teléfono" value={phone} onChange={e=>setPhone(e.target.value)}/><Input label="Domicilio" value={address} onChange={e=>setAddress(e.target.value)}/><Input label="Acreedor original" value={creditor} onChange={e=>setCreditor(e.target.value)}/></>:<><label className="block text-xs">Cliente<select required value={clientId} onChange={e=>setClientId(e.target.value)} className="mt-1 w-full rounded-xl border p-3 text-sm"><option value="">Seleccionar</option>{clients.map(c=><option key={c.id} value={c.id}>{c.full_name}</option>)}</select></label><Input label="Referencia" value={reference} onChange={e=>setReference(e.target.value)}/><Input label="Adeudo original" type="number" min="0" step="0.01" value={original} onChange={e=>setOriginal(e.target.value)} required/><Input label="Saldo actual" type="number" min="0" step="0.01" value={balance} onChange={e=>setBalance(e.target.value)} required/><Input label="Monto vencido" type="number" min="0" step="0.01" value={overdue} onChange={e=>setOverdue(e.target.value)}/></>}<div className="flex gap-2"><Button type="submit" variant="gold" disabled={saving}>Guardar</Button><Button type="button" variant="secondary" onClick={()=>setShow(false)}>Cancelar</Button></div></form></Card>}
    {clients.length===0?<EmptyState title="Sin clientes" description="Registra la primera cuenta de recuperación."/>:<div className="space-y-2">{clients.map(c=><Card key={c.id} className="p-3"><div className="flex justify-between"><b className="text-sm">{c.full_name}</b><Badge color="gray">{accounts.filter(a=>a.client_id===c.id).length} cuenta(s)</Badge></div><p className="text-xs text-slate-500">{c.phone||'Sin teléfono'}</p>{accounts.filter(a=>a.client_id===c.id).map(a=><div key={a.id} className="flex justify-between border-t mt-2 pt-2 text-xs"><span>{a.reference||'Adeudo'} · {a.status}</span><b>{cash(Number(a.current_balance))}</b></div>)}</Card>)}</div>}</>}
   {tab==='convenios'&&<><Button size="sm" variant="gold" onClick={()=>{setShow(!show);setError('')}}>Cotizar convenio semanal</Button>{show&&<Card className="p-3"><form onSubmit={saveAgreement} className="space-y-2"><label className="block text-xs">Cuenta<select required value={accountId} onChange={e=>setAccountId(e.target.value)} className="mt-1 w-full rounded-xl border p-3 text-sm"><option value="">Seleccionar</option>{accounts.filter(a=>a.status!=='settled').map(a=><option key={a.id} value={a.id}>{clientName(a.client_id)} · {cash(Number(a.current_balance))}</option>)}</select></label><Input label="Descuento propuesto" type="number" min="0" step="0.01" value={discount} onChange={e=>setDiscount(e.target.value)}/><Input label="Número de semanas" type="number" min="1" value={weeks} onChange={e=>setWeeks(e.target.value)}/><Input label="Pago semanal" type="number" min="0.01" step="0.01" value={weekly} onChange={e=>setWeekly(e.target.value)} required/><Input label="Primer pago" type="date" value={start} onChange={e=>setStart(e.target.value)}/><Button type="submit" variant="gold" disabled={saving}>Guardar convenio</Button></form></Card>}{agreements.length===0?<EmptyState title="Sin convenios"/>:<div className="space-y-2">{agreements.map(a=><Card key={a.id} className="p-3"><div className="flex justify-between"><b className="text-sm">{clientName(a.client_id)}</b><Badge color={a.status==='active'?'green':a.status==='pending_approval'?'gold':'gray'}>{a.status==='pending_approval'?'Por autorizar':a.status}</Badge></div><p className="text-xs text-slate-500">{a.installments_count} semanas desde {a.starts_on}</p><div className="flex justify-between text-sm"><span>{cash(Number(a.weekly_amount))}/semana</span><b>{cash(Number(a.agreed_total))}</b></div>{isGerencia&&a.status==='pending_approval'&&<Button size="sm" className="mt-2 w-full" variant="gold" onClick={()=>void approve(a.id)} disabled={saving}>Autorizar y generar calendario</Button>}</Card>)}</div>}</>}
   {tab==='abonos'&&<><Button size="sm" variant="gold" onClick={()=>{setShow(!show);setError('')}}>Registrar abono</Button>{show&&<Card className="p-3"><form onSubmit={savePayment} className="space-y-2"><label className="block text-xs">Cuenta<select required value={accountId} onChange={e=>setAccountId(e.target.value)} className="mt-1 w-full rounded-xl border p-3 text-sm"><option value="">Seleccionar</option>{accounts.filter(a=>a.status!=='settled').map(a=><option key={a.id} value={a.id}>{clientName(a.client_id)} · {cash(Number(a.current_balance))}</option>)}</select></label><Input label="Monto" type="number" min="0.01" step="0.01" value={amount} onChange={e=>setAmount(e.target.value)} required/><Input label="Fecha" type="date" value={paidOn} onChange={e=>setPaidOn(e.target.value)}/><label className="block text-xs">Método<select value={method} onChange={e=>setMethod(e.target.value)} className="mt-1 w-full rounded-xl border p-3 text-sm"><option value="transferencia">Transferencia</option><option value="efectivo">Efectivo</option><option value="deposito">Depósito</option></select></label><Button type="submit" variant="gold" disabled={saving}>Guardar abono</Button></form></Card>}{payments.length===0?<EmptyState title="Sin abonos"/>:<div className="space-y-2">{payments.map(p=><Card key={p.id} className="p-3 flex justify-between"><div><b className="text-sm">{clientName(p.client_id)}</b><p className="text-xs text-slate-500">{p.paid_on} · {p.method||'Sin método'}</p></div><b>{cash(Number(p.amount))}</b></Card>)}</div>}</>}
   {tab==='promesas'&&<><Button size="sm" variant="gold" onClick={()=>{setShow(!show);setError('')}}>Programar promesa</Button>{show&&<Card className="p-3"><form onSubmit={savePromise} className="space-y-2"><label className="block text-xs">Cuenta<select required value={accountId} onChange={e=>setAccountId(e.target.value)} className="mt-1 w-full rounded-xl border p-3 text-sm"><option value="">Seleccionar</option>{accounts.filter(a=>a.status!=='settled').map(a=><option key={a.id} value={a.id}>{clientName(a.client_id)}</option>)}</select></label><Input label="Fecha prometida" type="date" value={promiseOn} onChange={e=>setPromiseOn(e.target.value)}/><Input label="Monto prometido" type="number" min="0.01" step="0.01" value={amount} onChange={e=>setAmount(e.target.value)} required/><Button type="submit" variant="gold" disabled={saving}>Guardar promesa</Button></form></Card>}{promises.length===0?<EmptyState title="Sin promesas"/>:<div className="space-y-2">{promises.map(p=><Card key={p.id} className="p-3 flex justify-between"><div><b className="text-sm">{clientName(p.client_id)}</b><p className="text-xs text-slate-500">{p.promised_on} · {p.status}</p></div><b>{cash(Number(p.promised_amount))}</b></Card>)}</div>}</>}
  </>}
  <p className="text-[10px] text-slate-400">Información aislada de ALIANTA Nueva y Socios Más. Los asesores solo consultan y operan clientes asignados.</p>
 </div>
}
