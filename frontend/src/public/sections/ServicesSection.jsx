import React from 'react';
import { Link } from 'react-router-dom';

const SERVICES = [
  {
    num: '01', icon: '🩺', name: 'Ayurvedic Consultation',
    desc: 'Personalised Nadi Pariksha (pulse diagnosis) and Prakriti (body constitution) analysis. First consultation includes a complete health assessment and treatment plan.',
    price: '₹300 – ₹500', duration: 'First Visit'
  },
  {
    num: '02', icon: '🌊', name: 'Abhyanga Massage',
    desc: 'Full-body synchronised oil massage using warm medicated oils. Deeply relaxing, it improves circulation, nourishes tissues, and calms the nervous system.',
    price: '₹800 – ₹1,200', duration: '60 min'
  },
  {
    num: '03', icon: '💧', name: 'Shirodhara',
    desc: 'A continuous, meditative stream of warm oil poured on the forehead. Deeply effective for stress, insomnia, anxiety, and nervous system disorders.',
    price: '₹1,000 – ₹1,500', duration: '45 min'
  },
  {
    num: '04', icon: '🔥', name: 'Panchakarma',
    desc: 'The complete Ayurvedic detoxification system. A personalised 7–21 day programme cleansing the body of accumulated toxins and restoring dosha balance.',
    price: '₹8,000+', duration: '7–21 days'
  },
  {
    num: '05', icon: '🌾', name: 'Njavarakizhi',
    desc: 'A rejuvenating rice bolus massage where special medicated rice is cooked in milk and herbal decoctions, then applied in cloth bundles to nourish and strengthen tissues.',
    price: '₹1,200 – ₹1,800', duration: '60 min'
  },
  {
    num: '06', icon: '🧴', name: 'Ayurvedic Products',
    desc: 'Curated range of Triphala, Ashwagandha, Brahmi, Chyawanprash, healing oils and custom formulations prescribed by our doctors for at-home care.',
    price: '₹150 – ₹2,000', duration: 'In-clinic pharmacy'
  }
];

export default function ServicesSection() {
  return (
    <section className="services" id="services">
      <div className="container">
        <div className="services-header">
          <div className="fade-up">
            <p className="section-label">What We Offer</p>
            <h2 className="section-title">Our Core <em>Services</em></h2>
          </div>
          <Link to="/contact#appointment" className="btn-primary">Book a Session</Link>
        </div>
        <div className="services-grid">
          {SERVICES.map((s) => (
            <div key={s.num} className="service-card fade-up">
              <div className="service-num">{s.num}</div>
              <div className="service-icon">{s.icon}</div>
              <h3 className="service-name">{s.name}</h3>
              <p className="service-desc">{s.desc}</p>
              <div className="service-footer">
                <span className="service-price">{s.price}</span>
                <span className="service-duration">{s.duration}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
