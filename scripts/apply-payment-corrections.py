from pathlib import Path

project = next(Path("extracted").rglob("package.json")).parent

# Payments store the base quota; the protection contribution is collected separately.
cobranza = project / "src/pages/Cobranza.tsx"
s = cobranza.read_text(encoding="utf-8")
replacements = [
    ("type LoanRow = { id:string; portfolio_id:'alianta_nueva'|'socios_mas'; client_id:string; principal:number; scheduled_payment:number; clients?",
     "type LoanRow = { id:string; portfolio_id:'alianta_nueva'|'socios_mas'; client_id:string; principal:number; scheduled_payment:number; term_business_days:number; protection_agreed:number; clients?"),
    ("type Receipt = { receipt:string; verification_code:string; amount:number; paid_on:string; client:string }",
     "type Receipt = { receipt:string; verification_code:string; amount:number; protection_component:number; total_received:number; paid_on:string; client:string }"),
    ("select('id,portfolio_id,client_id,principal,scheduled_payment')",
     "select('id,portfolio_id,client_id,principal,scheduled_payment,term_business_days,protection_agreed')"),
    ("  const pending=useMemo(()=>selected?.installments?.filter(i=>Number(i.amount_paid)<Number(i.amount_due))??[],[selected])",
     "  const protectionPerInstallment=selected?Number(selected.protection_agreed||0)/Math.max(1,Number(selected.term_business_days||1)):0\n  const baseDaily=selected?Number(selected.scheduled_payment)-protectionPerInstallment:0\n  const pending=useMemo(()=>selected?.installments?.filter(i=>Number(i.amount_paid)<Number(i.amount_due))??[],[selected])"),
    ("const row=data as {receipt:string;verification_code:string;amount:number;paid_on:string}",
     "const row=data as {receipt:string;verification_code:string;amount:number;protection_component:number;total_received:number;paid_on:string}"),
    ("Monto: ${formatMoney(receipt.amount)}\\nFecha:",
     "Cuota base: ${formatMoney(receipt.amount)}\\nProtección: ${formatMoney(receipt.protection_component)}\\nTotal recibido: ${formatMoney(receipt.total_received)}\\nFecha:"),
    ("{formatMoney(receipt.amount)}</p></div>",
     "{formatMoney(receipt.total_received)}</p></div>"),
    ("<div className=\"flex justify-between\"><span>Fecha</span><b>{receipt.paid_on}</b></div>",
     "<div className=\"flex justify-between\"><span>Cuota base</span><b>{formatMoney(receipt.amount)}</b></div><div className=\"flex justify-between\"><span>Protección</span><b>{formatMoney(receipt.protection_component)}</b></div><div className=\"flex justify-between font-bold\"><span>Total recibido</span><b>{formatMoney(receipt.total_received)}</b></div><div className=\"flex justify-between\"><span>Fecha</span><b>{receipt.paid_on}</b></div>"),
    ("<div className=\"flex justify-between\"><span>Cuota diaria</span><b>{formatMoney(Number(selected.scheduled_payment))}</b></div><div className=\"flex justify-between mt-1\"><span>Saldo de la cuota seleccionada</span><b>{formatMoney(Number(pending[0]?.amount_due??0)-Number(pending[0]?.amount_paid??0))}</b></div>",
     "<div className=\"flex justify-between\"><span>Total diario a recibir</span><b>{formatMoney(Number(selected.scheduled_payment))}</b></div><div className=\"flex justify-between mt-1\"><span>Cuota base</span><b>{formatMoney(baseDaily)}</b></div><div className=\"flex justify-between mt-1\"><span>Protección diaria</span><b>{formatMoney(protectionPerInstallment)}</b></div><div className=\"flex justify-between mt-1\"><span>Saldo base pendiente</span><b>{formatMoney(Number(pending[0]?.amount_due??0)-Number(pending[0]?.amount_paid??0))}</b></div>"),
    ("<Input label=\"Monto recibido (MXN)\"",
     "<Input label=\"Monto base a registrar (sin protección)\""),
    ("<label className=\"block text-sm font-medium\">Método",
     "<p className=\"text-xs text-slate-500\">La protección se calcula y agrega automáticamente. El recibo mostrará el total de efectivo recibido.</p><label className=\"block text-sm font-medium\">Método"),
    ("El servidor valida el crédito, aplica primero a capital, actualiza la parcialidad y genera folio único.",
     "El servidor distribuye la cuota entre capital y utilidad, suma la protección por separado, actualiza la parcialidad y genera un folio único."),
]
for old, new in replacements:
    if old not in s:
        raise SystemExit("Cobranza patch anchor not found: " + old[:100])
    s = s.replace(old, new, 1)
cobranza.write_text(s, encoding="utf-8")

