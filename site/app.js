const RELEASE_API = 'https://api.github.com/repos/Jiranon-K/senrenbanka-thai/releases/latest';
const RELEASE_KEY = 'sbtp.release';
const RELEASE_MAX_AGE = 30 * 60 * 1000;

const find = (selector, root = document) => root.querySelector(selector);
const findAll = (selector, root = document) => [...root.querySelectorAll(selector)];

function readKeptRelease() {
  try {
    const kept = JSON.parse(sessionStorage.getItem(RELEASE_KEY));
    return kept && Date.now() - kept.savedAt < RELEASE_MAX_AGE ? kept.release : null;
  } catch {
    return null;
  }
}

function keepRelease(release) {
  try {
    sessionStorage.setItem(RELEASE_KEY, JSON.stringify({ savedAt: Date.now(), release }));
  } catch {
    return;
  }
}

async function fetchRelease() {
  const response = await fetch(RELEASE_API);
  if (!response.ok) throw new Error(`GitHub answered ${response.status}`);
  const data = await response.json();
  const zip = data.assets.find((asset) => asset.name.endsWith('.zip'));
  return {
    tag: data.tag_name,
    zip: zip && { name: zip.name, size: zip.size, url: zip.browser_download_url },
  };
}

function showRelease({ tag, zip }) {
  findAll('[data-tag]').forEach((element) => { element.textContent = tag; });
  if (!zip) return;
  const size = `${Math.round(zip.size / 1048576)} MB`;
  findAll('[data-size]').forEach((element) => { element.textContent = size; });
  findAll('[data-zip]').forEach((element) => { element.textContent = zip.name; });
  findAll('[data-dl]').forEach((link) => { link.href = zip.url; });
}

async function updateRelease() {
  const kept = readKeptRelease();
  if (kept) {
    showRelease(kept);
    return;
  }
  try {
    const release = await fetchRelease();
    showRelease(release);
    keepRelease(release);
  } catch (error) {
    console.info('Release details stay as written on the page.', error.message);
  }
}

function setUpLightbox() {
  const lightbox = find('.lightbox');
  const links = findAll('[data-full]');
  let current = 0;

  const show = (index) => {
    current = (index + links.length) % links.length;
    const link = links[current];
    const image = find('img', lightbox);
    image.src = link.dataset.full;
    image.alt = find('img', link).alt;
    find('p', lightbox).textContent = `${find('span', link).textContent} ${current + 1}/${links.length}`;
  };

  links.forEach((link, index) => link.addEventListener('click', (event) => {
    event.preventDefault();
    show(index);
    lightbox.showModal();
  }));
  find('[data-prev]').addEventListener('click', () => show(current - 1));
  find('[data-next]').addEventListener('click', () => show(current + 1));
  find('[data-close]').addEventListener('click', () => lightbox.close());
  lightbox.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowLeft') show(current - 1);
    if (event.key === 'ArrowRight') show(current + 1);
  });
  lightbox.addEventListener('click', (event) => {
    if (event.target === lightbox) lightbox.close();
  });
}

function openLinkedAnswer() {
  const id = decodeURIComponent(location.hash.slice(1));
  const answer = id && document.getElementById(id);
  if (!answer || answer.tagName !== 'DETAILS') return;
  answer.open = true;
  answer.scrollIntoView();
}

function setUpDock() {
  const dock = find('.dock');
  const visible = new Map();
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => visible.set(entry.target, entry.isIntersecting));
    dock.hidden = [...visible.values()].some(Boolean);
  });
  findAll('.hero, .end').forEach((section) => {
    visible.set(section, true);
    observer.observe(section);
  });
}

function setUpSword() {
  const hero = find('.hero');
  const slider = find('.pull');
  const hint = find('.hint');
  let last = slider.valueAsNumber;
  slider.addEventListener('input', () => {
    const value = slider.valueAsNumber;
    if (value !== last) hero.classList.toggle('right', value > last);
    last = value;
    hero.style.animation = 'none';
    hero.style.setProperty('--w', value * 1.1 - 5);
    hint.classList.add('off');
    slider.setAttribute('aria-valuetext', value < 50 ? 'ญี่ปุ่น' : 'ไทย');
  });
}

updateRelease();
setUpLightbox();
setUpDock();
setUpSword();
addEventListener('hashchange', openLinkedAnswer);
openLinkedAnswer();
