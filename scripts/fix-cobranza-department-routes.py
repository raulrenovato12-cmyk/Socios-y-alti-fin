from pathlib import Path
project=next(Path('extracted').rglob('package.json')).parent
app=project/'src/App.tsx'
s=app.read_text()
if "import CobranzaPendientes from './pages/CobranzaPendientes'" not in s:
 s=s.replace("import CobranzaCampo from './pages/CobranzaCampo'","import CobranzaCampo from './pages/CobranzaCampo'\nimport CobranzaPendientes from './pages/CobranzaPendientes'")
if '<Route path="campo-cobranza-pendientes"' not in s:
 s=s.replace('<Route path="campo-cobranza" element={<CobranzaCampo />} />','<Route path="campo-cobranza" element={<CobranzaCampo />} />\n        <Route path="campo-cobranza-pendientes" element={<CobranzaPendientes />} />')
if "import Usuarios from './pages/Usuarios'" not in s:
 s=s.replace("import Nomina from './pages/Nomina'","import Nomina from './pages/Nomina'\nimport Usuarios from './pages/Usuarios'")
if '<Route path="usuarios"' not in s:
 s=s.replace('<Route path="pendientes" element={<PendientesSemanales />} />','<Route path="pendientes" element={<PendientesSemanales />} />\n        <Route path="usuarios" element={<Usuarios />} />')
app.write_text(s)
layout=project/'src/components/Layout.tsx';s=layout.read_text()
start=s.index('const navGerencia = [');end=s.index('const navContraloria = [',start);block=s[start:end]
if "{ to: '/usuarios'" not in block:
 block=block.replace("  { to: '/pendientes', icon: ListChecks, label: 'Pendientes' },","  { to: '/pendientes', icon: ListChecks, label: 'Pendientes' },\n  { to: '/usuarios', icon: UserPlus, label: 'Usuarios' },")
 s=s[:start]+block+s[end:]
# Keep the Users shortcut exclusively in Gerencia navigation.
start=s.index('const navAsesor = [');end=s.index('const navGerencia = [',start)
advisor=s[start:end].replace("  { to: '/usuarios', icon: UserPlus, label: 'Usuarios' },\n","")
s=s[:start]+advisor+s[end:]
layout.write_text(s)
print('Completed Cobranza/Usuarios routes and Gerencia-only navigation.')
