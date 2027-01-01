// Build StarLord's README and local Cedar & Stone assets from public GitHub data.
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

const username = process.env.GITHUB_USERNAME || 'chvnagarjunababu14-boop';
const api = 'https://api.github.com';
const profileUrl = 'https://github.com/' + encodeURIComponent(username);
const snapshotPath = 'assets/solar-data.json';
const headers = { Accept: 'application/vnd.github+json', 'User-Agent': 'cedar-stone-profile' };
if (process.env.GITHUB_TOKEN) headers.Authorization = 'Bearer ' + process.env.GITHUB_TOKEN;

const featuredProjects = new Map([
  ['safeher', ['SafeHer', 'Privacy-first Android safety app with SOS, check-ins, and guardian alerts.']],
  ['knox', ['Knox', 'Rust knowledge graph that helps coding agents retain project context and decisions.']],
  ['store-point', ['StorePoint', 'Offline-first retail POS for checkout, inventory, and multi-branch analytics.']],
  ['devcatalyst-community-crm', ['DevCatalyst CRM', 'Workspace for student-club projects, events, recruitment, and member records.']],
]);

const stack = [
  ['Kotlin', 'kotlin', '#b896ed'], ['Jetpack Compose', 'jetpack-compose', '#72b8d9'],
  ['Rust', 'rust', '#e1a082'], ['Tauri', 'tauri', '#ddba77'],
  ['TypeScript', 'typescript', '#77aee2'], ['React', 'react', '#7ecddd'],
  ['Python', 'python', '#d8bd76'], ['PostgreSQL', 'postgresql', '#91afd2'],
];

const slug = text => text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const xml = text => String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;')
  .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const md = text => String(text).replace(/[\r\n]+/g, ' ').replace(/\\/g, '\\\\')
  .replace(/[*_[\]]/g, '\\$&').replace(/</g, '&lt;').replace(/>/g, '&gt;');

async function request(url) {
  const response = await fetch(url, { headers, signal: AbortSignal.timeout(15000) });
  if (!response.ok) throw new Error('GitHub returned ' + response.status);
  return response.json();
}

function selectFeatured(repositories) {
  const ranked = [...repositories].sort((a, b) => b.stars - a.stars
    || Date.parse(b.updated_at) - Date.parse(a.updated_at));
  const preferred = [...featuredProjects.keys()]
    .map(key => ranked.find(repo => slug(repo.name) === key)).filter(Boolean);
  return [...preferred, ...ranked.filter(repo => !preferred.includes(repo))].slice(0, 4);
}

async function readSnapshot() {
  try {
    const userPath = api + '/users/' + encodeURIComponent(username);
    const [user, repos] = await Promise.all([request(userPath), request(userPath + '/repos?type=owner&per_page=100')]);
    const publicRepos = repos.filter(repo => !repo.private && !repo.archived
      && repo.name.toLowerCase() !== username.toLowerCase());
    const languageMaps = await Promise.all(publicRepos.map(async repo => {
      try {
        return await request(api + '/repos/' + [username, repo.name].map(encodeURIComponent).join('/') + '/languages');
      } catch {
        return repo.language ? { [repo.language]: 1 } : {};
      }
    }));
    const totals = new Map();
    for (const languages of languageMaps) {
      for (const [language, bytes] of Object.entries(languages)) {
        totals.set(language, (totals.get(language) || 0) + bytes);
      }
    }
    const publicRepositories = publicRepos.map(repo => ({
      name: repo.name, description: repo.description, language: repo.language,
      stars: repo.stargazers_count, updated_at: repo.updated_at, url: repo.html_url,
    }));
    return {
      username, theme: 'text-first',
      profile: {
        login: user.login, name: user.name, avatar_url: user.avatar_url,
        followers: user.followers, public_repos: user.public_repos,
      },
      featuredRepositories: selectFeatured(publicRepositories),
      publicRepositories,
      languages: [...totals].sort((a, b) => b[1] - a[1]),
      totalStars: publicRepositories.reduce((total, repo) => total + repo.stars, 0),
    };
  } catch (error) {
    const snapshot = JSON.parse(await readFile(snapshotPath, 'utf8'));
    if (snapshot.username.toLowerCase() !== username.toLowerCase()) throw error;
    console.warn('Using the previously captured public snapshot: ' + error.message);
    return snapshot;
  }
}

