import React from 'react';
import { Link } from 'react-router-dom';

export default function PublicFooter() {
  return (
    <footer>
      <div className="container">
        <div className="footer-grid">
          <div className="footer-brand">
            <p>An Ayurvedic wellness clinic and Panchakarma centre dedicated to authentic healing at Kengeri Satellite Town, Bangalore. AYUSH Registered.</p>
          </div>
          <div className="footer-col">
            <h5>Services</h5>
            <ul>
              <li><Link to="/services">Consultations</Link></li>
              <li><Link to="/treatments">Abhyanga</Link></li>
              <li><Link to="/treatments">Shirodhara</Link></li>
              <li><Link to="/treatments">Panchakarma</Link></li>
              <li><Link to="/treatments">Njavarakizhi</Link></li>
            </ul>
          </div>
          <div className="footer-col">
            <h5>Packages</h5>
            <ul>
              <li><Link to="/packages">Detox Lite</Link></li>
              <li><Link to="/packages">Back & Spine</Link></li>
              <li><Link to="/packages">Stress Relief</Link></li>
              <li><Link to="/packages">Post-Delivery</Link></li>
              <li><Link to="/packages">Monthly Plan</Link></li>
            </ul>
          </div>
          <div className="footer-col">
            <h5>Quick Links</h5>
            <ul>
              <li><Link to="/about">About Us</Link></li>
              <li><Link to="/doctor">Our Doctor</Link></li>
              <li><Link to="/contact#appointment">Book Now</Link></li>
              <li><Link to="/contact">Find Us</Link></li>
              <li><Link to="/admin">Staff Login</Link></li>
            </ul>
          </div>
        </div>
        <div className="footer-bottom">
          <span>© {new Date().getFullYear()} KayaSparsha Ayurvedic Wellness. All rights reserved. AYUSH Registered Clinic.</span>
          <span className="footer-tagline">Kaya · Sparsha · Svastha</span>
        </div>
      </div>
    </footer>
  );
}
