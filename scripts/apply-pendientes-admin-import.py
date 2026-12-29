from pathlib import Path

project = next(Path('extracted').rglob('package.json')).parent
path = project / 'src/pages/PendientesSemanales.tsx'
s = path.read_text(encoding='utf-8')

s = s.replace(
    "type Client={id:string;full_name:string;phone:string|null}",
    "type Client={id:string;full_name:string;phone:string|null;assigned_to:string|null}"
)
s = s.replace(
    "const cash=(n:number)=>formatMoney(Number(n||0))",
    """const cash=(n:number)=>formatMoney(Number(n||0))
function csvRecords(input:string):string[][]{
 const first=input.split(/\\r?\\n/,1)[0]||''
 const delimiter=(first.match(/;/g)||[]).length>(first.match(/,/g)||[]).length?';':','
 const rows:string[][]=[];let row:string[]=[],field='',quoted=false
 for(let i=0;i<input.length;i++){
  const ch=input[i]
  if(ch==='"'&&quoted&&input[i+1]==='"'){field+='"';i++}
  else if(ch==='"')quoted=!quoted
  else if(ch===delimiter&&!quoted){row.push(field.trim());field=''}
  else if((ch==='\\\\n'||ch==='\\\\r')&&!quoted){if(ch==='\\\\r'&&input[i+1]==='\\\\n')i++;row.push(field.trim());if(row.some(v=>v!==''))rows.push(row);row=[];field=''}
  else field+=ch
 }
 row.push(field.trim());if(row.some(v=>v!==''))rows.push(row)
 return rows
}
function csvDate(v:string):string|null{
 if(!v)return null
 if(/^\\\\d{4}-\\\\d{2}-\\\\d{2}$/.test(v))return v
 const m=v.match(/^(\\\\d{1,2})[\\\\/-](\\\\d{1,2})[\\\\/-](\\\\d{4})$/)
 return m?m[3]+'-'+m[2].padStart(2,'0')+'-'+m[1].padStart(2,'0'):null
}"""
)
s = s.replace(
    "const [show,setShow]=useState(false)",
    """const [show,setShow]=useState(false)
 const [advisors,setAdvisors]=useState<{auth_user_id:string;full_name:string}[]>([])
 const [importFile,setImportFile]=useState<File|null>(null),[importRows,setImportRows]=useState<any[]>([]),[importErrors,setImportErrors]=useState<string[]>([]),[importAdvisor,setImportAdvisor]=useState(''),[importing,setImporting]=useState(false)"""
)
s = s.replace(
    "const [c,a,g,p,pr]=await Promise.all([",
    "const [c,a,g,p,pr,tm]=await Promise.all(["
)
s = s.replace(
    "supabase.from('weekly_recovery_promises').select('id,client_id,status,promised_on,promised_amount').order('promised_on'),\\n  ])",
    "supabase.from('weekly_recovery_promises').select('id,client_id,status,promised_on,promised_amount').order('promised_on'),\\n   supabase.from('team_members').select('auth_user_id,full_name,role,active').eq('active',true).eq('role','asesor').not('auth_user_id','is',null).order('full_name'),\\n  ])"
)
s = s.replace(
    "setClients(c.data??[]);setAccounts(a.data??[]);setAgreements(g.data??[]);setPayments(p.data??[]);setPromises(pr.data??[]);setLoading(false)",
    "setClients(c.data??[]);setAccounts(a.data??[]);setAgreements(g.data??[]);setPayments(p.data??[]);setPromises(pr.data??[]);setAdvisors((tm.data??[]).filter(x=>x.auth_user_id));setLoading(false)"
)
anchor = " const clientName=(id:string)=>clients.find(c=>c.id===id)?.full_name||'Cliente'"
addition = """ const clientName=(id:string)=>clients.find(c=>c.id===id)?.full_name||'Cliente'
 async function assignClient(clientId:string,assignedTo:string){
  if(!isGerencia)return;setSaving(true);setError('')
  const {error:e}=await supabase.from('weekly_recovery_clients').update({assigned_to:assignedTo||null}).eq('id',clientId)
  if(e)setError(e.message);else{setNotice('Asignación actualizada.');await load()}setSaving(false)
 }
 async function readImportFile(file:File){
  setImportFile(file);setImportRows([]);setImportErrors([])
  const records=csvRecords(await file.text());if(records.length<2){setImportErrors(['El archivo debe incluir encabezados y al menos un registro.']);return}
  const headers=records[0].map(h=>h.toLowerCase().normalize('NFD').replace(/[\\\\u0300-\\\\u036f]/g,'').trim())
  const aliases:{[key:string]:string[]}={name:['nombre','nombre_completo','full_name'],phone:['telefono','celular','phone'],address:['domicilio','direccion','address'],creditor:['acreedor','acreedor_original','original_creditor'],reference:['referencia','folio','reference'],original:['adeudo_original','monto_original','original_amount'],balance:['saldo_actual','saldo','current_balance'],overdue:['monto_vencido','vencido','overdue_amount'],opened:['fecha_origen','fecha_apertura','original_opened_on'],mora:['fecha_mora','mora_desde','mora_since'],notes:['notas','observaciones','notes']}
  const index=(key:string)=>headers.findIndex(h=>aliases[key].includes(h))
  const required=['name','original','balance'];const missing=required.filter(k=>index(k)<0)
  if(missing.length){setImportErrors(['Faltan encabezados obligatorios: nombre, adeudo_original y saldo_actual.']);return}
  const errors:string[]=[],valid:any[]=[]
  records.slice(1).forEach((r,i)=>{
   const get=(k:string)=>{const n=index(k);return n<0?'':(r[n]||'').trim()}
   const original=Number(get('original')),balance=Number(get('balance')),overdue=Number(get('overdue')||'0')
   const name=get('name'),opened=csvDate(get('opened')),mora=csvDate(get('mora'))
   if(!name||!Number.isFinite(original)||!Number.isFinite(balance)||!Number.isFinite(overdue)||original<0||balance<0||balance>original||overdue<0||overdue>balance){errors.push('Fila '+(i+2)+': nombre o importes inválidos.');return}
   if(get('opened')&&!opened||get('mora')&&!mora){errors.push('Fila '+(i+2)+': fecha inválida; usa AAAA-MM-DD o DD/MM/AAAA.');return}
   valid.push({full_name:name,phone:get('phone'),address:get('address'),creditor:get('creditor'),reference:get('reference'),original_amount:original,current_balance:balance,overdue_amount:overdue,original_opened_on:opened,mora_since:mora,notes:get('notes')})
  })
  setImportRows(valid);setImportErrors(errors)
 }
 async function importCsv(){
  if(!isGerencia||!usuario||!importFile||!importRows.length)return
  setImporting(true);setError('');setNotice('')
  const {data:batch,error:be}=await supabase.from('weekly_recovery_import_batches').insert({source_file:importFile.name,total_rows:importRows.length,created_by:usuario.id}).select('id').single()
  if(be||!batch){setError(be?.message||'No se pudo crear el registro de importación.');setImporting(false);return}
  let imported=0,skipped=0;const errors=[...importErrors],seen=new Set<string>()
  for(let i=0;i<importRows.length;i++){
   const r=importRows[i],key=(r.full_name+'|'+(r.phone||'')).toLocaleLowerCase()
   if(seen.has(key)||clients.some(c=>c.full_name.toLocaleLowerCase()===r.full_name.toLocaleLowerCase()&&((r.phone&&c.phone===r.phone)||(!r.phone&&!c.phone)))){skipped++;continue}
   seen.add(key)
   const {error:e}=await supabase.rpc('import_weekly_recovery_row',{p_batch_id:batch.id,p_full_name:r.full_name,p_phone:r.phone||null,p_address:r.address||null,p_creditor:r.creditor||null,p_reference:r.reference||null,p_original_amount:r.original_amount,p_current_balance:r.current_balance,p_overdue_amount:r.overdue_amount,p_original_opened_on:r.original_opened_on,p_mora_since:r.mora_since,p_notes:r.notes||null,p_assigned_to:importAdvisor||null})
   if(e)errors.push('Fila importada '+(i+1)+': '+e.message);else imported++
  }
  const {error:ue}=await supabase.from('weekly_recovery_import_batches').update({imported_rows:imported,skipped_rows:skipped,errors}).eq('id',batch.id)
  if(ue)errors.push('No se pudo actualizar el resumen de importación: '+ue.message)
  setNotice('Importación terminada: '+imported+' importados, '+skipped+' duplicados omitidos, '+errors.length+' incidencias.')
  setImportRows([]);setImportFile(null);setImportErrors(errors);await load();setImporting(false)
 }"""
