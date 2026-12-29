from pathlib import Path
import os

p = Path(os.environ.get("PROJECT_DIR", "."))
component = p / "src/components/NotificationCenter.tsx"
component.write_text(r'''import {useEffect,useMemo,useState} from 'react'
import {Bell,CheckCheck, X} from 'lucide-react'
import {supabase} from '../lib/supabase'
import {useAuth} from '../contexts/AuthContext'
type Notice={id:string;kind:string;title:string;body:string;created_at:string;read_at:string|null}
export default function NotificationCenter(){
 const {usuario}=useAuth()
 const [items,setItems]=useState<Notice[]>([])
 const [open,setOpen]=useState(false)
 const [loading,setLoading]=useState(false)
 const unread=useMemo(()=>items.filter(x=>!x.read_at).length,[items])
 async function load(){
  if(!usuario?.id)return
  setLoading(true)
  const {data,error}=await supabase.from('app_notifications').select('id,kind,title,body,created_at,read_at').eq('user_id',usuario.id).order('created_at',{ascending:false}).limit(30)
  if(!error)setItems((data??[]) as Notice[])
  setLoading(false)
 }
 useEffect(()=>{
  if(!usuario?.id)return
  void load()
  const channel=supabase.channel('alianta-notifications-'+usuario.id)
   .on('postgres_changes',{event:'INSERT',schema:'public',table:'app_notifications',filter:'user_id=eq.'+usuario.id},payload=>{
    const row=payload.new as Notice
    setItems(prev=>[row,...prev.filter(x=>x.id!==row.id)].slice(0,30))
   })
   .subscribe()
  return()=>{void supabase.removeChannel(channel)}
 },[usuario?.id])
 async function markRead(item:Notice){
  if(item.read_at)return
  const at=new Date().toISOString()
  const {error}=await supabase.from('app_notifications').update({read_at:at}).eq('id',item.id).eq('user_id',usuario?.id??'')
  if(!error)setItems(prev=>prev.map(x=>x.id===item.id?{...x,read_at:at}:x))
 }
 async function markAll(){
  if(!usuario?.id)return
  const at=new Date().toISOString()
  const {error}=await supabase.from('app_notifications').update({read_at:at}).eq('user_id',usuario.id).is('read_at',null)
  if(!error)setItems(prev=>prev.map(x=>({...x,read_at:x.read_at??at})))
 }
 if(!usuario?.id)return null
 return <div className="fixed right-4 bottom-24 z-[90]">
  <button type="button" aria-label="Notificaciones" onClick={()=>{setOpen(v=>!v);if(!open)void load()}} className="relative flex h-12 w-12 items-center justify-center rounded-full bg-[#0B1F3A] text-white shadow-xl ring-2 ring-white">
   <Bell size={20}/>
   {unread>0&&<span className="absolute -right-1 -top-1 min-w-5 rounded-full bg-red-600 px-1.5 py-0.5 text-center text-[10px] font-bold text-white">{unread>99?'99+':unread}</span>}
  </button>
  {open&&<section className="absolute bottom-14 right-0 flex max-h-[65vh] w-[min(340px,calc(100vw-2rem))] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white text-slate-900 shadow-2xl">
   <header className="flex items-center justify-between border-b border-slate-100 bg-[#0B1F3A] px-4 py-3 text-white">
    <div><b>Notificaciones</b><p className="text-xs text-slate-300">{unread} sin leer</p></div>
    <div className="flex items-center gap-3">
     {unread>0&&<button type="button" aria-label="Marcar todas como leídas" onClick={()=>void markAll()} className="text-xs text-[#E7C66B]"><CheckCheck size={18}/></button>}
     <button type="button" aria-label="Cerrar" onClick={()=>setOpen(false)}><X size={18}/></button>
    </div>
   </header>
   <div className="overflow-y-auto">
    {loading?<p className="p-5 text-center text-sm text-slate-500">Cargando…</p>:items.length===0?<p className="p-5 text-center text-sm text-slate-500">No tienes notificaciones todavía.</p>:items.map(item=><button key={item.id} type="button" onClick={()=>void markRead(item)} className={'block w-full border-b border-slate-100 px-4 py-3 text-left '+(item.read_at?'bg-white':'bg-amber-50')}>
     <div className="flex items-start gap-2"><span className={'mt-1.5 h-2 w-2 shrink-0 rounded-full '+(item.read_at?'bg-slate-300':'bg-amber-500')}/><div className="min-w-0 flex-1"><b className="block text-sm text-[#0B1F3A]">{item.title}</b><p className="mt-1 whitespace-normal text-xs leading-5 text-slate-600">{item.body}</p><time className="mt-1 block text-[10px] text-slate-400">{new Date(item.created_at).toLocaleString('es-MX')}</time></div></div>
    </button>)}
   </div>
  </section>}
 </div>
}
''', encoding="utf-8")

app = p / "src/App.tsx"
source = app.read_text(encoding="utf-8")
if "import NotificationCenter" not in source:
    source = source.replace("import OperationalAlerts from './components/OperationalAlerts'", "import OperationalAlerts from './components/OperationalAlerts'\nimport NotificationCenter from './components/NotificationCenter'")
source = source.replace("<><OperationalAlerts /><Layout /></>", "<><OperationalAlerts /><NotificationCenter /><Layout /></>")
if "NotificationCenter" not in source or "<NotificationCenter />" not in source:
    raise SystemExit("Notification center mount failed; refusing incomplete build.")
app.write_text(source, encoding="utf-8")
print("Persistent notification center installed.")
