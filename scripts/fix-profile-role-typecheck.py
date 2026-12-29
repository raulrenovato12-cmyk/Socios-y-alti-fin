from pathlib import Path
project = next(Path('extracted').rglob('package.json')).parent
path = project / 'src/pages/Perfil.tsx'
source = path.read_text(encoding='utf-8')
source = source.replace("usuario?.rol === 'Asesor'", "usuario?.rol === 'asesor'")
path.write_text(source, encoding='utf-8')
print('Normalized Perfil role comparison for TypeScript.')
