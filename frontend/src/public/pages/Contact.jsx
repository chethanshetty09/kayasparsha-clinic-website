import React, { useState } from 'react';

const SERVICE_OPTIONS = [
  'First Consultation (₹300–500)',
  'Follow-up Consultation (₹150–200)',
  'Teleconsultation (₹200–300)',
  'Abhyanga Massage (₹800–1,200)',
  'Shirodhara (₹1,000–1,500)',
  'Kati / Greeva / Janu Basti',
  'Udvartana (₹800–1,200)',
  'Nasyam (₹500–800)',
  'Pizhichil (₹1,500–2,500)',
  'Njavarakizhi (₹1,200–1,800)',
  'Steam Bath (₹300–500)',
  'Detox Lite Package (₹5,000–7,000)',
  'Panchakarma Basic (₹8,000–15,000)',
  'Panchakarma Full (₹18,000–28,000)',
  'Back & Spine Care Package',
  'Stress Relief Package',
  'Post-Delivery Care Package',
  'Monthly Wellness Subscription'
];

export default function Contact() {
  const [form, setForm] = useState({
    name: '', phone: '', email: '', service: '', date: '', message: ''
  });
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');

  // BUG-K3: use functional updater to avoid stale-closure bug
  const onChange = (e) => {
    const { name, value } = e.target;
    setForm(prev => ({ ...prev, [name]: value }));
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!form.name || !form.phone || !form.service) {
      setError('Please fill in your name, phone number, and select a service.');
      return;
    }
    setSubmitting(true);
    try {
      // BUG-K1: detect failure properly — only show success on HTTP 2xx
      let ok = false;
      try {
        const res = await fetch('/api/public/appointments', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(form)
        });
        ok = res.ok;
        if (!res.ok) {
          const d = await res.json().catch(() => ({}));
          setError(d.message || 'Submission failed. Please try again or call us directly.');
        }
      } catch {
        setError('Could not reach server. Please check your connection or call us directly.');
        return;
      }
      if (ok) {
        setSuccess(true);
        // BUG-K2: reset form so user can submit again if needed
        setForm({ name: '', phone: '', email: '', service: '', date: '', message: '' });
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      {/* APPOINTMENT */}
      <section className="appointment" id="appointment" style={{ paddingTop: 72 }}>
        <div className="container">
          <div className="appt-grid">
            <div className="appt-info fade-up">
              <p className="section-label" style={{ color: 'var(--gold)' }}>Reserve Your Visit</p>
              <h2 className="section-title">
                Book Your<br /><em>Healing</em><br />Journey
              </h2>
              <p className="appt-info section-body">
                Take the first step towards authentic Ayurvedic care. Our team will confirm
                your appointment within 2 hours.
              </p>
              <div className="appt-features">
                <div className="appt-feature">
                  <div className="appt-feature-icon">📅</div>
                  <div className="appt-feature-text">
                    <h4>Flexible Scheduling</h4>
                    <p>Monday to Saturday, 8 AM – 8 PM. Sunday by appointment.</p>
                  </div>
                </div>
                <div className="appt-feature">
                  <div className="appt-feature-icon">🔒</div>
                  <div className="appt-feature-text">
                    <h4>Dedicated Rooms</h4>
                    <p>Separate treatment rooms for male and female patients with complete privacy.</p>
                  </div>
                </div>
                <div className="appt-feature">
                  <div className="appt-feature-icon">📱</div>
                  <div className="appt-feature-text">
                    <h4>WhatsApp Reminders</h4>
                    <p>You'll receive appointment confirmations and treatment reminders via WhatsApp.</p>
                  </div>
                </div>
                <div className="appt-feature">
                  <div className="appt-feature-icon">💻</div>
                  <div className="appt-feature-text">
                    <h4>Online Consultation</h4>
                    <p>Can't visit in person? Book a teleconsultation at ₹200–300.</p>
                  </div>
                </div>
              </div>
            </div>

            <form className="appt-form fade-up" onSubmit={onSubmit}>
              <h3 className="form-title">Request an Appointment</h3>
              <div className="form-row">
                <div className="form-group">
                  <label>Full Name *</label>
                  <input type="text" name="name" value={form.name} onChange={onChange} placeholder="Your name" />
                </div>
                <div className="form-group">
                  <label>Phone Number *</label>
                  <input type="tel" name="phone" value={form.phone} onChange={onChange} placeholder="+91 XXXXX XXXXX" />
                </div>
              </div>
              <div className="form-group">
                <label>Email Address</label>
                <input type="email" name="email" value={form.email} onChange={onChange} placeholder="your@email.com" />
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label>Service *</label>
                  <select name="service" value={form.service} onChange={onChange}>
                    <option value="">Select a service</option>
                    {SERVICE_OPTIONS.map((o) => <option key={o}>{o}</option>)}
                  </select>
                </div>
                <div className="form-group">
                  <label>Preferred Date</label>
                  <input type="date" name="date" value={form.date} onChange={onChange} />
                </div>
              </div>
              <div className="form-group">
                <label>Health Concern / Message</label>
                <textarea name="message" value={form.message} onChange={onChange}
                  placeholder="Briefly describe your health concern or question..." />
              </div>
              {error && <p style={{ color: '#c45555', fontSize: 14, marginTop: 8 }}>{error}</p>}
              <button className="submit-btn" type="submit" disabled={submitting}
                style={success ? { background: 'var(--sage)' } : undefined}>
                {success ? 'Request Sent ✦' : submitting ? 'Sending…' : 'Request Appointment →'}
              </button>
              <p className="form-note">* We'll confirm via WhatsApp/call within 2 hours during clinic hours.</p>
              <div className="success-msg" style={{ display: success ? 'block' : 'none' }}>
                ✦ Thank you! We'll confirm your appointment shortly via WhatsApp.
              </div>
            </form>
          </div>
        </div>
      </section>

      {/* LOCATION */}
      <section className="location" id="location">
        <div className="location-grid">
          <div className="location-map">
            <div className="map-placeholder">
              <div className="map-pin">📍</div>
              <strong style={{ fontFamily: "'Cormorant Garamond', serif", fontSize: 22, color: 'var(--forest)' }}>
                KayaSparsha Wellness
              </strong>
              <p style={{ color: 'var(--text-mid)' }}>Kengeri Satellite Town, Bangalore</p>
              <a
                href="https://maps.google.com/?q=Kengeri+Satellite+Town+Bangalore"
                target="_blank"
                rel="noopener noreferrer"
                style={{ marginTop: 16, padding: '10px 24px', background: 'var(--forest)', color: 'var(--gold-pale)', textDecoration: 'none', fontSize: 12, letterSpacing: 1.5, textTransform: 'uppercase' }}
              >
                Open in Maps →
              </a>
            </div>
          </div>
          <div className="location-info">
            <p className="section-label">Find Us</p>
            <h2 className="section-title">
              Visit the<br /><em>Clinic</em>
            </h2>
            <div className="location-details">
              <div className="loc-item">
                <div className="loc-icon">📍</div>
                <div className="loc-text">
                  <h4>Address</h4>
                  <p>KayaSparsha Ayurvedic Wellness<br />Kengeri Satellite Town<br />Bangalore – 560060, Karnataka</p>
                </div>
              </div>
              <div className="loc-item">
                <div className="loc-icon">🕐</div>
                <div className="loc-text">
                  <h4>Clinic Hours</h4>
                  <p>Monday – Saturday: 8:00 AM – 8:00 PM<br />Sunday: By Appointment Only</p>
                </div>
              </div>
              <div className="loc-item">
                <div className="loc-icon">📞</div>
                <div className="loc-text">
                  <h4>Contact</h4>
                  <p>+91 XXXXX XXXXX<br />info@kayasparsha.com</p>
                </div>
              </div>
              <div className="loc-item">
                <div className="loc-icon">🚇</div>
                <div className="loc-text">
                  <h4>How to Reach</h4>
                  <p>Nearest Metro: Kengeri Station (Purple Line)<br />Parking available on premises</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
