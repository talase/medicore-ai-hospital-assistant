import { useEffect, useRef, useState } from 'react'
import './App.css'

function App() {
  // Controls whether the chat panel is open
  const [chatOpen, setChatOpen] = useState(false)

  // Stores the text currently being typed
  const [message, setMessage] = useState('')

  // Stores messages displayed in the chat
  const [messages, setMessages] = useState([])

  const chatPanelRef = useRef(null)
  const conversationIdRef = useRef('patient-demo-1')
  const [chatScrollRequest, setChatScrollRequest] = useState(0)

  const [doctors, setDoctors] = useState([]) 

  const [doctorsLoading, setDoctorsLoading] = useState(true)
  // Adds the patient's message to the chat
  
  useEffect(() => {
  async function fetchDoctors() {
    try {
      const response = await fetch('http://127.0.0.1:8000/doctors')

      if (!response.ok) {
        throw new Error('Failed to fetch doctors')
      }

      const data = await response.json()
      setDoctors(data.doctors)
    } catch (error) {
      console.error('Error fetching doctors:', error)
    } finally {
      setDoctorsLoading(false)
    }
  }

  fetchDoctors()
}, [])

  useEffect(() => {
    if (chatScrollRequest && chatPanelRef.current) {
      chatPanelRef.current.scrollIntoView({
        behavior: 'smooth',
        block: 'center'
      })
    }
  }, [chatScrollRequest])

async function sendMessage() {
  const text = message.trim()

  if (!text) return

  // Display the patient's message immediately.
  setMessages((previous) => [
    ...previous,
    { text, sender: 'patient' }
  ])

  setMessage('')

  try {
    // Send the message to our FastAPI backend.
    const response = await fetch('http://127.0.0.1:8000/chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        message: text,
        conversation_id: conversationIdRef.current
      })
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.detail || 'The request failed.')
    }

    // Display the reply returned by the backend.
    setMessages((previous) => [
      ...previous,
      {
        text: data.reply ?? 'The assistant returned no reply.',
        sender: 'assistant'
      }
    ])
  } catch (error) {
    console.error('Chat error:', error)

    setMessages((previous) => [
      ...previous,
      {
        text: 'Sorry, I could not connect to the assistant. Please try again.',
        sender: 'assistant'
      }
    ])
  }
}


  return (
    <div className="patient-page">
      {/* Navigation header */}
      <header className="patient-header">
        <h2>MediCore</h2>

        <nav>
          <a href="#home">Home</a>
          <a href="#doctors">Doctors</a>
          <a href="#appointments">Appointments</a>
        </nav>
      </header>

      <main id="home">
        {/* Welcome section */}
        <section className="hero-section">
          <p className="eyebrow">YOUR HEALTH, OUR PRIORITY</p>

          <h1>Healthcare made simpler.</h1>

          <p className="hero-description">
            Find doctors, manage appointments, and get help
            from your hospital assistant.
          </p>

          <button
            type="button"
            className="primary-button"
            onClick={() => setChatOpen(!chatOpen)}
          >
            {chatOpen
              ? 'Close assistant ↑'
              : 'Chat with our AI assistant →'}
          </button>
        </section>

        {/* Chat panel appears when chatOpen is true */}
        {chatOpen && (
          <section className="chat-panel" id="assistant" ref={chatPanelRef}>
            <h2>AI Hospital Assistant</h2>

            <div className="chat-messages">
              <p className="assistant-message">
                Hello! How can I help you today?
              </p>

              {messages.map((item, index) => (
  <p
    className={
      item.sender === 'patient'
        ? 'patient-message'
        : 'assistant-message'
    }
    key={index}
  >
    {item.text}
  </p>
))}
            </div>

            <form
              className="chat-form"
              onSubmit={(event) => {
                event.preventDefault()
                sendMessage()
              }}
            >
              <input
                type="text"
                value={message}
                onChange={(event) => setMessage(event.target.value)}
                placeholder="Ask about appointments or doctors..."
                aria-label="Type your message"
              />

              <button type="submit" className="primary-button">
                Send
              </button>
            </form>
          </section>
        )}

        {/* Patient services */}
        <section className="service-grid">
          <article className="service-card" id="appointments">
            <h3>Book an appointment</h3>
            <p>
              Find a suitable doctor and appointment time.
            </p>
          </article>

          <article className="service-card" id="doctors">
            <h3>Find a doctor</h3>
            <p>
              Explore our doctors and hospital departments.
            </p>
          </article>
        </section>
        <section className="doctors-section" id="doctors">
  <div className="section-heading">
    <p className="section-label">OUR MEDICAL TEAM</p>
    <h2>Meet Our Doctors</h2>
    <p>Experienced professionals committed to your care.</p>
  </div>

  {doctorsLoading ? (
    <p>Loading doctors...</p>
  ) : doctors.length === 0 ? (
    <p>Doctors could not be loaded. Please try again later.</p>
  ) : (
    <div className="doctors-grid">
      {doctors.map((doctor) => (
        <article className="doctor-card" key={doctor.id}>
          <div className="doctor-avatar">
            {doctor.name.replace('Dr. ', '').charAt(0)}
          </div>

          <h3>{doctor.name}</h3>
          <p className="doctor-department">{doctor.department}</p>

          <button
            className="doctor-book-button"
            onClick={() => {
              setChatOpen(true)
              setMessage(`I want to book an appointment with ${doctor.name}`)
              setChatScrollRequest((request) => request + 1)
            }}
          >
            Book Appointment
          </button>
        </article>
      ))}
    </div>
  )}
</section>
      </main>
    </div>
  )
}

export default App
