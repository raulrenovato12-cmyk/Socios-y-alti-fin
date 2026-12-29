from pathlib import Path

project = next(Path('extracted').rglob('package.json')).parent
page_source = Path('scripts/pendientes-semanales-page.tsx').read_text(encoding='utf-8')
page_source = page_source.replace(
    "const [show,setShow]=useState(false)",
    "const [show,setShow]=useState(false),[formMode,setFormMode]=useState<'client'|'account'>('client')"
)
page_source = page_source.replace(
    "const begin=(next:string)=>{setShow(show?false:true);setError('');setNotice('');if(next==='client')setTab('clientes');else if(next==='agreement')setTab('convenios');else if(next==='payment')setTab('abonos');else setTab('promesas')}",
    "const begin=(next:string)=>{setFormMode(next==='client'?'client':'account');setShow(true);setError('');setNotice('');if(next==='client'||next==='account')setTab('clientes');else if(next==='agreement')setTab('convenios');else if(next==='payment')setTab('abonos');else setTab('promesas')}"
)
page_source = page_source.replace('onSubmit={name||phone?saveClient:saveAccount}', "onSubmit={formMode==='client'?saveClient:saveAccount}")
page_source = page_source.replace('{name||phone?', "{formMode==='client'?")
page_source = page_source.replace("{name||phone?'Alta de cliente':'Registrar adeudo'}", "{formMode==='client'?'Alta de cliente':'Registrar adeudo'}")
(project / 'src/pages/PendientesSemanales.tsx').write_text(page_source, encoding='utf-8')

types = project / 'src/types/index.ts'
s = types.read_text(encoding='utf-8')
s = s.replace("export type Cartera = 'alianta_nueva' | 'socios_mas' | 'consolidado'", "export type Cartera = 'alianta_nueva' | 'socios_mas' | 'pendientes_semanales' | 'consolidado'")
types.write_text(s, encoding='utf-8')

layout = project / 'src/components/Layout.tsx'
s = layout.read_text(encoding='utf-8')
if 'ListChecks,' not in s:
    s = s.replace('  User,\n', '  User,\n  ListChecks,\n', 1)
s = s.replace("{ id: 'socios_mas', label: 'Socios Más' },\n    { id: 'consolidado'", "{ id: 'socios_mas', label: 'Socios Más' },\n    { id: 'pendientes_semanales', label: 'Pendientes Semanales' },\n    { id: 'consolidado'")
for nav_name in ('navAsesor', 'navGerencia', 'navContraloria'):
    start = s.find(f'const {nav_name} = [')
    if start < 0:
        raise SystemExit(f'{nav_name} not found')
    end = s.find(']', start)
    if "to: '/pendientes'" not in s[start:end]:
        s = s[:end] + "  { to: '/pendientes', icon: ListChecks, label: 'Pendientes' },\n" + s[end:]
s = s.replace(
    "setCarteraActiva(c.id)\n                        setShowCartera(false)",
    "setCarteraActiva(c.id)\n                        setShowCartera(false)\n                        if (c.id === 'pendientes_semanales') navigate('/pendientes')\n                        else if (carteraActiva === 'pendientes_semanales') navigate('/')"
)
layout.write_text(s, encoding='utf-8')

app = project / 'src/App.tsx'
s = app.read_text(encoding='utf-8')
if "import PendientesSemanales from './pages/PendientesSemanales'" not in s:
    s = s.replace("import Respaldo from './pages/Respaldo'", "import Respaldo from './pages/Respaldo'\nimport PendientesSemanales from './pages/PendientesSemanales'")
if '<Route path="pendientes"' not in s:
    s = s.replace('<Route path="nomina" element={<Placeholder module="nomina" />} />', '<Route path="nomina" element={<Placeholder module="nomina" />} />\n        <Route path="pendientes" element={<PendientesSemanales />} />')
app.write_text(s, encoding='utf-8')
print('Pendientes Semanales: selector, role navigation, route and isolated screens applied.')
