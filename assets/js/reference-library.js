/* First-party local-only search. No storage, network calls or telemetry. */
(function () {
  'use strict';
  const controls = document.getElementById('reference-controls');
  if (!controls) return;
  const search = document.getElementById('reference-search');
  const category = document.getElementById('reference-category');
  const theme = document.getElementById('reference-theme');
  const kind = document.getElementById('reference-kind');
  const application = document.getElementById('reference-application');
  const status = document.getElementById('reference-status');
  const more = document.getElementById('reference-more');
  const empty = document.getElementById('reference-empty');
  const rows = [...document.querySelectorAll('#reference-results [data-reference]')];
  const pageSize = 48;
  let limit = pageSize;
  const normalize = s => (s || '').normalize('NFKC').toLocaleLowerCase();
  const indexed = rows.map(row => ({row, text: normalize(row.dataset.search)}));
  function populate(select, property) {
    const values = [...new Set(rows.map(row => row.dataset[property]).filter(Boolean))]
      .sort((a, b) => a.localeCompare(b));
    for (const value of values) {
      const option = document.createElement('option');
      option.value = value;
      option.textContent = value;
      select.appendChild(option);
    }
  }
  populate(kind, 'kind');
  populate(application, 'application');
  function render(reset) {
    if (reset) limit = pageSize;
    const words = normalize(search.value).trim().split(/\s+/).filter(Boolean);
    let matches = 0, shown = 0;
    for (const {row, text} of indexed) {
      const match = (!theme.value || (row.dataset.themes || '').split(' ').includes(theme.value))
        && (!category.value || row.dataset.category === category.value)
        && (!kind.value || row.dataset.kind === kind.value)
        && (!application.value || row.dataset.application === application.value)
        && words.every(word => text.includes(word));
      if (match) matches++;
      const visible = match && shown < limit;
      if (visible) shown++;
      row.hidden = !visible;
    }
    status.textContent = matches === 0 ? '0 matching resources.' :
      'Showing ' + shown + ' of ' + matches + ' matching ' + (matches === 1 ? 'resource.' : 'resources.');
    more.hidden = shown >= matches;
    empty.hidden = matches !== 0;
  }
  search.addEventListener('input', () => render(true));
  for (const select of [theme, category, kind, application]) select.addEventListener('change', () => render(true));
  document.getElementById('reference-clear').addEventListener('click', () => {
    for (const field of [search, theme, category, kind, application]) field.value = '';
    render(true);
    search.focus();
  });
  more.addEventListener('click', () => {limit += pageSize; render(false);});
  controls.hidden = false;
  render(true);
})();
