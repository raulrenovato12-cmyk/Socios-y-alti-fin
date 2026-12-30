from pathlib import Path
import os
import re

project_dir = os.environ.get('PROJECT_DIR')
if project_dir:
    root = Path(project_dir)
else:
    packages = list(Path('extracted').rglob('package.json'))
    if not packages:
        raise SystemExit('No se encontró package.json dentro de extracted; se cancela para evitar editar la carpeta equivocada.')
    root = packages[0].parent
if not (root / 'src/lib/utils.ts').is_file():
    raise SystemExit(f'Proyecto ALIANTA no válido: falta src/lib/utils.ts en {root}')

utils = root / 'src/lib/utils.ts'
source = utils.read_text()
pattern = r"export function cotizarCreditoAlianta\([\s\S]*?\n}\n\nexport function generarFolio"
replacement = """export function cotizarCreditoAlianta(
  monto: number,
  dias: 23 | 29 = 29,
  tarifaSeleccionada?: 50 | 55 | 57 | 60 | 76 | 80,
): CotizacionResult {
  const valor_por_mil = tarifaSeleccionada ?? (dias === 29 ? 60 : 76)
  const montoMinimo = valor_por_mil === 80 ? 1000 : 5000
  if (monto < montoMinimo || monto > 10000 || monto % 1000 !== 0) {
    throw new Error(`Monto no permitido. Para la tarifa ${valor_por_mil}/mil, el monto debe ser de $${montoMinimo.toLocaleString('es-MX')} a $10,000 en múltiplos de $1,000.`)
  }
  if ((valor_por_mil === 80 && dias !== 29) || (valor_por_mil === 76 && dias !== 23) || ([50, 55, 57, 60].includes(valor_por_mil) && dias !== 29)) {
    throw new Error('La tarifa seleccionada no corresponde al plazo elegido.')
  }
  const base_diaria = (monto / 1000) * valor_por_mil
  const proteccion_diaria = (monto / 1000) * 1
  const pago_diario = base_diaria + proteccion_diaria
  const fondo_total = proteccion_diaria * dias
  const total_a_pagar = pago_diario * dias
  const efectivo_desembolsado = monto - pago_diario
  return { monto, dias, valor_por_mil, base_diaria, proteccion_diaria, pago_diario, fondo_total, total_a_pagar, efectivo_desembolsado }
}

export function generarFolio"""
new, count = re.subn(pattern, replacement, source, count=1)
if count != 1:
    raise SystemExit('No se encontró cotizarCreditoAlianta; cancelando.')
utils.write_text(new)

