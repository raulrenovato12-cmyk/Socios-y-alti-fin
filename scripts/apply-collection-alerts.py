from pathlib import Path
import json, os
p=Path(os.environ.get("PROJECT_DIR","."))

page = p/"src/pages/SeguimientoCobranza.tsx"
page.write_text(r'''import {useEffect,useMemo,useState} from 'react'
import {MessageCircle,RefreshCw,AlertTriangle} from 'lucide-react'
import {Card,Button,Badge,Spinner,EmptyState} from '../components/ui'
import {formatMoney} from '../lib/utils'
import {supabase} from '../lib/supabase'
import {useAuth} from '../contexts/AuthContext'
type Row={id:string;client_id:string;clients?:{full_name:string;phone:string|null};installments?:{due_on:string;amount_due:number;amount_paid:number;installment_no:number}[]}
const today=()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}
export default function SeguimientoCobranza(){
 const {usuario,isAsesor,carteraActiva}=useAuth();const [rows,setRows]=useState<Row[]>([]);const [busy,setBusy]=useState(true);const [error,setError]=useState('')
 async function load(){setBusy(true);setError('');try{
  let ids:string[]=[]
  if(isAsesor){const {data,error}=await supabase.from('clients').select('id').eq('portfolio_id','alianta_nueva').eq('assigned_to',usuario?.id??'');if(error)throw error;ids=(data??[]).map(x=>x.id);if(!ids.length){setRows([]);return}}
  let q=supabase.from('loans').select('id,client_id').eq('status','active')
  if(isAsesor)q=q.eq('portfolio_id','alianta_nueva').in('client_id',ids);else if(carteraActiva!=='consolidado')q=q.eq('portfolio_id',carteraActiva)
  const {data:loans,error:le}=await q;if(le)throw le;if(!loans?.length){setRows([]);return}
  const [{data:clients,error:ce},{data:inst,error:ie}]=await Promise.all([supabase.from('clients').select('id,full_name,phone').in('id',loans.map(x=>x.client_id)),supabase.from('installments').select('loan_id,due_on,amount_due,amount_paid,installment_no').in('loan_id',loans.map(x=>x.id)).order('due_on')])
  if(ce)throw ce;if(ie)throw ie
  setRows(loans.map(l=>({...l,clients:(clients??[]).find(c=>c.id===l.client_id),installments:(inst??[]).filter(i=>i.loan_id===l.id)})))
 }catch(e){setError(e instanceof Error?e.message:'No se pudo cargar seguimiento.')}finally{setBusy(false)}}
 useEffect(()=>{void load()},[usuario?.id,carteraActiva])
 const overdue=useMemo(()=>rows.map(r=>{const late=(r.installments??[]).filter(i=>i.due_on<today()&&Number(i.amount_paid)<Number(i.amount_due));const amount=late.reduce((s,i)=>s+Number(i.amount_due)-Number(i.amount_paid),0);const first=late[0]?.due_on;const days=first?Math.floor((new Date(today()+'T12:00:00').getTime()-new Date(first+'T12:00:00').getTime())/86400000):0;return {...r,late,amount,days}}).filter(r=>r.late.length).sort((a,b)=>b.days-a.days),[rows])
 const total=overdue.reduce((s,r)=>s+r.amount,0)
 function whatsapp(r:typeof overdue[number]){let phone=(r.clients?.phone??'').replace(/\D/g,'');if(phone.length===10)phone='52'+phone;if(!phone){setError('El cliente no tiene teléfono registrado.');return}const name=r.clients?.full_name??'cliente';const msg='Hola '+name+'. Te contactamos de ALIANTA Financiera para recordarte que tienes '+r.late.length+' pago(s) vencido(s), con '+r.days+' día(s) de atraso y un saldo vencido de '+formatMoney(r.amount)+'. Te pedimos apoyarnos regularizando tu pago. Si ya pagaste, compártenos tu comprobante. Gracias.';window.open('https://wa.me/'+phone+'?text='+encodeURIComponent(msg),'_blank','noopener,noreferrer')}
 return <div className="px-4 py-5 space-y-4"><div className="flex items-center justify-between"><div><h1 className="text-xl font-bold text-[#0B1F3A]">Seguimiento de cobranza</h1><p className="text-sm text-slate-500">Atrasos y recordatorios individuales por WhatsApp</p></div><Button size="sm" variant="secondary" onClick={()=>void load()}><RefreshCw size={15}/></Button></div>
 <div className="grid grid-cols-2 gap-3"><Card className="p-3"><p className="text-xs text-slate-500">Clientes atrasados</p><p className="text-2xl font-bold text-red-700">{overdue.length}</p></Card><Card className="p-3"><p className="text-xs text-slate-500">Saldo vencido</p><p className="text-xl font-bold">{formatMoney(total)}</p></Card></div>
 {error&&<p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
 {busy?<Spinner/>:overdue.length===0?<EmptyState title="Sin pagos atrasados" description="No hay parcialidades vencidas pendientes en los clientes visibles."/>:<div className="space-y-3">{overdue.map(r=><Card key={r.id} className="p-4 space-y-3"><div className="flex justify-between gap-2"><div><b className="text-[#0B1F3A]">{r.clients?.full_name??'Cliente'}</b><p className="text-xs text-slate-500">{r.late.length} cuota(s) vencida(s) · {r.days} día(s) de atraso</p></div><Badge color="red">Atraso</Badge></div><div className="flex justify-between text-sm"><span>Saldo vencido</span><b className="text-red-700">{formatMoney(r.amount)}</b></div><div className="text-xs text-slate-500">Vencimiento más antiguo: {r.late[0]?.due_on}</div><Button variant="gold" className="w-full" onClick={()=>whatsapp(r)}><MessageCircle size={16} className="mr-1"/>Preparar WhatsApp</Button></Card>)}</div>}
 <Card className="p-3 flex gap-2 items-start"><AlertTriangle size={17} className="text-[#C8A24A] mt-0.5"/><p className="text-xs text-slate-600">El botón abre WhatsApp con el texto y saldo vencido preparados. El asesor revisa el mensaje y confirma el envío desde WhatsApp.</p></Card></div>
}
''',encoding="utf-8")

