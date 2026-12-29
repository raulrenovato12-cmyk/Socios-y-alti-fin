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
if "from 'react'" not in source:
    source = "import { useEffect, useState } from 'react'\\n" + source
elif "useEffect" not in source.split("from 'react'")[0]:
    source = re.sub(r"import \\{([^}]+)\\} from 'react'", lambda m: "import { " + m.group(1).strip() + ", useEffect, useState } from 'react'", source, count=1)
if "import { supabase } from './lib/supabase'" not in source:
    source = "import { supabase } from './lib/supabase'\\n" + source
if "import Usuarios from './pages/Usuarios'" not in source:
    import_anchor = "import Respaldo from './pages/Respaldo'"
    if import_anchor not in source:
        raise SystemExit("Respaldo import anchor not found.")
    source = source.replace(import_anchor, import_anchor + "\nimport Usuarios from './pages/Usuarios'", 1)

if '<Route path="usuarios" element={<Usuarios />} />' not in source:
    route_anchor = '<Route path="nomina" element={<Nomina />} />'
    if route_anchor not in source:
        raise SystemExit("Nomina route anchor not found.")
    source = source.replace(route_anchor, '<Route path="usuarios" element={<Usuarios />} />\n        ' + route_anchor, 1)
if "function RoleRoute(" not in source:
    anchor = "function PrivateRoute("
    if anchor not in source:
        raise SystemExit("PrivateRoute anchor not found.")
    guard = """function RoleRoute({ children, allow, permission }: {
  children: React.ReactNode
  allow: Array<'gerencia' | 'contraloria' | 'asesor'>
  permission?: string
}) {
  const { usuario } = useAuth()
  const [authorized, setAuthorized] = useState(!permission)
  const [checking, setChecking] = useState(Boolean(permission))
  useEffect(() => {
    let active = true
    if (!permission) { setAuthorized(true); setChecking(false); return }
    setChecking(true)
    supabase.rpc('has_app_permission', { p_permission_key: permission }).then(({ data, error }) => {
      if (active) { setAuthorized(!error && data === true); setChecking(false) }
    })
    return () => { active = false }
  }, [permission, usuario?.rol])
  if (!usuario || !allow.includes(usuario.rol)) return <Navigate to="/" replace />
  if (checking) return <div className="p-5 text-sm text-slate-500">Validando permisos…</div>
  if (!authorized) return <Navigate to="/" replace />
  return <>{children}</>
}

"""
    source = source.replace(anchor, guard + anchor, 1)

routes = {
    "/": ("Dashboard", ["gerencia", "contraloria", "asesor"], "dashboard.view"),
    "clientes": ("Clientes", ["gerencia", "contraloria", "asesor"], "clients.view"),
    "cotizador": ("Cotizador", ["gerencia", "asesor"], "credit.create"),
    "cobranza": ("Cobranza", ["gerencia", "asesor"], "collection.register"),
    "cierre": ("Cierre", ["gerencia", "contraloria", "asesor"], "cash_closings.view"),
    "perfil": ("Perfil", ["gerencia", "contraloria", "asesor"], None),
    "solicitud": ("Solicitud", ["gerencia", "asesor"], "credit.create"),
    "autorizaciones": ("Autorizaciones", ["gerencia"], "credit.approve"),
    "gastos": ("Gastos", ["gerencia"], "expenses.create"),
    "auditoria": ("Auditoria", ["gerencia", "contraloria"], "audit.view"),
    "respaldo": ("Respaldo", ["gerencia"], "backups.manage"),
    "usuarios": ("Usuarios", ["gerencia"], "users.manage"),
    "nomina": ("Nomina", ["gerencia", "contraloria"], "payroll.view"),
    "tesoreria": ("Tesoreria", ["gerencia", "contraloria"], "treasury.view"),
    "contabilidad": ("Contabilidad", ["gerencia", "contraloria"], "accounting.view"),
    "riesgo": ("Riesgo", ["gerencia", "contraloria"], "risk.view"),
    "analisis": ("Analisis", ["gerencia", "contraloria"], "analytics.view"),
}
for path, (component, roles, permission) in routes.items():
    old = f'<Route path="{path}" element={{<{component} />}} />'
    allow = ", ".join("'" + role + "'" for role in roles)
    permission_prop = "" if permission is None else f' permission="{permission}"'
    new = f'<Route path="{path}" element={{<RoleRoute allow={{[{allow}]}{permission_prop}><{component} /></RoleRoute>}} />'
    if new in source:
        continue
    if old not in source:
        raise SystemExit(f"Expected route not found or changed: {path}")
    source = source.replace(old, new, 1)

app.write_text(source, encoding="utf-8")
print("Applied Contraloría review navigation and route-level role guards.")