if anchor not in s: raise SystemExit('clientName anchor not found')
s = s.replace(anchor, addition)
old = "<p className=\"text-xs text-slate-500\">{c.phone||'Sin teléfono'}</p>{accounts.filter"
new = """<p className="text-xs text-slate-500">{c.phone||'Sin teléfono'}</p>{isGerencia&&<label className="mt-2 block text-xs text-slate-500">Asesor asignado<select value={c.assigned_to||''} onChange={e=>void assignClient(c.id,e.target.value)} disabled={saving} className="mt-1 w-full rounded-lg border p-2 text-sm"><option value="">Sin asignar</option>{advisors.map(a=><option key={a.auth_user_id} value={a.auth_user_id}>{a.full_name}</option>)}</select></label>}{accounts.filter"""
if old not in s: raise SystemExit('client card anchor not found')
s = s.replace(old,new)
old = "{clients.length===0?<EmptyState title=\"Sin clientes\" description=\"Registra la primera cuenta de recuperación.\"/>:"
new = """{isGerencia&&<Card className="space-y-2 p-3"><div><b className="text-sm">Importar cartera desde CSV</b><p className="text-xs text-slate-500">Columnas: nombre, telefono, domicilio, acreedor, referencia, adeudo_original, saldo_actual, monto_vencido, fecha_origen, fecha_mora, notas. Las fechas aceptan AAAA-MM-DD o DD/MM/AAAA.</p></div><input type="file" accept=".csv,text/csv" onChange={e=>{const f=e.target.files?.[0];if(f)void readImportFile(f)}} className="block w-full text-xs"/><label className="block text-xs">Asignar los registros importados a<select value={importAdvisor} onChange={e=>setImportAdvisor(e.target.value)} className="mt-1 w-full rounded-lg border p-2 text-sm"><option value="">Sin asignar</option>{advisors.map(a=><option key={a.auth_user_id} value={a.auth_user_id}>{a.full_name}</option>)}</select></label>{importFile&&<p className="text-xs">{importFile.name} · {importRows.length} filas válidas · {importErrors.length} incidencias</p>}{importErrors.slice(0,5).map((e,i)=><p key={i} className="text-xs text-red-600">{e}</p>)}{importRows.length>0&&<><div className="overflow-x-auto"><table className="w-full text-left text-xs"><thead><tr><th>Cliente</th><th>Saldo</th><th>Vencido</th></tr></thead><tbody>{importRows.slice(0,5).map((r,i)=><tr key={i}><td>{r.full_name}</td><td>{cash(r.current_balance)}</td><td>{cash(r.overdue_amount)}</td></tr>)}</tbody></table></div><Button size="sm" variant="gold" onClick={()=>void importCsv()} disabled={importing}>{importing?'Importando…':'Importar '+importRows.length+' registros'}</Button></>}</Card>}{clients.length===0?<EmptyState title="Sin clientes" description="Registra la primera cuenta de recuperación."/>:"""
if old not in s: raise SystemExit('client list anchor not found')
s = s.replace(old,new)
path.write_text(s, encoding='utf-8')
print('Advisor assignment and audited CSV import UI applied.')
