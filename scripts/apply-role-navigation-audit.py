from pathlib import Path
import re

project = next(Path("extracted").rglob("package.json")).parent

# Contraloría receives the full review surface, but not operational write actions.
layout = project / "src/components/Layout.tsx"
ui = layout.read_text(encoding="utf-8")
match = re.search(r"const navContraloria = \[.*?\n\s*\]", ui, re.S)
if not match:
    raise SystemExit("Contraloría navigation block not found; refusing to guess.")
nav = """const navContraloria = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/clientes', icon: Users, label: 'Clientes' },
  { to: '/cierre', icon: ClipboardCheck, label: 'Cierre' },
  { to: '/auditoria', icon: Shield, label: 'Auditoría' },
  { to: '/tesoreria', icon: Banknote, label: 'Tesorería' },
  { to: '/contabilidad', icon: BookOpen, label: 'Contabilidad' },
  { to: '/riesgo', icon: ShieldAlert, label: 'Riesgo' },
  { to: '/analisis', icon: BarChart3, label: 'Análisis' },
  { to: '/nomina', icon: User, label: 'Nómina' },
]"""
ui = ui[:match.start()] + nav + ui[match.end():]
# Ensure all icons used by the review menu are imported.
import_match = re.search(r"import \{([\s\S]*?)\} from 'lucide-react'", ui)
if not import_match:
    raise SystemExit("lucide-react import not found.")
icons = import_match.group(1)
for icon in ["BookOpen", "ShieldAlert", "BarChart3", "UserCog"]:
    if re.search(r"\b" + icon + r"\b", icons) is None:
        icons = icons.rstrip()
        if icons.endswith(","):
            icons = icons[:-1].rstrip()
        icons = icons + ",\n  " + icon
ui = ui[:import_match.start(1)] + icons + ui[import_match.end(1):]
layout.write_text(ui, encoding="utf-8")

# Enforce role-level route access in addition to the database's RLS policies.
app = project / "src/App.tsx"
source = app.read_text(encoding="utf-8")
react_import = re.search(r"import\s+\{([^}]+)\}\s+from 'react'", source)
if react_import:
    names = [name.strip() for name in react_import.group(1).split(",") if name.strip()]
    for required in ("useEffect", "useState"):
        if required not in names:
            names.append(required)
    source = source[:react_import.start(1)] + ", ".join(names) + source[react_import.end(1):]
elif "from 'react'" not in source:
    source = "import { useEffect, useState } from 'react'\n" + source
else:
    source = "import { useEffect, useState } from 'react'\n" + source
if "import { supabase } from './lib/supabase'" not in source:
    source = "import { supabase } from './lib/supabase'\n" + source

routes = {
    "/": ("Dashboard", ["gerencia", "contraloria", "asesor"], "dashboard.view"),
    "clientes": ("Clientes", ["gerencia", "contraloria", "asesor"], "clients.view"),
    "cotizador": ("Cotizador", ["gerencia", "asesor"], "credit.create"),
    "cobranza": ("Cobranza", ["gerencia", "asesor"], "collection.register"),
    "cierre": ("Cierre", ["gerencia", "contraloria", "asesor"], "cash_closings.view"),
    "perfil": ("Perfil", ["gerencia", "contraloria", "asesor"], None),
    "solicitud": ("Solicitud", ["gerencia", "asesor"], "credit.create"),
    "autorizaciones": ("Autorizaciones", ["gerencia"], "credit.approve"),
    "gastos": ("Gastos", ["gerencia", "contraloria", "asesor"], "expenses.create"),
    "auditoria": ("Auditoria", ["gerencia", "contraloria", "asesor"], "audit.view"),
    "respaldo": ("Respaldo", ["gerencia"], "backups.manage"),
    "usuarios": ("Usuarios", ["gerencia"], "users.manage"),
    "nomina": ("Nomina", ["gerencia", "contraloria", "asesor"], "payroll.view"),
    "tesoreria": ("Tesoreria", ["gerencia", "contraloria", "asesor"], "treasury.view"),
    "contabilidad": ("Contabilidad", ["gerencia", "contraloria", "asesor"], "accounting.view"),
    "riesgo": ("Riesgo", ["gerencia", "contraloria", "asesor"], "risk.view"),
    "analisis": ("Analisis", ["gerencia", "contraloria", "asesor"], "analytics.view"),
}
for path, (component, roles, permission) in routes.items():
    old = f'<Route path="{path}" element={{<{component} />}} />'
    allow = ", ".join("'" + role + "'" for role in roles)
    permission_prop = "" if permission is None else f' permission="{permission}"'
    new = f'<Route path="{path}" element={{<RoleRoute allow={{[{allow}]}}{permission_prop}><{component} /></RoleRoute>}} />'
    if new in source:
        continue
    if old not in source:
        raise SystemExit(f"Expected route not found or changed: {path}")
    source = source.replace(old, new, 1)

app.write_text(source, encoding="utf-8")
print("Applied Contraloría review navigation and route-level role guards.")
