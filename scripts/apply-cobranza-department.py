from pathlib import Path
project = next(Path('extracted').rglob('package.json')).parent

# Dedicated role type and authentication flag.
types = project / 'src/types/index.ts'
s = types.read_text()
s = s.replace("export type Rol = 'gerencia' | 'contraloria' | 'asesor'", "export type Rol = 'gerencia' | 'contraloria' | 'asesor' | 'cobranza'")
types.write_text(s)
auth = project / 'src/contexts/AuthContext.tsx'
s = auth.read_text()
s = s.replace('  isAsesor: boolean\n', '  isAsesor: boolean\n  isCobranza: boolean\n')
s = s.replace("  const isAsesor = usuario?.rol === 'asesor'\n", "  const isAsesor = usuario?.rol === 'asesor'\n  const isCobranza = usuario?.rol === 'cobranza'\n")
s = s.replace('isGerencia, isContraloria, isAsesor,\n', 'isGerencia, isContraloria, isAsesor, isCobranza,\n')
auth.write_text(s)

# Field collection page: the database RLS policy supplies only overdue clients across portfolios.
page = project / 'src/pages/CobranzaCampo.tsx'
page.write_text(r'''import {useEffect,useMemo,useState} from 'react'
import {MapPin,Phone,RefreshCw,ClipboardCheck,AlertTriangle} from 'lucide-react'
import {Card,Button,Badge,Spinner,EmptyState} from '../components/ui'
import {formatMoney} from '../lib/utils'
import {supabase} from '../lib/supabase'
import {useAuth} from '../contexts/AuthContext'
type Loan={id:string;client_id:string;portfolio_id:string;status:string}
type Client={id:string;full_name:string;phone:string|null;address:string|null;portfolio_id:string}
type Installment={loan_id:string;due_on:string;amount_due:number;amount_paid:number;installment_no:number}
type Visit={id:string;client_id:string;outcome:string;visited_at:string}
type Row={loan:Loan;client:Client;late:Installment[];amount:number;days:number;visit?:Visit}
const today=()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}
const portfolioLabel:Record<string,string>={alianta_nueva:'ALIANTA',socios_mas:'Socios Más',pendientes_semanales:'Pendientes Semanales'}
export default function CobranzaCampo(){
 const {usuario}=useAuth();const [rows,setRows]=useState<Row[]>([]);const [busy,setBusy]=useState(true);const [saving,setSaving]=useState<string|null>(null);const [error,setError]=useState('');const [notice,setNotice]=useState('')
 async function load(){setBusy(true);setError('');try{
  const {data:loans,error:le}=await supabase.from('loans').select('id,client_id,portfolio_id,status').eq('status','active').neq('portfolio_id','pendientes_semanales');if(le)throw le
  const ls=(loans??[]) as Loan[];if(!ls.length){setRows([]);return}
  const ids=ls.map(x=>x.client_id),lids=ls.map(x=>x.id)
  const [{data:cs,error:ce},{data:is,error:ie},{data:vs,error:ve}]=await Promise.all([
   supabase.from('clients').select('id,full_name,phone,address,portfolio_id').in('id',ids),
   supabase.from('installments').select('loan_id,due_on,amount_due,amount_paid,installment_no').in('loan_id',lids).order('due_on'),
   supabase.from('collection_field_visits').select('id,client_id,outcome,visited_at').in('client_id',ids).order('visited_at',{ascending:false})
  ]);if(ce)throw ce;if(ie)throw ie;if(ve)throw ve
  const result:Row[]=[];for(const loan of ls){const client=(cs??[] as Client[]).find((c:any)=>c.id===loan.client_id) as Client|undefined;if(!client)continue
   const late=((is??[]) as Installment[]).filter(i=>i.loan_id===loan.id&&i.due_on<today()&&Number(i.amount_due)>Number(i.amount_paid));if(!late.length)continue
   const first=late[0].due_on,days=Math.max(0,Math.floor((new Date(today()+'T12:00:00').getTime()-new Date(first+'T12:00:00').getTime())/86400000))
   result.push({loan,client,late,amount:late.reduce((n,i)=>n+Number(i.amount_due)-Number(i.amount_paid),0),days,visit:((vs??[]) as Visit[]).find(v=>v.client_id===client.id)})
  }setRows(result.sort((a,b)=>b.days-a.days))
 }catch(e){setError(e instanceof Error?e.message:'No se pudo cargar la cartera vencida.')}finally{setBusy(false)}}
 useEffect(()=>{void load()},[usuario?.id]);const total=useMemo(()=>rows.reduce((n,r)=>n+r.amount,0),[rows])
 async function visit(r:Row,outcome:'contactado'|'no_localizado'|'promesa_pago'){const note=window.prompt('Notas de la visita (opcional):',outcome);if(note===null)return;setSaving(r.loan.id);setError('');setNotice('')
  try{const {error:e}=await supabase.from('collection_field_visits').insert({client_id:r.client.id,loan_id:r.loan.id,portfolio_id:r.loan.portfolio_id,outcome,notes:note.trim()});if(e)throw e;setNotice('Visita registrada en el expediente.');await load()}catch(e){setError(e instanceof Error?e.message:'No se pudo registrar la visita.')}finally{setSaving(null)}}
 return <div className="px-4 py-5 space-y-4"><div className="flex justify-between items-center"><div><h1 className="text-xl font-bold text-[#0B1F3A]">Cobranza diaria · ALIANTA</h1><p className="text-sm text-slate-500">ALIANTA y cartera histórica Socios Más · visitas y seguimiento</p></div><Button size="sm" variant="secondary" onClick={()=>void load()}><RefreshCw size={15}/></Button></div>
 <div className="grid grid-cols-2 gap-3"><Card className="p-3"><p className="text-xs text-slate-500">Cuentas en mora</p><p className="text-2xl font-bold text-red-700">{rows.length}</p></Card><Card className="p-3"><p className="text-xs text-slate-500">Saldo vencido</p><p className="text-xl font-bold">{formatMoney(total)}</p></Card></div>
 {error&&<p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}{notice&&<p className="rounded-xl bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</p>}
 {busy?<Spinner/>:!rows.length?<EmptyState title="Sin cuentas vencidas" description="No hay cuotas vencidas pendientes en las carteras visibles."/>:<div className="space-y-3">{rows.map(r=><Card key={r.loan.id} className="p-4 space-y-3"><div className="flex justify-between gap-2"><div><b>{r.client.full_name}</b><p className="text-xs text-slate-500">{portfolioLabel[r.loan.portfolio_id]??r.loan.portfolio_id} · {r.late.length} cuota(s) · {r.days} día(s) de atraso</p></div><Badge color="red">En mora</Badge></div><div className="flex justify-between text-sm"><span>Saldo vencido</span><b className="text-red-700">{formatMoney(r.amount)}</b></div><p className="text-xs text-slate-500">Vencimiento más antiguo: {r.late[0].due_on}</p>
 {r.client.address&&<a className="flex gap-2 text-sm text-blue-700 underline" target="_blank" rel="noreferrer" href={'https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(r.client.address)}><MapPin size={16}/>{r.client.address}</a>}{r.client.phone&&<a className="flex gap-2 text-sm text-blue-700" href={'tel:'+r.client.phone}><Phone size={15}/>{r.client.phone}</a>}
 {r.visit&&<p className="text-xs text-slate-500">Última visita: {new Date(r.visit.visited_at).toLocaleString('es-MX')} · {r.visit.outcome}</p>}
 <div className="grid grid-cols-2 gap-2"><Button size="sm" variant="secondary" disabled={saving===r.loan.id} onClick={()=>void visit(r,'contactado')}><ClipboardCheck size={14}/>Contactado</Button><Button size="sm" variant="secondary" disabled={saving===r.loan.id} onClick={()=>void visit(r,'no_localizado')}><AlertTriangle size={14}/>No localizado</Button></div><Button size="sm" variant="gold" className="w-full" disabled={saving===r.loan.id} onClick={()=>void visit(r,'promesa_pago')}>Registrar promesa de pago</Button></Card>)}</div>}
 <Card className="p-3"><p className="text-xs text-slate-600">Cobranza ve únicamente cuentas con cuotas vencidas pendientes. Las visitas quedan registradas por usuario, cartera, crédito, fecha y resultado. No puede autorizar créditos ni cambiar saldos o condiciones.</p></Card></div>
}
''',encoding='utf-8')

