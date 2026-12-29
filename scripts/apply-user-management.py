from pathlib import Path

project = next(Path("extracted").rglob("package.json")).parent
pages = project / "src/pages"
pages.mkdir(parents=True, exist_ok=True)

(pages / "Usuarios.tsx").write_text(r'''import { useEffect, useState } from 'react'
import { KeyRound, RefreshCw, ShieldCheck, UserPlus, UserRoundX } from 'lucide-react'
import { Card, Button, Input, Badge, Spinner, EmptyState } from '../components/ui'
import { supabase } from '../lib/supabase'
import { useAuth } from '../contexts/AuthContext'

type TeamMember = {
  id: string
  full_name: string
  role: 'gerencia' | 'contraloria' | 'asesor'
  phone_e164: string
  active: boolean
  has_account: boolean
  activation_pending: boolean
  activation_expires_at: string | null
}

const roleLabels: Record<string, string> = {
  gerencia: 'Gerencia',
  contraloria: 'Contraloría',
  asesor: 'Asesor',
}

export default function Usuarios() {
  const { isGerencia } = useAuth()
  const [members, setMembers] = useState<TeamMember[]>([])
  const [fullName, setFullName] = useState('')
  const [phone, setPhone] = useState('')
  const [role, setRole] = useState<'gerencia' | 'contraloria' | 'asesor'>('asesor')
  const [activationCode, setActivationCode] = useState('')
  const [activationExpiry, setActivationExpiry] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function invoke(action: string, payload: Record<string, unknown> = {}) {
    const result = await supabase.functions.invoke('manage-team-members', {
      body: { action, ...payload },
    })
    if (result.error) throw new Error(result.error.message)
    if (result.data?.error) throw new Error(result.data.error)
    return result.data
  }

  async function load() {
    setLoading(true)
    setError('')
    try {
      const data = await invoke('list')
      setMembers(data?.members ?? [])
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo cargar el equipo.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void load() }, [])

  async function createMember(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true)
    setError('')
    setMessage('')
    setActivationCode('')
    try {
      const data = await invoke('create', { full_name: fullName, phone, role })
      setActivationCode(String(data.activation_code ?? ''))
      setActivationExpiry('48 horas')
      setMessage('Usuario creado. Comparte el código de activación por un canal privado.')
      setFullName('')
      setPhone('')
      setRole('asesor')
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo crear el usuario.')
    } finally {
      setSaving(false)
    }
  }

  async function updateMember(member: TeamMember, changes: Record<string, unknown>) {
    setBusyId(member.id)
    setError('')
    setMessage('')
    try {
      await invoke('update', { id: member.id, ...changes })
      setMessage('Permisos y estado del usuario actualizados.')
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo actualizar el usuario.')
    } finally {
      setBusyId(null)
    }
  }

  async function resendActivation(member: TeamMember) {
    setBusyId(member.id)
    setError('')
    setMessage('')
    setActivationCode('')
    try {
      const data = await invoke('resend_activation', { id: member.id })
      setActivationCode(String(data.activation_code ?? ''))
      setActivationExpiry('48 horas')
      setMessage('Se generó un nuevo código. El anterior quedó invalidado.')
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo generar otro código.')
    } finally {
      setBusyId(null)
    }
  }

  if (!isGerencia) return <div className="p-5 text-sm text-red-700">Acceso exclusivo de Gerencia.</div>

  return <div className="px-4 py-5 space-y-4">
    <div className="flex items-center justify-between gap-3">
      <div>
        <h1 className="text-xl font-bold text-[#0B1F3A]">Administración de usuarios</h1>
        <p className="text-xs text-slate-500">Altas, roles, activación y bloqueo lógico del equipo.</p>
      </div>
      <Button size="sm" variant="secondary" onClick={() => void load()}><RefreshCw size={15}/></Button>
    </div>

    {error && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
    {message && <p className="rounded-xl bg-emerald-50 p-3 text-sm text-emerald-800">{message}</p>}

    {activationCode && <Card className="border border-amber-300 bg-amber-50 p-4 space-y-2">
      <div className="flex items-center gap-2 font-semibold text-amber-900"><KeyRound size={18}/> Código de activación de un solo uso</div>
      <p className="text-3xl font-bold tracking-widest text-[#0B1F3A]">{activationCode}</p>
      <p className="text-xs text-amber-900">Vigencia: {activationExpiry}. Entrégalo directamente al colaborador; no se vuelve a mostrar después de salir de esta pantalla.</p>
    </Card>}

    <Card className="p-4 space-y-3">
      <h2 className="flex items-center gap-2 font-semibold text-[#0B1F3A]"><UserPlus size={18}/> Alta de colaborador</h2>
      <form onSubmit={createMember} className="space-y-3">
        <Input label="Nombre completo" value={fullName} onChange={e => setFullName(e.target.value)} required placeholder="Nombre del colaborador"/>
        <Input label="Teléfono celular" type="tel" value={phone} onChange={e => setPhone(e.target.value)} required placeholder="10 dígitos"/>
        <label className="block text-sm font-medium">Rol
          <select value={role} onChange={e => setRole(e.target.value as TeamMember['role'])} className="mt-1 w-full rounded-xl border border-slate-200 bg-white p-3">
            <option value="asesor">Asesor</option>
            <option value="contraloria">Contraloría</option>
            <option value="gerencia">Gerencia</option>
          </select>
        </label>
        <p className="text-xs text-slate-500">El usuario iniciará sesión con su teléfono y una contraseña nueva de al menos 12 caracteres.</p>
        <Button type="submit" variant="gold" className="w-full" disabled={saving || fullName.trim().length < 3 || phone.replace(/\D/g, '').length < 10}>
          {saving ? 'Creando usuario…' : 'Crear usuario y generar código'}
        </Button>
      </form>
    </Card>

    <section className="space-y-2">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-[#0B1F3A]">Equipo registrado</h2>
        <span className="text-xs text-slate-500">{members.length} usuarios</span>
      </div>
      {loading ? <Spinner/> : members.length === 0 ? <EmptyState title="Sin usuarios" description="Todavía no hay colaboradores registrados."/> :
        members.map(member => <Card key={member.id} className="p-3 space-y-3">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="font-semibold text-[#0B1F3A]">{member.full_name}</p>
              <p className="text-xs text-slate-500">{member.phone_e164}</p>
              <p className="mt-1 text-xs text-slate-500">{member.has_account ? 'Cuenta activada' : member.activation_pending ? 'Invitación pendiente' : 'Pendiente de activación'}</p>
            </div>
            <Badge color={member.active ? 'green' : 'red'}>{member.active ? 'Activo' : 'Bloqueado'}</Badge>
          </div>
          <div className="flex items-center gap-2">
            <label className="flex-1 text-xs text-slate-500">Rol
              <select value={member.role} disabled={busyId === member.id} onChange={e => void updateMember(member, { role: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-200 bg-white p-2 text-sm text-[#0B1F3A]">
                <option value="asesor">Asesor</option>
                <option value="contraloria">Contraloría</option>
                <option value="gerencia">Gerencia</option>
              </select>
            </label>
            <div className="flex flex-col gap-2 pt-4">
              <Button size="sm" variant="secondary" disabled={busyId === member.id} onClick={() => void updateMember(member, { active: !member.active })}>
                {member.active ? <><UserRoundX size={14}/> Bloquear</> : <><ShieldCheck size={14}/> Reactivar</>}
              </Button>
              {!member.has_account && member.active && <Button size="sm" variant="secondary" disabled={busyId === member.id} onClick={() => void resendActivation(member)}>
                <KeyRound size={14}/> Nuevo código
              </Button>}
            </div>
          </div>
        </Card>)
      }
    </section>
    <p className="text-[11px] text-slate-400">Los usuarios no se eliminan físicamente: se bloquean y sus cambios quedan sujetos a auditoría. No se permite desactivar al último usuario activo de Gerencia.</p>
  </div>
}
''', encoding='utf-8')

auth = project / "src/contexts/AuthContext.tsx"
source = auth.read_text(encoding="utf-8")
old = "  return PHONE_EMAILS[digits] ?? ''"
new = "  return PHONE_EMAILS[digits] ?? (digits.length === 10 ? `usuario+${digits}@alianta.mx` : '')"
if old not in source:
    raise SystemExit("AuthContext phone mapping anchor not found.")
auth.write_text(source.replace(old, new), encoding="utf-8")

profile = project / "src/pages/Perfil.tsx"
source = profile.read_text(encoding="utf-8")
source = source.replace("if (newPass.length < 6)", "if (newPass.length < 12)")
source = source.replace("La contraseña debe tener al menos 6 caracteres", "La contraseña debe tener al menos 12 caracteres")
source = source.replace("Mínimo 6 caracteres", "Mínimo 12 caracteres")
profile.write_text(source, encoding="utf-8")

print("Applied dynamic phone login, 12-character password minimum, and user administration screen.")
