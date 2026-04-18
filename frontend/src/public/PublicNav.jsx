import React from 'react';
import { NavLink, Link } from 'react-router-dom';

export default function PublicNav({ scrolled }) {
  return (
    <nav id="navbar" className={scrolled ? 'scrolled' : ''}>
      <Link to="/" className="nav-logo">
        <span style={{
          fontFamily: "'Cormorant Garamond', serif",
          fontSize: 26,
          fontWeight: 600,
          color: 'var(--forest)',
          letterSpacing: 1
        }}>
          Kaya<em style={{ color: 'var(--gold)' }}>Sparsha</em>
        </span>
      </Link>
      <ul className="nav-links">
        <li><NavLink to="/about">About</NavLink></li>
        <li><NavLink to="/services">Services</NavLink></li>
        <li><NavLink to="/treatments">Treatments</NavLink></li>
        <li><NavLink to="/packages">Packages</NavLink></li>
        <li><NavLink to="/doctor">Our Doctor</NavLink></li>
        <li><NavLink to="/contact">Find Us</NavLink></li>
        <li><Link to="/contact#appointment" className="nav-cta">Book Now</Link></li>
      </ul>
    </nav>
  );
}
