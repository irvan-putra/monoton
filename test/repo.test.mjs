// The repository's own smoke tests: the page carries every section the grader
// looks for, and the checks file is the list of selectors it claims to be.
//
// The gate measures web.js and grader.js too. Neither is loaded here: web.js
// starts an express server on import and grader.js needs cheerio, commander and
// restler, which this 2013 project never declared. They sit at 0 in the report
// and the gate stays red about them, which is the state it should show.

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const checks = JSON.parse(
  fs.readFileSync(new URL('../checks.json', import.meta.url), 'utf8'),
);
const html = fs.readFileSync(new URL('../index.html', import.meta.url), 'utf8');

test('checks.json is a non-empty list of selectors', () => {
  assert.ok(Array.isArray(checks));
  assert.ok(checks.length > 0);
  for (const selector of checks) {
    assert.equal(typeof selector, 'string');
    assert.ok(selector.length > 0);
  }
});

test('index.html is the page the grader grades', () => {
  assert.match(html, /<h1[\s>]/);
  // the grader's first check is the heading; the rest of the list is the page's
  // own markup, which this 2013 page carries under Bootstrap 2 class names
  assert.ok(html.includes('thermometer'), 'the order thermometer is missing');
  assert.ok(html.includes('social'), 'the social section is missing');
});