p = root / 'src/pages/Cotizador.tsx'
s = p.read_text()
s = s.replace("const MONTOS = [5000, 6000, 7000, 8000, 9000, 10000] as const\nconst DIAS_OPTIONS = [\n  { value: 29 as const, label: '29 días hábiles', tarifa: '$60 / mil' },\n  { value: 23 as const, label: '23 días hábiles', tarifa: '$76 / mil' },\n]", """const MONTOS = [1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000] as const
const TARIFAS = [
  { value: 60 as const, dias: 29 as const, label: '$60 por cada $1,000', plazo: '29 días hábiles', min: 5000 },
  { value: 57 as const, dias: 29 as const, label: '$57 por cada $1,000', plazo: '29 días hábiles', min: 5000 },
  { value: 55 as const, dias: 29 as const, label: '$55 por cada $1,000', plazo: '29 días hábiles', min: 5000 },
  { value: 50 as const, dias: 29 as const, label: '$50 por cada $1,000', plazo: '29 días hábiles', min: 5000 },
  { value: 76 as const, dias: 23 as const, label: '$76 por cada $1,000', plazo: '23 días hábiles', min: 5000 },
  { value: 80 as const, dias: 29 as const, label: '$80 por cada $1,000', plazo: '29 días hábiles', min: 1000 },
]""")
s = s.replace("const [monto, setMonto] = useState(5000)\n  const [dias, setDias] = useState<23 | 29>(29)", "const [monto, setMonto] = useState(5000)\n  const [tarifa, setTarifa] = useState<50 | 55 | 57 | 60 | 76 | 80>(60)\n  const dias = tarifa === 76 ? 23 : 29\n  const tarifaActiva = TARIFAS.find((t) => t.value === tarifa)!")
s = s.replace("return cotizarCreditoAlianta(monto, dias)", "return cotizarCreditoAlianta(monto, dias, tarifa)")
s = s.replace("}, [monto, dias])", "}, [monto, dias, tarifa])")
s = s.replace("{MONTOS.map((m) => (", "{MONTOS.filter((m) => m >= tarifaActiva.min).map((m) => (")
start = s.index('      {/* Selector de plazo */}')
end = s.index('\n\n      {error &&', start)
selector = """      {/* Selector de tarifa y plazo */}
      <Card className="p-4">
        <p className="text-xs font-semibold uppercase tracking-wide text-[#0B1F3A]/50 mb-3">Tarifa y plazo</p>
        <div className="grid grid-cols-2 gap-2">
          {TARIFAS.map((t) => (
            <button key={t.value} onClick={() => { setTarifa(t.value); if (monto < t.min) setMonto(t.min) }}
              className={`py-3 px-3 rounded-xl text-left transition ${tarifa === t.value ? 'bg-[#0B1F3A] text-white shadow-md' : 'bg-[#F4F6F9] text-[#0B1F3A] hover:bg-[#0B1F3A]/10'}`}>
              <p className="text-sm font-semibold">{t.label}</p>
              <p className={`text-xs mt-0.5 ${tarifa === t.value ? 'text-white/70' : 'text-[#0B1F3A]/50'}`}>{t.plazo}{t.value === 80 ? ' · Desde $1,000' : ''}</p>
            </button>
          ))}
        </div>
      </Card>"""
s = s[:start] + selector + s[end:]
s = s.replace("Fondo de Protección incluido", "Fondo de Protección separado")
s = s.replace("monto === m && dias === 29", "monto === m && tarifa === 60")
s = s.replace("monto === m && tarifa === 60 ? 'gold'", "monto === m && tarifa === 60 ? 'gold'")
s = s.replace("Tabulador oficial · 29 días · $60/mil + 0.10%", "Referencia histórica · tarifa $60/mil + protección separada")
s = s.replace("label=\"Tarifa base\" value={`$${cotizacion.valor_por_mil} / mil`}", "label=\"Tarifa base\" value={`$${cotizacion.valor_por_mil} / mil · ${dias} pagos`}")
p.write_text(s)

p = root / 'src/pages/Solicitud.tsx'
s = p.read_text()
s = s.replace("const [term,setTerm]=useState<'29'|'23'>('29')", "const [term,setTerm]=useState<'29'|'23'>('29');const [rate,setRate]=useState<'50'|'55'|'57'|'60'|'76'|'80'>('60')")
s = s.replace("cotizarCreditoAlianta(Number(principal),Number(term) as 23|29)", "cotizarCreditoAlianta(Number(principal),Number(term) as 23|29,Number(rate) as 50|55|57|60|76|80)")
s = s.replace("const rate=Number(term)===29?60:76;const {error:e2}=await supabase.from('loans').insert({portfolio_id:'alianta_nueva',client_id:client,principal:Number(principal),term_business_days:Number(term),rate_per_thousand:rate,scheduled_payment:quote.pago_diario,total_agreed:quote.total_a_pagar,profit_agreed:((Number(principal)/1000)*rate*Number(term))-Number(principal),", "const selectedRate=Number(rate);const {error:e2}=await supabase.from('loans').insert({portfolio_id:'alianta_nueva',client_id:client,principal:Number(principal),term_business_days:Number(term),rate_per_thousand:selectedRate,scheduled_payment:quote.pago_diario,total_agreed:quote.total_a_pagar,profit_agreed:((Number(principal)/1000)*selectedRate*Number(term))-Number(principal),")
s = s.replace("{[5000,6000,7000,8000,9000,10000].map(n=><option key={n} value={n}>{formatMoney(n)}</option>)}", "{[1000,2000,3000,4000,5000,6000,7000,8000,9000,10000].filter(n=>Number(rate)===80?n>=1000:n>=5000).map(n=><option key={n} value={n}>{formatMoney(n)}</option>)}")
s = s.replace('<label className="block text-sm font-medium">Plazo<select value={term} onChange={e=>setTerm(e.target.value as \'23\'|\'29\')} className="mt-1 w-full rounded-xl border border-slate-200 bg-white p-3"><option value="29">29 días hábiles · $60 por mil</option><option value="23">23 días hábiles · $76 por mil</option></select></label>', '<label className="block text-sm font-medium">Tarifa<select value={rate} onChange={e=>{const v=e.target.value as typeof rate;setRate(v);setTerm(v===\'76\'?\'23\':\'29\');if(v!==\'80\'&&Number(principal)<5000)setPrincipal(\'5000\')}} className="mt-1 w-full rounded-xl border border-slate-200 bg-white p-3"><option value="60">29 días hábiles · $60 por mil</option><option value="57">29 días hábiles · $57 por mil</option><option value="55">29 días hábiles · $55 por mil</option><option value="50">29 días hábiles · $50 por mil</option><option value="76">23 días hábiles · $76 por mil</option><option value="80">29 días hábiles · $80 por mil (desde $1,000)</option></select></label>')
p.write_text(s)
print('Tarifa $80/mil y selector completo instalados.')