# Daily cash closeouts must include the protection collected with each base quota.
cierre = project / "src/pages/Cierre.tsx"
s = cierre.read_text(encoding="utf-8")
s = s.replace("const [collected,setCollected]=useState(0);", "const [collected,setCollected]=useState(0); const [baseCollected,setBaseCollected]=useState(0); const [protectionCollected,setProtectionCollected]=useState(0);")
old = "select('amount').eq('paid_on',today)"
new = "select('amount,protection_component').eq('paid_on',today)"
if old not in s: raise SystemExit("Cierre payment select anchor not found.")
s = s.replace(old, new, 1)
old = "setCollected((payments??[]).reduce((s,p)=>s+Number(p.amount),0))"
new = "const baseTotal=(payments??[]).reduce((s,p)=>s+Number(p.amount||0),0);const protectionTotal=(payments??[]).reduce((s,p)=>s+Number(p.protection_component||0),0);setBaseCollected(baseTotal);setProtectionCollected(protectionTotal);setCollected(baseTotal+protectionTotal)"
if old not in s: raise SystemExit("Cierre total calculation anchor not found.")
s = s.replace(old, new, 1)
old = "<p className=\"text-xs text-slate-500\">Total de pagos confirmados</p>"
new = "<p className=\"text-xs text-slate-500\">Efectivo total recibido</p><div className=\"mt-2 flex justify-between text-xs text-slate-500\"><span>Cuotas base</span><b>{formatMoney(baseCollected)}</b></div><div className=\"flex justify-between text-xs text-slate-500\"><span>Protección</span><b>{formatMoney(protectionCollected)}</b></div>"
if old not in s: raise SystemExit("Cierre summary label anchor not found.")
s = s.replace(old, new, 1)
cierre.write_text(s, encoding="utf-8")

# Executive and home dashboards report cash received, with the base/protection split visible in KPIs.
dashboard = project / "src/pages/Dashboard.tsx"
s = dashboard.read_text(encoding="utf-8")
s = s.replace("select('amount').eq('paid_on',today)", "select('amount,protection_component').eq('paid_on',today)", 1)
s = s.replace("paid:(payments??[]).reduce((s,p)=>s+Number(p.amount),0)", "paid:(payments??[]).reduce((s,p)=>s+Number(p.amount||0)+Number(p.protection_component||0),0)", 1)
s = s.replace('title="Cobrado hoy" value={formatMoney(stats.paid)} subtitle="Pagos confirmados"', 'title="Efectivo recibido hoy" value={formatMoney(stats.paid)} subtitle="Cuota base + protección"', 1)
dashboard.write_text(s, encoding="utf-8")

analisis = project / "src/pages/Analisis.tsx"
s = analisis.read_text(encoding="utf-8")
s = s.replace("type Payment = { id:string; amount:number|string; capital_component:number|string|null; profit_component:number|string|null; paid_on:string }",
              "type Payment = { id:string; amount:number|string; capital_component:number|string|null; protection_component:number|string|null; profit_component:number|string|null; paid_on:string }")
s = s.replace("select('id,amount,capital_component,profit_component,paid_on')",
              "select('id,amount,capital_component,protection_component,profit_component,paid_on')")
s = s.replace("const capital=recentPayments.reduce((s,p)=>s+Number(p.capital_component||0),0)",
              "const protection=recentPayments.reduce((s,p)=>s+Number(p.protection_component||0),0)\n    const cashReceived=collected+protection\n    const capital=recentPayments.reduce((s,p)=>s+Number(p.capital_component||0),0)")
s = s.replace("const total=payments.filter(p=>p.paid_on===key).reduce((s,p)=>s+Number(p.amount||0),0)",
              "const total=payments.filter(p=>p.paid_on===key).reduce((s,p)=>s+Number(p.amount||0)+Number(p.protection_component||0),0)")
s = s.replace("return {collected,capital,profit,spent,net:collected-spent,active:",
              "return {collected,protection,cashReceived,capital,profit,spent,net:cashReceived-spent,active:")
s = s.replace('<KPICard title="Cobranza 30 días" value={formatMoney(data.collected)} subtitle="Pagos registrados"/>',
              '<KPICard title="Cobranza base 30 días" value={formatMoney(data.collected)} subtitle="Cuotas sin protección"/><KPICard title="Protección 30 días" value={formatMoney(data.protection)} subtitle="Fondo separado"/><KPICard title="Efectivo recibido 30 días" value={formatMoney(data.cashReceived)} subtitle="Cuotas + protección"/>')
s = s.replace('<KPICard title="Flujo neto" value={formatMoney(data.net)} subtitle="Cobranza menos gastos"/>',
              '<KPICard title="Flujo neto de caja" value={formatMoney(data.net)} subtitle="Efectivo recibido menos gastos"/>')
s = s.replace("Cobranza diaria · 7 días", "Efectivo recibido · 7 días")
s = s.replace("formatMoney(data.collected/30)", "formatMoney(data.cashReceived/30)")
analisis.write_text(s, encoding="utf-8")

print("Separated base quota and protection across collection, closeout, and KPI screens.")