alerts=p/"src/components/OperationalAlerts.tsx"
alerts.write_text(r'''import {useEffect,useRef,useState} from 'react'
import {LocalNotifications} from '@capacitor/local-notifications'
import {supabase} from '../lib/supabase'
import {useAuth} from '../contexts/AuthContext'
const today=()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}
export default function OperationalAlerts(){
 const {usuario,isAsesor}=useAuth();const [notice,setNotice]=useState('');const checked=useRef('')
 useEffect(()=>{if(!usuario)return;let live=true
 const setup=async()=>{if(!isAsesor)return;try{let p=await LocalNotifications.checkPermissions();if(p.display==='prompt')p=await LocalNotifications.requestPermissions();if(p.display!=='granted')return
 await LocalNotifications.cancel({notifications:[{id:4501},{id:4502},{id:4503}]})
 await LocalNotifications.schedule({notifications:[
 {id:4501,title:'ALIANTA · Preparar corte',body:'3:45 p. m. Revisa tu cobranza y prepara el cierre.',schedule:{on:{hour:15,minute:45},allowWhileIdle:true}},
 {id:4502,title:'ALIANTA · Hora de corte',body:'4:00 p. m. Registra tu cierre de caja y verifica tus pagos.',schedule:{on:{hour:16,minute:0},allowWhileIdle:true}},
 {id:4503,title:'ALIANTA · Verificar pagos',body:'5:00 p. m. Revisa que todos los pagos del día estén capturados.',schedule:{on:{hour:17,minute:0},allowWhileIdle:true}}
 ]})}catch(e){console.warn('Recordatorios locales no disponibles',e)}}
 void setup()
 const check=async()=>{if(!live||!isAsesor)return;const d=new Date(),day=today();if(d.getHours()<17||checked.current===day)return;checked.current=day
 const {count,error}=await supabase.from('payments').select('id',{count:'exact',head:true}).eq('recorded_by',usuario.id).eq('paid_on',day)
 if(!error&&live&&(count??0)===0){const msg='A las 5:00 p. m. no aparecen pagos registrados a tu nombre hoy. Verifica si tu cobranza quedó pendiente.';setNotice(msg);try{await LocalNotifications.schedule({notifications:[{id:4504,title:'ALIANTA · Sin pagos registrados',body:msg,schedule:{at:new Date(Date.now()+1000)}}]})}catch{}}
 }
 void check();const timer=window.setInterval(()=>void check(),30000);const visible=()=>{if(document.visibilityState==='visible')void check()};document.addEventListener('visibilitychange',visible)
 const channel=supabase.channel('alianta-payments-'+usuario.id).on('postgres_changes',{event:'INSERT',schema:'public',table:'payments'},payload=>{if(!live)return;const row=payload.new as {amount?:number};const msg='Se registró un pago por '+Number(row.amount??0).toLocaleString('es-MX',{style:'currency',currency:'MXN'})+'.';setNotice(msg);window.setTimeout(()=>{if(live)setNotice('')},7000);void LocalNotifications.schedule({notifications:[{id:Math.floor(Date.now()%2000000000),title:'ALIANTA · Pago registrado',body:msg,schedule:{at:new Date(Date.now()+1000)}}]}).catch(()=>{})}).subscribe()
 return()=>{live=false;window.clearInterval(timer);document.removeEventListener('visibilitychange',visible);void supabase.removeChannel(channel)}
 },[usuario?.id,isAsesor])
 return notice?<div role="status" onClick={()=>setNotice('')} className="fixed top-16 left-3 right-3 z-[80] rounded-xl bg-[#0B1F3A] p-3 text-sm text-white shadow-xl">{notice}<span className="float-right text-[#C8A24A]">×</span></div>:null
}
''',encoding="utf-8")

