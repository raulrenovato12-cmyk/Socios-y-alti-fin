from pathlib import Path

project = next(Path('extracted').rglob('package.json')).parent
path = project / 'src/pages/PendientesSemanales.tsx'
s = path.read_text(encoding='utf-8')

# Load the complete agreement terms used by the printable agreement.
s = s.replace(
    "type Row={id:string;client_id:string;status?:string;",
    "type Row={id:string;client_id:string;base_balance?:number;discount_amount?:number;status?:string;"
)
s = s.replace(
    "select('id,client_id,status,agreed_total,weekly_amount,installments_count,starts_on')",
    "select('id,client_id,status,base_balance,discount_amount,agreed_total,weekly_amount,installments_count,starts_on')"
)

anchor = "const cash=(n:number)=>formatMoney(Number(n||0))"
addition = """const cash=(n:number)=>formatMoney(Number(n||0))
const safeHtml=(value:unknown)=>String(value??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;').replace(/'/g,'&#39;')
function printRecoveryDocument(title:string,content:string){
 const w=window.open('','_blank')
 if(!w){alert('Permite las ventanas emergentes para generar el documento.');return}
 w.document.write('<!doctype html><html lang="es"><head><meta charset="utf-8"><title>'+safeHtml(title)+'</title><style>body{font-family:Arial,sans-serif;color:#172033;margin:36px}h1{color:#0B1F3A;font-size:22px}h2{font-size:15px;margin-top:24px}p{line-height:1.5}.line{border-bottom:1px solid #cbd5e1;padding:10px 0}.muted{color:#64748b;font-size:11px}.amount{font-size:24px;font-weight:700;color:#0B1F3A}.sign{display:flex;gap:50px;margin-top:70px}.sign div{flex:1;border-top:1px solid #64748b;padding-top:8px;text-align:center;font-size:12px}@media print{body{margin:18mm}button{display:none}}</style></head><body>'+content+'<p class="muted">Documento interno de seguimiento · Pendientes Semanales · Generado '+new Date().toLocaleString('es-MX')+'</p><script>window.onload=()=>setTimeout(()=>window.print(),300)<\\/script></body></html>')
 w.document.close()
}
"""
if anchor not in s: raise SystemExit('cash helper anchor not found')
s = s.replace(anchor, addition, 1)

anchor = " async function savePromise(e:React.FormEvent){"
if anchor not in s: raise SystemExit('savePromise anchor not found')
# Add helpers before savePromise so they share state and loaded records.
addition = """ function printAgreement(a:Row){
  const rows='<h1>Convenio de recuperación semanal</h1><p><b>Cliente:</b> '+safeHtml(clientName(a.client_id))+'</p><p><b>Fecha de inicio:</b> '+safeHtml(a.starts_on||'')+'</p><div class="line">Saldo base: <b>'+cash(Number(a.base_balance||0))+'</b></div><div class="line">Descuento autorizado: <b>'+cash(Number(a.discount_amount||0))+'</b></div><div class="line">Total convenido: <b class="amount">'+cash(Number(a.agreed_total||0))+'</b></div><div class="line">Pago semanal: <b>'+cash(Number(a.weekly_amount||0))+'</b></div><div class="line">Número de pagos: <b>'+safeHtml(a.installments_count||0)+'</b></div><div class="line">Estatus: <b>'+safeHtml(a.status==='pending_approval'?'Pendiente de autorización':a.status)+'</b></div><p>El presente documento resume la propuesta registrada en el sistema. Cuando el convenio esté pendiente, no representa autorización ni sustituye la firma de las partes.</p><div class="sign"><div>Cliente</div><div>Representante de cobranza</div></div>'
  printRecoveryDocument('Convenio semanal',rows)
 }
 function printReceipt(p:any){
  const body='<h1>Comprobante interno de abono</h1><p><b>Folio:</b> PS-'+safeHtml(String(p.id||'').slice(0,8).toUpperCase())+'</p><p><b>Cliente:</b> '+safeHtml(clientName(p.client_id))+'</p><p><b>Fecha de pago:</b> '+safeHtml(p.paid_on||'')+'</p><p><b>Método:</b> '+safeHtml(p.method||'No especificado')+'</p><p><b>Referencia:</b> '+safeHtml(p.reference||'No registrada')+'</p><p class="amount">'+cash(Number(p.amount||0))+'</p><div class="sign"><div>Recibió</div><div>Cliente</div></div><p class="muted">Este comprobante acredita el registro interno del abono en Pendientes Semanales; no es un CFDI ni sustituye el comprobante bancario.</p>'
  printRecoveryDocument('Comprobante de abono',body)
 }
 async function updatePromise(id:string,status:string){
  if(!usuario)return;setSaving(true);setError('')
  const {error:e}=await supabase.from('weekly_recovery_promises').update({status}).eq('id',id)
  if(e)setError(e.message);else{setNotice(status==='fulfilled'?'Promesa marcada como cumplida.':status==='broken'?'Promesa marcada como incumplida.':'Promesa reabierta.');await load()}setSaving(false)
 }
"""
s = s.replace(anchor, addition + anchor, 1)

