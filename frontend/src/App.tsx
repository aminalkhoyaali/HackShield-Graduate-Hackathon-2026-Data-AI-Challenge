
import { useState } from 'react'
import {
  LayoutDashboard, FileText, Search, ShieldCheck,
  AlertTriangle, Settings, Bell, ChevronDown,
  ArrowUpRight, ArrowDownRight, Car, Clock,
  CheckCircle2, Eye, Menu, Plus, Download,
  Activity, Users, CircleDollarSign
} from 'lucide-react'

const claims = [
  { id: 'CLM-SYN-001', name: 'Collision latérale', date: '18 Nov 2026', amount: '1 850 €', status: 'Couvert', color: 'green', risk: 'Faible' },
  { id: 'CLM-SYN-002', name: 'Dommage avant', date: '22 Nov 2026', amount: '4 200 €', status: 'À vérifier', color: 'orange', risk: 'Modéré' },
  { id: 'CLM-SYN-003', name: 'Collision importante', date: '25 Nov 2026', amount: '9 800 €', status: 'Fraude suspectée', color: 'red', risk: 'Élevé' },
  { id: 'CLM-SYN-004', name: 'Panne mécanique', date: '28 Nov 2026', amount: '3 100 €', status: 'Non couvert', color: 'gray', risk: 'Faible' },
]

const navigation = [
  { name: 'Dashboard', icon: LayoutDashboard },
  { name: 'Sinistres', icon: FileText },
  { name: 'Analyse IA', icon: Search },
  { name: 'Rapports', icon: Activity },
]

