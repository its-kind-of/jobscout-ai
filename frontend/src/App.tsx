
import { useEffect, useState } from 'react'
import {
  LayoutDashboard, Globe, MapPin, Users,
  Bookmark, History, Settings, Play,
  ExternalLink, RefreshCw, Terminal,
  ChevronDown, BriefcaseBusiness
} from 'lucide-react'
import './App.css'

const API = 'http://localhost:8000/api'

type Job = {
  company: string
  role: string
  location: string
  url: string
  technical_match: number
  decision: string
  eligibility: string
  salary: string | null
  visa_support: string
  german_requirement: string
  matched_skills: string[]
  skill_gaps: string[]
  blockers: string[]
  uncertainties: string[]
  evidence: string[]
}

type Contact = {
  title: string
  role_category: string
  profile_url: string
  verification_status: string
}

type ContactGroup = {
  company: string
  contacts: Contact[]
}

type Dashboard = {
  jobs: {
    remote_jobs: Job[]
    germany_jobs: Job[]
    networking_companies: Job[]
  }
  contacts: ContactGroup[]
  evaluation: Record<string, number>
  workflow: {
    status?: string
    execution_seconds?: number
    warnings?: string[]
  }
}

type SavedJob = {
  job: Job
  status: string
  updated_at: string
}

type RunState = {
  running: boolean
  status: string
  logs: string[]
}

type HistoryItem = {
  id: number
  started_at: string
  finished_at: string
  status: string
  summary: Record<string, unknown>
}

const navigation = [
  { name: 'Overview', icon: LayoutDashboard },
  { name: 'Remote jobs', icon: Globe },
  { name: 'Germany jobs', icon: MapPin },
  { name: 'Networking', icon: Users },
  { name: 'Saved jobs', icon: Bookmark },
  { name: 'Run history', icon: History },
  { name: 'Settings', icon: Settings },
]

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(API + path, options)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }

  return response.json()
}

function JobCard({
  job, saved, onSave, contacts
}: {
  job: Job
  saved: boolean
  onSave: () => void
  contacts?: Contact[]
}) {
  return (
    <article className="job-card">
      <div className="job-header">
        <div>
          <span className="company">{job.company}</span>
          <h3>{job.role}</h3>
          <p className="location">
            <MapPin size={14} /> {job.location}
          </p>
        </div>
        <div className="score">
          {job.technical_match}%
          <small>Technical match</small>
        </div>
      </div>

      <div className="tags">
        <span className="tag">{job.decision}</span>
        <span className="tag">{job.eligibility}</span>
        <span className="tag">Visa: {job.visa_support}</span>
      </div>

      <p className="salary">
        {job.salary || 'Salary not disclosed'}
      </p>

      <div className="skills">
        {job.matched_skills.slice(0, 8).map(skill => (
          <span className="skill" key={skill}>{skill}</span>
        ))}
      </div>

      {job.uncertainties.map(item => (
        <p className="warning" key={item}>{item}</p>
      ))}

      <div className="card-actions">
        <a className="primary"
          href={job.url} target="_blank"
          rel="noopener noreferrer">
          View vacancy <ExternalLink size={14} />
        </a>
        <button className="secondary" onClick={onSave}>
          <Bookmark size={15}
            fill={saved ? 'currentColor' : 'none'} />
          {saved ? 'Saved' : 'Save job'}
        </button>
      </div>

      <details>
        <summary>
          Full job analysis <ChevronDown size={15} />
        </summary>

        <h4>All matched skills</h4>
        <div className="skills">
          {job.matched_skills.map(skill => (
            <span className="skill" key={skill}>{skill}</span>
          ))}
        </div>

        <h4>Potential skill gaps</h4>
        <div className="skills">
          {job.skill_gaps.map(skill => (
            <span className="gap" key={skill}>{skill}</span>
          ))}
          {!job.skill_gaps.length && <p>None identified</p>}
        </div>

        <h4>Eligibility blockers</h4>
        {job.blockers.length
          ? job.blockers.map(item => <p key={item}>{item}</p>)
          : <p>None reported</p>}

        <h4>German requirement</h4>
        <p>{job.german_requirement}</p>

        <h4>Source evidence</h4>
        {job.evidence.map((item, i) => (
          <blockquote key={i}>{item}</blockquote>
        ))}
      </details>

      {contacts !== undefined && (
        <div className="contacts">
          <h4>Networking contacts</h4>
          {!contacts.length && <p>No contacts identified.</p>}
          {contacts.map(contact => (
            <div className="contact" key={contact.profile_url}>
              <div>
                <strong>{contact.title}</strong>
                <p className="muted">
                  {contact.role_category} · {contact.verification_status}
                </p>
              </div>
              <a href={contact.profile_url} target="_blank"
                rel="noopener noreferrer">
                <ExternalLink size={17} />
              </a>
            </div>
          ))}
        </div>
      )}
    </article>
  )
}

