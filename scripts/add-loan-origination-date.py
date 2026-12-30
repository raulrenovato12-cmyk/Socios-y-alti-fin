from pathlib import Path

project = Path(__import__("os").environ["PROJECT_DIR"])
path = project / "src/pages/Solicitud.tsx"
s = path.read_text(encoding="utf-8")

old = "const [first,setFirst]=useState('');const [loading,setLoading]=useState(true)"
new = "const [openedOn,setOpenedOn]=useState(()=>new Date().toLocaleDateString('en-CA'));const [first,setFirst]=useState('');const [loading,setLoading]=useState(true)"
if old in s:
    s = s.replace(old, new, 1)
elif "const [openedOn,setOpenedOn]" not in s:
    raise SystemExit("No se encontró el bloque de estado esperado en Solicitud.tsx")

old = "const today=new Date().toLocaleDateString('en-CA');const selectedRate=Number(rate);"
new = "const selectedRate=Number(rate);"
if old in s:
    s = s.replace(old, new, 1)
elif "const selectedRate=Number(rate);" not in s:
    raise SystemExit("No se encontró el cálculo de tarifa esperado")

old = "protection_agreed:quote.fondo_total,opened_on:today,first_payment_on:first||null"
new = "protection_agreed:quote.fondo_total,opened_on:openedOn,first_payment_on:first||null"
if old in s:
    s = s.replace(old, new, 1)
elif "opened_on:openedOn" not in s:
    raise SystemExit("No se encontró el campo opened_on esperado")

needle = '<Input label="Primera fecha de pago (opcional)" type="date" value={first} onChange={e=>setFirst(e.target.value)}/>'
insert = '<label className="block text-sm font-medium">Fecha real de otorgamiento del crédito<input required type="date" max={new Date().toLocaleDateString(\'en-CA\')} value={openedOn} onChange={e=>setOpenedOn(e.target.value)} className="mt-1 w-full rounded-xl border border-slate-200 bg-white p-3"/><span className="mt-1 block text-xs font-normal text-slate-500">Puedes registrar una fecha anterior si el dinero se entregó días antes de capturarlo. La fecha de captura queda registrada por separado.</span></label><Input label="Primera fecha de pago (opcional)" type="date" value={first} onChange={e=>setFirst(e.target.value)}/>'
if needle in s:
    s = s.replace(needle, insert, 1)
elif "Fecha real de otorgamiento del crédito" not in s:
    raise SystemExit("No se encontró el control de primera fecha de pago")

path.write_text(s, encoding="utf-8")
print("Fecha real de otorgamiento editable integrada en Solicitud.tsx")