# Also allow Gerencia/Asesor to record the actual date the loan was delivered.
# The database trigger uses loans.opened_on to generate the installment calendar;
# created_at remains the independent capture/audit timestamp.
p = root / 'src/pages/Solicitud.tsx'
s = p.read_text()
old = "const [first,setFirst]=useState('');const [loading,setLoading]=useState(true)"
new = "const [openedOn,setOpenedOn]=useState(()=>new Date().toLocaleDateString('en-CA'));const [first,setFirst]=useState('');const [loading,setLoading]=useState(true)"
if old in s:
    s = s.replace(old, new, 1)
elif "const [openedOn,setOpenedOn]" not in s:
    raise SystemExit('No se encontró el estado de fecha en Solicitud.tsx')

old = "const today=new Date().toLocaleDateString('en-CA');const selectedRate=Number(rate);"
new = "const selectedRate=Number(rate);"
if old in s:
    s = s.replace(old, new, 1)
elif "const selectedRate=Number(rate);" not in s:
    raise SystemExit('No se encontró el cálculo de tarifa en Solicitud.tsx')

old = "protection_agreed:quote.fondo_total,opened_on:today,first_payment_on:first||null"
new = "protection_agreed:quote.fondo_total,opened_on:openedOn,first_payment_on:first||null"
if old in s:
    s = s.replace(old, new, 1)
elif "opened_on:openedOn" not in s:
    raise SystemExit('No se encontró opened_on en Solicitud.tsx')

needle = '<Input label="Primera fecha de pago (opcional)" type="date" value={first} onChange={e=>setFirst(e.target.value)}/>'
insert = '<label className="block text-sm font-medium">Fecha real de otorgamiento del crédito<input required type="date" max={new Date().toLocaleDateString(\'en-CA\')} value={openedOn} onChange={e=>setOpenedOn(e.target.value)} className="mt-1 w-full rounded-xl border border-slate-200 bg-white p-3"/><span className="mt-1 block text-xs font-normal text-slate-500">Puedes registrar una fecha anterior si el dinero se entregó días antes de capturarlo. La fecha de captura queda registrada por separado.</span></label><Input label="Primera fecha de pago (opcional)" type="date" value={first} onChange={e=>setFirst(e.target.value)}/>'
if needle in s:
    s = s.replace(needle, insert, 1)
elif "Fecha real de otorgamiento del crédito" not in s:
    raise SystemExit('No se encontró el control de primera fecha de pago')

p.write_text(s)
print('Fecha real de otorgamiento editable integrada en Solicitud.tsx')
