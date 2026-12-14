/* Read-only page snapshot & two-state style diff.
 * Load in a browser, then call webProbe({selector}) or webProbeDiff(before, after).
 * This is not a network capture tool or a complete design-token extractor. */
(function (rootScope) {
  'use strict';
  const fields = ['display', 'position', 'color', 'background', 'font-family',
    'font-size', 'font-weight', 'line-height', 'letter-spacing', 'font-variant-numeric',
    'padding', 'margin', 'border', 'border-top-width', 'border-top-color',
    'border-bottom-width', 'border-bottom-color', 'border-radius', 'box-shadow',
    'filter', 'backdrop-filter', 'transform', 'transition', 'opacity', 'visibility',
    'overflow', 'z-index', 'cursor', 'gap', 'flex-direction', 'justify-content',
    'align-items', 'grid-template-columns'];
  const styles = (element, pseudo) => {
    const computed = getComputedStyle(element, pseudo);
    const values = Object.fromEntries(fields.map(key => [key, computed.getPropertyValue(key)]));
    const variables = Array.from(computed).filter(key => key.startsWith('--'));
    values.variables_total = variables.length;
    values.variables_truncated = variables.length > 64;
    values.variables = Object.fromEntries(variables.slice(0, 64).map(key => [key, computed.getPropertyValue(key)]));
    return values;
  };
  const locationOnly = value => {
    try {
      const url = new URL(value, location.href);
      return ['http:', 'https:'].includes(url.protocol) ? url.origin + url.pathname : url.protocol;
    } catch { return 'unavailable'; }
  };
  rootScope.webProbe = function ({selector = 'body', maxElements = 200} = {}) {
    const report = {
      schema_version: 1, kind: 'web-snapshot', observed_at: new Date().toISOString(),
      context: {url: locationOnly(location.href), viewport: {width: innerWidth, height: innerHeight},
        dpr: devicePixelRatio, scroll: {x: scrollX, y: scrollY}, language: document.documentElement.lang || navigator.language,
        preferred_color_scheme: matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'},
      elements: [], animations: [], resources: [], truncated: false,
      warnings: ['Computed styles are resolved values, not original authored CSS.',
        'Closed shadow roots and iframe contents are not collected.',
        'No text/input values collected; CSS, element IDs and URL paths still require privacy review.',
        'Resources describe page-wide visible timing entries, not full requests or scoped feature ownership.']
    };
    if (typeof selector !== 'string' || !Number.isInteger(maxElements) || maxElements < 1 || maxElements > 10000) {
      report.warnings.push('Invalid selector type or maxElements; expected string and integer 1..10000.');
      return report;
    }
    let root;
    try { root = document.querySelector(selector); }
    catch { report.warnings.push('Invalid selector.'); return report; }
    if (!root) { report.warnings.push('No matching element.'); return report; }
    const nodes = new Map();
    // Bound traversal itself, not only its output, on large documents.
    const visit = (element, path) => {
      if (nodes.size >= maxElements) { report.truncated = true; return; }
      const index = nodes.size;
      nodes.set(element, index);
      const rect = element.getBoundingClientRect();
      report.elements.push({index, path, tag: element.localName, id: element.id,
        rect: {x: rect.x, y: rect.y, width: rect.width, height: rect.height},
        style: styles(element), pseudo: {before: styles(element, '::before'), after: styles(element, '::after')}});
      if (element.localName === 'iframe') report.warnings.push('iframe at ' + path + ' not traversed.');
      for (let child = element.firstElementChild, n = 0; child; child = child.nextElementSibling, n++) {
        if (nodes.size >= maxElements) { report.truncated = true; break; }
        visit(child, path + '/child[' + n + ']');
      }
      if (element.shadowRoot) {
        for (let child = element.shadowRoot.firstElementChild, n = 0; child; child = child.nextElementSibling, n++) {
          if (nodes.size >= maxElements) { report.truncated = true; break; }
          visit(child, path + '/shadow[' + n + ']');
        }
      }
    };
    visit(root, selector);
    const animations = new Set(document.getAnimations());
    for (const element of nodes.keys()) {
      if (element.shadowRoot && element.shadowRoot.getAnimations) {
        for (const animation of element.shadowRoot.getAnimations()) animations.add(animation);
      }
    }
    for (const animation of animations) {
      const effect = animation.effect;
      if (!effect || !nodes.has(effect.target)) continue;
      report.animations.push({target: nodes.get(effect.target), name: animation.animationName || animation.transitionProperty || null,
        play_state: animation.playState, current_time: animation.currentTime,
        timing: effect.getTiming(), keyframes: effect.getKeyframes()});
    }
    const resources = performance.getEntriesByType('resource');
    report.resources_truncated = resources.length > 200;
    report.resources = resources.slice(0, 200).map(entry => ({url: locationOnly(entry.name),
      type: entry.initiatorType, start_time: entry.startTime, duration: entry.duration,
      transfer_size: entry.transferSize, encoded_body_size: entry.encodedBodySize,
      decoded_body_size: entry.decodedBodySize}));
    report.warnings.push('Zero resource sizes may indicate cache or access restrictions; entries may have been evicted.');
    // JSON cannot encode Infinity (for example infinite animation iterations).
    return JSON.parse(JSON.stringify(report, (key, value) =>
      typeof value === 'number' && !Number.isFinite(value) ? String(value) : value));
  };
  if (typeof window !== 'undefined') window.webProbe = rootScope.webProbe;
  // Compare two webProbe snapshots (e.g. default vs hover/focus/loading/dark/mobile)
  // so designers and LLMs get exact changed CSS properties and geometry deltas.
  function diffStyles(a, b) {
    const out = {};
    if (!a || !b) return out;
    for (const key of fields) {
      if (a[key] !== b[key]) out[key] = {before: a[key], after: b[key]};
    }
    return out;
  }
  function diffRect(a, b) {
    if (!a || !b) return null;
    const d = {};
    for (const k of ['x', 'y', 'width', 'height']) {
      const delta = Math.round(((b[k] || 0) - (a[k] || 0)) * 100) / 100;
      if (Math.abs(delta) >= 0.5) d[k] = {before: a[k], after: b[k], delta};
    }
    return Object.keys(d).length ? d : null;
  }
  rootScope.webProbeDiff = function (before, after) {
    const keyOf = el => (el.id ? '#' + el.id : el.path);
    const mapA = new Map((before?.elements || []).map(el => [keyOf(el), el]));
    const mapB = new Map((after?.elements || []).map(el => [keyOf(el), el]));
    const changed = [], added = [], removed = [];
    for (const [k, elB] of mapB.entries()) {
      const elA = mapA.get(k);
      if (!elA) { added.push({key: k, tag: elB.tag, rect: elB.rect}); continue; }
      const style = diffStyles(elA.style, elB.style);
      const beforePseudo = diffStyles(elA.pseudo?.before, elB.pseudo?.before);
      const afterPseudo = diffStyles(elA.pseudo?.after, elB.pseudo?.after);
      const rect = diffRect(elA.rect, elB.rect);
      if (Object.keys(style).length || Object.keys(beforePseudo).length || Object.keys(afterPseudo).length || rect) {
        changed.push({key: k, tag: elB.tag, ...(rect ? {rect} : {}), ...(Object.keys(style).length ? {style} : {}),
          ...(Object.keys(beforePseudo).length ? {before: beforePseudo} : {}),
          ...(Object.keys(afterPseudo).length ? {after: afterPseudo} : {})});
      }
    }
    for (const [k, elA] of mapA.entries()) {
      if (!mapB.has(k)) removed.push({key: k, tag: elA.tag});
    }
    const animKey = a => (a.name || 'anon') + '@' + a.target;
    const animA = new Map((before?.animations || []).map(a => [animKey(a), a]));
    const animB = new Map((after?.animations || []).map(a => [animKey(a), a]));
    const animAdded = [...animB.entries()].filter(([k]) => !animA.has(k)).map(([, v]) => v);
    const animRemoved = [...animA.entries()].filter(([k]) => !animB.has(k)).map(([, v]) => v);
    const warnings = [];
    if (before?.truncated || after?.truncated) {
      warnings.push('One or both snapshots were truncated at maxElements; scope webProbe({selector}) to the target component or modal before trusting added/removed counts.');
    }
    return {
      schema_version: 1,
      kind: 'web-snapshot-diff',
      context: {before: before?.context || null, after: after?.context || null},
      summary: {changed_elements: changed.length, added_elements: added.length, removed_elements: removed.length,
        added_animations: animAdded.length, removed_animations: animRemoved.length},
      changed, added, removed,
      animations: {added: animAdded, removed: animRemoved},
      warnings,
    };
  };
  if (typeof window !== 'undefined') window.webProbeDiff = rootScope.webProbeDiff;
})(typeof globalThis !== 'undefined' ? globalThis : window);