function App() {
  const [active, setActive] = useState('Dashboard')
  const [mobileOpen, setMobileOpen] = useState(false)

  return (
    <div className="min-h-screen bg-[#f5f7fb] text-slate-800">
      {/* Sidebar */}
      <aside className={`fixed inset-y-0 left-0 z-30 flex w-64 flex-col bg-[#082b68] text-white transition-transform lg:translate-x-0 ${mobileOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex h-20 items-center gap-3 border-b border-white/10 px-7">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white text-xl font-black text-[#0755a5]">
            AXA
          </div>
          <div>
            <p className="text-lg font-bold tracking-wide">VeriClaim</p>
            <p className="text-xs text-blue-200">AI Insurance Platform</p>
          </div>
        </div>

        <div className="px-5 pt-8">
          <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-widest text-blue-300">Menu principal</p>
          <nav className="space-y-2">
            {navigation.map((item) => {
              const Icon = item.icon
              return (
                <button
                  key={item.name}
                  onClick={() => { setActive(item.name); setMobileOpen(false) }}
                  className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition ${
                    active === item.name
                      ? 'bg-white text-[#0755a5] shadow-lg'
                      : 'text-blue-100 hover:bg-white/10'
                  }`}
                >
                  <Icon size={19} />
                  {item.name}
                </button>
              )
            })}
          </nav>
        </div>

        <div className="mt-auto px-5 pb-7">
          <div className="rounded-2xl bg-white/10 p-4">
            <div className="mb-3 flex items-center gap-2">
              <ShieldCheck size={20} className="text-blue-200" />
              <span className="text-sm font-semibold">Protection IA</span>
            </div>
            <p className="text-xs leading-5 text-blue-100">
              Analyse intelligente et sécurisée des dossiers d'assurance.
            </p>
          </div>
          <button className="mt-5 flex w-full items-center gap-3 px-3 text-sm text-blue-100 hover:text-white">
            <Settings size={18} /> Paramètres
          </button>
        </div>
      </aside>

      {mobileOpen && (
        <button
          aria-label="Fermer le menu"
          onClick={() => setMobileOpen(false)}
          className="fixed inset-0 z-20 bg-black/40 lg:hidden"
        />
      )}

      {/* Main */}
      <main className="min-h-screen lg:ml-64">
        {/* Topbar */}
        <header className="sticky top-0 z-10 flex h-20 items-center justify-between border-b border-slate-200 bg-white/95 px-5 backdrop-blur md:px-8">
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileOpen(!mobileOpen)} className="rounded-lg p-2 hover:bg-slate-100 lg:hidden">
              <Menu size={22} />
            </button>
            <div>
              <p className="text-sm text-slate-400">Espace de gestion / {active}</p>
              <h1 className="text-lg font-bold text-[#082b68]">{active}</h1>
            </div>
          </div>

          <div className="flex items-center gap-3 md:gap-5">
            <button aria-label="Notifications" className="relative rounded-xl p-2 text-slate-500 hover:bg-slate-100">
              <Bell size={21} />
              <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-red-500 ring-2 ring-white" />
            </button>
            <div className="hidden items-center gap-3 border-l border-slate-200 pl-5 sm:flex">
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-blue-100 font-bold text-[#0755a5]">AL</div>
              <div>
                <p className="text-sm font-semibold">Administrateur</p>
                <p className="text-xs text-slate-400">Équipe VeriClaim</p>
              </div>
              <ChevronDown size={16} className="text-slate-400" />
            </div>
          </div>
        </header>

        <div className="space-y-7 p-5 md:p-8">
          {/* Welcome */}
          <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
            <div>
              <p className="text-sm text-slate-500">Mercredi 10 décembre 2026</p>
              <h2 className="mt-1 text-2xl font-bold text-[#082b68]">Bienvenue sur VeriClaim 👋</h2>
              <p className="mt-1 text-sm text-slate-500">Voici un aperçu de vos dossiers de sinistres.</p>
            </div>
            <button onClick={() => setActive('Sinistres')} className="flex items-center justify-center gap-2 rounded-xl bg-[#0755a5] px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-blue-900/10 transition hover:bg-[#063d7b]">
              <Plus size={18} /> Nouveau sinistre
            </button>
          </section>

          {/* KPI cards */}
          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard title="Total des sinistres" value="4" note="Dossiers de démonstration" icon={FileText} color="blue" trend="100%" />
            <StatCard title="Sinistres couverts" value="1" note="Décision automatique" icon={ShieldCheck} color="green" trend="25%" />
            <StatCard title="À vérifier" value="1" note="Intervention humaine" icon={Clock} color="orange" trend="25%" />
            <StatCard title="Fraudes suspectées" value="1" note="Analyse approfondie" icon={AlertTriangle} color="red" trend="25%" />
          </section>

          {/* Charts and summary */}
          <section className="grid gap-6 xl:grid-cols-3">
            <div className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm xl:col-span-2">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-bold text-[#082b68]">Activité des sinistres</h3>
                  <p className="mt-1 text-xs text-slate-400">Répartition des dossiers de démonstration</p>
                </div>
                <span className="rounded-lg bg-blue-50 px-3 py-2 text-xs font-semibold text-[#0755a5]">Vue globale</span>
              </div>
              <div className="mt-8 flex h-48 items-end justify-around gap-5 border-b border-l border-slate-100 px-4">
                {[1, 2, 3, 4, 3, 4, 2].map((height, i) => (
                  <div key={i} className="flex h-full flex-1 flex-col items-center justify-end gap-2">
                    <div style={{ height: `${height * 18}%` }} className="w-full max-w-12 rounded-t-lg bg-gradient-to-t from-[#0755a5] to-blue-300 transition hover:opacity-70" />
                    <span className="text-xs text-slate-400">{['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'][i]}</span>
                  </div>
                ))}
              </div>
              <p className="mt-4 text-center text-xs text-slate-400">Graphique illustratif — données de démonstration</p>
            </div>

            <div className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm">
              <h3 className="font-bold text-[#082b68]">Répartition des dossiers</h3>
              <p className="mt-1 text-xs text-slate-400">État actuel des 4 sinistres</p>
              <div className="mx-auto my-7 flex h-36 w-36 items-center justify-center rounded-full" style={{ background: 'conic-gradient(#16a36a 0% 25%, #f59e0b 25% 50%, #dc3545 50% 75%, #94a3b8 75% 100%)' }}>
                <div className="flex h-24 w-24 flex-col items-center justify-center rounded-full bg-white">
                  <span className="text-3xl font-bold text-[#082b68]">4</span>
                  <span className="text-xs text-slate-400">Dossiers</span>
                </div>
              </div>
              <div className="space-y-3 text-sm">
                <Legend color="bg-emerald-500" label="Couvert" value="1" />
                <Legend color="bg-amber-500" label="À vérifier" value="1" />
                <Legend color="bg-red-500" label="Fraude suspectée" value="1" />
                <Legend color="bg-slate-400" label="Non couvert" value="1" />
              </div>
            </div>
          </section>

          {/* Claims table */}
          <section className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-sm">
            <div className="flex flex-col justify-between gap-3 border-b border-slate-100 p-6 sm:flex-row sm:items-center">
              <div>
                <h3 className="font-bold text-[#082b68]">Derniers sinistres analysés</h3>
                <p className="mt-1 text-xs text-slate-400">Suivi des dossiers et de leurs décisions</p>
              </div>
              <button onClick={() => setActive('Sinistres')} className="flex items-center gap-2 text-sm font-semibold text-[#0755a5] hover:underline">
                Voir tous les dossiers <ArrowUpRight size={16} />
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full min-w-[750px] text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-400">
                  <tr>
                    <th className="px-6 py-4 font-semibold">Référence</th>
                    <th className="px-6 py-4 font-semibold">Type de sinistre</th>
                    <th className="px-6 py-4 font-semibold">Date</th>
                    <th className="px-6 py-4 font-semibold">Montant</th>
                    <th className="px-6 py-4 font-semibold">Statut</th>
                    <th className="px-6 py-4 font-semibold">Risque</th>
                    <th className="px-6 py-4 font-semibold">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {claims.map((claim) => (
                    <tr key={claim.id} className="transition hover:bg-blue-50/40">
                      <td className="px-6 py-4 font-semibold text-[#0755a5]">{claim.id}</td>
                      <td className="px-6 py-4">{claim.name}</td>
                      <td className="px-6 py-4 text-slate-500">{claim.date}</td>
                      <td className="px-6 py-4 font-semibold">{claim.amount}</td>
                      <td className="px-6 py-4"><Status color={claim.color}>{claim.status}</Status></td>
                      <td className="px-6 py-4 text-slate-600">{claim.risk}</td>
                      <td className="px-6 py-4">
                        <button onClick={() => setActive('Analyse IA')} aria-label={`Voir ${claim.id}`} className="rounded-lg p-2 text-[#0755a5] hover:bg-blue-100">
                          <Eye size={18} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex items-center justify-between border-t border-slate-100 px-6 py-4 text-xs text-slate-400">
              <span>Affichage de 4 dossiers sur 4</span>
              <span>Données synthétiques du hackathon</span>
            </div>
          </section>

          <footer className="pb-3 text-center text-xs text-slate-400">
            VeriClaim © 2026 — AI Insurance Claims Analysis
          </footer>
        </div>
      </main>
    </div>
  )
}

function StatCard({ title, value, note, icon: Icon, color, trend }: any) {
  const colors: any = {
    blue: 'bg-blue-50 text-blue-700',
    green: 'bg-emerald-50 text-emerald-600',
    orange: 'bg-amber-50 text-amber-600',
    red: 'bg-red-50 text-red-600',
  }
  return (
    <div className="rounded-2xl border border-slate-100 bg-white p-5 shadow-sm transition hover:-translate-y-1 hover:shadow-md">
      <div className="flex items-center justify-between">
        <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${colors[color]}`}><Icon size={22} /></div>
        <span className="rounded-lg bg-slate-50 px-2 py-1 text-xs font-semibold text-slate-500">{trend}</span>
      </div>
      <p className="mt-5 text-sm text-slate-500">{title}</p>
      <p className="mt-1 text-3xl font-bold text-[#082b68]">{value}</p>
      <p className="mt-2 text-xs text-slate-400">{note}</p>
    </div>
  )
}

function Legend({ color, label, value }: any) {
  return <div className="flex items-center justify-between"><div className="flex items-center gap-2"><span className={`h-2.5 w-2.5 rounded-full ${color}`} /><span className="text-slate-600">{label}</span></div><span className="font-semibold text-slate-700">{value}</span></div>
}

function Status({ color, children }: any) {
  const styles: any = {
    green: 'bg-emerald-50 text-emerald-700',
    orange: 'bg-amber-50 text-amber-700',
    red: 'bg-red-50 text-red-700',
    gray: 'bg-slate-100 text-slate-600',
  }
  return <span className={`whitespace-nowrap rounded-full px-3 py-1.5 text-xs font-semibold ${styles[color]}`}>{children}</span>
}

export default App
