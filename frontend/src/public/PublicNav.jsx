import React from 'react';
import { NavLink, Link } from 'react-router-dom';

export default function PublicNav({ scrolled }) {
  return (
    <nav id="navbar" className={scrolled ? 'scrolled' : ''}>
      <Link to="/" className="nav-logo">
        <img
          src="/images/kayasparsha-logo.png"
          alt="KayaSparsha"
          style={{ height: 48, width: 'auto', display: 'block' }}
        />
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
