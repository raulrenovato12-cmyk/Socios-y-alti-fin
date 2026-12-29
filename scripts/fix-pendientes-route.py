from pathlib import Path
import re
project = next(Path('extracted').rglob('package.json')).parent
app = project / 'src/App.tsx'
s = app.read_text(encoding='utf-8')
if "import PendientesSemanales from './pages/PendientesSemanales'" not in s:
    s = s.replace("import Respaldo from './pages/Respaldo'", "import Respaldo from './pages/Respaldo'\nimport PendientesSemanales from './pages/PendientesSemanales'")
if '<Route path="pendientes"' not in s:
    anchor = re.search(r'\n\s*</Route>\s*\n\s*<Route path="\*" ', s)
    if not anchor:
        anchor = re.search(r'\n\s*</Route>\s*\n\s*<Route\s+path="\*" ', s)
    if not anchor:
        raise SystemExit('Authenticated route group closing anchor not found.')
    insertion = '\n        <Route path="pendientes" element={<PendientesSemanales />} />'
    s = s[:anchor.start()] + insertion + s[anchor.start():]
app.write_text(s, encoding='utf-8')
print('Verified Pendientes Semanales route after existing operational modules are applied.')
