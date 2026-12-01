(() => {
  const normalize = (value) => value.toLowerCase().replace(/ё/g, 'е').trim();

  /* Irregular verbs: search and translation toggle */
  const verbSearch = document.getElementById('verb-search');
  const verbCount = document.getElementById('verb-count');
  const verbsTable = document.getElementById('verbs-table');
  const toggleTranslation = document.getElementById('toggle-translation');
  const verbRows = verbsTable ? [...verbsTable.querySelectorAll('tbody tr')] : [];
  const verbTotal = verbRows.length;

  function filterVerbs() {
    const query = normalize(verbSearch.value);
    let visible = 0;

    verbRows.forEach((row) => {
      const match = !query || normalize(row.textContent).includes(query);
      row.hidden = !match;
      if (match) visible += 1;
    });

    if (verbCount) {
      verbCount.textContent = visible === verbTotal
        ? `${verbTotal} глагола`
        : `Найдено: ${visible} из ${verbTotal}`;
    }
  }

  if (verbSearch) {
    verbSearch.addEventListener('input', filterVerbs);
  }

  if (toggleTranslation && verbsTable) {
    toggleTranslation.addEventListener('click', () => {
      const hidden = verbsTable.classList.toggle('hide-translation');
      toggleTranslation.textContent = hidden ? 'Показать перевод' : 'Скрыть перевод';
      toggleTranslation.setAttribute('aria-pressed', String(hidden));
    });
  }

  /* Vocabulary: search in every text block */
  document.querySelectorAll('[data-vocab]').forEach((block) => {
    const vocabSearch = block.querySelector('.vocab-search');
    const vocabCount = block.querySelector('.vocab-count');
    const vocabEmpty = block.querySelector('.vocab-empty');
    const vocabItems = [...block.querySelectorAll('.vocab-item')];
    const vocabTotal = vocabItems.length;

    if (!vocabSearch) return;

    function filterVocab() {
      const query = normalize(vocabSearch.value);
      let visible = 0;

      vocabItems.forEach((item) => {
        const match = !query || normalize(item.textContent).includes(query);
        item.hidden = !match;
        if (match) visible += 1;
      });

      if (vocabCount) {
        vocabCount.textContent = visible === vocabTotal
          ? `${vocabTotal} слов`
          : `Найдено: ${visible}`;
      }

      if (vocabEmpty) {
        vocabEmpty.hidden = visible !== 0;
      }
    }

    vocabSearch.addEventListener('input', filterVocab);
  });

  /* Highlight the current section in the navigation */
  const navLinks = [...document.querySelectorAll('.nav a')];
  const sections = [...document.querySelectorAll('main section[id]')];

  if ('IntersectionObserver' in window && sections.length) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;

        navLinks.forEach((link) => {
          link.classList.toggle('active', link.getAttribute('href') === `#${entry.target.id}`);
        });
      });
    }, { rootMargin: '-15% 0px -70% 0px' });

    sections.forEach((section) => observer.observe(section));
  }

  /* Math formulas: render with KaTeX when the library is available */
  document.addEventListener('DOMContentLoaded', () => {
    if (typeof window.renderMathInElement !== 'function') return;

    window.renderMathInElement(document.body, {
      delimiters: [
        { left: '$$', right: '$$', display: true },
        { left: '$', right: '$', display: false },
        { left: '\\(', right: '\\)', display: false },
        { left: '\\[', right: '\\]', display: true },
      ],
      throwOnError: false,
      ignoredTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code'],
    });
  });
})();
