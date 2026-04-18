import React from 'react';

const TESTIMONIALS = [
  {
    text: "After years of chronic back pain from desk work, just one week of Kati Basti and Abhyanga changed everything. I had forgotten what pain-free mornings felt like.",
    avatar: 'R', name: 'Rahul M.', label: 'IT Professional, Kengeri'
  },
  {
    text: "The Shirodhara was the most deeply relaxing experience of my life. The doctor's consultation was thorough and I felt genuinely heard for the first time in a wellness visit.",
    avatar: 'P', name: 'Priya S.', label: 'Teacher, Bangalore'
  },
  {
    text: "Post-delivery care at KayaSparsha was a blessing. The therapists were skilled, the space was clean and private, and I recovered so much faster than expected.",
    avatar: 'A', name: 'Ananya K.', label: 'New Mother, Kengeri'
  }
];

export default function TestimonialsSection() {
  return (
    <section className="testimonials" id="testimonials">
      <div className="container">
        <div className="fade-up" style={{ textAlign: 'center', maxWidth: 560, margin: '0 auto 64px' }}>
          <p className="section-label" style={{ justifyContent: 'center' }}>Patient Stories</p>
          <h2 className="section-title" style={{ textAlign: 'center' }}>
            Words of <em>Healing</em>
          </h2>
        </div>
        <div className="testi-grid">
          {TESTIMONIALS.map((t, i) => (
            <div key={i} className="testi-card fade-up">
              <div className="testi-quote">"</div>
              <p className="testi-text">{t.text}</p>
              <div className="testi-stars">★★★★★</div>
              <div className="testi-author">
                <div className="testi-avatar">{t.avatar}</div>
                <div>
                  <div className="testi-name">{t.name}</div>
                  <div className="testi-label">{t.label}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