s = s.replace(
 "  <div className=\"grid grid-cols-2 gap-2\">{[['Clientes',clients.length],['Saldo pendiente',cash(total)],['Adeudo vencido',cash(overdueTotal)],['Recuperado reciente',cash(recovered)]].map(([k,v])=><Card key={String(k)} className=\"p-3\"><p className=\"text-xs text-slate-500\">{k}</p><p className=\"text-lg font-bold\">{v}</p></Card>)}</div>",
 "  <div className=\"grid grid-cols-2 sm:grid-cols-3 gap-2\">{[['Clientes',clients.length],['Saldo pendiente',cash(total)],['Adeudo vencido',cash(overdueTotal)],['Recuperado (últimos 50)',cash(recovered)],['Convenios activos',agreements.filter(a=>a.status==='active').length],['Promesas incumplidas',promises.filter(p=>p.status==='broken').length],['Visitas pendientes',visits.filter(v=>!v.completed_at).length]].map(([k,v])=><Card key={String(k)} className=\"p-3\"><p className=\"text-xs text-slate-500\">{k}</p><p className=\"text-lg font-bold\">{v}</p></Card>)}</div>",
 1
)

old = "{isGerencia&&a.status==='pending_approval'&&<Button size=\"sm\" className=\"mt-2 w-full\" variant=\"gold\" onClick={()=>void approve(a.id)} disabled={saving}>Autorizar y generar calendario</Button>}"
new = old + "<Button size=\"sm\" className=\"mt-2 w-full\" variant=\"secondary\" onClick={()=>printAgreement(a)}>Imprimir / Guardar convenio en PDF</Button>"
if old not in s: raise SystemExit('agreement approval button anchor not found')
s = s.replace(old, new, 1)

old = """{payments.map(p=><Card key={p.id} className="p-3 flex justify-between"><div><b className="text-sm">{clientName(p.client_id)}</b><p className="text-xs text-slate-500">{p.paid_on} · {p.method||'Sin método'}</p></div><b>{cash(Number(p.amount))}</b></Card>)}"""
new = """{payments.map(p=><Card key={p.id} className="p-3"><div className="flex justify-between gap-2"><div><b className="text-sm">{clientName(p.client_id)}</b><p className="text-xs text-slate-500">{p.paid_on} · {p.method||'Sin método'}</p><p className="text-[10px] text-slate-400">Folio PS-{String(p.id).slice(0,8).toUpperCase()}</p></div><b>{cash(Number(p.amount))}</b></div><Button size="sm" variant="secondary" className="mt-2 w-full" onClick={()=>printReceipt(p)}>Imprimir comprobante / Guardar PDF</Button></Card>)}"""
if old not in s: raise SystemExit('payment card anchor not found')
s = s.replace(old, new, 1)

old = """{promises.map(p=><Card key={p.id} className="p-3 flex justify-between"><div><b className="text-sm">{clientName(p.client_id)}</b><p className="text-xs text-slate-500">{p.promised_on} · {p.status}</p></div><b>{cash(Number(p.promised_amount))}</b></Card>)}"""
new = """{promises.map(p=><Card key={p.id} className="p-3"><div className="flex justify-between gap-2"><div><b className="text-sm">{clientName(p.client_id)}</b><p className="text-xs text-slate-500">{p.promised_on} · {p.status==='fulfilled'?'Cumplida':p.status==='broken'?'Incumplida':'Pendiente'}</p></div><b>{cash(Number(p.promised_amount))}</b></div><div className="mt-2 flex flex-wrap gap-2">{p.status!=='fulfilled'&&<Button size="sm" variant="secondary" onClick={()=>void updatePromise(p.id,'fulfilled')} disabled={saving}>Cumplida</Button>}{p.status!=='broken'&&<Button size="sm" variant="secondary" onClick={()=>void updatePromise(p.id,'broken')} disabled={saving}>Incumplida</Button>}{p.status!=='pending'&&<Button size="sm" variant="secondary" onClick={()=>void updatePromise(p.id,'pending')} disabled={saving}>Reabrir</Button>}</div></Card>)}"""
if old not in s: raise SystemExit('promise card anchor not found')
s = s.replace(old, new, 1)

path.write_text(s, encoding='utf-8')
print('Pendientes Semanales: printable agreements/receipts, promise outcome controls and recovery KPIs applied.')
