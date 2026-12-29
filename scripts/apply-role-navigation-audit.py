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
    guard = """function RoleRoute({ children, allow }: {
  children: React.ReactNode
  allow: Array<'gerencia' | 'contraloria' | 'asesor'>
}) {
  const { usuario } = useAuth()
  if (!usuario || !allow.includes(usuario.rol)) return <Navigate to="/" replace />
  return <>{children}</>
}

"""
    source = source.replace(anchor, guard + anchor, 1)

routes = {
    "clientes": ("Clientes", ["gerencia", "contraloria", "asesor"]),
    "cotizador": ("Cotizador", ["gerencia", "asesor"]),
    "cobranza": ("Cobranza", ["gerencia", "asesor"]),
    "cierre": ("Cierre", ["gerencia", "contraloria", "asesor"]),
    "perfil": ("Perfil", ["gerencia", "contraloria", "asesor"]),
    "solicitud": ("Solicitud", ["gerencia", "asesor"]),
    "autorizaciones": ("Autorizaciones", ["gerencia"]),
    "gastos": ("Gastos", ["gerencia"]),
    "auditoria": ("Auditoria", ["gerencia", "contraloria"]),
    "respaldo": ("Respaldo", ["gerencia"]),
    "usuarios": ("Usuarios", ["gerencia"]),
    "nomina": ("Nomina", ["gerencia", "contraloria"]),
    "tesoreria": ("Tesoreria", ["gerencia", "contraloria"]),
    "contabilidad": ("Contabilidad", ["gerencia", "contraloria"]),
    "riesgo": ("Riesgo", ["gerencia", "contraloria"]),
    "analisis": ("Analisis", ["gerencia", "contraloria"]),
}
for path, (component, roles) in routes.items():
    old = f'<Route path="{path}" element={{<{component} />}} />'
    allow = ", ".join("'" + role + "'" for role in roles)
    new = f'<Route path="{path}" element={{<RoleRoute allow={{[{allow}]}}><{component} /></RoleRoute>}} />'
    if new in source:
        continue
    if old not in source:
        raise SystemExit(f"Expected route not found or changed: {path}")
    source = source.replace(old, new, 1)

app.write_text(source, encoding="utf-8")
print("Applied Contraloría review navigation and route-level role guards.")
