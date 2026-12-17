// The one file that carries this site's wiring: identity, navigation, the booking
// and contact links. Page copy lives in src/pages/.

export const SITE = {
  name: 'Mavi Futures',
  person: 'Nina Qaiem Maqami',
  tagline: 'Climate adaptation and water risk advisory, from the social side.',
  // Netlify sets URL to the site's main address on every build.
  canonicalOrigin: process.env.URL || 'https://mavifutures.eu',
  location: 'The Hague',
  contactEmail: 'nina@mavifutures.eu',
  booking: { href: 'https://calendly.com/ninamaqami/30min', label: 'Book a 30-minute call' },

  navLinks: [
    { href: '/work', label: 'Work' },
    { href: '/tools', label: 'Tools' },
    { href: '/notes', label: 'Field notes' },
    { href: '/about', label: 'About' },
  ],

  social: [{ href: 'https://www.linkedin.com/in/ninamaqami/', label: 'LinkedIn' }],

};
