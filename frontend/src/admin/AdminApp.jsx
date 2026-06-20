/**
 * Admin App — mounted at /admin/*
 * Keeps the existing JWT login flow and dashboard. Non-logged-in visitors
 * land on the login screen; authenticated staff see the clinic software.
 */

import React, { useEffect, useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import '../App.css';
import {
  Login,
  Dashboard,
  PatientRegistration,
  AppointmentsPage,
  MedicalForm,
  PrescriptionView,
  InvoiceGenerator,
  ServiceManagement,
  ReportsPage,
  UserManagement,
  PatientHistory,
  SlotScheduler,
  Navbar
} from './components';

export default function AdminApp() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null);
  const [currentPage, setCurrentPage] = useState('dashboard');
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const location = useLocation();

  // Derive sub-page from URL (e.g. /admin/patients → 'register-patient')
  useEffect(() => {
    const sub = location.pathname.replace(/^\/admin\/?/, '').split('/')[0] || 'dashboard';
    const pageMap = {
      '': 'dashboard',
      dashboard: 'dashboard',
      appointments: 'appointments',
      patients: 'register-patient',
      'medical-records': 'medical-form',
      prescriptions: 'prescriptions',
      invoices: 'invoices',
      services: 'services',
      reports: 'reports',
      users: 'users',
      history: 'patient-history',
      slots: 'slots',
      login: 'login'
    };
    setCurrentPage(pageMap[sub] || 'dashboard');
  }, [location.pathname]);

  useEffect(() => {
    const token = localStorage.getItem('token');
    const userData = localStorage.getItem('user');
    if (token && userData) {
      try {
        setUser(JSON.parse(userData));
        setIsAuthenticated(true);
      } catch (e) {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
      }
    }
    setLoading(false);
  }, []);

  const handleLogin = (token, userObj) => {
    localStorage.setItem('token', token);
    localStorage.setItem('user', JSON.stringify(userObj));
    setIsAuthenticated(true);
    setUser(userObj);
    navigate('/admin/dashboard');
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setIsAuthenticated(false);
    setUser(null);
    navigate('/admin');
  };

  // Sidebar/Navbar page changer — translate to URL
  const goToPage = (page) => {
    const urlMap = {
      dashboard: '/admin/dashboard',
      appointments: '/admin/appointments',
      'register-patient': '/admin/patients',
      'medical-form': '/admin/medical-records',
      prescriptions: '/admin/prescriptions',
      invoices: '/admin/invoices',
      services: '/admin/services',
      reports: '/admin/reports',
      users: '/admin/users',
      'patient-history': '/admin/history',
      slots: '/admin/slots',
    };
    navigate(urlMap[page] || '/admin/dashboard');
  };

  if (loading) {
    return <div className="loading">Loading…</div>;
  }

  if (!isAuthenticated) {
    return <Login onLogin={handleLogin} />;
  }

  return (
    <div className="app">
      <Navbar user={user} onLogout={handleLogout} setCurrentPage={goToPage} />
      <div className="app-content">
        {currentPage === 'dashboard'    && <Dashboard user={user} setCurrentPage={goToPage} />}
        {currentPage === 'appointments' && <AppointmentsPage user={user} setCurrentPage={goToPage} />}
        {currentPage === 'register-patient' && (user.role === 'doctor' || user.role === 'receptionist' || user.role === 'admin') && <PatientRegistration user={user} />}
        {currentPage === 'medical-form' && (user.role === 'doctor' || user.role === 'admin') && <MedicalForm user={user} />}
        {currentPage === 'prescriptions' && <PrescriptionView user={user} />}
        {currentPage === 'invoices' && (user.role === 'doctor' || user.role === 'receptionist' || user.role === 'admin') && <InvoiceGenerator user={user} />}
        {currentPage === 'services' && (user.role === 'admin' || user.role === 'doctor') && <ServiceManagement user={user} />}
        {currentPage === 'reports' && user.role === 'admin' && <ReportsPage user={user} />}
        {currentPage === 'users' && user.role === 'admin' && <UserManagement user={user} />}
        {currentPage === 'patient-history' && (user.role === 'doctor' || user.role === 'admin') && <PatientHistory user={user} />}
        {currentPage === 'slots' && <SlotScheduler user={user} />}
      </div>
    </div>
  );
}
