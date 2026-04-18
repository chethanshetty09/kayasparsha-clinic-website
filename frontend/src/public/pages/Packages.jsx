import React from 'react';
import { Link } from 'react-router-dom';

const PACKAGES = [
  {
    icon: '🌱', name: 'Detox Lite', duration: '3 Days', featured: false,
    price: '₹5,000', priceSuffix: ' – ₹7,000',
    note: 'Ideal for first-timers',
    includes: [
      'Doctor consultation & assessment',
      '3 full therapy sessions',
      'Take-home herbal prescription',
      'Diet & lifestyle guidance'
    ]
  },
  {
    icon: '🔥', name: 'Panchakarma Basic', duration: '7 Days', featured: true,
    price: '₹8,000', priceSuffix: ' – ₹15,000',
    note: 'Our signature detox programme',
    includes: [
      'Consultation + Prakriti analysis',
      '7 customised therapy sessions',
      'Abhyanga + Shirodhara included',
      'Herbal medicines & oils',
      'Post-programme follow-up'
    ]
  },
  {
    icon: '✨', name: 'Panchakarma Full', duration: '14 Days', featured: false,
    price: '₹18,000', priceSuffix: ' – ₹28,000',
    note: 'Complete detox & rejuvenation',
    includes: [
      'Full Panchakarma protocols',
      '14 therapy sessions',
      'Vamana or Virechana included',
      'All medicines & oils',
      '2 follow-up consultations'
    ]
  },
  {
    icon: '🦴', name: 'Back & Spine Care', duration: '7 Days', featured: false,
    price: '₹6,000', priceSuffix: ' – ₹10,000',
    note: 'For desk workers & IT professionals',
    includes: [
      'Kati Basti + Abhyanga + Steam',
      '7 targeted therapy sessions',
      'Pain relief oils & liniments',
      'Ergonomic guidance'
    ]
  },
  {
    icon: '🧘', name: 'Stress Relief', duration: '5 Days', featured: false,
    price: '₹5,000', priceSuffix: ' – ₹8,000',
    note: 'For burnout & anxiety',
    includes: [
      'Shirodhara + Abhyanga + Nasya',
      '5 calming sessions',
      'Brahmi & Ashwagandha prescriptions',
      'Sleep & stress protocol'
    ]
  },
  {
    icon: '🤱', name: 'Post-Delivery Care', duration: '10 Sessions', featured: false,
    price: '₹8,000', priceSuffix: ' – ₹12,000',
    note: 'For new mothers',
    includes: [
      'Abhyanga + herbal bath + steam',
      '10 postnatal therapy sessions',
      'Lactation & recovery support',
      'Dietary counselling'
    ]
  }
];

export default function Packages() {
  return (
    <section className="packages" id="packages" style={{ paddingTop: 180 }}>
      <div className="container">
        <div className="fade-up" style={{ textAlign: 'center', maxWidth: 600, margin: '0 auto' }}>
          <p className="section-label" style={{ justifyContent: 'center' }}>Curated Programmes</p>
          <h2 className="section-title" style={{ textAlign: 'center' }}>
            Wellness <em>Packages</em>
          </h2>
          <p className="section-body" style={{ maxWidth: '100%', textAlign: 'center' }}>
            Our packages ensure complete, committed healing with prepaid programmes that include
            consultations, multiple therapy sessions, and take-home prescriptions.
          </p>
        </div>
        <div className="packages-grid">
          {PACKAGES.map((p) => (
            <div key={p.name} className={`pkg-card fade-up ${p.featured ? 'featured' : ''}`}>
              {p.featured && <div className="pkg-badge">Most Popular</div>}
              <div className="pkg-icon">{p.icon}</div>
              <h3 className="pkg-name">{p.name}</h3>
              <div className="pkg-duration">{p.duration}</div>
              <div className="pkg-price">
                {p.price}<span style={{ fontSize: 20, fontWeight: 400 }}>{p.priceSuffix}</span>
              </div>
              <p className="pkg-price-note">{p.note}</p>
              <ul className="pkg-includes">
                {p.includes.map((li, i) => <li key={i}>{li}</li>)}
              </ul>
              <Link to="/contact#appointment" className="pkg-btn">
                {p.featured ? 'Book Now' : 'Enquire Now'}
              </Link>
            </div>
          ))}
        </div>
        <div className="fade-up" style={{ marginTop: 40, padding: 32, background: 'var(--forest)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 24 }}>
          <div>
            <p style={{ fontFamily: "'Cormorant Garamond', serif", fontSize: 26, color: '#f0ebe0' }}>
              Monthly Wellness Subscription
            </p>
            <p style={{ color: 'rgba(240,235,224,0.6)', fontSize: 14, marginTop: 6 }}>
              4 sessions/month — Weekly Abhyanga or Shirodhara for ongoing balance
            </p>
          </div>
          <div style={{ textAlign: 'right' }}>
            <p style={{ fontFamily: "'Cormorant Garamond', serif", fontSize: 36, color: 'var(--gold-light)' }}>
              ₹3,000 – ₹4,500<span style={{ fontSize: 18, color: 'rgba(240,235,224,0.5)' }}>/month</span>
            </p>
            <Link to="/contact#appointment" className="btn-primary" style={{ marginTop: 12, fontSize: 12, padding: '12px 28px' }}>
              Subscribe
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
