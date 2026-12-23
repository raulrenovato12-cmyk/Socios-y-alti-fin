from pathlib import Path
import re

project = next(Path("extracted").rglob("package.json")).parent
pages = project / "src/pages"

# Contraloría releases only submitted payroll periods through a narrow database RPC.
nomina = pages / "Nomina.tsx"
source = nomina.read_text(encoding="utf-8")
source = source.replace(
    "const {usuario,isGerencia}=useAuth()",
    "const {usuario,isGerencia,isContraloria}=useAuth()"
)
if "async function release(" not in source:
    anchor = " async function status(id:string,next:string){"
    release = """ async function release(id:string){
  setSaving(true);setError('')
  const {error:e}=await supabase.rpc('release_payroll_period',{p_period_id:id})
  if(e)setError(e.message);else await load()
  setSaving(false)
 }
"""
    if anchor not in source:
        raise SystemExit("Payroll status handler anchor not found.")
    source = source.replace(anchor, release + anchor)
if "Liberar nómina" not in source:
    anchor = "{p.status==='submitted'&&<button onClick={()=>void status(p.id,'approved')} className=\"rounded bg-slate-100 px-3 py-1 text-xs\">Aprobar</button>}"
    addition = anchor + "{isContraloria&&p.status==='submitted'&&<button disabled={saving} onClick={()=>void release(p.id)} className=\"rounded bg-[#0B1F3A] px-3 py-1 text-xs text-white\">Liberar nómina</button>}"
    if anchor not in source:
        raise SystemExit("Submitted payroll action anchor not found.")
    source = source.replace(anchor, addition)
nomina.write_text(source, encoding="utf-8")

# Make the cash/protection split explicit in accounting without treating protected funds as operating profit.
accounting = pages / "Contabilidad.tsx"
source = accounting.read_text(encoding="utf-8")
if "cashInflow:" not in source:
    source = source.replace(
        "protection: payments.reduce((s,r)=>s+Number(r.protection_component||0),0),",
        "protection: payments.reduce((s,r)=>s+Number(r.protection_component||0),0),\n    cashInflow: payments.reduce((s,r)=>s+Number(r.amount||0)+Number(r.protection_component||0),0),"
    )
    source = source.replace(
        "const net = sums.income - sums.expense",
        "const net = sums.income - sums.expense\n  const cashAfterExpenses = sums.cashInflow - sums.expense"
    )
    source = source.replace(
        "{tile('Cobranza registrada',sums.income)}{tile('Gastos registrados',sums.expense)}{tile('Recuperación de capital',sums.capital)}{tile('Utilidad registrada',sums.profit)}{tile('Fondo de protección',sums.protection)}{tile('Flujo neto de caja',net)}",
        "{tile('Cobranza operativa',sums.income)}{tile('Gastos registrados',sums.expense)}{tile('Recuperación de capital',sums.capital)}{tile('Utilidad cobrada',sums.profit)}{tile('Fondo de protección',sums.protection)}{tile('Efectivo total recibido',sums.cashInflow)}{tile('Disponible operativo',net)}{tile('Efectivo menos gastos',cashAfterExpenses)}"
    )
accounting.write_text(source, encoding="utf-8")

# Give Contraloría access to review-only navigation entries.
layout = project / "src/components/Layout.tsx"
ui = layout.read_text(encoding="utf-8")
match = re.search(r"const navContraloria = \[.*?\n\s*\]", ui, re.S)
if not match:
    raise SystemExit("Contraloría navigation block not found.")
block = match.group(0)
items = []
if "to: '/nomina'" not in block:
    items.append("  { to: '/nomina', icon: User, label: 'Nómina' },")
if "to: '/cierre'" not in block:
    items.append("  { to: '/cierre', icon: ClipboardCheck, label: 'Cierre' },")
if items:
    block = block[:-1].rstrip() + "\n" + "\n".join(items) + "\n]"
    ui = ui[:match.start()] + block + ui[match.end():]
layout.write_text(ui, encoding="utf-8")
print("Applied accounting cash/protection split and Contraloría payroll-release UI.")
