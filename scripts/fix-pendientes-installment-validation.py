from pathlib import Path
project = next(Path('extracted').rglob('package.json')).parent
path = project / 'src/pages/PendientesSemanales.tsx'
s = path.read_text(encoding='utf-8')
old = "if(off<0||off>base||per<=0||per*count<sum)"
new = "if(off<0||off>base||per<=0||per*(count-1)>=sum||per*count<sum)"
if old not in s:
    raise SystemExit('Agreement installment validation anchor not found; refusing unsafe patch.')
path.write_text(s.replace(old,new), encoding='utf-8')
print('Weekly agreement validation now prevents zero or negative final installments.')