weekly=project/'src/pages/CobranzaPendientes.tsx'
weekly.write_text(r'''import {useEffect,useMemo,useState} from 'react'
import {MapPin,Phone,RefreshCw,ClipboardCheck} from 'lucide-react'
import {Card,Button,Badge,Spinner,EmptyState} from '../components/ui'
import {formatMoney} from '../lib/utils'
import {supabase} from '../lib/supabase'
import {useAuth} from '../contexts/AuthContext'
type Account={id:string;client_id:string;reference:string|null;original_amount:number;current_balance:number;overdue_amount:number;mora_since:string|null;status:string}
type Client={id:string;full_name:string;phone:string|null;alternate_phone:string|null;address:string|null}
export default function CobranzaPendientes(){
 const {usuario}=useAuth();const [rows,setRows]=useState<Array<{account:Account;client:Client}>>([]);const [busy,setBusy]=useState(true);const [error,setError]=useState('');const [notice,setNotice]=useState('');const [saving,setSaving]=useState<string|null>(null)
 async function load(){setBusy(true);setError('');try{const {data:accounts,error:ae}=await supabase.from('weekly_recovery_accounts').select('id,client_id,reference,original_amount,current_balance,overdue_amount,mora_since,status').gt('overdue_amount',0).not('mora_since','is',null);if(ae)throw ae
 const ids=(accounts??[]).map(a=>a.client_id);if(!ids.length){setRows([]);return}const {data:clients,error:ce}=await supabase.from('weekly_recovery_clients').select('id,full_name,phone,alternate_phone,address').in('id',ids);if(ce)throw ce
 setRows((accounts??[]).flatMap(account=>{const client=(clients??[]).find(c=>c.id===account.client_id) as Client|undefined;return client?[{account:account as Account,client}]:[]}))}catch(e){setError(e instanceof Error?e.message:'No se pudo cargar Pendientes Semanales.')}finally{setBusy(false)}}
 useEffect(()=>{void load()},[usuario?.id]);const total=useMemo(()=>rows.reduce((n,r)=>n+Number(r.account.overdue_amount),0),[rows])
 async function visit(row:{account:Account;client:Client}){const notes=window.prompt('Notas de la visita (opcional):','Visita de cobranza');if(notes===null)return;setSaving(row.account.id);setError('');setNotice('');try{const {error:e}=await supabase.from('weekly_recovery_visits').insert({client_id:row.client.id,account_id:row.account.id,scheduled_for:new Date().toISOString(),completed_at:new Date().toISOString(),outcome:'contactado',notes:notes.trim(),assigned_to:usuario?.id,created_by:usuario?.id});if(e)throw e;setNotice('Visita registrada en Pendientes Semanales.')}catch(e){setError(e instanceof Error?e.message:'No se pudo registrar la visita.')}finally{setSaving(null)}}
 return <div className="px-4 py-5 space-y-4"><div className="flex justify-between items-center"><div><h1 className="text-xl font-bold text-[#0B1F3A]">Pendientes Semanales · Cobranza</h1><p className="text-sm text-slate-500">Cuentas vencidas de esta cartera</p></div><Button size="sm" variant="secondary" onClick={()=>void load()}><RefreshCw size={15}/></Button></div>
 <div className="grid grid-cols-2 gap-3"><Card className="p-3"><p className="text-xs text-slate-500">Cuentas en mora</p><p className="text-2xl font-bold text-red-700">{rows.length}</p></Card><Card className="p-3"><p className="text-xs text-slate-500">Adeudo vencido</p><p className="text-xl font-bold">{formatMoney(total)}</p></Card></div>
 {error&&<p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}{notice&&<p className="rounded-xl bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</p>}
 {busy?<Spinner/>:!rows.length?<EmptyState title="Sin cuentas vencidas" description="No hay adeudos vencidos registrados en esta cartera."/>:<div className="space-y-3">{rows.map(r=><Card key={r.account.id} className="p-4 space-y-3"><div className="flex justify-between"><div><b>{r.client.full_name}</b><p className="text-xs text-slate-500">Pendientes Semanales · {r.account.reference??'Cuenta sin referencia'}</p></div><Badge color="red">En mora</Badge></div><div className="flex justify-between text-sm"><span>Adeudo vencido</span><b className="text-red-700">{formatMoney(Number(r.account.overdue_amount))}</b></div><p className="text-xs text-slate-500">Mora desde: {r.account.mora_since??'—'} · Saldo actual: {formatMoney(Number(r.account.current_balance))}</p>
 {r.client.address&&<a className="flex gap-2 text-sm text-blue-700 underline" target="_blank" rel="noreferrer" href={'https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(r.client.address)}><MapPin size={16}/>{r.client.address}</a>}{(r.client.phone||r.client.alternate_phone)&&<a className="flex gap-2 text-sm text-blue-700" href={'tel:'+(r.client.phone||r.client.alternate_phone)}><Phone size={15}/>{r.client.phone||r.client.alternate_phone}</a>}
 <Button size="sm" variant="gold" className="w-full" disabled={saving===r.account.id} onClick={()=>void visit(r)}><ClipboardCheck size={14}/>Registrar visita</Button></Card>)}</div>}</div>
}
''',encoding='utf-8')