function badge(label, accent, icon) {
  if (!icon) throw new Error('Missing skill icon for ' + label);
  const width = 35 + Math.round(label.length * 7.2);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="30" viewBox="0 0 ${width} 30">
<rect x=".5" y=".5" width="${width - 1}" height="29" rx="5" fill="#161b22" stroke="#3d4654"/>
<path d="${xml(icon)}" transform="translate(9 7) scale(.667)" fill="${accent}"/>
<text x="31" y="20" font-family="system-ui,sans-serif" font-size="13" font-weight="600" fill="#e6edf3">${xml(label)}</text>
</svg>
`;
}

function readme(snapshot) {
  const featured = snapshot.featuredRepositories;
  const secondary = snapshot.publicRepositories.filter(repo => !featured.some(project => project.url === repo.url));
  const topLanguages = snapshot.languages
    .filter(([name]) => !['HTML', 'CSS', 'Shell', 'Batchfile'].includes(name))
    .slice(0, 5).map(([name]) => md(name)).join(' · ');
  return [
    '<!-- Generated by scripts/generate.js. -->',
    '<div align="center">',
    '',
    '# Hi, I’m StarLord',
    '',
    '**AI Engineer | Creative Skills | Full-Stack Developer**',
    '',
    'Venkata Nagarjuna Babu Chitturi · Hyderabad',
    '',
    '</div>',
    '',
    '## What I do',
    '',
    '```javascript',
    'const starLord = {',
    '  android: "Privacy-first safety apps",',
    '  devTools: "Project context for coding agents",',
    '  web: "Retail and community platforms",',
    '};',
    '```',
    '',
    '## Tech stack',
    '',
    '<p align="center">' + stack.map(([label, id]) => '<img src="./assets/stack/' + id + '.svg" alt="' + xml(label) + '">').join(' ') + '</p>',
    '',
    '## Projects',
    '',
    ...featured.map(repo => {
      const [name, description] = featuredProjects.get(slug(repo.name))
        || [repo.name, repo.description || 'Public software project.'];
      return '- **[' + md(name) + '](' + repo.url + ')** · ' + md(description);
    }),
    '',
    ...(secondary.length ? [
      '<details>',
      '<summary>More public projects</summary>',
      '',
      ...secondary.map(repo => '- [' + md(repo.name) + '](' + repo.url + ')'),
      '',
      '</details>',
      '',
    ] : []),
    '## Focus areas',
    '',
    'Privacy-first Android · Offline-first software · Project memory for coding agents',
    '',
    '## GitHub snapshot',
    '',
    '**' + snapshot.publicRepositories.length + '** public projects · **' + snapshot.totalStars + '** stars · **' + snapshot.profile.followers + '** followers',
    ...(topLanguages ? ['', '**Top languages** · ' + topLanguages] : []),
    '',
    '---',
    '',
    '<div align="center">',
    '',
    '[@' + md(username) + '](' + profileUrl + ') · [Browse repositories](' + profileUrl + '?tab=repositories)',
    '',
    '</div>',
    '',
  ].join('\n');
}

async function write(path, contents) {
  await mkdir(dirname(path), { recursive: true });
  await writeFile(path, contents);
}

const snapshot = await readSnapshot();
const { paths: skillIcons } = JSON.parse(await readFile('scripts/stack-icons.json', 'utf8'));
await Promise.all([
  write('README.md', readme(snapshot)),
  write(snapshotPath, JSON.stringify(snapshot, null, 2) + '\n'),
  ...stack.map(([label, id, accent]) => write('assets/stack/' + id + '.svg', badge(label, accent, skillIcons[id]))),
]);
console.log('Generated the StarLord README with ' + snapshot.featuredRepositories.length + ' featured projects.');
