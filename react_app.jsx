/**
 * Kayasprasha Clinic - AI SaaS Tool
 * React Frontend Application
 * Main App Component
 */

import React, { useState, useEffect } from 'react';
import './App.css';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import PatientRegistration from './components/PatientRegistration';
import MedicalForm from './components/MedicalForm';
import PrescriptionView from './components/PrescriptionView';
import InvoiceGenerator from './components/InvoiceGenerator';
import ServiceManagement from './components/ServiceManagement';
import ReportsPage from './components/ReportsPage';
import Navbar from './components/Navbar';

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  const [currentPage, setCurrentPage] = useState('login');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check if user is already logged in
    const token = localStorage.getItem('token');
    const userData = localStorage.getItem('user');

    if (token && userData) {
      setUser(JSON.parse(userData));
      setIsAuthenticated(true);
      setCurrentPage('dashboard');
    }

    setLoading(false);
  }, []);

  const handleLogin = (token, user) => {
    localStorage.setItem('token', token);
    localStorage.setItem('user', JSON.stringify(user));
    setIsAuthenticated(true);
    setUser(user);
    setCurrentPage('dashboard');
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setIsAuthenticated(false);
    setUser(null);
    setCurrentPage('login');
  };

  if (loading) {
    return <div className="loading">Loading...</div>;
  }

  if (!isAuthenticated) {
    return <Login onLogin={handleLogin} />;
  }

  return (
    <div className="app">
      <Navbar user={user} onLogout={handleLogout} setCurrentPage={setCurrentPage} />
      <div className="app-content">
        {currentPage === 'dashboard' && <Dashboard user={user} setCurrentPage={setCurrentPage} />}
        {currentPage === 'register-patient' && <PatientRegistration user={user} />}
        {currentPage === 'medical-form' && <MedicalForm user={user} />}
        {currentPage === 'prescriptions' && <PrescriptionView user={user} />}
        {currentPage === 'invoices' && <InvoiceGenerator user={user} />}
        {currentPage === 'services' && user.role === 'admin' && <ServiceManagement user={user} />}
        {currentPage === 'reports' && user.role === 'admin' && <ReportsPage user={user} />}
      </div>
    </div>
  );
}

export default App;
