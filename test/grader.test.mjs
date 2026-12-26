// grader.js: the checks it runs over a page, both as a module and as the command
// line it was written to be.
//
// The module is imported for checkHtmlFile, and the command line is spawned for
// the rest, because the flags, the file checks and the two ways it exits are
// only reachable through `require.main == module`.

import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync, spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const require = createRequire(import.meta.url);
const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '..');
const grader = path.join(root, 'grader.js');
const page = path.join(root, 'index.html');
const checks = path.join(root, 'checks.json');
const { checkHtmlFile } = require(grader);

test('checkHtmlFile answers every selector in the checks file', () => {
  const out = checkHtmlFile(page, checks);
  const wanted = JSON.parse(fs.readFileSync(checks, 'utf8'));
  assert.deepEqual(Object.keys(out).sort(), [...wanted].sort());
  for (const [selector, present] of Object.entries(out)) {
    assert.equal(typeof present, 'boolean', selector);
  }
  assert.equal(out.h1, true, 'the page has a heading');
});

test('the command line grades a file and prints the JSON', () => {
  const r = spawnSync(process.execPath, [grader, '-f', page, '-c', checks], {
    cwd: root,
    encoding: 'utf8',
  });
  assert.equal(r.status, 0, r.stderr);
  const out = JSON.parse(r.stdout);
  assert.equal(out.h1, true);
});

test('the command line refuses a file that is not there', () => {
  const r = spawnSync(process.execPath, [grader, '-f', 'no-such-page.html'], {
    cwd: root,
    encoding: 'utf8',
  });
  assert.equal(r.status, 1);
  assert.match(r.stdout, /no-such-page\.html does not exist\. Exiting\./);
});

test('the command line grades a page it fetches over HTTP', async () => {
  const body = fs.readFileSync(page);
  const server = http.createServer((req, res) => {
    res.writeHead(200, { 'Content-Type': 'text/html' });
    res.end(body);
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address();
  try {
    const out = await new Promise((resolve, reject) => {
      const child = spawn(
        process.execPath,
        [grader, '-u', `http://127.0.0.1:${port}/`, '-c', checks],
        { cwd: root },
      );
      let stdout = '';
      child.stdout.on('data', (d) => (stdout += d));
      child.on('error', reject);
      child.on('close', () => resolve(stdout));
    });
    assert.equal(JSON.parse(out).h1, true);
  } finally {
    server.close();
  }
});

test('the command line says so when the URL cannot be fetched', () => {
  const r = spawnSync(
    process.execPath,
    [grader, '-u', 'http://127.0.0.1:1/', '-c', checks],
    { cwd: root, encoding: 'utf8' },
  );
  assert.equal(r.status, 1);
  assert.match(
    r.stdout,
    /http:\/\/127\.0\.0\.1:1\/ does not exist\. Exiting\./,
  );
});

test('the command line grades with the checks file it defaults to', () => {
  const r = spawnSync(process.execPath, [grader, '-f', page], {
    cwd: root,
    encoding: 'utf8',
  });
  assert.equal(r.status, 0, r.stderr);
  assert.equal(JSON.parse(r.stdout).h1, true);
});