app=p/"src/App.tsx";s=app.read_text(encoding="utf-8")
if "import SeguimientoCobranza" not in s:s=s.replace("import Cobranza from './pages/Cobranza'","import Cobranza from './pages/Cobranza'\nimport SeguimientoCobranza from './pages/SeguimientoCobranza'\nimport OperationalAlerts from './components/OperationalAlerts'")
s=s.replace("<Layout />","<><OperationalAlerts /><Layout /></>",1)
if 'path="seguimiento-cobranza"' not in s:
    import re
    match = re.search(r'(<Route\\s+path=["\\']cierre["\\'])', s)
    if not match:
        raise SystemExit("Could not find the existing cierre route; refusing to leave collection route unregistered.")
    route = '<Route path="seguimiento-cobranza" element={<SeguimientoCobranza />} />\\n        '
    s = s[:match.start()] + route + s[match.start():]
if 'path="seguimiento-cobranza"' not in s:
    raise SystemExit("Seguimiento de cobranza route registration failed.")
app.write_text(s,encoding="utf-8")
layout=p/"src/components/Layout.tsx";s=layout.read_text(encoding="utf-8")
s=s.replace("{ to: '/cobranza', icon: Banknote, label: 'Cobranza' },","{ to: '/cobranza', icon: Banknote, label: 'Cobranza' },\n  { to: '/seguimiento-cobranza', icon: MessageCircle, label: 'Atrasos' },")
if "  MessageCircle," not in s:s=s.replace("  Banknote,","  Banknote,\n  MessageCircle,")
layout.write_text(s,encoding="utf-8")
pkg=p/"package.json";data=json.loads(pkg.read_text(encoding="utf-8"));data.setdefault("dependencies",{})["@capacitor/local-notifications"]="^7.0.1";pkg.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("Added advisor collection follow-up, WhatsApp reminders, realtime payment notifications and daily cutoff alerts.")
