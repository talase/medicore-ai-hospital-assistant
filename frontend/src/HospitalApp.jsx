import { useEffect, useMemo, useRef, useState } from 'react'
import './HospitalApp.css'

const API_BASE = 'http://127.0.0.1:8000'

function formatMessage(text) {
  return String(text).split('\n').map((line, index) => {
    const parts = line.split(/(\*\*[^*]+\*\*)/g)
    return (
      <span className="message-line" key={`${index}-${line}`}>
        {parts.map((part, partIndex) => {
          if (part.startsWith('**') && part.endsWith('**')) {
            return <strong key={partIndex}>{part.slice(2, -2)}</strong>
          }
          return <span key={partIndex}>{part}</span>
        })}
      </span>
    )
  })
}

function Brand({ compact = false }) {
  return (
    <button className={`brand ${compact ? 'brand-compact' : ''}`} type="button" onClick={() => { window.location.hash = '' }}>
      <span className="brand-mark" aria-hidden="true"><span /></span>
      <span>Medi<span>Core</span></span>
    </button>
  )
}

function Assistant({ open, onClose, initialPrompt }) {
  const [message, setMessage] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const conversationIdRef = useRef('patient-demo-1')
  const endRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [messages, loading])

  useEffect(() => {
    if (open && initialPrompt) setMessage(initialPrompt)
  }, [open, initialPrompt])

  async function sendMessage(textOverride) {
    const text = (textOverride ?? message).trim()
    if (!text || loading) return

    setMessages((current) => [...current, { text, sender: 'patient' }])
    setMessage('')
    setLoading(true)

    try {
      const response = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, conversation_id: conversationIdRef.current }),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'The request could not be completed.')
      setMessages((current) => [...current, {
        text: data.reply ?? 'The assistant returned no reply.',
        sender: 'assistant',
      }])
    } catch (error) {
      setMessages((current) => [...current, {
        text: 'I could not connect to the hospital assistant. Please try again in a moment.',
        sender: 'assistant',
        error: true,
      }])
    } finally {
      setLoading(false)
    }
  }

  if (!open) return null

  const suggestions = ['Show me my appointments', 'What doctors are available?', 'How do I book an appointment?']

  return (
    <aside className="assistant-panel" aria-label="AI Hospital Assistant">
      <div className="assistant-header">
        <div>
          <span className="status-dot" />
          <div>
            <h2>MediCore Assistant</h2>
            <p>Demonstration chat</p>
          </div>
        </div>
        <button className="icon-button" type="button" onClick={onClose} aria-label="Close assistant">×</button>
      </div>

      <div className="assistant-messages">
        {messages.length === 0 && (
          <div className="assistant-welcome">
            <p className="assistant-name">MediCore Assistant</p>
            <h3>How can we help today?</h3>
            <p>Ask about appointments, doctors or general hospital information.</p>
          </div>
        )}
        {messages.map((item, index) => (
          <div className={`message-row ${item.sender}`} key={index}>
            {item.sender === 'assistant' && <span className="message-avatar">M</span>}
            <div className={`message-bubble ${item.error ? 'message-error' : ''}`}>
              {formatMessage(item.text)}
            </div>
          </div>
        ))}
        {loading && (
          <div className="message-row assistant">
            <span className="message-avatar">M</span>
            <div className="message-bubble typing" aria-label="Assistant is typing"><i /><i /><i /></div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {messages.length === 0 && (
        <div className="suggestion-list">
          {suggestions.map((suggestion) => (
            <button type="button" key={suggestion} onClick={() => sendMessage(suggestion)}>{suggestion}</button>
          ))}
        </div>
      )}

      <form className="assistant-form" onSubmit={(event) => { event.preventDefault(); sendMessage() }}>
        <input
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          placeholder="Ask about appointments or doctors..."
          aria-label="Message MediCore Assistant"
        />
        <button type="submit" disabled={loading || !message.trim()} aria-label="Send message">→</button>
      </form>
    </aside>
  )
}

function PatientWebsite() {
  const [chatOpen, setChatOpen] = useState(false)
  const [doctors, setDoctors] = useState([])
  const [doctorsLoading, setDoctorsLoading] = useState(true)
  const [doctorsError, setDoctorsError] = useState('')
  const [assistantPrompt, setAssistantPrompt] = useState('')

  useEffect(() => {
    async function fetchDoctors() {
      try {
        const response = await fetch(`${API_BASE}/doctors`)
        if (!response.ok) throw new Error('Doctor data is unavailable.')
        const data = await response.json()
        setDoctors(Array.isArray(data.doctors) ? data.doctors : [])
      } catch (error) {
        setDoctorsError(error.message)
      } finally {
        setDoctorsLoading(false)
      }
    }
    fetchDoctors()
  }, [])

  const doctorDepartments = useMemo(() => [...new Set(doctors.map((doctor) => doctor.department).filter(Boolean))], [doctors])
  const departments = useMemo(() => [...new Set([
    ...doctorDepartments,
    ...appointments.map((item) => item.department),
  ].filter(Boolean))], [doctorDepartments, appointments])

  return (
    <div className="patient-page">
      <header className="site-header">
        <Brand />
        <nav aria-label="Main navigation">
          <a href="#departments">Departments</a>
          <a href="#doctors">Doctors</a>
          <a href="#assistant-anchor">Appointments</a>
        </nav>
        <button className="staff-link" type="button" onClick={() => { window.location.hash = 'staff' }}>Staff dashboard</button>
      </header>

      <main>
        <section className="hero-section" id="assistant-anchor">
          <div className="hero-copy">
            <p className="eyebrow">HOSPITAL DEMONSTRATION</p>
            <h1>Thoughtful care,<br />made easier.</h1>
            <p className="hero-description">Find a specialist, request an appointment and get clear guidance through our MediCore assistant.</p>
            <button className="primary-button" type="button" onClick={() => setChatOpen(true)}>Talk to the assistant <span>→</span></button>
          </div>
          <div className="hero-visual" aria-label="MediCore care illustration">
            <div className="visual-grid" />
            <div className="care-card">
              <span className="care-card-label">Patient support</span>
              <strong>Appointments</strong>
              <div className="care-line"><span /><span /></div>
              <div className="care-line short"><span /><span /></div>
            </div>
            <div className="care-badge"><span>24</span><small>demo support</small></div>
          </div>
        </section>

        <section className="department-section" id="departments">
          <div className="section-heading">
            <p className="eyebrow">CARE SPECIALITIES</p>
            <h2>Departments</h2>
          </div>
          <div className="department-grid">
            {departments.length ? departments.map((department, index) => (
              <article className="department-card" key={department}>
                <span className="department-number">0{index + 1}</span>
                <h3>{department}</h3>
                <p>Consultations with specialist care teams.</p>
                <a href="#doctors">View specialists <span>→</span></a>
              </article>
            )) : !doctorsLoading && (
              <p className="inline-state">Department information is unavailable.</p>
            )}
          </div>
        </section>

        <section className="doctors-section" id="doctors">
          <div className="section-heading doctors-heading">
            <div>
              <p className="eyebrow">OUR MEDICAL TEAM</p>
              <h2>Meet your care specialists</h2>
            </div>
            <p>Choose a doctor to begin an appointment request.</p>
          </div>

          {doctorsLoading && <p className="loading-state">Loading medical team...</p>}
          {doctorsError && <p className="error-state">{doctorsError}</p>}
          {!doctorsLoading && !doctorsError && (
            <div className="doctors-grid">
              {doctors.map((doctor) => (
                <article className="doctor-card" key={doctor.id}>
                  <div className="doctor-avatar">{doctor.name?.replace('Dr. ', '').charAt(0) || 'D'}</div>
                  <p className="doctor-department">{doctor.department}</p>
                  <h3>{doctor.name}</h3>
                  <button className="doctor-book-button" type="button" onClick={() => openBooking(doctor.name)}>Book appointment</button>
                </article>
              ))}
            </div>
          )}
        </section>

        <section className="demo-note">
          <p><strong>Portfolio demonstration.</strong> MediCore is fictional. Do not enter sensitive personal or medical information.</p>
        </section>
      </main>

      <footer>
        <Brand compact />
        <p>Professional care. Clear communication.</p>
        <span>© 2026 MediCore Demonstration</span>
      </footer>

      <Assistant open={chatOpen} onClose={() => setChatOpen(false)} initialPrompt={assistantPrompt} />
      {!chatOpen && <button className="chat-launcher" type="button" onClick={() => setChatOpen(true)}><span className="launcher-mark">M</span><span>Assistant</span></button>}
    </div>
  )
}

function StaffDashboard() {
  const [appointments, setAppointments] = useState([])
  const [doctors, setDoctors] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [department, setDepartment] = useState('All departments')
  const [dateFilter, setDateFilter] = useState('')
  const [selected, setSelected] = useState(null)

  useEffect(() => {
    async function loadDashboard() {
      setLoading(true)
      setError('')
      try {
        const [appointmentResponse, doctorResponse] = await Promise.all([
          fetch(`${API_BASE}/appointments`),
          fetch(`${API_BASE}/doctors`),
        ])
        if (!appointmentResponse.ok || !doctorResponse.ok) throw new Error('Database data could not be loaded.')
        const appointmentData = await appointmentResponse.json()
        const doctorData = await doctorResponse.json()
        setAppointments(Array.isArray(appointmentData.appointments) ? appointmentData.appointments : [])
        setDoctors(Array.isArray(doctorData.doctors) ? doctorData.doctors : [])
      } catch (loadError) {
        setError(loadError.message)
      } finally {
        setLoading(false)
      }
    }
    loadDashboard()
  }, [])

  const doctorDepartments = useMemo(() => [...new Set(doctors.map((doctor) => doctor.department).filter(Boolean))], [doctors])
  const departments = useMemo(() => [...new Set([
    ...doctorDepartments,
    ...appointments.map((item) => item.department),
  ].filter(Boolean))], [doctorDepartments, appointments])

  const filtered = useMemo(() => {
    const term = search.toLowerCase()
    return appointments
      .filter((item) => {
        const matchesSearch = !term || [item.doctor_name, item.department]
          .some((value) => String(value || '').toLowerCase().includes(term))
        const matchesDepartment = department === 'All departments' || item.department === department
        const matchesDate = !dateFilter || String(item.appointment_date).startsWith(dateFilter)
        return matchesSearch && matchesDepartment && matchesDate
      })
      .sort((a, b) => {
        const aKey = `${String(a.appointment_date).slice(0, 10)} ${String(a.appointment_time || '00:00').slice(0, 5)}`
        const bKey = `${String(b.appointment_date).slice(0, 10)} ${String(b.appointment_time || '00:00').slice(0, 5)}`
        return aKey.localeCompare(bKey)
      })
  }, [appointments, search, department, dateFilter])

  const today = new Date().toISOString().slice(0, 10)
  const upcoming = appointments.filter((item) => appointmentStatus(item) === 'Upcoming').length
  const past = appointments.filter((item) => appointmentStatus(item) === 'Past').length

  return (
    <div className="dashboard-shell">
      <aside className="dashboard-sidebar">
        <Brand compact />
        <nav>
          <button className="active" type="button"><span className="nav-icon"><DashboardIcon name="overview" /></span>Overview</button>
          <button type="button" onClick={() => document.querySelector('.appointment-table-card')?.scrollIntoView({ behavior: 'smooth' })}><span className="nav-icon"><DashboardIcon name="appointments" /></span>Appointments</button>
          <button type="button" onClick={() => { window.location.hash = '' }}><span className="nav-icon"><DashboardIcon name="patient" /></span>Patient website</button>
        </nav>
        <div className="demo-profile"><span>MD</span><div><strong>Staff demonstration</strong><small>Read-only demo view</small></div></div>
      </aside>

      <main className="dashboard-main">
        <header className="dashboard-header">
          <div><p>STAFF DEMONSTRATION</p><h1>Appointments overview</h1></div>
          <button type="button" onClick={() => { window.location.hash = '' }}>View patient site</button>
        </header>

        {loading && <div className="dashboard-state">Loading database records...</div>}
        {error && <div className="dashboard-state dashboard-error">{error}</div>}

        {!loading && !error && (
          <>
            <section className="stats-grid">
              <article><p>Total appointments</p><strong>{appointments.length}</strong><span>From live database response</span></article>
              <article><p>Upcoming</p><strong>{upcoming}</strong><span>From appointment date and time</span></article>
              <article><p>Past</p><strong>{past}</strong><span>From appointment date and time</span></article>
              <article><p>Doctors</p><strong>{doctors.length}</strong><span>{departments.length} departments</span></article>
            </section>

            <section className="appointment-table-card">
              <div className="table-toolbar">
                <div><p>APPOINTMENTS</p><h2>Patient bookings</h2></div>
                <div className="table-filters">
                  <input className="filter-search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search doctor or department" aria-label="Search appointments" />
                  <select className="filter-select" value={department} onChange={(event) => setDepartment(event.target.value)} aria-label="Filter department">
                    <option>All departments</option>
                    {departments.map((item) => <option key={item}>{item}</option>)}
                  </select>
                  <input className="filter-date" type="date" value={dateFilter} onChange={(event) => setDateFilter(event.target.value)} aria-label="Filter date" />
                  <button className="clear-filters" type="button" disabled={!search && department === 'All departments' && !dateFilter} onClick={() => { setSearch(''); setDepartment('All departments'); setDateFilter('') }}>Clear filters</button>
                </div>
              </div>

              {filtered.length === 0 ? (
                <div className="table-empty"><strong>No matching appointments</strong><p>Try changing your search or filters.</p></div>
              ) : (
                <div className="table-scroll">
                  <table>
                    <thead><tr><th>ID</th><th>Doctor</th><th>Department</th><th>Date</th><th>Time</th><th>Status</th><th /></tr></thead>
                    <tbody>
                      {filtered.map((item) => {
                        const status = appointmentStatus(item)
                        return (
                          <tr key={item.id}>
                            <td><strong>#{item.id}</strong></td>
                            <td>{item.doctor_name}</td>
                            <td><span className="department-pill">{item.department}</span></td>
                            <td>{formatAppointmentDate(item.appointment_date)}</td>
                            <td>{formatAppointmentTime(item.appointment_time)}</td>
                            <td><span className={`status-label ${status.toLowerCase()}`}>{status}</span></td>
                            <td><button type="button" onClick={() => setSelected(item)} aria-label={`View appointment ${item.id}`}>Details</button></td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
      </main>

      {selected && (
        <div className="modal-backdrop" role="presentation" onMouseDown={() => setSelected(null)}>
          <section className="appointment-modal" role="dialog" aria-modal="true" aria-label="Appointment details" onMouseDown={(event) => event.stopPropagation()}>
            <button className="modal-close" type="button" onClick={() => setSelected(null)} aria-label="Close details">×</button>
            <p className="eyebrow">APPOINTMENT DETAILS</p>
            <h2>Appointment {selected.id}</h2>
            <dl>
              <div><dt>Patient</dt><dd>Demonstration patient</dd></div>
              <div><dt>Doctor</dt><dd>{selected.doctor_name}</dd></div>
              <div><dt>Department</dt><dd>{selected.department}</dd></div>
              <div><dt>Date</dt><dd>{formatAppointmentDate(selected.appointment_date)}</dd></div>
              <div><dt>Time</dt><dd>{formatAppointmentTime(selected.appointment_time)}</dd></div>
            </dl>
          </section>
        </div>
      )}
    </div>
  )
}

function DashboardIcon({ name }) {
  const icons = {
    overview: <><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></>,
    appointments: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/><path d="M8 14h3M13 14h3M8 18h3"/></>,
    patient: <><path d="M3 11l9-8 9 8"/><path d="M5 10v11h14V10M9 21v-7h6v7"/></>,
  }
  return <svg className="nav-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{icons[name]}</svg>
}

function formatAppointmentDate(value) {
  if (!value) return '—'
  const date = new Date(`${String(value).slice(0, 10)}T12:00:00`)
  if (Number.isNaN(date.getTime())) return String(value)
  return new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }).format(date)
}

function formatAppointmentTime(value) {
  if (!value) return '—'
  const match = String(value).match(/^(\d{1,2}):(\d{2})/)
  if (!match) return String(value)
  let hours = Number(match[1])
  const minutes = match[2]
  const period = hours >= 12 ? 'PM' : 'AM'
  hours = hours % 12 || 12
  return `${hours}:${minutes} ${period}`
}

function appointmentStatus(item) {
  const date = String(item.appointment_date || '').slice(0, 10)
  const time = String(item.appointment_time || '00:00').slice(0, 5)
  const appointmentDate = new Date(`${date}T${time}:00`)
  if (Number.isNaN(appointmentDate.getTime())) return 'Upcoming'
  return appointmentDate >= new Date() ? 'Upcoming' : 'Past'
}

export default function HospitalApp() {
  const [view, setView] = useState(window.location.hash === '#staff' ? 'staff' : 'patient')

  useEffect(() => {
    function updateView() {
      setView(window.location.hash === '#staff' ? 'staff' : 'patient')
      window.scrollTo({ top: 0, behavior: 'smooth' })
    }
    window.addEventListener('hashchange', updateView)
    return () => window.removeEventListener('hashchange', updateView)
  }, [])

  return view === 'staff' ? <StaffDashboard /> : <PatientWebsite />
}
