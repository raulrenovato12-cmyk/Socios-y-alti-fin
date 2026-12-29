from pathlib import Path
project = next(Path('extracted').rglob('package.json')).parent
path = project / 'src/pages/PendientesSemanales.tsx'
s = path.read_text(encoding='utf-8')
s = s.replace('type Row={id:string;client_id:string;status:string;', 'type Row={id:string;client_id:string;status?:string;')
s = s.replace("useState<'clientes'|'convenios'|'abonos'|'promesas'>('clientes')", "useState<'clientes'|'convenios'|'abonos'|'promesas'|'agenda'>('clientes')")
s = s.replace(
 "type Row={id:string;client_id:string;status?:string;promised_on?:string;promised_amount?:number;agreed_total?:number;weekly_amount?:number;installments_count?:number;starts_on?:string}",
 "type Row={id:string;client_id:string;status?:string;promised_on?:string;promised_amount?:number;agreed_total?:number;weekly_amount?:number;installments_count?:number;starts_on?:string;due_on?:string;amount?:number;scheduled_for?:string;completed_at?:string|null;outcome?:string;notes?:string;assigned_to?:string|null}"
)
s = s.replace(
 "const [agreements,setAgreements]=useState<Row[]>([]),[payments,setPayments]=useState<any[]>([]),[promises,setPromises]=useState<Row[]>([])",
 "const [agreements,setAgreements]=useState<Row[]>([]),[payments,setPayments]=useState<any[]>([]),[promises,setPromises]=useState<Row[]>([]),[visits,setVisits]=useState<Row[]>([]),[installments,setInstallments]=useState<Row[]>([])"
)
s = s.replace("const [c,a,g,p,pr,tm]=await Promise.all([", "const [c,a,g,p,pr,tm,v,ins]=await Promise.all([")
needle = "supabase.from('team_members').select('auth_user_id,full_name,role,active').eq('active',true).eq('role','asesor').not('auth_user_id','is',null).order('full_name'),"
if needle not in s: raise SystemExit('Advisor query not found for agenda insertion.')
if "from('weekly_recovery_visits')" not in s:
 s=s.replace(needle,needle+chr(10)+"   supabase.from('weekly_recovery_visits').select('id,client_id,account_id,scheduled_for,completed_at,outcome,notes,assigned_to').order('scheduled_for'),"+chr(10)+"   supabase.from('weekly_recovery_installments').select('id,client_id,agreement_id,due_on,amount,status').order('due_on'),")
s=s.replace(
 "setAdvisors((tm.data??[]).filter(x=>x.auth_user_id));setLoading(false)",
 "setAdvisors((tm.data??[]).filter(x=>x.auth_user_id));setVisits(v.data??[]);setInstallments(ins.data??[]);setLoading(false)"
)
anchor = " const [promiseOn,setPromiseOn]=useState(today())"
if anchor in s and "const [visitAt,setVisitAt]" not in s:
 s=s.replace(anchor,anchor+chr(10)+" const [visitAccountId,setVisitAccountId]=useState(''),[visitAt,setVisitAt]=useState(today()+'T09:00'),[visitNotes,setVisitNotes]=useState('')")
anchor = " async function savePromise(e:React.FormEvent){"
addition = """ async function saveVisit(e:React.FormEvent){
  e.preventDefault();if(!usuario||!visitAccountId)return;setSaving(true);setError('')
  const a=accounts.find(x=>x.id===visitAccountId),c=clients.find(x=>x.id===a?.client_id)
  const {error:e2}=await supabase.from('weekly_recovery_visits').insert({client_id:a?.client_id,account_id:visitAccountId,scheduled_for:new Date(visitAt).toISOString(),assigned_to:c?.assigned_to||usuario.id,notes:visitNotes||null,created_by:usuario.id})
  if(e2)setError(e2.message);else{setNotice('Visita programada.');setVisitNotes('');setShow(false);await load()}setSaving(false)
 }
 async function completeVisit(id:string){
  if(!usuario)return;setSaving(true);setError('')
  const {error:e}=await supabase.from('weekly_recovery_visits').update({completed_at:new Date().toISOString(),outcome:'completed'}).eq('id',id)
  if(e)setError(e.message);else{setNotice('Visita marcada como realizada.');await load()}setSaving(false)
 }
"""
if anchor not in s: raise SystemExit('savePromise anchor not found')
s=s.replace(anchor,addition+anchor)
s=s.replace("const tabs=[['clientes','Clientes'],['convenios','Convenios'],['abonos','Abonos'],['promesas','Promesas']] as const","const tabs=[['clientes','Clientes'],['convenios','Convenios'],['abonos','Abonos'],['promesas','Promesas'],['agenda','Agenda']] as const")
s=s.replace('className="grid grid-cols-4 gap-1 rounded-xl bg-slate-100 p-1"','className="grid grid-cols-5 gap-1 rounded-xl bg-slate-100 p-1"')
marker = "  </>}"
agenda = """   {tab==='agenda'&&<><Button size="sm" variant="gold" onClick={()=>{setShow(!show);setError('')}}>Programar visita</Button>{show&&<Card className="p-3"><form onSubmit={saveVisit} className="space-y-2"><label className="block text-xs">Cuenta<select required value={visitAccountId} onChange={e=>setVisitAccountId(e.target.value)} className="mt-1 w-full rounded-xl border p-3 text-sm"><option value="">Seleccionar</option>{accounts.filter(a=>a.status!=='settled').map(a=><option key={a.id} value={a.id}>{clientName(a.client_id)} · {cash(Number(a.current_balance))}</option>)}</select></label><Input label="Fecha y hora" type="datetime-local" value={visitAt} onChange={e=>setVisitAt(e.target.value)} required/><Input label="Notas" value={visitNotes} onChange={e=>setVisitNotes(e.target.value)}/><Button type="submit" variant="gold" disabled={saving}>Guardar visita</Button></form></Card>}<h3 className="text-sm font-semibold">Visitas programadas</h3>{visits.length===0?<EmptyState title="Sin visitas"/>:<div className="space-y-2">{visits.map(v=><Card key={v.id} className="p-3"><div className="flex justify-between"><b className="text-sm">{clientName(v.client_id)}</b><Badge color={v.completed_at?'green':'gold'}>{v.completed_at?'Realizada':'Pendiente'}</Badge></div><p className="text-xs text-slate-500">{new Date(String(v.scheduled_for)).toLocaleString('es-MX')} · {v.notes||'Sin notas'}</p>{!v.completed_at&&<Button size="sm" variant="secondary" className="mt-2" onClick={()=>void completeVisit(v.id)} disabled={saving}>Marcar realizada</Button>}</Card>)}</div>}<h3 className="pt-2 text-sm font-semibold">Calendario de convenios</h3>{installments.length===0?<EmptyState title="Sin pagos semanales programados"/>:<div className="space-y-2">{installments.map(i=><Card key={i.id} className="flex justify-between p-3"><div><b className="text-sm">{clientName(i.client_id)}</b><p className="text-xs text-slate-500">{i.due_on} · {i.status}</p></div><b>{cash(Number(i.amount))}</b></Card>)}</div>}</>}
"""
if marker not in s: raise SystemExit('main content close marker not found')
s=s.replace(marker,agenda+marker,1)
path.write_text(s,encoding='utf-8')
print('Weekly visit agenda and installment calendar applied.')