function App() {
  const [page, setPage] = useState('Overview')
  const [data, setData] = useState<Dashboard | null>(null)
  const [saved, setSaved] = useState<SavedJob[]>([])
  const [history, setHistory] = useState<HistoryItem[]>([])
  const [profile, setProfile] = useState<Record<string, unknown>>({})
  const [run, setRun] = useState<RunState>({
    running: false, status: 'idle', logs: []
  })
  const [error, setError] = useState('')
  const [starting, setStarting] = useState(false)
  const [minScore, setMinScore] = useState(0)
  const [search, setSearch] = useState('')
  const [maxCalls, setMaxCalls] = useState(6)
  const [delay, setDelay] = useState(15)
  const [live, setLive] = useState(true)
  const [showLogs, setShowLogs] = useState(false)

  async function refresh() {
    try {
      const result = await request<Dashboard>('/dashboard')
      setData(result)
      setError('')
    } catch (err) {
      setError(String(err))
    }
  }

  async function refreshSaved() {
    setSaved(await request<SavedJob[]>('/saved'))
  }

  useEffect(() => {
    refresh()
    refreshSaved().catch(err => setError(String(err)))
    request<Record<string, unknown>>('/profile')
      .then(setProfile)
      .catch(err => setError(String(err)))

    const timer = setInterval(() => {
      request<RunState>('/status')
        .then(setRun)
        .catch(err => setError(String(err)))
    }, 1000)

    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    if (!run.running) {
      refresh()
      request<HistoryItem[]>('/history')
        .then(setHistory)
        .catch(err => setError(String(err)))
    }
  }, [run.running, run.status])

  async function startAgent() {
    setStarting(true)
    setError('')
    setShowLogs(true)

    try {
      await request('/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          live,
          max_api_calls: maxCalls,
          delay
        })
      })

      setRun(await request<RunState>('/status'))
    } catch (err) {
      setError(String(err))
    } finally {
      setStarting(false)
    }
  }

  async function saveJob(job: Job, status: string) {
    try {
      await request('/saved', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ job, status })
      })
      await refreshSaved()
    } catch (err) {
      setError(String(err))
    }
  }

  function renderJobs(jobs: Job[], networking = false) {
    const filtered = jobs.filter(job =>
      job.technical_match >= minScore &&
      `${job.company} ${job.role} ${job.location}`
        .toLowerCase().includes(search.toLowerCase())
    )

    if (!filtered.length) {
      return (
        <div className="empty">
          <BriefcaseBusiness size={36} />
          <h3>No matching opportunities</h3>
          <p>Try changing filters or running the agent again.</p>
        </div>
      )
    }

    return filtered.map(job => {
      const isSaved = saved.some(item => item.job.url === job.url)

      return (
        <JobCard
          key={job.url}
          job={job}
          saved={isSaved}
          onSave={() => saveJob(job, isSaved ? 'remove' : 'saved')}
          contacts={networking
            ? data?.contacts.find(
                group => group.company === job.company
              )?.contacts || []
            : undefined}
        />
      )
    })
  }

  const remote = data?.jobs.remote_jobs || []
  const germany = data?.jobs.germany_jobs || []
  const networking = data?.jobs.networking_companies || []

  const metrics = [
    ['Remote jobs', remote.length],
    ['Germany jobs', germany.length],
    ['Networking', networking.length],
    ['Contacts', data?.contacts.reduce(
      (sum, item) => sum + item.contacts.length, 0
    ) || 0],
    ['Jobs evaluated', data?.evaluation.evaluated_jobs || 0],
    ['API calls', data?.evaluation.api_calls || 0],
  ]

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <BriefcaseBusiness size={22} />
          </div>
          <div>
            <strong>JobScout AI</strong>
            <small>Career intelligence</small>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        {navigation.map(item => (
          <button
            key={item.name}
            className={`nav ${page === item.name ? 'active' : ''}`}
            onClick={() => {
              setPage(item.name)
              setSearch('')
              setMinScore(0)
            }}>
            <item.icon size={19} />
            {item.name}
          </button>
        ))}

        <div className="sidebar-footer">
          <span className="dot" />
          Local AI workspace
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <span className="muted">JobScout / {page}</span>
            <h1>{page}</h1>
          </div>
          <button className="primary"
            disabled={run.running || starting}
            onClick={startAgent}>
            {run.running
              ? <RefreshCw className="spin" size={17} />
              : <Play size={17} />}
            {run.running ? 'Agent running...' : 'Run agent'}
          </button>
        </header>

        {error && <div className="error">{error}</div>}

        {data?.workflow.warnings?.map(item => (
          <div className="error" key={item}>{item}</div>
        ))}

        {(showLogs || run.running) && (
          <section className="panel log-panel">
            <div className="row">
              <h3><Terminal size={17} /> Execution logs</h3>
              <button className="secondary"
                onClick={() => setShowLogs(!showLogs)}>
                {showLogs ? 'Hide' : 'Show'}
              </button>
            </div>
            <p>Status: {run.status}</p>
            {showLogs && (
              <pre>{run.logs.join('\n') || 'Starting...'}</pre>
            )}
          </section>
        )}

        {page === 'Overview' && (
          <>
            <section className="welcome">
              <h2>Your next opportunity starts here.</h2>
              <p>
                Discover AI engineering roles, relocation
                opportunities and professional connections.
              </p>
              <span>
                Latest workflow: {data?.workflow.status || 'Unknown'}
                {' · '}
                {data?.workflow.execution_seconds || 0}s
              </span>
            </section>

            <div className="metrics">
              {metrics.map(([label, value]) => (
                <div className="metric" key={label}>
                  <span>{label}</span>
                  <strong>{value}</strong>
                </div>
              ))}
            </div>

            <h2 className="section-title">Top opportunities</h2>
            {renderJobs([...remote, ...germany]
              .sort((a, b) => b.technical_match - a.technical_match))}
          </>
        )}

        {['Remote jobs', 'Germany jobs', 'Networking'].includes(page) && (
          <>
            <div className="filters">
              <input placeholder="Search company, role or location"
                value={search}
                onChange={e => setSearch(e.target.value)} />
              <select value={minScore}
                onChange={e => setMinScore(Number(e.target.value))}>
                <option value={0}>All scores</option>
                <option value={60}>60% and above</option>
                <option value={75}>75% and above</option>
                <option value={85}>85% and above</option>
              </select>
            </div>

            {renderJobs(
              page === 'Remote jobs' ? remote :
              page === 'Germany jobs' ? germany : networking,
              page === 'Networking'
            )}
          </>
        )}

        {page === 'Saved jobs' && (
          <>
            {!saved.length && (
              <div className="empty">No saved jobs yet.</div>
            )}
            {saved.map(item => (
              <div key={item.job.url}>
                <div className="tracker">
                  <span>Application status</span>
                  <select value={item.status}
                    onChange={e => saveJob(item.job, e.target.value)}>
                    {['saved', 'applied', 'interviewing',
                      'rejected', 'offered'].map(status => (
                      <option key={status}>{status}</option>
                    ))}
                  </select>
                </div>
                <JobCard job={item.job} saved={true}
                  onSave={() => saveJob(item.job, 'remove')} />
              </div>
            ))}
          </>
        )}

        {page === 'Run history' && (
          <>
            {!history.length && (
              <div className="empty">
                Runs launched from this application will appear here.
              </div>
            )}
            {history.map(item => (
              <div className="panel" key={item.id}>
                <div className="row">
                  <h3>{new Date(item.started_at).toLocaleString()}</h3>
                  <span className="tag">{item.status}</span>
                </div>
                <p>Runtime: {String(
                  item.summary.execution_seconds || 'Unknown'
                )} seconds</p>
              </div>
            ))}
          </>
        )}

        {page === 'Settings' && (
          <section className="panel settings">
            <h2>Execution settings</h2>

            <label>Maximum new Groq API calls</label>
            <input type="number" min={0} max={20}
              value={maxCalls}
              onChange={e => setMaxCalls(Number(e.target.value))} />

            <label>Delay between API calls (seconds)</label>
            <input type="number" min={0} max={120}
              value={delay}
              onChange={e => setDelay(Number(e.target.value))} />

            <label className="checkbox">
              <input type="checkbox" checked={live}
                onChange={e => setLive(e.target.checked)} />
              Enable live browser discovery
            </label>

            <p className="muted">
              Execution settings apply to your next run.
            </p>

            <h2>Candidate profile</h2>
            <p className="muted">
              Currently read-only. Edit config/profile.json
              to update your candidate profile.
            </p>
            <pre>{JSON.stringify(profile, null, 2)}</pre>
          </section>
        )}

        <footer>
          Match scores are heuristic estimates.
          Verify salary, visa eligibility and contacts independently.
          No applications or messages are sent automatically.
        </footer>
      </main>
    </div>
  )
}

export default App