app=project/'src/App.tsx';s=app.read_text()
s=s.replace("import Cobranza from './pages/Cobranza'","import Cobranza from './pages/Cobranza'\nimport CobranzaCampo from './pages/CobranzaCampo'")
s=s.replace('<Route path="cobranza" element={<Cobranza />} />','<Route path="cobranza" element={<Cobranza />} />\n        <Route path="campo-cobranza" element={<CobranzaCampo />} />')
if "import Usuarios from './pages/Usuarios'" not in s:s=s.replace("import Nomina from './pages/Nomina'","import Nomina from './pages/Nomina'\nimport Usuarios from './pages/Usuarios'")
if '<Route path="usuarios"' not in s:s=s.replace('<Route path="pendientes" element={<PendientesSemanales />} />','<Route path="pendientes" element={<PendientesSemanales />} />\n        <Route path="usuarios" element={<Usuarios />} />')
app.write_text(s)

layout=project/'src/components/Layout.tsx';s=layout.read_text()
if '  MapPin,' not in s:s=s.replace('  ShieldAlert,','  ShieldAlert,\n  MapPin,')
if '  UserPlus,' not in s:s=s.replace('  MapPin,','  MapPin,\n  UserPlus,')
s=s.replace('    isContraloria,','    isContraloria,\n    isCobranza,')
if 'const navCobranza = [' not in s:s=s.replace('const navContraloria = [',"""const navCobranza = [
  { to: '/', icon: LayoutDashboard, label: 'Inicio' },
  { to: '/campo-cobranza', icon: MapPin, label: 'Cobranza diaria · ALIANTA' },\n  { to: '/campo-cobranza-pendientes', icon: ClipboardCheck, label: 'Cobranza semanal' },
  { to: '/perfil', icon: User, label: 'Mi perfil' },
]

const navContraloria = [""")
s=s.replace('    : isContraloria\n      ? navContraloria\n      : navAsesor','    : isContraloria\n      ? navContraloria\n      : isCobranza\n        ? navCobranza\n        : navAsesor')
s=s.replace("  { to: '/pendientes', icon: ListChecks, label: 'Pendientes' },\n]","  { to: '/pendientes', icon: ListChecks, label: 'Pendientes' },\n  { to: '/usuarios', icon: UserPlus, label: 'Usuarios' },\n]",1)
layout.write_text(s)

users=project/'src/pages/Usuarios.tsx'
if users.exists():
 s=users.read_text()
 s=s.replace("'gerencia' | 'contraloria' | 'asesor'","'gerencia' | 'contraloria' | 'asesor' | 'cobranza'")
 s=s.replace("  asesor: 'Asesor',","  asesor: 'Asesor',\n  cobranza: 'Cobranza',")
 s=s.replace('<option value="asesor">Asesor</option>','<option value="asesor">Asesor</option>\n            <option value="cobranza">Cobranza</option>')
 users.write_text(s)
print('Cobranza role and field collection screen installed.')
