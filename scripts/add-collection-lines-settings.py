from pathlib import Path
import os
p = Path(os.environ['PROJECT_DIR'])

page = r'''import {useEffect,useState} from 'react'
import {MessageCircle,Plus,Power,RefreshCw} from 'lucide-react'
import {Card,Button,Input,Spinner,EmptyState} from '../components/ui'
import {supabase} from '../lib/supabase'
import {useAuth} from '../contexts/AuthContext'
type Line={id:string;label:string;phone_e164:string;is_active:boolean}
function normalizePhone(value:string){let digits=value.replace(/\D/g,'');if(digits.length===10)digits='52'+digits;if(digits.length===12&&digits.startsWith('52'))return '+'+digits;if(digits.length>=11&&digits.length<=15)return '+'+digits;return ''}
export default function LineasCobranza(){
 const {isGerencia,usuario}=useAuth();const [lines,setLines]=useState<Line[]>([]);const [label,setLabel]=useState('Línea de cobranza');const [phone,setPhone]=useState('');const [busy,setBusy]=useState(true);const [saving,setSaving]=useState(false);const [error,setError]=useState('');const [ok,setOk]=useState('')
 async function load(){setBusy(true);setError('');const {data,error}=await supabase.from('collection_whatsapp_lines').select('id,label,phone_e164,is_active').order('created_at',{ascending:true});if(error)setError(error.message);else setLines((data??[]) as Line[]);setBusy(false)}
 useEffect(()=>{void load()},[])
 async function add(){setError('');setOk('');const normalized=normalizePhone(phone);if(!normalized){setError('Captura un número válido con lada de país. Ejemplo: +52 861 123 4567.');return}setSaving(true);const {error}=await supabase.from('collection_whatsapp_lines').insert({label:label.trim()||'Línea de cobranza',phone_e164:normalized,is_active:true,created_by:usuario?.id??null});setSaving(false);if(error){setError(error.code==='23505'?'Ese teléfono ya está registrado.':error.message);return}setPhone('');setLabel('Línea de cobranza');setOk('Línea agregada.');await load()}
 async function toggle(line:Line){setError('');const {error}=await supabase.from('collection_whatsapp_lines').update({is_active:!line.is_active,updated_at:new Date().toISOString()}).eq('id',line.id);if(error)setError(error.message);else await load()}
 if(!isGerencia)return <div className="p-5 text-sm text-slate-600">Esta configuración está disponible únicamente para Gerencia.</div>
 return <div className="px-4 py-5 space-y-4"><div className="flex items-center justify-between"><div><h1 className="text-xl font-bold text-[#0B1F3A]">Teléfonos de cobranza</h1><p className="text-sm text-slate-500">Administra una o varias líneas de contacto de ALIANTA.</p></div><Button size="sm" variant="secondary" onClick={()=>void load()}><RefreshCw size={15}/></Button></div>
 <Card className="p-4 space-y-3"><h2 className="font-semibold text-[#0B1F3A]">Agregar teléfono</h2><Input label="Nombre de la línea" value={label} onChange={e=>setLabel(e.target.value)} placeholder="Ej. Cobranza principal"/><Input label="Teléfono con lada" type="tel" inputMode="tel" value={phone} onChange={e=>setPhone(e.target.value)} placeholder="+52 861 123 4567"/><Button className="w-full" variant="gold" disabled={saving} onClick={()=>void add()}><Plus size={16} className="mr-1"/>{saving?'Guardando…':'Agregar línea'}</Button><p className="text-xs text-slate-500">Puedes registrar varias líneas. Se guardan con formato internacional y pueden activarse o pausarse individualmente.</p></Card>
 {error&&<p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}{ok&&<p className="rounded-xl bg-emerald-50 p-3 text-sm text-emerald-700">{ok}</p>}
 {busy?<Spinner/>:lines.length===0?<EmptyState title="Sin teléfonos registrados" description="Agrega la primera línea de contacto de cobranza."/>:<div className="space-y-2">{lines.map(line=><Card key={line.id} className="p-4 flex items-center justify-between gap-3"><div className="min-w-0"><div className="flex items-center gap-2"><MessageCircle size={16} className="text-[#C8A24A]"/><b className="truncate text-[#0B1F3A]">{line.label}</b></div><p className="text-sm text-slate-600 mt-1">{line.phone_e164}</p><p className="text-xs mt-1 text-slate-500">{line.is_active?'Se incluye en los recordatorios':'Pausada'}</p></div><Button size="sm" variant={line.is_active?'secondary':'gold'} onClick={()=>void toggle(line)}><Power size={15} className="mr-1"/>{line.is_active?'Pausar':'Activar'}</Button></Card>)}</div>}
 <Card className="p-3"><p className="text-xs text-slate-600">Estas líneas se mostrarán como teléfonos de contacto en los mensajes preparados para clientes. WhatsApp Business todavía debe configurarse en el dispositivo que realizará los envíos; registrar un teléfono aquí no cambia automáticamente la cuenta remitente.</p></Card></div>
}
'''
(p/'src/pages/LineasCobranza.tsx').write_text(page,encoding='utf-8')

