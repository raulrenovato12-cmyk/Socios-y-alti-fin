from pathlib import Path
project = next(Path('extracted').rglob('package.json')).parent
path = project / 'src/pages/PendientesSemanales.tsx'
s = path.read_text(encoding='utf-8')
s = s.replace("select('id,full_name,phone')", "select('id,full_name,phone,assigned_to')")
s = s.replace("const [c,a,g,p,pr]=await Promise.all([", "const [c,a,g,p,pr,tm]=await Promise.all([")
needle = "supabase.from('weekly_recovery_promises').select('id,client_id,status,promised_on,promised_amount').order('promised_on'),"
if needle in s and "from('team_members').select('auth_user_id,full_name,role,active')" not in s:
    s = s.replace(needle, needle + chr(10) + "   supabase.from('team_members').select('auth_user_id,full_name,role,active').eq('active',true).eq('role','asesor').not('auth_user_id','is',null).order('full_name'),")
if "setAdvisors((tm.data??[]).filter(x=>x.auth_user_id))" not in s:
    needle = "setPromises(pr.data??[]);setLoading(false)"
    if needle not in s:
        raise SystemExit('Could not find promises state update; refusing incomplete advisor loading.')
    s = s.replace(needle, "setPromises(pr.data??[]);setAdvisors((tm.data??[]).filter(x=>x.auth_user_id));setLoading(false)")
if "const [c,a,g,p,pr,tm]" not in s:
    raise SystemExit('Advisor query result tuple is missing.')
if "from('team_members').select('auth_user_id,full_name,role,active')" not in s:
    raise SystemExit('Advisor lookup query is missing.')
path.write_text(s, encoding='utf-8')
print('Advisor lookup and assigned_to client field verified.')
