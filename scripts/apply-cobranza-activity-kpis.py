from pathlib import Path
project = next(Path('extracted').rglob('package.json')).parent

# Add auditable, per-user field activity indicators.
field = project / 'src/pages/CobranzaCampo.tsx'
s = field.read_text(encoding='utf-8')
s = s.replace("type Visit={id:string;client_id:string;outcome:string;visited_at:string}",
              "type Visit={id:string;client_id:string;outcome:string;visited_at:string;created_by:string}")
s = s.replace("const [notice,setNotice]=useState('')",
              "const [notice,setNotice]=useState('');const [activity,setActivity]=useState({today:0,month:0,promises:0})")
s = s.replace("select('id,client_id,outcome,visited_at')",
              "select('id,client_id,outcome,visited_at,created_by')")
s = s.replace("  }setRows(result.sort((a,b)=>b.days-a.days))",
"""  }
  const now=new Date(),monthStart=new Date(now.getFullYear(),now.getMonth(),1)
  const {data:mineVisits,error:mineError}=await supabase.from('collection_field_visits').select('id,outcome,visited_at,created_by')
    .eq('created_by',usuario?.id??'').gte('visited_at',monthStart.toISOString())
  if(mineError)throw mineError
  const mine=(mineVisits??[]) as Visit[]
  setActivity({today:mine.filter(v=>new Date(v.visited_at).toDateString()===now.toDateString()).length,
    month:mine.length,promises:mine.filter(v=>v.outcome==='promesa_pago').length})
  setRows(result.sort((a,b)=>b.days-a.days))""")
s = s.replace('<div className="grid grid-cols-2 gap-3"><Card className="p-3"><p className="text-xs text-slate-500">Cuentas en mora</p><p className="text-2xl font-bold text-red-700">{rows.length}</p></Card><Card className="p-3"><p className="text-xs text-slate-500">Saldo vencido</p><p className="text-xl font-bold">{formatMoney(total)}</p></Card></div>',
'''<div className="grid grid-cols-2 gap-3">
 <Card className="p-3"><p className="text-xs text-slate-500">Cuentas en mora</p><p className="text-2xl font-bold text-red-700">{rows.length}</p></Card>
 <Card className="p-3"><p className="text-xs text-slate-500">Saldo vencido</p><p className="text-xl font-bold">{formatMoney(total)}</p></Card>
 <Card className="p-3"><p className="text-xs text-slate-500">Visitas de hoy</p><p className="text-2xl font-bold">{activity.today}</p></Card>
 <Card className="p-3"><p className="text-xs text-slate-500">Visitas del mes</p><p className="text-2xl font-bold">{activity.month}</p></Card>
 <Card className="p-3 col-span-2"><p className="text-xs text-slate-500">Promesas de pago registradas este mes</p><p className="text-2xl font-bold text-emerald-700">{activity.promises}</p></Card>
</div>''')
field.write_text(s, encoding='utf-8')

weekly = project / 'src/pages/CobranzaPendientes.tsx'
s = weekly.read_text(encoding='utf-8')
s = s.replace("type Client={id:string;full_name:string;phone:string|null;alternate_phone:string|null;address:string|null}",
              "type Client={id:string;full_name:string;phone:string|null;alternate_phone:string|null;address:string|null}\ntype Visit={id:string;outcome:string|null;created_at:string;created_by:string|null}")
s = s.replace("const [saving,setSaving]=useState<string|null>(null)",
              "const [saving,setSaving]=useState<string|null>(null);const [activity,setActivity]=useState({today:0,month:0})")
s = s.replace("async function load(){setBusy(true);setError('');try{const {data:accounts,error:ae}=await supabase.from('weekly_recovery_accounts')",
              "async function load(){setBusy(true);setError('');try{const {data:accounts,error:ae}=await supabase.from('weekly_recovery_accounts')")
# Load own visits before the account list, so activity remains visible when no overdue clients remain.
s = s.replace("const ids=(accounts??[]).map(a=>a.client_id);if(!ids.length){setRows([]);return}",
"""const {data:visits,error:ve}=await supabase.from('weekly_recovery_visits').select('id,outcome,created_at,created_by').eq('created_by',usuario?.id??'').gte('created_at',new Date(new Date().getFullYear(),new Date().getMonth(),1).toISOString());if(ve)throw ve
 const mine=(visits??[]) as Visit[],now=new Date()
 setActivity({today:mine.filter(v=>new Date(v.created_at).toDateString()===now.toDateString()).length,month:mine.length})
 const ids=(accounts??[]).map(a=>a.client_id);if(!ids.length){setRows([]);return}""")
s = s.replace('<div className="grid grid-cols-2 gap-3"><Card className="p-3"><p className="text-xs text-slate-500">Cuentas en mora</p><p className="text-2xl font-bold text-red-700">{rows.length}</p></Card><Card className="p-3"><p className="text-xs text-slate-500">Adeudo vencido</p><p className="text-xl font-bold">{formatMoney(total)}</p></Card></div>',
'''<div className="grid grid-cols-2 gap-3">
 <Card className="p-3"><p className="text-xs text-slate-500">Cuentas en mora</p><p className="text-2xl font-bold text-red-700">{rows.length}</p></Card>
 <Card className="p-3"><p className="text-xs text-slate-500">Adeudo vencido</p><p className="text-xl font-bold">{formatMoney(total)}</p></Card>
 <Card className="p-3"><p className="text-xs text-slate-500">Visitas de hoy</p><p className="text-2xl font-bold">{activity.today}</p></Card>
 <Card className="p-3"><p className="text-xs text-slate-500">Visitas del mes</p><p className="text-2xl font-bold">{activity.month}</p></Card>
</div>''')
weekly.write_text(s, encoding='utf-8')
print('Added Cobranza activity KPIs: delinquent portfolio, visits today/month and monthly payment promises.')
