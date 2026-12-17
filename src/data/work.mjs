// Each place keeps one lens everywhere it appears: `lens` is the file number in public/lens, and art/lenses.json says which rivers it shows.
export const WORK = [
  {
    place: 'Philippines',
    lens: [2],
    title: 'Coastal community risk assessment',
    note: 'Coastal community risk assessment for Partners in Resilience, a programme funded by the Dutch government',
  },
  {
    place: 'Türkiye and Somalia',
    lens: [1, 3],
    title: 'Disaster and climate risk: design and baseline',
    note: 'Disaster and climate risk: project design and baseline for UNDP',
  },
  {
    place: 'Ankara',
    lens: [1],
    title: 'Climate change and human mobility consultations',
    note: 'Climate change and human mobility consultations at UNCCD COP12',
  },
  {
    place: 'Colombia',
    lens: [4],
    title: 'Disaster risk reduction and adaptation proposal',
    note: 'Disaster risk reduction and climate adaptation proposal for EU ECHO, with Save the Children',
  },
  {
    place: 'Türkiye',
    lens: [1],
    title: 'Vocational training partnerships',
    note: '3RP Resilience Project: vocational training partnerships across 13 cities, with IMPR',
  },
  {
    place: 'Kenya',
    lens: [5],
    title: 'Livelihoods support and GRI reporting',
    note: 'Livelihoods support for agricultural micro-entrepreneurs, and GRI sustainability reporting',
  },
  {
    place: 'London',
    lens: [6],
    title: 'Compound risk in coastal megacities',
    note: 'Compound risk and adaptation in coastal megacities, a research volume with King’s College London',
  },
];

export const FEATURED = ['Philippines', 'Türkiye and Somalia', 'Kenya'].map((place) => WORK.find((w) => w.place === place));
