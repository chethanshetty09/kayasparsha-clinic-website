import React from 'react';
import { Link } from 'react-router-dom';

export default function PublicFooter() {
  return (
    <footer>
      <div className="footer-grid">
        <div className="footer-brand">
          <div className="footer-brand-name">KAYA<span>·</span>SPARSHA</div>
          <p>An authentic Ayurvedic wellness clinic and Panchakarma centre dedicated to genuine healing. Rooted in 5,000-year-old tradition. Kengeri, Bangalore.</p>
          <div className="footer-brand-sub">AYUSH REGISTERED · EST. 2026 · BANGALORE</div>
        </div>

        <div className="footer-col">
          <h5>Treatments</h5>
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
            <li><Link to="/packages">Back &amp; Spine</Link></li>
            <li><Link to="/packages">Stress Relief</Link></li>
            <li><Link to="/packages">Post-Delivery</Link></li>
            <li><Link to="/packages">Monthly Plan</Link></li>
          </ul>
        </div>

        <div className="footer-col">
          <h5>Visit Us</h5>
          <ul>
            <li><Link to="/about">About</Link></li>
            <li><Link to="/doctor">Our Doctor</Link></li>
            <li><Link to="/contact#appointment">Book Now</Link></li>
            <li><Link to="/contact">Find Us</Link></li>
            <li><Link to="/admin">Staff Login</Link></li>
          </ul>
        </div>
      </div>

      <div className="footer-bottom">
        <span className="footer-copy">© {new Date().getFullYear()} KayaSparsha Ayurvedic Wellness. All rights reserved.</span>
        <span className="footer-tagline">Kaya · Sparsha · Svastha</span>
        <div className="footer-socials">
          <div className="footer-soc">f</div>
          <div className="footer-soc">ig</div>
          <div className="footer-soc">yt</div>
        </div>
      </div>
    </footer>
  );
}
