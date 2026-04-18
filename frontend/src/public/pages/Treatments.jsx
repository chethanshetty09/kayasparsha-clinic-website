import React, { useState } from 'react';

const CONSULT = [
  { t: 'First Consultation', sub: 'Nadi Pariksha + Prakriti Analysis + Treatment Plan', dur: 'Full Assessment', price: '₹300 – ₹500' },
  { t: 'Follow-up Consultation', sub: 'Progress review, prescription update', dur: '30 min', price: '₹150 – ₹200' },
  { t: 'Teleconsultation', sub: 'Online video consultation with prescription', dur: 'Virtual', price: '₹200 – ₹300' }
];

const THERAPY = [
  { t: 'Abhyanga — Full body oil massage', dur: '60 min', price: '₹800 – ₹1,200' },
  { t: 'Shirodhara — Oil stream on forehead', dur: '45 min', price: '₹1,000 – ₹1,500' },
  { t: 'Kati / Greeva / Janu Basti — Localised oil pooling', dur: '30–45 min', price: '₹600 – ₹900' },
  { t: 'Udvartana — Herbal powder massage', dur: '45 min', price: '₹800 – ₹1,200' },
  { t: 'Nasyam — Nasal therapy', dur: '20–30 min', price: '₹500 – ₹800' },
  { t: 'Pizhichil — Oil bath therapy', dur: '60–90 min', price: '₹1,500 – ₹2,500' },
  { t: 'Njavarakizhi — Rice bundle massage', dur: '60 min', price: '₹1,200 – ₹1,800' },
  { t: 'Steam Bath / Swedana — Herbal steam', dur: '15–20 min', price: '₹300 – ₹500' }
];

const PANCHAKARMA = [
  { t: 'Vamana — Therapeutic emesis (Kapha purge)', dur: 'Half day', price: '₹2,000 – ₹3,500' },
  { t: 'Virechana — Purgation therapy (Pitta cleanse)', dur: 'Half day', price: '₹2,000 – ₹4,000' },
  { t: 'Basti — Medicated enema (Vata therapy)', dur: '30–45 min', price: '₹800 – ₹1,500' },
  { t: 'Nasyam (Panchakarma) — Deep nasal therapy', dur: '30–45 min', price: '₹500 – ₹800' },
  { t: 'Raktamokshana — Blood purification', dur: 'As prescribed', price: 'By consultation' }
];

function Table({ rows, consult }) {
  return (
    <table className="treat-table">
      <thead>
        <tr>
          <th>{consult ? 'Service' : 'Treatment'}</th>
          <th>{consult ? 'Details' : 'Duration'}</th>
          <th>{consult ? 'Price' : 'Price (per session)'}</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i}>
            <td>
              <strong>{r.t.split(' — ')[0]}</strong>
              {r.sub && <><br /><span style={{ fontSize: 13, color: 'rgba(240,235,224,0.45)' }}>{r.sub}</span></>}
              {!r.sub && r.t.includes(' — ') && <span style={{ color: 'rgba(240,235,224,0.6)' }}> — {r.t.split(' — ')[1]}</span>}
            </td>
            <td className="duration-cell">{r.dur}</td>
            <td className="price-cell">{r.price}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function Treatments() {
  const [tab, setTab] = useState('consult');

  return (
    <section className="treatments" id="treatments" style={{ paddingTop: 180 }}>
      <div className="container">
        <div className="fade-up" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: 48, flexWrap: 'wrap', gap: 24 }}>
          <div>
            <p className="section-label">Full Menu</p>
            <h2 className="section-title">Treatment <em>Pricing</em></h2>
          </div>
        </div>
        <div className="treat-tabs fade-up">
          <button className={`treat-tab ${tab === 'consult' ? 'active' : ''}`} onClick={() => setTab('consult')}>Consultations</button>
          <button className={`treat-tab ${tab === 'therapy' ? 'active' : ''}`} onClick={() => setTab('therapy')}>Therapies</button>
          <button className={`treat-tab ${tab === 'panchakarma' ? 'active' : ''}`} onClick={() => setTab('panchakarma')}>Panchakarma</button>
        </div>
        <div className={`treat-panel fade-up ${tab === 'consult' ? 'active' : ''}`} style={{ display: tab === 'consult' ? 'block' : 'none' }}>
          <Table rows={CONSULT} consult />
        </div>
        <div className={`treat-panel fade-up ${tab === 'therapy' ? 'active' : ''}`} style={{ display: tab === 'therapy' ? 'block' : 'none' }}>
          <Table rows={THERAPY} />
        </div>
        <div className={`treat-panel fade-up ${tab === 'panchakarma' ? 'active' : ''}`} style={{ display: tab === 'panchakarma' ? 'block' : 'none' }}>
          <Table rows={PANCHAKARMA} />
        </div>
      </div>
    </section>
  );
}
