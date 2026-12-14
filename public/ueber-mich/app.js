import { profileTextGraphics } from './profile-text-graphics.js?v=2026-12-14-profile';

const viewer = document.querySelector('[data-profile-readme]');
const profileFocus = document.querySelector('.profile-focus');
const languageButtons = [...document.querySelectorAll('[data-profile-language]')];
const profilePageVersion = '2026-12-14-profile-fix';
let activeLanguage = null;

function createTextSemantics(template, segmentCount) {
  const sections = Array.from({ length: segmentCount }, () => {
    const section = document.createElement('div');
    section.className = 'profile-readme__semantics';
    return section;
  });
  let sectionIndex = 0;
  for (const child of template.content.children) {
    if (child.hasAttribute('data-profile-segment')) {
      sectionIndex = Number(child.getAttribute('data-profile-segment'));
    }
    const copy = child.cloneNode(true);
    copy.removeAttribute('data-profile-segment');
    sections[sectionIndex].append(copy);
  }
  return sections;
}

function renderProfile(language) {
  const resolvedLanguage = language === 'en' ? 'en' : 'de';

  if (!(viewer instanceof HTMLElement) || activeLanguage === resolvedLanguage) {
    return;
  }

  const content = document.createDocumentFragment();
  const graphics = profileTextGraphics[resolvedLanguage];
  const template = document.querySelector(`#profile-text-${resolvedLanguage}`);
  const segmentMarkers = template.content.querySelectorAll('[data-profile-segment]');
  const nextUrl = new URL(window.location.href);
  nextUrl.searchParams.set('lang', resolvedLanguage);
  nextUrl.searchParams.delete('view');

  // A cached page from before the profile update still declares four segments.
  if (segmentMarkers.length !== graphics.length) {
    if (nextUrl.searchParams.get('v') !== profilePageVersion) {
      nextUrl.searchParams.set('v', profilePageVersion);
      window.location.replace(nextUrl);
    }
    return;
  }

  const semantics = createTextSemantics(template, graphics.length);
  for (const [index, graphic] of graphics.entries()) {
    const graphicTemplate = document.createElement('template');
    // Generated only from the checked-in SVG assets, never from user input.
    graphicTemplate.innerHTML = graphic;
    const visual = graphicTemplate.content.firstElementChild;
    const wrapper = document.createElement('div');
    wrapper.className = 'profile-readme__section';
    wrapper.append(semantics[index], visual);
    content.append(wrapper);
  }
  viewer.replaceChildren(content);
  for (const svg of viewer.querySelectorAll('svg')) svg.setCurrentTime(0);
  viewer.lang = resolvedLanguage;
  if (profileFocus) {
    profileFocus.textContent = semantics[0].querySelector('p').textContent;
    profileFocus.lang = resolvedLanguage;
  }
  activeLanguage = resolvedLanguage;

  for (const button of languageButtons) {
    button.setAttribute(
      'aria-pressed',
      String(button.getAttribute('data-profile-language') === resolvedLanguage)
    );
  }

  window.history.replaceState(null, '', nextUrl);
}

for (const button of languageButtons) {
  button.addEventListener('click', () => {
    renderProfile(button.getAttribute('data-profile-language'));
  });
}

const requested = new URL(window.location.href).searchParams;
renderProfile(requested.get('lang'));
