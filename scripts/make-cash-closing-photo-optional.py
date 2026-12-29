from pathlib import Path

project = Path(__import__("os").environ.get("PROJECT_DIR", "."))
path = project / "src/pages/Cierre.tsx"
source = path.read_text(encoding="utf-8")

old_submit = """  async function submit(){if(!usuario||!deposit||!reference||!photo)return;setSaving(true);setError('');try{
    const ext=photo.name.split('.').').lower()
"""
# Replace the complete submit function using stable function boundaries.
start = source.find("  async function submit(){")
end = source.find("  async function review(", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate Cierre submit/review functions; refusing to patch.")
submit = """  async function submit(){if(!usuario||!deposit||!reference)return;setSaving(true);setError('');try{
    let path:string|null=null
    if(photo){
      const ext=photo.name.split('.').pop()?.toLowerCase()||'jpg'
      path=`closeouts/${usuario.id}/${today}-${Date.now()}.${ext}`
      const {error:up}=await supabase.storage.from('alianta-private').upload(path,photo,{contentType:photo.type||'image/jpeg',upsert:false})
      if(up)throw up
    }
    const {error:ins}=await supabase.from('cash_closings').insert({portfolio_id:portfolio,business_date:today,collected_total:collected,deposit_amount:Number(deposit),bank_reference:reference.trim(),receipt_path:path,notes:notes.trim()||null,submitted_by:usuario.id})
    if(ins){if(path)await supabase.storage.from('alianta-private').remove([path]);throw ins}
    setDeposit('');setReference('');setPhoto(null);setNotes('')
    await load()
  }catch(e){setError(e instanceof Error?e.message:'No se pudo enviar el cierre.')}finally{setSaving(false)}}
"""
source = source[:start] + submit + source[end:]

source = source.replace('capture="environment" onChange={e=>setPhoto(e.target.files?.[0]??null)} className="mt-2 block w-full text-sm" required/>',
                        'capture="environment" onChange={e=>setPhoto(e.target.files?.[0]??null)} className="mt-2 block w-full text-sm"/>')
source = source.replace('Se exige fotografía y referencia bancaria para enviar el cierre.',
                        'La fotografía del comprobante es opcional; la referencia bancaria es obligatoria.')
source = source.replace('disabled={!deposit||!reference||!photo||saving||loading}',
                        'disabled={!deposit||!reference||saving||loading}')
path.write_text(source, encoding="utf-8")
print("Cierre de caja: fotografía opcional; depósito y referencia siguen siendo obligatorios.")
