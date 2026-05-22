/**
 * Kayasprasha Clinic - React Components
 * All major components in one file for easy reference
 */

import React, { useState, useEffect } from 'react';

// API Helper — same-origin in production ("/api" served by Flask at
// kayasparshaclinic.com/api), dev uses CRA proxy (see package.json).
const API_URL = process.env.REACT_APP_API_URL || '/api';

const getAuthHeader = () => {
  const token = localStorage.getItem('token');
  return {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  };
};

// ==================== LOGIN COMPONENT ====================
export function Login({ onLogin }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const response = await fetch(`${API_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password })
      });

      const data = await response.json();

      if (response.ok) {
        onLogin(data.token, data.user);
      } else {
        setError(data.message || 'Login failed');
      }
    } catch (err) {
      setError('Network error. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-container">
      <div className="login-card">
        <h1>🌿 Kayasprasha Clinic</h1>
        <h2>AI SaaS Management System</h2>

        <form onSubmit={handleLogin}>
          <div className="form-group">
            <label>Email:</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              placeholder="your@email.com"
            />
          </div>

          <div className="form-group">
            <label>Password:</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              placeholder="Enter password"
            />
          </div>

          {error && <div className="error-message">{error}</div>}

          <button type="submit" disabled={loading} className="btn btn-primary">
            {loading ? 'Logging in...' : 'Login'}
          </button>
        </form>
      </div>
    </div>
  );
}


// ==================== NAVBAR COMPONENT ====================
export function Navbar({ user, onLogout, setCurrentPage }) {
  return (
    <nav className="navbar">
      <div className="navbar-brand">
        <h1>🌿 Kayasprasha Clinic</h1>
      </div>

      <div className="navbar-menu">
        <button onClick={() => setCurrentPage('dashboard')} className="nav-btn">Dashboard</button>

        <button onClick={() => setCurrentPage('appointments')} className="nav-btn">📅 Appointments</button>

        {(user.role === 'receptionist' || user.role === 'admin') && (
          <button onClick={() => setCurrentPage('register-patient')} className="nav-btn">Register Patient</button>
        )}

        {(user.role === 'doctor' || user.role === 'admin') && (
          <>
            <button onClick={() => setCurrentPage('medical-form')} className="nav-btn">Medical Form</button>
            <button onClick={() => setCurrentPage('prescriptions')} className="nav-btn">Prescriptions</button>
          </>
        )}

        {(user.role === 'receptionist' || user.role === 'admin') && (
          <button onClick={() => setCurrentPage('invoices')} className="nav-btn">Invoices</button>
        )}

        {user.role === 'admin' && (
          <>
            <button onClick={() => setCurrentPage('services')} className="nav-btn">Services</button>
            <button onClick={() => setCurrentPage('reports')} className="nav-btn">Reports</button>
            <button onClick={() => setCurrentPage('users')} className="nav-btn">👥 Users</button>
          </>
        )}
      </div>

      <div className="navbar-user">
        <span>{user.name} ({user.role})</span>
        <button onClick={onLogout} className="btn-logout">Logout</button>
      </div>
    </nav>
  );
}


// ==================== DASHBOARD COMPONENT ====================
const STATUS_COLORS = {
  new:       { bg: '#eff6ff', color: '#1d4ed8', label: '🆕 New' },
  contacted: { bg: '#fefce8', color: '#b45309', label: '📞 Contacted' },
  booked:    { bg: '#f0fdf4', color: '#15803d', label: '✅ Booked' },
  cancelled: { bg: '#fef2f2', color: '#b91c1c', label: '❌ Cancelled' },
};

export function Dashboard({ user, setCurrentPage }) {
  const [stats, setStats]         = useState({ total_patients: 0, new_enquiries: 0, today_appointments: 0, pending_invoices: 0, recent_patients: [] });
  const [enquiries, setEnquiries] = useState([]);
  const [loadingStats, setLoadingStats] = useState(true);
  const [updatingId, setUpdatingId]     = useState(null);

  useEffect(() => { fetchAll(); }, []);

  const fetchAll = async () => {
    setLoadingStats(true);
    try {
      const [sRes, aRes] = await Promise.all([
        fetch(`${API_URL}/stats`,        { headers: getAuthHeader() }),
        fetch(`${API_URL}/appointments?status=new`, { headers: getAuthHeader() }),
      ]);
      const sData = await sRes.json();
      const aData = await aRes.json();
      setStats(sData);
      setEnquiries(aData.appointments || []);
    } catch (e) {
      console.error('Dashboard fetch error', e);
    } finally {
      setLoadingStats(false);
    }
  };

  const updateStatus = async (id, status) => {
    setUpdatingId(id);
    try {
      await fetch(`${API_URL}/appointments/${id}`, {
        method: 'PUT',
        headers: getAuthHeader(),
        body: JSON.stringify({ status }),
      });
      fetchAll();
    } finally {
      setUpdatingId(null);
    }
  };

  const fmtDate = (iso) => iso ? new Date(iso).toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—';

  const TH = ({ children, w }) => <th style={{ padding: '9px 12px', fontWeight: 600, background: '#f1f5f9', textAlign: 'left', whiteSpace: 'nowrap', width: w }}>{children}</th>;
  const TD = ({ children, style }) => <td style={{ padding: '9px 12px', borderBottom: '1px solid #e2e8f0', verticalAlign: 'middle', ...style }}>{children}</td>;

  return (
    <div className="dashboard" style={{ padding: '24px 28px' }}>
      <h2 style={{ marginBottom: 6 }}>Welcome, {user.name}!</h2>
      <p style={{ color: '#64748b', marginBottom: 28, fontSize: 14 }}>Here's what's happening at the clinic today.</p>

      {/* ── STAT CARDS ── */}
      <div className="dashboard-stats" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px,1fr))', gap: 16, marginBottom: 36 }}>
        <div className="stat-card" style={{ cursor: 'pointer' }} onClick={() => setCurrentPage('register-patient')}>
          <h3>Total Patients</h3>
          <p className="stat-value">{loadingStats ? '…' : stats.total_patients}</p>
        </div>
        <div className="stat-card" style={{ cursor: 'pointer', borderTop: '3px solid #1d4ed8' }} onClick={() => setCurrentPage('appointments')}>
          <h3>New Enquiries</h3>
          <p className="stat-value" style={{ color: '#1d4ed8' }}>{loadingStats ? '…' : stats.new_enquiries}</p>
          <p style={{ fontSize: 11, color: '#64748b', marginTop: 4 }}>Via website / chatbot</p>
        </div>
        <div className="stat-card">
          <h3>Today's Bookings</h3>
          <p className="stat-value">{loadingStats ? '…' : stats.today_appointments}</p>
        </div>
        {(user.role === 'receptionist' || user.role === 'admin') && (
          <div className="stat-card" style={{ cursor: 'pointer' }} onClick={() => setCurrentPage('invoices')}>
            <h3>Pending Invoices</h3>
            <p className="stat-value" style={{ color: '#dc2626' }}>{loadingStats ? '…' : stats.pending_invoices}</p>
          </div>
        )}
      </div>

      {/* ── NEW WEBSITE ENQUIRIES ── */}
      <div style={{ marginBottom: 40 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
          <h3 style={{ margin: 0 }}>🆕 New Website / Chatbot Enquiries</h3>
          <button className="btn" style={{ fontSize: 13 }} onClick={() => setCurrentPage('appointments')}>View All Appointments →</button>
        </div>
        {enquiries.length === 0 && !loadingStats ? (
          <p style={{ color: '#64748b', padding: '16px 0' }}>No new enquiries — you're all caught up! 🎉</p>
        ) : (
          <div style={{ overflowX: 'auto', borderRadius: 8, border: '1px solid #e2e8f0' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr>
                  <TH>Name</TH><TH>Phone</TH><TH>Service Requested</TH><TH>Preferred Date/Time</TH><TH>Received</TH><TH>Action</TH>
                </tr>
              </thead>
              <tbody>
                {enquiries.map(a => (
                  <tr key={a.id} style={{ background: '#fff' }}>
                    <TD style={{ fontWeight: 500 }}>{a.name}</TD>
                    <TD><a href={`tel:${a.phone}`} style={{ color: '#0891b2', textDecoration: 'none' }}>{a.phone}</a></TD>
                    <TD>{a.service || '—'}</TD>
                    <TD>{a.preferred_date || '—'}</TD>
                    <TD style={{ fontSize: 12, color: '#64748b' }}>{fmtDate(a.created_at)}</TD>
                    <TD>
                      <div style={{ display: 'flex', gap: 6 }}>
                        <button onClick={() => updateStatus(a.id, 'contacted')} disabled={updatingId === a.id}
                          className="btn" style={{ fontSize: 12, padding: '4px 10px', background: '#fefce8', color: '#b45309', border: '1px solid #d97706' }}>
                          📞 Contacted
                        </button>
                        <button onClick={() => updateStatus(a.id, 'booked')} disabled={updatingId === a.id}
                          className="btn" style={{ fontSize: 12, padding: '4px 10px', background: '#f0fdf4', color: '#15803d', border: '1px solid #16a34a' }}>
                          ✅ Booked
                        </button>
                      </div>
                    </TD>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* ── RECENT PATIENTS ── */}
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
          <h3 style={{ margin: 0 }}>👥 Recent Patients</h3>
          {(user.role === 'receptionist' || user.role === 'admin') && (
            <button className="btn btn-primary" style={{ fontSize: 13 }} onClick={() => setCurrentPage('register-patient')}>➕ Register New Patient</button>
          )}
        </div>
        {!loadingStats && stats.recent_patients.length === 0 ? (
          <p style={{ color: '#64748b' }}>No patients registered yet.</p>
        ) : (
          <div style={{ overflowX: 'auto', borderRadius: 8, border: '1px solid #e2e8f0' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr>
                  <TH>Patient ID</TH><TH>Name</TH><TH>Age / Sex</TH><TH>Phone</TH><TH>Registered On</TH><TH>Action</TH>
                </tr>
              </thead>
              <tbody>
                {(stats.recent_patients || []).map(p => (
                  <tr key={p.id} style={{ background: '#fff' }}>
                    <TD>
                      <code style={{ background: '#f1f5f9', padding: '2px 8px', borderRadius: 4, fontSize: 13, fontWeight: 600, color: '#1d4ed8' }}>{p.patient_id}</code>
                    </TD>
                    <TD style={{ fontWeight: 500 }}>{p.name}</TD>
                    <TD style={{ color: '#475569' }}>{p.age ? `${p.age} yrs` : '—'}{p.sex ? ` / ${p.sex}` : ''}</TD>
                    <TD><a href={`tel:${p.phone}`} style={{ color: '#0891b2', textDecoration: 'none' }}>{p.phone}</a></TD>
                    <TD style={{ fontSize: 12, color: '#64748b' }}>{fmtDate(p.created_at)}</TD>
                    <TD>
                      {(user.role === 'doctor' || user.role === 'admin') && (
                        <button className="btn" style={{ fontSize: 12, padding: '4px 10px' }} onClick={() => setCurrentPage('medical-form')}>📋 Medical Form</button>
                      )}
                    </TD>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}


// ==================== PATIENT REGISTRATION COMPONENT ====================
export function PatientRegistration({ user }) {
  const emptyForm = { name: '', sex: '', age: '', phone: '', email: '', address: '', city: '', state: '', pincode: '', blood_group: '', allergies: '' };
  const [formData, setFormData] = useState(emptyForm);
  const [loading, setLoading]   = useState(false);
  const [message, setMessage]   = useState('');
  const [lastPatientId, setLastPatientId] = useState('');

  // Patient list state
  const [patients, setPatients] = useState([]);
  const [listLoading, setListLoading] = useState(true);
  const [search, setSearch] = useState('');

  useEffect(() => { fetchPatients(); }, []);

  const fetchPatients = async () => {
    setListLoading(true);
    try {
      const res = await fetch(`${API_URL}/patients`, { headers: getAuthHeader() });
      const data = await res.json();
      setPatients(data.patients || []);
    } catch (e) {
      console.error('Failed to load patients', e);
    } finally {
      setListLoading(false);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage('');
    try {
      const response = await fetch(`${API_URL}/patients`, {
        method: 'POST',
        headers: getAuthHeader(),
        body: JSON.stringify(formData)
      });
      const data = await response.json();
      if (response.ok) {
        setLastPatientId(data.patient.patient_id);
        setMessage('success');
        setFormData(emptyForm);
        fetchPatients(); // refresh list
      } else {
        setMessage(data.message || 'Error registering patient');
      }
    } catch (error) {
      setMessage('Network error. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const filtered = patients.filter(p =>
    p.name.toLowerCase().includes(search.toLowerCase()) ||
    p.patient_id.toLowerCase().includes(search.toLowerCase()) ||
    (p.phone || '').includes(search)
  );

  const fmtDate = (iso) => iso ? new Date(iso).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : '—';

  return (
    <div className="page-container" style={{ maxWidth: 1100 }}>

      {/* ── CLARIFICATION BANNER ── */}
      <div style={{ background: '#eff6ff', border: '1px solid #bfdbfe', borderRadius: 8, padding: '12px 16px', marginBottom: 24, fontSize: 13, color: '#1e40af' }}>
        <strong>📋 Register Patient vs Book Appointment</strong><br />
        <span style={{ color: '#1e3a8a' }}>
          <b>Register Patient</b> creates a permanent medical record with a unique KY-ID — do this once for every new patient visiting the clinic.<br />
          <b>Appointments</b> (from the website chatbot or enquiry form) are managed separately under the <b>📅 Appointments</b> tab. Once contacted, you can mark them as Booked and register them as a patient here.
        </span>
      </div>

      <h2 style={{ marginBottom: 20 }}>Register New Patient</h2>

      {message === 'success' && (
        <div style={{ background: '#f0fdf4', border: '1px solid #86efac', borderRadius: 8, padding: '14px 18px', marginBottom: 20, display: 'flex', alignItems: 'center', gap: 12 }}>
          <span style={{ fontSize: 22 }}>✅</span>
          <div>
            <strong style={{ color: '#15803d' }}>Patient registered successfully!</strong>
            <div style={{ marginTop: 4 }}>
              Patient ID: <code style={{ background: '#dcfce7', padding: '2px 10px', borderRadius: 4, fontWeight: 700, fontSize: 15, color: '#166534' }}>{lastPatientId}</code>
              <span style={{ color: '#64748b', fontSize: 12, marginLeft: 10 }}>Use this ID for medical records and invoices</span>
            </div>
          </div>
        </div>
      )}
      {message && message !== 'success' && (
        <div className="error-message" style={{ marginBottom: 16 }}>{message}</div>
      )}

      <form onSubmit={handleSubmit} className="patient-form">
        <div className="form-row">
          <div className="form-group">
            <label>Full Name *</label>
            <input type="text" name="name" value={formData.name} onChange={handleChange} required placeholder="Patient's full name" />
          </div>
          <div className="form-group">
            <label>Sex</label>
            <select name="sex" value={formData.sex} onChange={handleChange}>
              <option value="">Select</option>
              <option value="male">Male</option>
              <option value="female">Female</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div className="form-group">
            <label>Age</label>
            <input type="number" name="age" value={formData.age} onChange={handleChange} placeholder="Age in years" min="0" max="120" />
          </div>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label>Phone *</label>
            <input type="tel" name="phone" value={formData.phone} onChange={handleChange} required placeholder="+91 XXXXX XXXXX" />
          </div>
          <div className="form-group">
            <label>Email</label>
            <input type="email" name="email" value={formData.email} onChange={handleChange} placeholder="patient@email.com" />
          </div>
          <div className="form-group">
            <label>Blood Group</label>
            <select name="blood_group" value={formData.blood_group} onChange={handleChange}>
              <option value="">Select</option>
              {['O+','O-','A+','A-','B+','B-','AB+','AB-'].map(b => <option key={b}>{b}</option>)}
            </select>
          </div>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label>Address</label>
            <input type="text" name="address" value={formData.address} onChange={handleChange} placeholder="Street address" />
          </div>
          <div className="form-group">
            <label>City</label>
            <input type="text" name="city" value={formData.city} onChange={handleChange} placeholder="City" />
          </div>
          <div className="form-group">
            <label>Pincode</label>
            <input type="text" name="pincode" value={formData.pincode} onChange={handleChange} placeholder="560060" />
          </div>
        </div>

        <div className="form-group">
          <label>Known Allergies</label>
          <textarea name="allergies" value={formData.allergies} onChange={handleChange} placeholder="List any known allergies or leave blank" rows="2" />
        </div>

        <button type="submit" disabled={loading} className="btn btn-primary">
          {loading ? 'Registering…' : '✅ Register Patient'}
        </button>
      </form>

      {/* ── ALL PATIENTS LIST ── */}
      <div style={{ marginTop: 40 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14, flexWrap: 'wrap', gap: 10 }}>
          <h3 style={{ margin: 0 }}>All Registered Patients ({patients.length})</h3>
          <input
            type="text"
            placeholder="Search by name, ID or phone…"
            value={search}
            onChange={e => setSearch(e.target.value)}
            style={{ padding: '8px 14px', border: '1px solid #e2e8f0', borderRadius: 6, fontSize: 13, width: 260, color: '#1a1a1a', background: '#ffffff' }}
          />
        </div>

        {listLoading ? (
          <p style={{ color: '#64748b' }}>Loading patients…</p>
        ) : filtered.length === 0 ? (
          <p style={{ color: '#64748b' }}>{search ? 'No patients match your search.' : 'No patients registered yet.'}</p>
        ) : (
          <div style={{ overflowX: 'auto', borderRadius: 8, border: '1px solid #e2e8f0' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ background: '#f1f5f9' }}>
                  {['Patient ID','Name','Age / Sex','Phone','Email','Blood Grp','Registered'].map(h => (
                    <th key={h} style={{ padding: '9px 12px', fontWeight: 600, textAlign: 'left', whiteSpace: 'nowrap', fontSize: 13 }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filtered.map(p => (
                  <tr key={p.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                    <td style={{ padding: '9px 12px' }}>
                      <code style={{ background: '#eff6ff', padding: '2px 8px', borderRadius: 4, fontWeight: 700, fontSize: 12, color: '#1d4ed8' }}>{p.patient_id}</code>
                    </td>
                    <td style={{ padding: '9px 12px', fontWeight: 500 }}>{p.name}</td>
                    <td style={{ padding: '9px 12px', color: '#475569', fontSize: 13 }}>{p.age ? `${p.age}y` : '—'}{p.sex ? ` / ${p.sex}` : ''}</td>
                    <td style={{ padding: '9px 12px' }}><a href={`tel:${p.phone}`} style={{ color: '#0891b2', textDecoration: 'none' }}>{p.phone}</a></td>
                    <td style={{ padding: '9px 12px', color: '#475569', fontSize: 13 }}>{p.email || '—'}</td>
                    <td style={{ padding: '9px 12px', color: '#475569', fontSize: 13 }}>{p.blood_group || '—'}</td>
                    <td style={{ padding: '9px 12px', color: '#64748b', fontSize: 12 }}>{fmtDate(p.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}


// ==================== MEDICAL FORM COMPONENT ====================
export function MedicalForm({ user }) {
  const emptyForm = {
    chief_complaint: '', previous_medical_history: '', family_history: '',
    current_medications: '', examination_findings: '', diagnosis: '',
    treatment_notes: '', is_follow_up: false,
  };

  // Patient dropdown
  const [patients, setPatients]         = useState([]);
  const [patientsLoading, setPatientsLoading] = useState(true);
  const [selectedDbId, setSelectedDbId] = useState('');   // integer PK sent to API
  const [selectedInfo, setSelectedInfo] = useState(null); // full patient obj for display

  const [formData, setFormData] = useState(emptyForm);
  const [loading, setLoading]   = useState(false);
  const [message, setMessage]   = useState({ text: '', type: '' });

  useEffect(() => { fetchPatients(); }, []);

  const fetchPatients = async () => {
    setPatientsLoading(true);
    try {
      const res  = await fetch(`${API_URL}/patients`, { headers: getAuthHeader() });
      const data = await res.json();
      setPatients(data.patients || []);
    } catch (e) {
      console.error('Failed to load patients', e);
    } finally {
      setPatientsLoading(false);
    }
  };

  const handlePatientSelect = (e) => {
    const dbId = e.target.value;
    setSelectedDbId(dbId);
    setSelectedInfo(patients.find(p => String(p.id) === dbId) || null);
  };

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));
  };

  const showMsg = (text, type = 'success') => {
    setMessage({ text, type });
    setTimeout(() => setMessage({ text: '', type: '' }), 5000);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedDbId) { showMsg('Please select a patient.', 'error'); return; }
    setLoading(true);
    try {
      const res  = await fetch(`${API_URL}/medical-records`, {
        method: 'POST',
        headers: getAuthHeader(),
        body: JSON.stringify({ patient_id: parseInt(selectedDbId), ...formData })
      });
      const data = await res.json();
      if (res.ok) {
        showMsg(`Medical record saved for ${selectedInfo?.name || 'patient'}! Record ID: ${data.record?.id}`);
        setFormData(emptyForm);
        setSelectedDbId('');
        setSelectedInfo(null);
      } else {
        showMsg(data.message || 'Failed to save medical record.', 'error');
      }
    } catch (err) {
      showMsg('Network error. Please try again.', 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container" style={{ maxWidth: 860 }}>
      <h2 style={{ marginBottom: 6 }}>Medical Form</h2>
      <p style={{ color: '#64748b', fontSize: 13, marginBottom: 24 }}>
        Select a patient from the dropdown, fill in clinical details, then save.
      </p>

      {message.text && (
        <div className={`message ${message.type === 'error' ? 'error' : 'success'}`} style={{ marginBottom: 20 }}>
          {message.text}
        </div>
      )}

      <form onSubmit={handleSubmit} className="medical-form">

        {/* ── PATIENT SELECTOR ── */}
        <div className="form-group" style={{ marginBottom: 8 }}>
          <label style={{ fontWeight: 600 }}>Select Patient *</label>
          {patientsLoading ? (
            <p style={{ color: '#64748b', fontSize: 13 }}>Loading patient list…</p>
          ) : patients.length === 0 ? (
            <p style={{ color: '#dc2626', fontSize: 13 }}>No registered patients found. Please register a patient first.</p>
          ) : (
            <select
              value={selectedDbId}
              onChange={handlePatientSelect}
              required
              style={{ width: '100%', padding: '10px 12px', border: '1px solid #e2e8f0', borderRadius: 6, fontSize: 14, color: '#1a1a1a', background: '#ffffff' }}
            >
              <option value="">— Choose a patient —</option>
              {patients.map(p => (
                <option key={p.id} value={p.id}>
                  {p.patient_id} — {p.name}{p.age ? ` (${p.age}y` : ''}{p.sex ? `, ${p.sex})` : p.age ? ')' : ''}
                </option>
              ))}
            </select>
          )}
        </div>

        {/* Selected patient info strip */}
        {selectedInfo && (
          <div style={{ background: '#eff6ff', border: '1px solid #bfdbfe', borderRadius: 8, padding: '10px 16px', marginBottom: 24, fontSize: 13, display: 'flex', gap: 24, flexWrap: 'wrap' }}>
            <span>📋 <strong>{selectedInfo.patient_id}</strong></span>
            <span>👤 {selectedInfo.name}</span>
            {selectedInfo.age && <span>🎂 {selectedInfo.age} yrs</span>}
            {selectedInfo.sex && <span>⚥ {selectedInfo.sex}</span>}
            {selectedInfo.phone && <span>📞 {selectedInfo.phone}</span>}
            {selectedInfo.blood_group && <span>🩸 {selectedInfo.blood_group}</span>}
          </div>
        )}

        {/* ── CLINICAL FIELDS ── */}
        <div className="form-group">
          <label>Chief Complaint *</label>
          <textarea name="chief_complaint" value={formData.chief_complaint} onChange={handleChange}
            placeholder="Main reason for today's visit" rows="3" required />
        </div>

        <div className="form-row">
          <div className="form-group">
            <label>Previous Medical History</label>
            <textarea name="previous_medical_history" value={formData.previous_medical_history} onChange={handleChange}
              placeholder="Past illnesses, surgeries, hospitalizations" rows="3" />
          </div>
          <div className="form-group">
            <label>Family History</label>
            <textarea name="family_history" value={formData.family_history} onChange={handleChange}
              placeholder="Hereditary conditions in family" rows="3" />
          </div>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label>Current Medications</label>
            <textarea name="current_medications" value={formData.current_medications} onChange={handleChange}
              placeholder="Ongoing medications, supplements" rows="3" />
          </div>
          <div className="form-group">
            <label>Examination Findings</label>
            <textarea name="examination_findings" value={formData.examination_findings} onChange={handleChange}
              placeholder="Pulse (Nadi), tongue, eyes, physical exam" rows="3" />
          </div>
        </div>

        <div className="form-group">
          <label>Diagnosis *</label>
          <textarea name="diagnosis" value={formData.diagnosis} onChange={handleChange}
            placeholder="Ayurvedic and/or clinical diagnosis" rows="3" required />
        </div>

        <div className="form-group">
          <label>Treatment Plan / Notes</label>
          <textarea name="treatment_notes" value={formData.treatment_notes} onChange={handleChange}
            placeholder="Therapies prescribed, oils to use, duration, lifestyle guidance" rows="4" />
        </div>

        <div className="form-group checkbox" style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <input type="checkbox" name="is_follow_up" id="is_follow_up" checked={formData.is_follow_up} onChange={handleChange} />
          <label htmlFor="is_follow_up" style={{ fontWeight: 400, cursor: 'pointer' }}>This is a follow-up visit</label>
        </div>

        <button type="submit" disabled={loading || !selectedDbId} className="btn btn-primary" style={{ marginTop: 8 }}>
          {loading ? 'Saving…' : '💾 Save Medical Record'}
        </button>
      </form>
    </div>
  );
}


// ==================== PRESCRIPTION VIEW COMPONENT ====================
export function PrescriptionView() {
  const [prescriptions, setPrescriptions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');

  useEffect(() => {
    fetchPrescriptions();
  }, []);

  const fetchPrescriptions = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetch(`${API_URL}/prescriptions`, { headers: getAuthHeader() });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setPrescriptions(data.prescriptions || []);
    } catch (err) {
      setError('Failed to load prescriptions. Please try again.');
      console.error('Error fetching prescriptions:', err);
    } finally {
      setLoading(false);
    }
  };

  const fmtDate = (iso) => iso
    ? new Date(iso).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
    : '—';

  const filtered = prescriptions.filter(p =>
    !search ||
    (p.prescription_id || '').toLowerCase().includes(search.toLowerCase()) ||
    (p.patient_name || '').toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="page-container" style={{ maxWidth: 1100 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16, flexWrap: 'wrap', gap: 10 }}>
        <h2 style={{ margin: 0 }}>💊 Prescriptions</h2>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <input
            type="text"
            placeholder="Search by ID or patient name…"
            value={search}
            onChange={e => setSearch(e.target.value)}
            style={{ padding: '7px 12px', border: '1px solid #e2e8f0', borderRadius: 6, fontSize: 13, minWidth: 220 }}
          />
          <button className="btn" style={{ fontSize: 13 }} onClick={fetchPrescriptions}>🔄 Refresh</button>
        </div>
      </div>

      {error && <div className="message error" style={{ marginBottom: 14 }}>{error}</div>}

      {loading ? (
        <p style={{ color: '#64748b' }}>Loading prescriptions…</p>
      ) : filtered.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '48px 0', color: '#94a3b8' }}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>💊</div>
          <p style={{ fontSize: 15 }}>{search ? 'No matching prescriptions.' : 'No prescriptions yet.'}</p>
        </div>
      ) : (
        <div style={{ overflowX: 'auto', borderRadius: 8, border: '1px solid #e2e8f0' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ background: '#f8fafc' }}>
                {['Rx ID', 'Patient', 'Doctor', 'Date', 'Duration', 'Medications'].map(h => (
                  <th key={h} style={{ padding: '9px 12px', fontWeight: 600, textAlign: 'left', fontSize: 13 }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map((rx, i) => (
                <tr key={rx.id} style={{ borderBottom: '1px solid #f1f5f9', background: i % 2 === 0 ? '#fff' : '#fafafa' }}>
                  <td style={{ padding: '9px 12px', fontFamily: 'monospace', fontSize: 13, color: '#4f46e5' }}>{rx.prescription_id}</td>
                  <td style={{ padding: '9px 12px', fontWeight: 500 }}>{rx.patient_name || `ID: ${rx.patient_id}`}</td>
                  <td style={{ padding: '9px 12px', color: '#475569', fontSize: 13 }}>{rx.doctor_name || '—'}</td>
                  <td style={{ padding: '9px 12px', color: '#64748b', fontSize: 13, whiteSpace: 'nowrap' }}>{fmtDate(rx.created_at)}</td>
                  <td style={{ padding: '9px 12px', color: '#64748b', fontSize: 13 }}>{rx.duration_days ? `${rx.duration_days} days` : '—'}</td>
                  <td style={{ padding: '9px 12px', fontSize: 13, maxWidth: 260, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={rx.oral_medications}>
                    {rx.oral_medications || <span style={{ color: '#94a3b8' }}>—</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p style={{ padding: '8px 12px', color: '#94a3b8', fontSize: 12 }}>
            {filtered.length} prescription{filtered.length !== 1 ? 's' : ''}
          </p>
        </div>
      )}
    </div>
  );
}


// ==================== INVOICE GENERATOR COMPONENT ====================
export function InvoiceGenerator() {
  const [patientId, setPatientId] = useState('');
  const [invoiceItems, setInvoiceItems] = useState([]);
  const [selectedService, setSelectedService] = useState('');
  const [quantity, setQuantity] = useState(1);
  const [services, setServices] = useState([]);

  useEffect(() => {
    fetchServices();
  }, []);

  const fetchServices = async () => {
    try {
      const response = await fetch(`${API_URL}/services`, {
        headers: getAuthHeader()
      });
      const data = await response.json();
      setServices(data.services || []);
    } catch (error) {
      console.error('Error fetching services:', error);
    }
  };

  const addItem = () => {
    if (selectedService && quantity > 0) {
      const service = services.find(s => s.id === parseInt(selectedService));
      if (service) {
        setInvoiceItems([...invoiceItems, {
          service_id: service.id,
          description: service.service_name,
          quantity: parseInt(quantity),
          unit_price: service.price,
          total_price: service.price * parseInt(quantity)
        }]);
        setSelectedService('');
        setQuantity(1);
      }
    }
  };

  const removeItem = (index) => {
    setInvoiceItems(invoiceItems.filter((_, i) => i !== index));
  };

  const handleCreateInvoice = async () => {
    if (!patientId || invoiceItems.length === 0) {
      alert('Please select patient and add items');
      return;
    }

    try {
      // Get patient ID first
      const patientResponse = await fetch(`${API_URL}/patients`, {
        headers: getAuthHeader()
      });
      const patientsData = await patientResponse.json();
      const patientList = patientsData.patients || [];
      const selectedPatient = patientList.find(p => p.patient_id === patientId);

      if (!selectedPatient) {
        alert('Patient not found');
        return;
      }

      const response = await fetch(`${API_URL}/invoices`, {
        method: 'POST',
        headers: getAuthHeader(),
        body: JSON.stringify({
          patient_id: selectedPatient.id,
          items: invoiceItems
        })
      });

      const data = await response.json();

      if (response.ok) {
        alert(`Invoice created: ${data.invoice.invoice_id}`);
        setPatientId('');
        setInvoiceItems([]);
      }
    } catch (error) {
      alert('Error creating invoice');
    }
  };

  const subtotal = invoiceItems.reduce((sum, item) => sum + item.total_price, 0);
  const tax = subtotal * 0.05;
  const total = subtotal + tax;

  return (
    <div className="page-container">
      <h2>Invoice Generator</h2>

      <div className="invoice-form">
        <div className="form-group">
          <label>Patient ID *</label>
          <input
            type="text"
            value={patientId}
            onChange={(e) => setPatientId(e.target.value)}
            placeholder="Enter Patient ID"
          />
        </div>

        <div className="service-selector">
          <div className="form-row">
            <div className="form-group">
              <label>Select Service</label>
              <select value={selectedService} onChange={(e) => setSelectedService(e.target.value)}>
                <option value="">Choose a service</option>
                {services.map(service => (
                  <option key={service.id} value={service.id}>
                    {service.service_name} (₹{service.price})
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label>Quantity</label>
              <input
                type="number"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                min="1"
              />
            </div>

            <button onClick={addItem} className="btn btn-primary">
              Add Item
            </button>
          </div>
        </div>

        <div className="invoice-items">
          {invoiceItems.length > 0 && (
            <table>
              <thead>
                <tr>
                  <th>Description</th>
                  <th>Qty</th>
                  <th>Unit Price</th>
                  <th>Total</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {invoiceItems.map((item, idx) => (
                  <tr key={idx}>
                    <td>{item.description}</td>
                    <td>{item.quantity}</td>
                    <td>₹{item.unit_price}</td>
                    <td>₹{item.total_price}</td>
                    <td>
                      <button onClick={() => removeItem(idx)} className="btn-delete">
                        ✕
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        {invoiceItems.length > 0 && (
          <div className="invoice-totals">
            <div className="total-row">
              <span>Subtotal:</span>
              <span>₹{subtotal.toFixed(2)}</span>
            </div>
            <div className="total-row">
              <span>Tax (5%):</span>
              <span>₹{tax.toFixed(2)}</span>
            </div>
            <div className="total-row total">
              <span>Total:</span>
              <span>₹{total.toFixed(2)}</span>
            </div>

            <button onClick={handleCreateInvoice} className="btn btn-primary btn-large">
              Create Invoice
            </button>
          </div>
        )}
      </div>
    </div>
  );
}


// ==================== SERVICE MANAGEMENT COMPONENT ====================
export function ServiceManagement() {
  const [services, setServices] = useState([]);
  const [formData, setFormData] = useState({
    service_name: '',
    category: 'other',
    price: '',
    description: ''
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchServices();
  }, []);

  const fetchServices = async () => {
    try {
      const response = await fetch(`${API_URL}/services`, {
        headers: getAuthHeader()
      });
      const data = await response.json();
      setServices(data.services || []);
    } catch (error) {
      console.error('Error fetching services:', error);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleAddService = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/services`, {
        method: 'POST',
        headers: getAuthHeader(),
        body: JSON.stringify(formData)
      });

      if (response.ok) {
        fetchServices();
        setFormData({ service_name: '', category: 'other', price: '', description: '' });
      }
    } catch (error) {
      console.error('Error adding service:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container">
      <h2>Manage Services & Pricing</h2>

      <div className="services-container">
        <div className="add-service">
          <h3>Add New Service</h3>
          <form onSubmit={handleAddService}>
            <div className="form-group">
              <label>Service Name *</label>
              <input
                type="text"
                name="service_name"
                value={formData.service_name}
                onChange={handleChange}
                required
                placeholder="e.g., Abhyanga"
              />
            </div>

            <div className="form-group">
              <label>Category</label>
              <select name="category" value={formData.category} onChange={handleChange}>
                <option value="consultation">Consultation</option>
                <option value="panchakarma">Panchakarma</option>
                <option value="other">Other</option>
              </select>
            </div>

            <div className="form-group">
              <label>Price (₹) *</label>
              <input
                type="number"
                name="price"
                value={formData.price}
                onChange={handleChange}
                required
                placeholder="Service price"
              />
            </div>

            <div className="form-group">
              <label>Description</label>
              <textarea
                name="description"
                value={formData.description}
                onChange={handleChange}
                placeholder="Service description"
                rows="3"
              />
            </div>

            <button type="submit" disabled={loading} className="btn btn-primary">
              {loading ? 'Adding...' : 'Add Service'}
            </button>
          </form>
        </div>

        <div className="services-list">
          <h3>All Services</h3>
          <table>
            <thead>
              <tr>
                <th>Service Name</th>
                <th>Category</th>
                <th>Price</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {services.map(service => (
                <tr key={service.id}>
                  <td>{service.service_name}</td>
                  <td>{service.category}</td>
                  <td>₹{service.price}</td>
                  <td>{service.is_active ? '✓ Active' : '✗ Inactive'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}


// ==================== USER MANAGEMENT COMPONENT (Admin only) ====================
export function UserManagement() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState({ text: '', type: '' });

  // Add-user form state
  const [showAddForm, setShowAddForm] = useState(false);
  const [addForm, setAddForm] = useState({ name: '', email: '', phone: '', role: 'receptionist', password: '' });
  const [addLoading, setAddLoading] = useState(false);

  // Reset-password modal state
  const [resetTarget, setResetTarget] = useState(null); // user object
  const [newPassword, setNewPassword] = useState('');
  const [resetLoading, setResetLoading] = useState(false);

  useEffect(() => { fetchUsers(); }, []);

  const fetchUsers = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/users`, { headers: getAuthHeader() });
      const data = await res.json();
      setUsers(data.users || []);
    } catch (e) {
      showMsg('Failed to load users', 'error');
    } finally {
      setLoading(false);
    }
  };

  const showMsg = (text, type = 'success') => {
    setMessage({ text, type });
    setTimeout(() => setMessage({ text: '', type: '' }), 4000);
  };

  // ---- Add User ----
  const handleAddUser = async (e) => {
    e.preventDefault();
    setAddLoading(true);
    try {
      const res = await fetch(`${API_URL}/users`, {
        method: 'POST',
        headers: getAuthHeader(),
        body: JSON.stringify(addForm)
      });
      const data = await res.json();
      if (res.ok) {
        showMsg(`User "${addForm.name}" created successfully!`);
        setAddForm({ name: '', email: '', phone: '', role: 'receptionist', password: '' });
        setShowAddForm(false);
        fetchUsers();
      } else {
        showMsg(data.message || 'Failed to create user', 'error');
      }
    } catch (e) {
      showMsg('Network error', 'error');
    } finally {
      setAddLoading(false);
    }
  };

  // ---- Toggle Active ----
  const handleToggleActive = async (user) => {
    try {
      const res = await fetch(`${API_URL}/users/${user.user_id}`, {
        method: 'PUT',
        headers: getAuthHeader(),
        body: JSON.stringify({ is_active: !user.is_active })
      });
      const data = await res.json();
      if (res.ok) {
        showMsg(`${user.name} ${!user.is_active ? 'activated' : 'deactivated'}`);
        fetchUsers();
      } else {
        showMsg(data.message || 'Update failed', 'error');
      }
    } catch (e) {
      showMsg('Network error', 'error');
    }
  };

  // ---- Reset Password ----
  const handleResetPassword = async (e) => {
    e.preventDefault();
    setResetLoading(true);
    try {
      const res = await fetch(`${API_URL}/users/${resetTarget.user_id}/password`, {
        method: 'PUT',
        headers: getAuthHeader(),
        body: JSON.stringify({ new_password: newPassword })
      });
      const data = await res.json();
      if (res.ok) {
        showMsg(`Password for ${resetTarget.name} reset successfully`);
        setResetTarget(null);
        setNewPassword('');
      } else {
        showMsg(data.message || 'Reset failed', 'error');
      }
    } catch (e) {
      showMsg('Network error', 'error');
    } finally {
      setResetLoading(false);
    }
  };

  const roleColors = { admin: '#7c3aed', doctor: '#0891b2', receptionist: '#059669' };
  const roleLabel = { admin: '🛡️ Admin', doctor: '🩺 Doctor', receptionist: '📋 Receptionist' };

  return (
    <div className="page-container" style={{ maxWidth: '1200px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '12px' }}>
        <h2 style={{ margin: 0 }}>User Management</h2>
        <button className="btn btn-primary" onClick={() => setShowAddForm(!showAddForm)}>
          {showAddForm ? '✕ Cancel' : '➕ Add User'}
        </button>
      </div>

      {message.text && (
        <div className={`message ${message.type === 'error' ? 'error' : 'success'}`} style={{ marginBottom: '1rem' }}>
          {message.text}
        </div>
      )}

      {/* Add User Form */}
      {showAddForm && (
        <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '1.5rem', marginBottom: '2rem' }}>
          <h3 style={{ marginTop: 0, marginBottom: '1rem' }}>Add New Staff User</h3>
          <form onSubmit={handleAddUser}>
            <div className="form-row">
              <div className="form-group">
                <label>Full Name *</label>
                <input
                  type="text"
                  value={addForm.name}
                  onChange={e => setAddForm(p => ({ ...p, name: e.target.value }))}
                  placeholder="e.g. Dr. Anil Kumar"
                  required
                />
              </div>
              <div className="form-group">
                <label>Email *</label>
                <input
                  type="email"
                  value={addForm.email}
                  onChange={e => setAddForm(p => ({ ...p, email: e.target.value }))}
                  placeholder="user@clinic.com"
                  required
                />
              </div>
              <div className="form-group">
                <label>Phone *</label>
                <input
                  type="tel"
                  value={addForm.phone}
                  onChange={e => setAddForm(p => ({ ...p, phone: e.target.value }))}
                  placeholder="10-digit mobile"
                  required
                />
              </div>
            </div>
            <div className="form-row">
              <div className="form-group">
                <label>Role *</label>
                <select value={addForm.role} onChange={e => setAddForm(p => ({ ...p, role: e.target.value }))}>
                  <option value="receptionist">Receptionist</option>
                  <option value="doctor">Doctor</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
              <div className="form-group">
                <label>Initial Password *</label>
                <input
                  type="password"
                  value={addForm.password}
                  onChange={e => setAddForm(p => ({ ...p, password: e.target.value }))}
                  placeholder="Min 6 characters"
                  minLength={6}
                  required
                />
              </div>
            </div>
            <button type="submit" disabled={addLoading} className="btn btn-primary">
              {addLoading ? 'Creating...' : 'Create User'}
            </button>
          </form>
        </div>
      )}

      {/* Users Table */}
      {loading ? (
        <p>Loading users...</p>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ background: '#f1f5f9', textAlign: 'left' }}>
                <th style={{ padding: '10px 12px', fontWeight: 600 }}>Name</th>
                <th style={{ padding: '10px 12px', fontWeight: 600 }}>Email</th>
                <th style={{ padding: '10px 12px', fontWeight: 600 }}>Phone</th>
                <th style={{ padding: '10px 12px', fontWeight: 600 }}>Role</th>
                <th style={{ padding: '10px 12px', fontWeight: 600 }}>Status</th>
                <th style={{ padding: '10px 12px', fontWeight: 600 }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map(u => (
                <tr key={u.user_id} style={{ borderBottom: '1px solid #e2e8f0', opacity: u.is_active ? 1 : 0.55 }}>
                  <td style={{ padding: '10px 12px', fontWeight: 500 }}>{u.name}</td>
                  <td style={{ padding: '10px 12px', color: '#475569', fontSize: '0.9rem' }}>{u.email}</td>
                  <td style={{ padding: '10px 12px', color: '#475569', fontSize: '0.9rem' }}>{u.phone}</td>
                  <td style={{ padding: '10px 12px' }}>
                    <span style={{
                      background: roleColors[u.role] + '20',
                      color: roleColors[u.role],
                      padding: '2px 10px',
                      borderRadius: '12px',
                      fontSize: '0.82rem',
                      fontWeight: 600
                    }}>
                      {roleLabel[u.role] || u.role}
                    </span>
                  </td>
                  <td style={{ padding: '10px 12px' }}>
                    <span style={{
                      background: u.is_active ? '#dcfce7' : '#fee2e2',
                      color: u.is_active ? '#16a34a' : '#dc2626',
                      padding: '2px 10px',
                      borderRadius: '12px',
                      fontSize: '0.82rem',
                      fontWeight: 600
                    }}>
                      {u.is_active ? '✓ Active' : '✗ Inactive'}
                    </span>
                  </td>
                  <td style={{ padding: '10px 12px', whiteSpace: 'nowrap' }}><div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      onClick={() => { setResetTarget(u); setNewPassword(''); }}
                      className="btn"
                      style={{ fontSize: '0.82rem', padding: '4px 10px' }}
                    >
                      🔑 Reset Password
                    </button>
                    <button
                      onClick={() => handleToggleActive(u)}
                      className="btn"
                      style={{
                        fontSize: '0.82rem',
                        padding: '4px 10px',
                        background: u.is_active ? '#fee2e2' : '#dcfce7',
                        color: u.is_active ? '#dc2626' : '#16a34a',
                        border: 'none'
                      }}
                    >
                      {u.is_active ? '🚫 Deactivate' : '✅ Activate'}
                    </button>
                  </div></td>
                </tr>
              ))}
            </tbody>
          </table>
          {users.length === 0 && <p style={{ textAlign: 'center', color: '#64748b', marginTop: '2rem' }}>No users found.</p>}
        </div>
      )}

      {/* Reset Password Modal */}
      {resetTarget && (
        <div style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.45)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000
        }}>
          <div style={{ background: '#fff', borderRadius: '10px', padding: '2rem', width: '380px', boxShadow: '0 20px 60px rgba(0,0,0,0.2)' }}>
            <h3 style={{ marginTop: 0 }}>🔑 Reset Password</h3>
            <p style={{ color: '#475569', marginBottom: '1.2rem' }}>
              Set a new password for <strong>{resetTarget.name}</strong>
            </p>
            <form onSubmit={handleResetPassword}>
              <div className="form-group">
                <label>New Password *</label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={e => setNewPassword(e.target.value)}
                  placeholder="Min 6 characters"
                  minLength={6}
                  required
                  autoFocus
                />
              </div>
              <div style={{ display: 'flex', gap: '10px', marginTop: '1rem' }}>
                <button type="submit" disabled={resetLoading} className="btn btn-primary" style={{ flex: 1 }}>
                  {resetLoading ? 'Resetting...' : 'Reset Password'}
                </button>
                <button type="button" className="btn" style={{ flex: 1 }} onClick={() => { setResetTarget(null); setNewPassword(''); }}>
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}


// ==================== APPOINTMENTS PAGE ====================
export function AppointmentsPage({ user }) {
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading]           = useState(true);
  const [activeTab, setActiveTab]       = useState('all');
  const [updatingId, setUpdatingId]     = useState(null);
  const [message, setMessage]           = useState('');

  useEffect(() => { fetchAppointments(); }, [activeTab]);

  const fetchAppointments = async () => {
    setLoading(true);
    try {
      const url = activeTab === 'all'
        ? `${API_URL}/appointments`
        : `${API_URL}/appointments?status=${activeTab}`;
      const res  = await fetch(url, { headers: getAuthHeader() });
      const data = await res.json();
      setAppointments(data.appointments || []);
    } catch (e) {
      console.error('Failed to load appointments', e);
    } finally {
      setLoading(false);
    }
  };

  const updateStatus = async (id, status) => {
    setUpdatingId(id);
    try {
      const res = await fetch(`${API_URL}/appointments/${id}`, {
        method: 'PUT',
        headers: getAuthHeader(),
        body: JSON.stringify({ status }),
      });
      const data = await res.json();
      if (res.ok) {
        showMsg(`Status updated to "${status}"`);
        fetchAppointments();
      } else {
        showMsg(data.message || 'Update failed', 'error');
      }
    } finally {
      setUpdatingId(null);
    }
  };

  const showMsg = (text, type = 'success') => {
    setMessage({ text, type });
    setTimeout(() => setMessage(''), 3500);
  };

  const fmtDate = (iso) => iso
    ? new Date(iso).toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
    : '—';

  const TABS = [
    { key: 'all',       label: 'All' },
    { key: 'new',       label: '🆕 New' },
    { key: 'contacted', label: '📞 Contacted' },
    { key: 'booked',    label: '✅ Booked' },
    { key: 'cancelled', label: '❌ Cancelled' },
  ];

  const STATUS_STYLE = {
    new:       { background: '#eff6ff', color: '#1d4ed8' },
    contacted: { background: '#fefce8', color: '#b45309' },
    booked:    { background: '#f0fdf4', color: '#15803d' },
    cancelled: { background: '#fef2f2', color: '#b91c1c' },
  };

  return (
    <div className="page-container" style={{ maxWidth: 1200 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8, flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h2 style={{ margin: 0 }}>📅 Appointments</h2>
          <p style={{ color: '#64748b', fontSize: 13, marginTop: 4 }}>
            All enquiries from the website contact form and the booking chatbot.
          </p>
        </div>
        <button className="btn" style={{ fontSize: 13 }} onClick={fetchAppointments}>🔄 Refresh</button>
      </div>

      {/* Info box */}
      <div style={{ background: '#f0fdf4', border: '1px solid #86efac', borderRadius: 8, padding: '10px 16px', marginBottom: 20, fontSize: 13, color: '#166534' }}>
        <strong>How it works:</strong> Patients booking via the website chatbot or contact form appear here as <b>New</b>.
        Mark as <b>Contacted</b> once you've called them, then <b>Booked</b> after confirming — then register them as a patient using the <b>Register Patient</b> page.
      </div>

      {message && message.text && (
        <div className={`message ${message.type === 'error' ? 'error' : 'success'}`} style={{ marginBottom: 14 }}>{message.text}</div>
      )}

      {/* Status filter tabs */}
      <div style={{ display: 'flex', gap: 0, marginBottom: 20, borderBottom: '2px solid #e2e8f0' }}>
        {TABS.map(t => (
          <button
            key={t.key}
            onClick={() => setActiveTab(t.key)}
            style={{
              padding: '9px 18px',
              border: 'none',
              background: 'transparent',
              cursor: 'pointer',
              fontWeight: activeTab === t.key ? 600 : 400,
              color: activeTab === t.key ? '#1d4ed8' : '#64748b',
              borderBottom: activeTab === t.key ? '2px solid #1d4ed8' : '2px solid transparent',
              fontSize: 13,
              marginBottom: -2,
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <p style={{ color: '#64748b' }}>Loading appointments…</p>
      ) : appointments.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '48px 0', color: '#94a3b8' }}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>📭</div>
          <p style={{ fontSize: 15 }}>No appointments in this category.</p>
        </div>
      ) : (
        <div style={{ overflowX: 'auto', borderRadius: 8, border: '1px solid #e2e8f0' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ background: '#f8fafc' }}>
                {['#','Name','Phone','Service Requested','Preferred Date/Time','Received','Status','Actions'].map(h => (
                  <th key={h} style={{ padding: '9px 12px', fontWeight: 600, textAlign: 'left', fontSize: 13, whiteSpace: 'nowrap' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {appointments.map((a, i) => (
                <tr key={a.id} style={{ borderBottom: '1px solid #f1f5f9', background: i % 2 === 0 ? '#fff' : '#fafafa' }}>
                  <td style={{ padding: '9px 12px', color: '#94a3b8', fontSize: 12 }}>{a.id}</td>
                  <td style={{ padding: '9px 12px', fontWeight: 500 }}>{a.name}</td>
                  <td style={{ padding: '9px 12px' }}>
                    <a href={`tel:${a.phone}`} style={{ color: '#0891b2', textDecoration: 'none' }}>{a.phone}</a>
                  </td>
                  <td style={{ padding: '9px 12px', maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={a.service}>{a.service || '—'}</td>
                  <td style={{ padding: '9px 12px', whiteSpace: 'nowrap', color: '#475569', fontSize: 13 }}>{a.preferred_date || '—'}</td>
                  <td style={{ padding: '9px 12px', color: '#64748b', fontSize: 12, whiteSpace: 'nowrap' }}>{fmtDate(a.created_at)}</td>
                  <td style={{ padding: '9px 12px' }}>
                    <span style={{ ...STATUS_STYLE[a.status] || {}, padding: '3px 10px', borderRadius: 12, fontSize: 12, fontWeight: 600 }}>
                      {a.status}
                    </span>
                  </td>
                  <td style={{ padding: '9px 12px', whiteSpace: 'nowrap' }}>
                    {(user.role === 'admin' || user.role === 'receptionist') && (
                      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                        {a.status === 'new' && (
                          <button onClick={() => updateStatus(a.id, 'contacted')} disabled={updatingId === a.id}
                            className="btn" style={{ fontSize: 11, padding: '4px 8px', background: '#fefce8', color: '#b45309', border: '1px solid #d97706' }}>
                            📞 Contacted
                          </button>
                        )}
                        {(a.status === 'new' || a.status === 'contacted') && (
                          <button onClick={() => updateStatus(a.id, 'booked')} disabled={updatingId === a.id}
                            className="btn" style={{ fontSize: 11, padding: '4px 8px', background: '#f0fdf4', color: '#15803d', border: '1px solid #16a34a' }}>
                            ✅ Booked
                          </button>
                        )}
                        {a.status !== 'cancelled' && (
                          <button onClick={() => updateStatus(a.id, 'cancelled')} disabled={updatingId === a.id}
                            className="btn" style={{ fontSize: 11, padding: '4px 8px', background: '#fef2f2', color: '#b91c1c', border: '1px solid #fca5a5' }}>
                            ✕
                          </button>
                        )}
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p style={{ marginTop: 16, color: '#94a3b8', fontSize: 12 }}>
        Total: {appointments.length} appointment{appointments.length !== 1 ? 's' : ''}
      </p>
    </div>
  );
}


// ==================== REPORTS PAGE COMPONENT ====================
export function ReportsPage() {
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState({ text: '', type: '' });

  const showMsg = (text, type = 'success') => {
    setMessage({ text, type });
    setTimeout(() => setMessage({ text: '', type: '' }), 5000);
  };

  const handleGenerateReport = async (type) => {
    setLoading(true);
    try {
      const response = await fetch(`${API_URL}/reports/export?type=${type}`, {
        headers: getAuthHeader()
      });

      if (response.ok) {
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${type}_report_${new Date().toISOString().slice(0,10)}.xlsx`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
        showMsg(`${type} report downloaded successfully.`);
      } else {
        const data = await response.json().catch(() => ({}));
        showMsg(data.message || `Report generation failed (HTTP ${response.status}). This feature may not be available yet.`, 'error');
      }
    } catch (error) {
      showMsg('Network error — could not generate report. Please check your connection.', 'error');
      console.error('Error generating report:', error);
    } finally {
      setLoading(false);
    }
  };

  const REPORTS = [
    { type: 'patients',       icon: '📋', label: 'Patient Report' },
    { type: 'medical_records', icon: '🏥', label: 'Medical Records' },
    { type: 'invoices',       icon: '💰', label: 'Financial Report' },
    { type: 'prescriptions',  icon: '💊', label: 'Prescriptions Report' },
  ];

  return (
    <div className="page-container" style={{ maxWidth: 800 }}>
      <h2>📊 Generate Reports</h2>
      <p style={{ color: '#64748b', marginTop: 4 }}>Download data exports as Excel files.</p>

      {message.text && (
        <div className={`message ${message.type === 'error' ? 'error' : 'success'}`} style={{ margin: '16px 0' }}>
          {message.text}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 16, marginTop: 24 }}>
        {REPORTS.map(r => (
          <button
            key={r.type}
            onClick={() => handleGenerateReport(r.type)}
            disabled={loading}
            style={{
              display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8,
              padding: '24px 16px', border: '1px solid #e2e8f0', borderRadius: 10,
              background: loading ? '#f8fafc' : '#fff', cursor: loading ? 'not-allowed' : 'pointer',
              transition: 'box-shadow 0.15s', fontSize: 13, fontWeight: 500, color: '#1e293b',
            }}
            onMouseOver={e => { if (!loading) e.currentTarget.style.boxShadow = '0 2px 12px rgba(0,0,0,0.08)'; }}
            onMouseOut={e => { e.currentTarget.style.boxShadow = 'none'; }}
          >
            <span style={{ fontSize: 32 }}>{r.icon}</span>
            {r.label}
          </button>
        ))}
      </div>

      {loading && (
        <p style={{ color: '#64748b', marginTop: 20, textAlign: 'center' }}>⏳ Generating report…</p>
      )}
    </div>
  );
}
