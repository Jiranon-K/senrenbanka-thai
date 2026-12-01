const rootStyle = getComputedStyle(document.documentElement);
const rootRule = [...document.styleSheets]
  .flatMap((sheet) => [...sheet.cssRules])
  .find((rule) => rule.selectorText === ':root');
const tokens = [...rootRule.style].filter((name) => name.startsWith('--'));

function addSwatch(list, token) {
  const item = document.createElement('li');
  const chip = document.createElement('i');
  const label = document.createElement('code');
  item.className = 'ds-swatch';
  chip.style.background = `var(${token})`;
  label.textContent = `${token} ${rootStyle.getPropertyValue(token).trim()}`;
  item.append(chip, label);
  list.append(item);
}

function addSpace(list, token) {
  const item = document.createElement('li');
  const bar = document.createElement('i');
  const label = document.createElement('code');
  bar.style.width = `var(${token})`;
  label.textContent = token;
  item.append(bar, label);
  list.append(item);
}

const swatches = document.querySelector('[data-tokens]');
tokens.filter((token) => token.startsWith(swatches.dataset.tokens)).forEach((token) => addSwatch(swatches, token));
const spaces = document.querySelector('[data-spaces]');
tokens.filter((token) => token.startsWith('--space-')).forEach((token) => addSpace(spaces, token));