app=p/'src/App.tsx';s=app.read_text(encoding='utf-8')
if "import LineasCobranza" not in s:
    s=s.replace("import SeguimientoCobranza from './pages/SeguimientoCobranza'", "import SeguimientoCobranza from './pages/SeguimientoCobranza'\nimport LineasCobranza from './pages/LineasCobranza'")
if 'path="lineas-cobranza"' not in s:
    import re
    match = re.search(r'(<Route\\s+path=["\\']cierre["\\'])', s)
    if not match:
        raise SystemExit("Could not find the existing cierre route; refusing to leave phone settings route unregistered.")
    route = '<Route path="lineas-cobranza" element={<LineasCobranza />} />\\n        '
    s = s[:match.start()] + route + s[match.start():]
if 'path="lineas-cobranza"' not in s:
    raise SystemExit("Collection phone route registration failed.")
app.write_text(s,encoding='utf-8')

layout=p/'src/components/Layout.tsx';s=layout.read_text(encoding='utf-8')
needle="  { to: '/seguimiento-cobranza', icon: MessageCircle, label: 'Atrasos' },"
if "label: 'Teléfonos'" not in s:
    start=s.index('const navGerencia = [');end=s.index('const navContraloria = [',start)
    block=s[start:end]
    block=block.replace(needle,needle+"\n  { to: '/lineas-cobranza', icon: MessageCircle, label: 'Teléfonos' },")
    s=s[:start]+block+s[end:]
layout.write_text(s,encoding='utf-8')

follow=p/'src/pages/SeguimientoCobranza.tsx';s=follow.read_text(encoding='utf-8')
if 'collection_whatsapp_lines' not in s:
    s=s.replace("type Row={", "type ContactLine={label:string;phone_e164:string}\ntype Row={")
    s=s.replace("const {usuario,isAsesor,carteraActiva}=useAuth();const [rows,setRows]=useState<Row[]>([]);", "const {usuario,isAsesor,carteraActiva}=useAuth();const [rows,setRows]=useState<Row[]>([]);const [contactLines,setContactLines]=useState<ContactLine[]>([]);")
    s=s.replace("async function load(){setBusy(true);setError('');try{", "async function load(){setBusy(true);setError('');try{const {data:contacts}=await supabase.from('collection_whatsapp_lines').select('label,phone_e164').eq('is_active',true).order('created_at');setContactLines((contacts??[]) as ContactLine[]);")
    old="const msg='Hola '+name+'. Te contactamos de ALIANTA Financiera para recordarte que tienes '+r.late.length+' pago(s) vencido(s), con '+r.days+' día(s) de atraso y un saldo vencido de '+formatMoney(r.amount)+'. Te pedimos apoyarnos regularizando tu pago. Si ya pagaste, compártenos tu comprobante. Gracias.';"
    new="const contactText=contactLines.length?String.fromCharCode(10,10)+'Líneas de atención ALIANTA: '+contactLines.map(x=>x.label+': '+x.phone_e164).join(' | '):'';const msg='Hola '+name+'. Te contactamos de ALIANTA Financiera para recordarte que tienes '+r.late.length+' pago(s) vencido(s), con '+r.days+' día(s) de atraso y un saldo vencido de '+formatMoney(r.amount)+'. Te pedimos apoyarnos regularizando tu pago. Si ya pagaste, compártenos tu comprobante. Gracias.'+contactText;"
    s=s.replace(old,new)
follow.write_text(s,encoding='utf-8')
print('Installed multi-line collection contact settings.')
