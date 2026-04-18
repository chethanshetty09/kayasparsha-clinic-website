/**
 * API Client Service for Kayasprasha Clinic
 * Handles all HTTP requests to the backend
 */

// Same-origin in production (served by Flask under kayasparshaclinic.com/api).
// In development, CRA's `proxy` in package.json forwards to http://localhost:5000
const API_URL = process.env.REACT_APP_API_URL || '/api';

const getAuthHeader = () => {
  const token = localStorage.getItem('token');
  return {
    'Content-Type': 'application/json',
    ...(token && { 'Authorization': `Bearer ${token}` })
  };
};

const handleResponse = async (response) => {
  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.message || 'An error occurred');
  }

  return data;
};

export const authService = {
  register: (email, password, name, phone, role) =>
    fetch(`${API_URL}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, name, phone, role })
    }).then(handleResponse),

  login: (email, password) =>
    fetch(`${API_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    }).then(handleResponse),

  verify: () =>
    fetch(`${API_URL}/auth/verify`, {
      headers: getAuthHeader()
    }).then(handleResponse)
};

export const patientService = {
  create: (patientData) =>
    fetch(`${API_URL}/patients`, {
      method: 'POST',
      headers: getAuthHeader(),
      body: JSON.stringify(patientData)
    }).then(handleResponse),

  getAll: () =>
    fetch(`${API_URL}/patients`, {
      headers: getAuthHeader()
    }).then(handleResponse),

  getById: (patientId) =>
    fetch(`${API_URL}/patients/${patientId}`, {
      headers: getAuthHeader()
    }).then(handleResponse),

  update: (patientId, data) =>
    fetch(`${API_URL}/patients/${patientId}`, {
      method: 'PUT',
      headers: getAuthHeader(),
      body: JSON.stringify(data)
    }).then(handleResponse)
};

export const medicalRecordService = {
  create: (recordData) =>
    fetch(`${API_URL}/medical-records`, {
      method: 'POST',
      headers: getAuthHeader(),
      body: JSON.stringify(recordData)
    }).then(handleResponse),

  getById: (recordId) =>
    fetch(`${API_URL}/medical-records/${recordId}`, {
      headers: getAuthHeader()
    }).then(handleResponse),

  getByPatientId: (patientId) =>
    fetch(`${API_URL}/medical-records/patient/${patientId}`, {
      headers: getAuthHeader()
    }).then(handleResponse)
};

export const prescriptionService = {
  create: (prescriptionData) =>
    fetch(`${API_URL}/prescriptions`, {
      method: 'POST',
      headers: getAuthHeader(),
      body: JSON.stringify(prescriptionData)
    }).then(handleResponse),

  getById: (prescriptionId) =>
    fetch(`${API_URL}/prescriptions/${prescriptionId}`, {
      headers: getAuthHeader()
    }).then(handleResponse),

  downloadPDF: (prescriptionId) =>
    `${API_URL}/prescriptions/${prescriptionId}/pdf`,

  shareSMS: (prescriptionId) =>
    fetch(`${API_URL}/prescriptions/${prescriptionId}/share-sms`, {
      method: 'POST',
      headers: getAuthHeader()
    }).then(handleResponse),

  shareWhatsApp: (prescriptionId) =>
    fetch(`${API_URL}/prescriptions/${prescriptionId}/share-whatsapp`, {
      method: 'POST',
      headers: getAuthHeader()
    }).then(handleResponse)
};

export const invoiceService = {
  create: (invoiceData) =>
    fetch(`${API_URL}/invoices`, {
      method: 'POST',
      headers: getAuthHeader(),
      body: JSON.stringify(invoiceData)
    }).then(handleResponse),

  getById: (invoiceId) =>
    fetch(`${API_URL}/invoices/${invoiceId}`, {
      headers: getAuthHeader()
    }).then(handleResponse),

  downloadPDF: (invoiceId) =>
    `${API_URL}/invoices/${invoiceId}/pdf`,

  shareSMS: (invoiceId) =>
    fetch(`${API_URL}/invoices/${invoiceId}/share-sms`, {
      method: 'POST',
      headers: getAuthHeader()
    }).then(handleResponse),

  shareWhatsApp: (invoiceId) =>
    fetch(`${API_URL}/invoices/${invoiceId}/share-whatsapp`, {
      method: 'POST',
      headers: getAuthHeader()
    }).then(handleResponse),

  updatePayment: (invoiceId, paymentData) =>
    fetch(`${API_URL}/invoices/${invoiceId}/payment`, {
      method: 'PUT',
      headers: getAuthHeader(),
      body: JSON.stringify(paymentData)
    }).then(handleResponse)
};

export const serviceService = {
  getAll: () =>
    fetch(`${API_URL}/services`, {
      headers: getAuthHeader()
    }).then(handleResponse),

  create: (serviceData) =>
    fetch(`${API_URL}/services`, {
      method: 'POST',
      headers: getAuthHeader(),
      body: JSON.stringify(serviceData)
    }).then(handleResponse),

  update: (serviceId, data) =>
    fetch(`${API_URL}/services/${serviceId}`, {
      method: 'PUT',
      headers: getAuthHeader(),
      body: JSON.stringify(data)
    }).then(handleResponse)
};

export const reportService = {
  exportPatients: () =>
    `${API_URL}/reports/export?type=patients`,

  exportMedicalRecords: () =>
    `${API_URL}/reports/export?type=medical_records`,

  exportInvoices: () =>
    `${API_URL}/reports/export?type=invoices`,

  exportPrescriptions: () =>
    `${API_URL}/reports/export?type=prescriptions`
};

export const dashboardService = {
  getStats: () =>
    fetch(`${API_URL}/dashboard/stats`, {
      headers: getAuthHeader()
    }).then(handleResponse),

  getTodayAppointments: () =>
    fetch(`${API_URL}/dashboard/today-appointments`, {
      headers: getAuthHeader()
    }).then(handleResponse),

  getRevenueSummary: () =>
    fetch(`${API_URL}/dashboard/revenue-summary`, {
      headers: getAuthHeader()
    }).then(handleResponse)
};
