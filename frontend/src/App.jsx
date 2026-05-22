/**
 * KayaSparsha — Unified App
 *
 * Routing:
 *   /            → Public marketing site (Home)
 *   /about       → About the clinic
 *   /services    → Services listing
 *   /treatments  → Treatment price menu
 *   /packages    → Wellness packages
 *   /doctor      → Meet the doctor
 *   /contact     → Location map + contact info
 *   /enquiry     → Place an enquiry (name, email, phone, message → email to support@)
 *   /admin/*     → Private clinic software (JWT-protected React app)
 */

import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';

// Public site
import PublicLayout from './public/PublicLayout';
import Home from './public/pages/Home';
import About from './public/pages/About';
import Services from './public/pages/Services';
import Treatments from './public/pages/Treatments';
import Packages from './public/pages/Packages';
import Doctor from './public/pages/Doctor';
import Contact from './public/pages/Contact';
import Enquiry from './public/pages/Enquiry';
import NotFound from './public/pages/NotFound';

// Admin (clinic software)
import AdminApp from './admin/AdminApp';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public marketing site */}
        <Route element={<PublicLayout />}>
          <Route index element={<Home />} />
          <Route path="about" element={<About />} />
          <Route path="services" element={<Services />} />
          <Route path="treatments" element={<Treatments />} />
          <Route path="packages" element={<Packages />} />
          <Route path="doctor" element={<Doctor />} />
          <Route path="contact" element={<Contact />} />
          <Route path="enquiry" element={<Enquiry />} />
          {/* Legacy redirect: old Book Now link used /contact#appointment */}
          <Route path="book" element={<Navigate to="/enquiry" replace />} />
        </Route>

        {/* Clinic software — private, JWT gated inside AdminApp */}
        <Route path="/admin/*" element={<AdminApp />} />

        {/* Legacy hash redirects */}
        <Route path="/index.html" element={<Navigate to="/" replace />} />

        {/* Fallback */}
        <Route path="*" element={<NotFound />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
