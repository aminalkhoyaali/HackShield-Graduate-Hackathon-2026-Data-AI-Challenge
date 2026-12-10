import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import {
  LayoutDashboard, FileText, Search, ShieldCheck,
  AlertTriangle, Settings, Bell, ChevronDown,
  ArrowUpRight, Clock, Eye, Menu, Download,
  Activity, RefreshCw, X, CircleDollarSign,
} from 'lucide-react'

/* ---------- API ---------- */
const API = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://127.0.0.1:8000'

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API}${path}`)
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return (await res.json()) as T
}

type Summary = {
  claim_id: string
  incident_type: string | null
  description: string | null
  incident_date: string | null
  amount_eur: number | null
  coverage_decision: 'covered' | 'not_covered' | 'undetermined'
  route: 'automatic' | 'human_review' | 'fraud_review'
  fraud_risk: string
  payable_amount_eur: number | null
  fraud_score: number
  consistency_status: 'consistent' | 'ambiguous' | 'inconsistent'
  clause_ids: string[]
}

type Detail = {
  claim_id: string
  decision: {
    coverage_decision: string
    route: string
    payable_amount_eur: number | null
    citations: { evidence_ids: string[]; clause_ids: string[] }
  }
  contract: {
    deductible_eur: number
    applicable_clauses: { clause_id: string; title: string; reason?: string }[]
  }
  fraud: {
    score: number
    score_100: number
    level: string
    signal_details: { code: string; label: string; weight: number; triggered: boolean; explanation: string }[]
  }
  consistency: {
    status: string
    issues: string[]
    missing_documents: string[]
  }
  evidence_store: {
    evidences: { evidence_id: string; source_type: string; claim: string; confidence: number }[]
  }
  report_markdown: string
}

/* ---------- Présentation ---------- */
type Color = 'green' | 'orange' | 'red' | 'gray'
type View = 'Dashboard' | 'Sinistres' | 'Analyse IA' | 'Rapports'

const navigation: { name: View; icon: typeof LayoutDashboard }[] = [
  { name: 'Dashboard', icon: LayoutDashboard },
  { name: 'Sinistres', icon: FileText },
  { name: 'Analyse IA', icon: Search },
  { name: 'Rapports', icon: Activity },
]

function statusOf(s: Summary): { label: string; color: Color } {
  if (s.route === 'fraud_review') return { label: 'Fraude suspectée', color: 'red' }
  if (s.route === 'human_review') return { label: 'À vérifier', color: 'orange' }
  if (s.coverage_decision === 'not_covered') return { label: 'Non couvert', color: 'gray' }
  return { label: 'Couvert', color: 'green' }
}

function riskOf(score: number): string {
  return score >= 0.6 ? 'Élevé' : score >= 0.3 ? 'Modéré' : 'Faible'
}

function typeLabel(t: string | null): string {
  if (t === 'collision') return 'Collision'
  if (t === 'mechanical_failure') return 'Panne mécanique'
  return t ?? 'Sinistre'
}

const eur = (n: number | null | undefined) =>
  n === null || n === undefined ? '—' : `${n.toLocaleString('fr-FR')} €`

const day = (iso: string | null) =>
  iso ? new Date(iso).toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' }) : '—'

function downloadReport(id: string, markdown: string) {
  const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `rapport-${id}.md`
  a.click()
  URL.revokeObjectURL(url)
}

/* ---------- Application ---------- */
function App() {
  const [active, setActive] = useState<View>('Dashboard')
  const [mobileOpen, setMobileOpen] = useState(false)
  const [showAlerts, setShowAlerts] = useState(false)

  const [claims, setClaims] = useState<Summary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)

  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [details, setDetails] = useState<Record<string, Detail>>({})
  const [detailError, setDetailError] = useState<string | null>(null)

  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<'all' | Color>('all')

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    getJson<Summary[]>('/claims/summary')
      .then((rows) => { if (!cancelled) { setClaims(rows); setError(null) } })
      .catch((e: Error) => { if (!cancelled) setError(e.message) })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [reloadKey])

  const loadDetail = useCallback(async (id: string) => {
    setDetailError(null)
    try {
      const d = await getJson<Detail>(`/claims/${id}/analysis`)
      setDetails((prev) => ({ ...prev, [id]: d }))
    } catch (e) {
      setDetailError((e as Error).message)
    }
  }, [])

  useEffect(() => {
    if (selectedId && !details[selectedId]) void loadDetail(selectedId)
  }, [selectedId, details, loadDetail])

  const openAnalysis = (id: string) => { setSelectedId(id); setActive('Analyse IA'); setShowAlerts(false) }

  const stats = useMemo(() => {
    const by = (c: Color) => claims.filter((s) => statusOf(s).color === c).length
    const payable = claims.reduce((sum, s) => sum + (s.payable_amount_eur ?? 0), 0)
    return { total: claims.length, green: by('green'), orange: by('orange'), red: by('red'), gray: by('gray'), payable }
  }, [claims])

  const alerts = claims.filter((s) => s.route !== 'automatic')

  const filtered = claims.filter((s) => {
    const q = query.trim().toLowerCase()
    const matches = !q || `${s.claim_id} ${typeLabel(s.incident_type)} ${s.description ?? ''}`.toLowerCase().includes(q)
    return matches && (filter === 'all' || statusOf(s).color === filter)
  })

  const today = new Date().toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })

  return (
    <div className="min-h-screen bg-[#f5f7fb] text-slate-800">
      {/* Sidebar */}
      <aside className={`fixed inset-y-0 left-0 z-30 flex w-64 flex-col bg-[#082b68] text-white transition-transform lg:translate-x-0 ${mobileOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex h-20 items-center gap-3 border-b border-white/10 px-7">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white text-xl font-black text-[#0755a5]">AXA</div>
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
                    active === item.name ? 'bg-white text-[#0755a5] shadow-lg' : 'text-blue-100 hover:bg-white/10'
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
            <p className="text-xs leading-5 text-blue-100">Analyse intelligente et sécurisée des dossiers d'assurance.</p>
          </div>
          <button className="mt-5 flex w-full items-center gap-3 px-3 text-sm text-blue-100 hover:text-white">
            <Settings size={18} /> Paramètres
          </button>
        </div>
      </aside>

      {mobileOpen && (
        <button aria-label="Fermer le menu" onClick={() => setMobileOpen(false)} className="fixed inset-0 z-20 bg-black/40 lg:hidden" />
      )}

      <main className="min-h-screen lg:ml-64">
        {/* Topbar */}
        <header className="sticky top-0 z-10 flex h-20 items-center justify-between border-b border-slate-200 bg-white/95 px-5 backdrop-blur md:px-8">
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileOpen(!mobileOpen)} className="rounded-lg p-2 hover:bg-slate-100 lg:hidden"><Menu size={22} /></button>
            <div>
              <p className="text-sm text-slate-400">Espace de gestion / {active}</p>
              <h1 className="text-lg font-bold text-[#082b68]">{active}</h1>
            </div>
          </div>
          <div className="flex items-center gap-3 md:gap-5">
            <div className="relative">
              <button aria-label="Notifications" onClick={() => setShowAlerts(!showAlerts)} className="relative rounded-xl p-2 text-slate-500 hover:bg-slate-100">
                <Bell size={21} />
                {alerts.length > 0 && <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-red-500 ring-2 ring-white" />}
              </button>
              {showAlerts && (
                <div className="absolute right-0 mt-2 w-80 rounded-2xl border border-slate-100 bg-white p-4 shadow-xl">
                  <div className="mb-3 flex items-center justify-between">
                    <p className="text-sm font-bold text-[#082b68]">Dossiers à traiter ({alerts.length})</p>
                    <button aria-label="Fermer" onClick={() => setShowAlerts(false)} className="rounded p-1 text-slate-400 hover:bg-slate-100"><X size={16} /></button>
                  </div>
                  {alerts.length === 0 && <p className="text-sm text-slate-400">Aucune action requise.</p>}
                  <ul className="space-y-2">
                    {alerts.map((s) => (
                      <li key={s.claim_id}>
                        <button onClick={() => openAnalysis(s.claim_id)} className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-left text-sm hover:bg-slate-50">
                          <span className="font-semibold text-[#0755a5]">{s.claim_id}</span>
                          <Status color={statusOf(s).color}>{statusOf(s).label}</Status>
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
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
          {/* Titre + actualiser */}
          <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
            <div>
              <p className="text-sm capitalize text-slate-500">{today}</p>
              <h2 className="mt-1 text-2xl font-bold text-[#082b68]">Bienvenue sur VeriClaim 👋</h2>
              <p className="mt-1 text-sm text-slate-500">Résultats calculés en direct par l'API d'analyse.</p>
            </div>
            <button onClick={() => setReloadKey((k) => k + 1)} disabled={loading} className="flex items-center justify-center gap-2 rounded-xl bg-[#0755a5] px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-blue-900/10 transition hover:bg-[#063d7b] disabled:opacity-60">
              <RefreshCw size={18} className={loading ? 'animate-spin' : ''} /> Actualiser
            </button>
          </section>

          {error && (
            <div className="flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-5 text-sm text-red-700">
              <AlertTriangle size={20} className="mt-0.5 shrink-0" />
              <div>
                <p className="font-semibold">Impossible de joindre l'API ({error})</p>
                <p className="mt-1">Lancez le backend : <code className="rounded bg-white px-1.5 py-0.5">python -m uvicorn app.api.main:app --reload</code> puis cliquez sur « Actualiser ».</p>
              </div>
            </div>
          )}

          {/* ---------- DASHBOARD ---------- */}
          {active === 'Dashboard' && (
            <>
              <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <StatCard title="Total des sinistres" value={String(stats.total)} note="Dossiers analysés" icon={FileText} color="blue" trend="100%" onClick={() => { setFilter('all'); setActive('Sinistres') }} />
                <StatCard title="Sinistres couverts" value={String(stats.green)} note="Décision automatique" icon={ShieldCheck} color="green" trend={pct(stats.green, stats.total)} onClick={() => { setFilter('green'); setActive('Sinistres') }} />
                <StatCard title="À vérifier" value={String(stats.orange)} note="Intervention humaine" icon={Clock} color="orange" trend={pct(stats.orange, stats.total)} onClick={() => { setFilter('orange'); setActive('Sinistres') }} />
                <StatCard title="Fraudes suspectées" value={String(stats.red)} note="Analyse approfondie" icon={AlertTriangle} color="red" trend={pct(stats.red, stats.total)} onClick={() => { setFilter('red'); setActive('Sinistres') }} />
              </section>

              <section className="grid gap-6 xl:grid-cols-3">
                <div className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm xl:col-span-2">
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="font-bold text-[#082b68]">Score de fraude par dossier</h3>
                      <p className="mt-1 text-xs text-slate-400">Calculé par le détecteur de fraude (0 % à 100 %) — cliquez sur une barre</p>
                    </div>
                    <span className="flex items-center gap-1 rounded-lg bg-blue-50 px-3 py-2 text-xs font-semibold text-[#0755a5]">
                      <CircleDollarSign size={14} /> À indemniser : {eur(stats.payable)}
                    </span>
                  </div>
                  <div className="mt-8 flex h-48 items-end justify-around gap-5 border-b border-l border-slate-100 px-4">
                    {claims.map((s) => {
                      const score = Math.round(s.fraud_score * 100)
                      const bar = s.fraud_score >= 0.7 ? 'from-red-600 to-red-300' : s.fraud_score >= 0.3 ? 'from-amber-500 to-amber-200' : 'from-[#0755a5] to-blue-300'
                      return (
                        <button key={s.claim_id} onClick={() => openAnalysis(s.claim_id)} title={`${s.claim_id} : ${score} %`} className="flex h-full flex-1 flex-col items-center justify-end gap-2">
                          <span className="text-xs font-semibold text-slate-500">{score} %</span>
                          <div style={{ height: `${Math.max(score, 3)}%` }} className={`w-full max-w-12 rounded-t-lg bg-gradient-to-t ${bar} transition hover:opacity-70`} />
                          <span className="text-xs text-slate-400">{s.claim_id.slice(-3)}</span>
                        </button>
                      )
                    })}
                  </div>
                  {!loading && claims.length === 0 && !error && <p className="mt-4 text-center text-xs text-slate-400">Aucun dossier.</p>}
                </div>

                <div className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm">
                  <h3 className="font-bold text-[#082b68]">Répartition des dossiers</h3>
                  <p className="mt-1 text-xs text-slate-400">État actuel des {stats.total} sinistres</p>
                  <div className="mx-auto my-7 flex h-36 w-36 items-center justify-center rounded-full" style={{ background: donut(stats) }}>
                    <div className="flex h-24 w-24 flex-col items-center justify-center rounded-full bg-white">
                      <span className="text-3xl font-bold text-[#082b68]">{stats.total}</span>
                      <span className="text-xs text-slate-400">Dossiers</span>
                    </div>
                  </div>
                  <div className="space-y-3 text-sm">
                    <Legend color="bg-emerald-500" label="Couvert" value={stats.green} />
                    <Legend color="bg-amber-500" label="À vérifier" value={stats.orange} />
                    <Legend color="bg-red-500" label="Fraude suspectée" value={stats.red} />
                    <Legend color="bg-slate-400" label="Non couvert" value={stats.gray} />
                  </div>
                </div>
              </section>

              <section className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-sm">
                <div className="flex flex-col justify-between gap-3 border-b border-slate-100 p-6 sm:flex-row sm:items-center">
                  <div>
                    <h3 className="font-bold text-[#082b68]">Derniers sinistres analysés</h3>
                    <p className="mt-1 text-xs text-slate-400">Cliquez sur l'œil pour voir l'analyse détaillée</p>
                  </div>
                  <button onClick={() => { setFilter('all'); setActive('Sinistres') }} className="flex items-center gap-2 text-sm font-semibold text-[#0755a5] hover:underline">
                    Voir tous les dossiers <ArrowUpRight size={16} />
                  </button>
                </div>
                <ClaimsTable rows={claims} loading={loading} onOpen={openAnalysis} />
              </section>
            </>
          )}

          {/* ---------- SINISTRES ---------- */}
          {active === 'Sinistres' && (
            <section className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-sm">
              <div className="flex flex-col gap-4 border-b border-slate-100 p-6">
                <h3 className="font-bold text-[#082b68]">Tous les sinistres</h3>
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                  <div className="relative flex-1">
                    <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <input
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                      placeholder="Rechercher une référence, un type…"
                      className="w-full rounded-xl border border-slate-200 py-2.5 pl-9 pr-3 text-sm outline-none focus:border-[#0755a5]"
                    />
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {([['all', 'Tous'], ['green', 'Couverts'], ['orange', 'À vérifier'], ['red', 'Fraude'], ['gray', 'Non couverts']] as const).map(([key, label]) => (
                      <button
                        key={key}
                        onClick={() => setFilter(key)}
                        className={`rounded-full px-4 py-2 text-xs font-semibold transition ${filter === key ? 'bg-[#0755a5] text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
              <ClaimsTable rows={filtered} loading={loading} onOpen={openAnalysis} />
              <div className="border-t border-slate-100 px-6 py-4 text-xs text-slate-400">Affichage de {filtered.length} dossier(s) sur {claims.length}</div>
            </section>
          )}

          {/* ---------- ANALYSE IA ---------- */}
          {active === 'Analyse IA' && (
            <section className="grid gap-6 xl:grid-cols-4">
              <div className="rounded-2xl border border-slate-100 bg-white p-4 shadow-sm xl:col-span-1">
                <p className="mb-3 px-2 text-xs font-semibold uppercase tracking-widest text-slate-400">Choisir un dossier</p>
                <ul className="space-y-2">
                  {claims.map((s) => (
                    <li key={s.claim_id}>
                      <button
                        onClick={() => setSelectedId(s.claim_id)}
                        className={`flex w-full items-center justify-between rounded-xl px-3 py-3 text-left text-sm transition ${selectedId === s.claim_id ? 'bg-blue-50 ring-1 ring-[#0755a5]' : 'hover:bg-slate-50'}`}
                      >
                        <span>
                          <span className="block font-semibold text-[#0755a5]">{s.claim_id}</span>
                          <span className="text-xs text-slate-400">{typeLabel(s.incident_type)}</span>
                        </span>
                        <Status color={statusOf(s).color}>{statusOf(s).label}</Status>
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="space-y-6 xl:col-span-3">
                {!selectedId && <Panel title="Analyse détaillée"><p className="text-sm text-slate-500">Sélectionnez un dossier à gauche pour afficher la décision, les preuves, le score de fraude et le rapport.</p></Panel>}
                {selectedId && detailError && <Panel title="Erreur"><p className="text-sm text-red-600">Analyse impossible : {detailError}</p></Panel>}
                {selectedId && !detailError && !details[selectedId] && <Panel title="Analyse en cours…"><p className="text-sm text-slate-500">Chargement de {selectedId}…</p></Panel>}
                {selectedId && details[selectedId] && <DetailView d={details[selectedId]} />}
              </div>
            </section>
          )}

          {/* ---------- RAPPORTS ---------- */}
          {active === 'Rapports' && (
            <section className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-sm">
              <div className="border-b border-slate-100 p-6">
                <h3 className="font-bold text-[#082b68]">Rapports d'analyse</h3>
                <p className="mt-1 text-xs text-slate-400">Un rapport lisible par dossier : preuves, clauses, score de fraude et décision</p>
              </div>
              <ul className="divide-y divide-slate-100">
                {claims.map((s) => (
                  <li key={s.claim_id} className="flex flex-col justify-between gap-3 px-6 py-4 sm:flex-row sm:items-center">
                    <div className="flex items-center gap-4">
                      <span className="font-semibold text-[#0755a5]">{s.claim_id}</span>
                      <Status color={statusOf(s).color}>{statusOf(s).label}</Status>
                      <span className="text-sm text-slate-500">{typeLabel(s.incident_type)}</span>
                    </div>
                    <div className="flex gap-2">
                      <button onClick={() => openAnalysis(s.claim_id)} className="flex items-center gap-2 rounded-xl border border-slate-200 px-4 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-50"><Eye size={16} /> Voir</button>
                      <button
                        onClick={async () => {
                          const d = details[s.claim_id] ?? (await getJson<Detail>(`/claims/${s.claim_id}/analysis`))
                          setDetails((prev) => ({ ...prev, [s.claim_id]: d }))
                          downloadReport(s.claim_id, d.report_markdown)
                        }}
                        className="flex items-center gap-2 rounded-xl bg-[#0755a5] px-4 py-2 text-sm font-semibold text-white hover:bg-[#063d7b]"
                      >
                        <Download size={16} /> Télécharger
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <footer className="pb-3 text-center text-xs text-slate-400">VeriClaim © 2026 — AI Insurance Claims Analysis</footer>
        </div>
      </main>
    </div>
  )
}

/* ---------- Composants ---------- */
function pct(n: number, total: number) {
  return total ? `${Math.round((n / total) * 100)}%` : '0%'
}

function donut(s: { total: number; green: number; orange: number; red: number; gray: number }) {
  if (!s.total) return '#e2e8f0'
  const parts: [string, number][] = [['#16a36a', s.green], ['#f59e0b', s.orange], ['#dc3545', s.red], ['#94a3b8', s.gray]]
  let start = 0
  const stops = parts.filter(([, n]) => n > 0).map(([c, n]) => {
    const end = start + (n / s.total) * 100
    const stop = `${c} ${start}% ${end}%`
    start = end
    return stop
  })
  return `conic-gradient(${stops.join(', ')})`
}

function ClaimsTable({ rows, loading, onOpen }: { rows: Summary[]; loading: boolean; onOpen: (id: string) => void }) {
  return (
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
          {loading && <tr><td colSpan={7} className="px-6 py-8 text-center text-slate-400">Chargement des dossiers…</td></tr>}
          {!loading && rows.length === 0 && <tr><td colSpan={7} className="px-6 py-8 text-center text-slate-400">Aucun dossier à afficher.</td></tr>}
          {rows.map((s) => (
            <tr key={s.claim_id} onClick={() => onOpen(s.claim_id)} className="cursor-pointer transition hover:bg-blue-50/40">
              <td className="px-6 py-4 font-semibold text-[#0755a5]">{s.claim_id}</td>
              <td className="px-6 py-4">{typeLabel(s.incident_type)}</td>
              <td className="px-6 py-4 text-slate-500">{day(s.incident_date)}</td>
              <td className="px-6 py-4 font-semibold">{eur(s.amount_eur)}</td>
              <td className="px-6 py-4"><Status color={statusOf(s).color}>{statusOf(s).label}</Status></td>
              <td className="px-6 py-4 text-slate-600">{riskOf(s.fraud_score)} <span className="text-xs text-slate-400">({Math.round(s.fraud_score * 100)} %)</span></td>
              <td className="px-6 py-4">
                <button onClick={(e) => { e.stopPropagation(); onOpen(s.claim_id) }} aria-label={`Voir ${s.claim_id}`} className="rounded-lg p-2 text-[#0755a5] hover:bg-blue-100"><Eye size={18} /></button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function DetailView({ d }: { d: Detail }) {
  const fired = d.fraud.signal_details.filter((s) => s.triggered)
  const decisionColor: Color = d.decision.route === 'fraud_review' ? 'red' : d.decision.route === 'human_review' ? 'orange' : d.decision.coverage_decision === 'not_covered' ? 'gray' : 'green'
  return (
    <>
      <Panel
        title={`Décision — ${d.claim_id}`}
        action={
          <button onClick={() => downloadReport(d.claim_id, d.report_markdown)} className="flex items-center gap-2 rounded-xl bg-[#0755a5] px-4 py-2 text-xs font-semibold text-white hover:bg-[#063d7b]">
            <Download size={14} /> Rapport (.md)
          </button>
        }
      >
        <div className="grid gap-4 sm:grid-cols-3">
          <Info label="Couverture"><Status color={decisionColor}>{d.decision.coverage_decision}</Status></Info>
          <Info label="Route"><span className="font-semibold">{d.decision.route}</span></Info>
          <Info label="Indemnisation"><span className="font-semibold">{eur(d.decision.payable_amount_eur)}</span><span className="ml-2 text-xs text-slate-400">(franchise {eur(d.contract.deductible_eur)})</span></Info>
        </div>
        <p className="mb-2 mt-6 text-xs font-semibold uppercase tracking-widest text-slate-400">Clauses appliquées</p>
        <ul className="space-y-2">
          {d.contract.applicable_clauses.map((c) => (
            <li key={c.clause_id} className="rounded-xl bg-slate-50 px-4 py-3 text-sm">
              <span className="font-semibold text-[#0755a5]">{c.clause_id}</span> — {c.title}
              {c.reason && <span className="mt-1 block text-xs text-slate-500">{c.reason}</span>}
            </li>
          ))}
        </ul>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title={`Score de fraude : ${d.fraud.score_100} / 100`}>
          <div className="mb-4 h-3 overflow-hidden rounded-full bg-slate-100">
            <div style={{ width: `${d.fraud.score_100}%` }} className={`h-full rounded-full ${d.fraud.score >= 0.7 ? 'bg-red-500' : d.fraud.score >= 0.3 ? 'bg-amber-500' : 'bg-emerald-500'}`} />
          </div>
          {fired.length === 0 && <p className="text-sm text-slate-500">Aucun signal de fraude déclenché.</p>}
          <ul className="space-y-3">
            {fired.map((s) => (
              <li key={s.code} className="rounded-xl bg-slate-50 px-4 py-3 text-sm">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">{s.code} · {s.label}</span>
                  <span className="rounded-lg bg-red-50 px-2 py-1 text-xs font-semibold text-red-600">+{s.weight}</span>
                </div>
                <p className="mt-1 text-xs text-slate-500">{s.explanation}</p>
              </li>
            ))}
          </ul>
        </Panel>

        <Panel title="Cohérence du dossier">
          <p className="mb-3 text-sm">Statut : <span className="font-semibold">{d.consistency.status}</span></p>
          {d.consistency.issues.length === 0 && <p className="text-sm text-slate-500">Aucune incohérence, dossier complet.</p>}
          <ul className="space-y-2">
            {d.consistency.issues.map((i) => <li key={i} className="rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-800">{i}</li>)}
          </ul>
        </Panel>
      </div>

      <Panel title={`Preuves utilisées (${d.evidence_store.evidences.length})`}>
        <ul className="space-y-2">
          {d.evidence_store.evidences.map((e) => (
            <li key={e.evidence_id} className="rounded-xl bg-slate-50 px-4 py-3 text-sm">
              <div className="flex items-center justify-between gap-3">
                <span className="font-mono text-xs text-[#0755a5]">{e.evidence_id}</span>
                <span className="text-xs text-slate-400">{e.source_type} · confiance {Math.round(e.confidence * 100)} %</span>
              </div>
              <p className="mt-1 text-slate-600">{e.claim}</p>
            </li>
          ))}
        </ul>
      </Panel>

      <Panel title="Rapport complet">
        <pre className="max-h-96 overflow-auto whitespace-pre-wrap rounded-xl bg-slate-50 p-4 text-xs leading-5 text-slate-700">{d.report_markdown}</pre>
      </Panel>
    </>
  )
}

function Panel({ title, action, children }: { title: string; action?: ReactNode; children: ReactNode }) {
  return (
    <div className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h3 className="font-bold text-[#082b68]">{title}</h3>
        {action}
      </div>
      {children}
    </div>
  )
}

function Info({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="rounded-xl border border-slate-100 p-4">
      <p className="mb-2 text-xs text-slate-400">{label}</p>
      <div className="text-sm">{children}</div>
    </div>
  )
}

function StatCard({ title, value, note, icon: Icon, color, trend, onClick }: {
  title: string; value: string; note: string; icon: typeof FileText; color: 'blue' | 'green' | 'orange' | 'red'; trend: string; onClick?: () => void
}) {
  const colors = {
    blue: 'bg-blue-50 text-blue-700',
    green: 'bg-emerald-50 text-emerald-600',
    orange: 'bg-amber-50 text-amber-600',
    red: 'bg-red-50 text-red-600',
  }
  return (
    <button onClick={onClick} className="rounded-2xl border border-slate-100 bg-white p-5 text-left shadow-sm transition hover:-translate-y-1 hover:shadow-md">
      <div className="flex items-center justify-between">
        <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${colors[color]}`}><Icon size={22} /></div>
        <span className="rounded-lg bg-slate-50 px-2 py-1 text-xs font-semibold text-slate-500">{trend}</span>
      </div>
      <p className="mt-5 text-sm text-slate-500">{title}</p>
      <p className="mt-1 text-3xl font-bold text-[#082b68]">{value}</p>
      <p className="mt-2 text-xs text-slate-400">{note}</p>
    </button>
  )
}

function Legend({ color, label, value }: { color: string; label: string; value: number }) {
  return (
    <div className="flex items-center justify-between">
      <div className="flex items-center gap-2"><span className={`h-2.5 w-2.5 rounded-full ${color}`} /><span className="text-slate-600">{label}</span></div>
      <span className="font-semibold text-slate-700">{value}</span>
    </div>
  )
}

function Status({ color, children }: { color: Color; children: ReactNode }) {
  const styles = {
    green: 'bg-emerald-50 text-emerald-700',
    orange: 'bg-amber-50 text-amber-700',
    red: 'bg-red-50 text-red-700',
    gray: 'bg-slate-100 text-slate-600',
  }
  return <span className={`whitespace-nowrap rounded-full px-3 py-1.5 text-xs font-semibold ${styles[color]}`}>{children}</span>
}

export default App
