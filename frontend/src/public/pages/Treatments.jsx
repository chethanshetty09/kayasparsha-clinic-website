import React, { useState } from 'react';

const CONSULT = [
  { t: 'First Consultation', sub: 'Nadi Pariksha + Prakriti Analysis + Treatment Plan', dur: 'Full Assessment' },
  { t: 'Follow-up Consultation', sub: 'Progress review, prescription update', dur: '30 min' },
  { t: 'Teleconsultation', sub: 'Online video consultation with prescription', dur: 'Virtual' }
];

const THERAPY = [
  { t: 'Abhyanga — Full body oil massage', dur: '60 min' },
  { t: 'Shirodhara — Oil stream on forehead', dur: '45 min' },
  { t: 'Kati / Greeva / Janu Basti — Localised oil pooling', dur: '30–45 min' },
  { t: 'Udvartana — Herbal powder massage', dur: '45 min' },
  { t: 'Nasyam — Nasal therapy', dur: '20–30 min' },
  { t: 'Pizhichil — Oil bath therapy', dur: '60–90 min' },
  { t: 'Njavarakizhi — Rice bundle massage', dur: '60 min' },
  { t: 'Steam Bath / Swedana — Herbal steam', dur: '15–20 min' }
];

const PANCHAKARMA = [
  { t: 'Vamana — Therapeutic emesis (Kapha purge)', dur: 'Half day' },
  { t: 'Virechana — Purgation therapy (Pitta cleanse)', dur: 'Half day' },
  { t: 'Basti — Medicated enema (Vata therapy)', dur: '30–45 min' },
  { t: 'Nasyam (Panchakarma) — Deep nasal therapy', dur: '30–45 min' },
  { t: 'Raktamokshana — Blood purification', dur: 'As prescribed' }
];

const PRICE_NOTE = 'Personalised pricing based on your constitution & treatment duration — contact us for details';

function Table({ rows, consult }) {
  return (
    <table className="treat-table">
      <thead>
        <tr>
          <th>{consult ? 'Service' : 'Treatment'}</th>
          <th>{consult ? 'Details' : 'Duration'}</th>
          <th>Availability</th>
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
            <td className="price-cell" style={{ fontSize: 12, color: 'rgba(240,235,224,0.55)', fontStyle: 'italic' }}>
              <a href="#appointment" style={{ color: 'var(--gold)', textDecoration: 'none', fontStyle: 'normal', fontSize: 12 }}>
                Contact clinic →
              </a>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function Treatments() {
  const [tab, setTab] = useState('consult');

  return (
    <section className="treatments" id="treatments" style={{ paddingTop: 72 }}>
      <div className="container">
        <div className="fade-up" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: 32, flexWrap: 'wrap', gap: 24 }}>
          <div>
            <p className="section-label">Full Menu</p>
            <h2 className="section-title">Our <em>Treatments</em></h2>
          </div>
        </div>
        <p className="fade-up" style={{ color: 'rgba(240,235,224,0.6)', fontSize: 14, marginBottom: 32, fontStyle: 'italic' }}>
          ✦ {PRICE_NOTE}
        </p>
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
        <div className="fade-up" style={{ marginTop: 32, padding: '16px 24px', background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 8, textAlign: 'center' }}>
          <p style={{ color: 'rgba(240,235,224,0.7)', fontSize: 14 }}>
            Charges vary based on your Prakriti assessment and treatment plan.{' '}
            <a href="/contact#appointment" style={{ color: 'var(--gold)', textDecoration: 'none', fontWeight: 600 }}>
              Book a consultation →
            </a>{' '}
            and our doctor will personalise a plan for you.
          </p>
        </div>
      </div>
    </section>
  );
}
