from pathlib import Path
import os
p=Path(os.environ.get('PROJECT_DIR','.'))/'src/pages/Clientes.tsx'
s=p.read_text()
s=s.replace("import { useEffect, useMemo, useState } from 'react'", "import { useEffect, useMemo, useRef, useState } from 'react'")
s=s.replace("import { Search, Plus, RefreshCw } from 'lucide-react'", "import { Search, Plus, RefreshCw, UserRound, FileText, Upload, Eye, X, CheckCircle2, Clock3 } from 'lucide-react'")
s=s.replace("import type { Cliente, Credito } from '../types'", "import type { Cliente, Credito } from '../types'\n\ntype ClientDocument = { id:string; portfolio_id:string; client_id:string; document_type:string; storage_path:string; created_at:string }\nconst REQUIRED_DOCUMENTS = [{id:'ine_frente',label:'Identificación oficial — frente'},{id:'ine_reverso',label:'Identificación oficial — reverso'},{id:'comprobante_domicilio',label:'Comprobante de domicilio'},{id:'solicitud_firmada',label:'Solicitud de crédito firmada'},{id:'pagare_contrato',label:'Pagaré / contrato'},{id:'comprobante_desembolso',label:'Comprobante de desembolso'},{id:'referencias',label:'Referencias / validación'}] as const")
needle="  const [error, setError] = useState('')\n"
insert=needle+"  const [selected,setSelected]=useState<Cliente|null>(null)\n  const [documents,setDocuments]=useState<ClientDocument[]>([])\n  const [docsLoading,setDocsLoading]=useState(false)\n  const [docType,setDocType]=useState<string>(REQUIRED_DOCUMENTS[0].id)\n  const [uploading,setUploading]=useState(false)\n  const [docError,setDocError]=useState('')\n  const fileRef=useRef<HTMLInputElement>(null)\n"
if needle not in s: raise SystemExit("Client state insertion point missing")
s=s.replace(needle,insert,1)
needle="  async function createClient(e: React.FormEvent) {"
func="""  async function openProfile(client:Cliente) {
    setSelected(client);setDocuments([]);setDocError('');setDocsLoading(true)
    const {data,error:e}=await supabase.from('client_documents').select('id,portfolio_id,client_id,document_type,storage_path,created_at').eq('client_id',client.id).eq('portfolio_id',client.portfolio_id).order('created_at',{ascending:false})
    if(e)setDocError(e.message);else setDocuments((data??[]) as ClientDocument[])
    setDocsLoading(false)
  }
  async function uploadDocument(file?:File) {
    if(!file||!selected||!usuario)return
    setUploading(true);setDocError('')
    try {
      if(file.size>15*1024*1024)throw new Error('El archivo supera el límite de 15 MB.')
      const ext=(file.name.split('.').pop()||'bin').toLowerCase().replace(/[^a-z0-9]/g,'')
      const path=`${selected.portfolio_id}/${selected.id}/${crypto.randomUUID()}.${ext}`
      const {error:ue}=await supabase.storage.from('client-documents').upload(path,file,{contentType:file.type||'application/octet-stream',upsert:false})
      if(ue)throw ue
      const {data,error:ie}=await supabase.from('client_documents').insert({portfolio_id:selected.portfolio_id,client_id:selected.id,document_type:docType,storage_path:path,uploaded_by:usuario.id}).select('id,portfolio_id,client_id,document_type,storage_path,created_at').single()
      if(ie){await supabase.storage.from('client-documents').remove([path]);throw ie}
      setDocuments(prev=>[data as ClientDocument,...prev])
    } catch(e) {setDocError(e instanceof Error?e.message:'No se pudo subir el documento.')}
    finally {setUploading(false);if(fileRef.current)fileRef.current.value=''}
  }
  async function openDocument(doc:ClientDocument) {
    const {data,error:e}=await supabase.storage.from('client-documents').createSignedUrl(doc.storage_path,120)
    if(e||!data?.signedUrl){setDocError(e?.message||'No se pudo abrir el documento.');return}
    window.open(data.signedUrl,'_blank','noopener,noreferrer')
  }

"""
if needle not in s: raise SystemExit("Client function insertion point missing")
s=s.replace(needle,func+needle,1)
s=s.replace("return <Card key={c.id} className=\"p-4 flex items-center gap-3\">", "return <button type=\"button\" key={c.id} onClick={()=>void openProfile(c)} className=\"w-full text-left\"><Card className=\"p-4 flex items-center gap-3\">")
s=s.replace("</div></Card>})}</div>}", "</div><UserRound size={18} className=\"text-slate-400\"/></Card></button>})}</div>}")
end="  </div>\n}\n"
modal="""    {selected&&<div className=\"fixed inset-0 z-50 bg-[#071629]/60 p-3 flex items-end sm:items-center justify-center\" onClick={()=>setSelected(null)}><div className=\"w-full max-w-xl max-h-[92vh] overflow-y-auto rounded-2xl bg-[#F7F8FA] p-4 space-y-4\" onClick={e=>e.stopPropagation()}>
      <div className=\"flex items-start justify-between\"><div><p className=\"text-xs uppercase tracking-wide text-slate-500\">Expediente del cliente</p><h2 className=\"text-lg font-bold text-[#0B1F3A]\">{selected.full_name}</h2><p className=\"text-xs text-slate-500\">{selected.portfolio_id==='socios_mas'?'Socios Más':'ALIANTA Nueva'}</p></div><button onClick={()=>setSelected(null)} className=\"rounded-full bg-white p-2\"><X size={18}/></button></div>
      <Card className=\"p-4 space-y-2\"><div className=\"font-semibold flex items-center gap-2\"><UserRound size={17}/> Datos personales</div><p className=\"text-sm\">Teléfono: {selected.phone||'Pendiente'}</p><p className=\"text-sm\">Domicilio: {selected.address||'Pendiente'}</p><p className=\"text-sm\">CURP: {selected.curp||'Pendiente'}</p><p className=\"text-sm\">Notas: {selected.notes||'Sin notas'}</p></Card>
      <Card className=\"p-4 space-y-2\"><div className=\"font-semibold flex items-center gap-2\"><FileText size={17}/> Crédito vigente</div>{activeLoan?<><p className=\"text-sm\">Principal: <b>{formatMoney(Number(activeLoan.principal))}</b></p><p className=\"text-sm\">Pago programado: <b>{formatMoney(Number(activeLoan.scheduled_payment))}</b></p><p className=\"text-sm\">Inicio: {activeLoan.opened_on}</p><p className=\"text-sm\">Primer pago: {activeLoan.first_payment_on||'Pendiente'}</p><Badge color=\"green\">Activo</Badge></>:pendingLoan?<Badge color=\"gold\">Solicitud en revisión</Badge>:<p className=\"text-sm text-slate-500\">Sin crédito activo registrado.</p>}</Card>
      <Card className=\"p-4 space-y-3\"><div className=\"flex items-center justify-between\"><div className=\"font-semibold flex items-center gap-2\"><FileText size={17}/> Documentos del expediente</div>{docsLoading&&<Spinner/>}</div><p className=\"text-xs text-slate-500\">Documentos recibidos y pendientes por subir.</p>
      <div className=\"space-y-2\">{REQUIRED_DOCUMENTS.map(req=>{const docs=documents.filter(d=>d.document_type===req.id);return <div key={req.id} className=\"flex items-center gap-2 rounded-lg bg-white p-2\"><div>{docs.length?<CheckCircle2 size={17} className=\"text-emerald-600\"/>:<Clock3 size={17} className=\"text-amber-600\"/>}</div><div className=\"min-w-0 flex-1\"><p className=\"text-xs font-medium\">{req.label}</p><p className=\"text-[10px] text-slate-500\">{docs.length?`${docs.length} archivo(s) recibido(s)`:'Pendiente de subir'}</p></div>{docs.length>0&&<button type=\"button\" onClick={()=>void openDocument(docs[0])} className=\"rounded-lg p-2\"><Eye size={16}/></button>}</div>})}</div>
      {documents.filter(d=>!REQUIRED_DOCUMENTS.some(r=>r.id===d.document_type)).map(doc=><button key={doc.id} type=\"button\" onClick={()=>void openDocument(doc)} className=\"flex w-full items-center gap-2 rounded-lg bg-white p-2 text-left text-xs\"><FileText size={16}/><span className=\"flex-1\">{doc.document_type}</span><Eye size={16}/></button>)}
      {(isGerencia||isAsesor)&&<div className=\"border-t pt-3 space-y-2\"><label className=\"text-xs font-medium\">Tipo de documento</label><select value={docType} onChange={e=>setDocType(e.target.value)} className=\"w-full rounded-lg border bg-white p-2 text-sm\">{REQUIRED_DOCUMENTS.map(x=><option key={x.id} value={x.id}>{x.label}</option>)}<option value=\"otro\">Otro documento</option></select><input ref={fileRef} type=\"file\" accept=\"application/pdf,image/jpeg,image/png,image/webp\" className=\"hidden\" onChange={e=>void uploadDocument(e.target.files?.[0])}/><Button variant=\"gold\" className=\"w-full\" disabled={uploading} onClick={()=>fileRef.current?.click()}><Upload size={16} className=\"mr-2\"/>{uploading?'Subiendo...':'Subir documento'}</Button><p className=\"text-[10px] text-slate-500\">PDF o imagen · máximo 15 MB. Contraloría puede consultar, pero no modificar.</p></div>}
      {docError&&<p className=\"rounded-lg bg-red-50 p-2 text-xs text-red-700\">{docError}</p>}</Card><Button variant=\"secondary\" className=\"w-full\" onClick={()=>setSelected(null)}>Cerrar expediente</Button>
    </div></div>}
"""
if not s.endswith(end): raise SystemExit("Unexpected Clients.tsx ending")
s=s[:-len(end)]+modal+end
p.write_text(s)
print('Client profile and document checklist installed.')
