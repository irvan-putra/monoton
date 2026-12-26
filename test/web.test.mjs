// web.js: the server the page is served from, and the port it chooses.
//
// The file starts listening only when it is run directly, so a test can require
// it and ask the two things that decide where it listens without leaving a
// server behind. The server itself is started once, on a port of the test's own,
// and asked for the page.

import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import http from 'node:http';
import { spawn } from 'node:child_process';

const require = createRequire(import.meta.url);
const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '..');
const web = require(path.join(root, 'web.js'));

test('the port is the one the environment names', () => {
  assert.equal(web.chosenPort({ PORT: '4321' }), '4321');
});

test('the port falls back to 8080 when nothing names one', () => {
  assert.equal(web.chosenPort({}), 8080);
});

test('the server answers the page it was given', async () => {
  const server = await new Promise((resolve) => {
    const started = web.start(0, resolve);
    assert.ok(started, 'start returns the server it opened');
  });
  try {
    const { port } = server.address();
    const body = await new Promise((resolve, reject) => {
      const req = http.get(`http://127.0.0.1:${port}/`, (res) => {
        let text = '';
        res.on('data', (d) => (text += d));
        res.on('end', () => resolve(text));
      });
      req.on('error', reject);
    });
    assert.equal(body, fs.readFileSync(path.join(root, 'index.html'), 'utf8'));
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test('the server starts without being told what to do when it is up', async () => {
  const server = web.start(0);
  try {
    await new Promise((resolve) => server.once('listening', resolve));
    assert.ok(server.address().port > 0);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test('a termination signal closes the server', async () => {
  const server = web.start(0);
  await new Promise((resolve) => server.once('listening', resolve));
  const closed = new Promise((resolve) => server.once('close', resolve));
  process.emit('SIGTERM');
  await closed;
  assert.equal(server.listening, false);
});

test('run as a program, it serves the page and stops when asked', async () => {
  const server = web.start(0);
  const { port } = await new Promise((resolve) => {
    server.once('listening', () => resolve(server.address()));
  });
  await new Promise((resolve) => server.close(resolve));

  const child = spawn(process.execPath, [path.join(root, 'web.js')], {
    cwd: root,
    env: { ...process.env, PORT: String(port) },
  });
  try {
    await new Promise((resolve, reject) => {
      let out = '';
      child.stdout.on('data', (d) => {
        out += d;
        if (out.includes('Listening on ' + port)) resolve();
      });
      child.on('exit', (code) =>
        reject(new Error('web.js exited ' + code + ' before listening: ' + out)),
      );
    });
    const body = await new Promise((resolve, reject) => {
      const req = http.get('http://127.0.0.1:' + port + '/', (res) => {
        let text = '';
        res.on('data', (d) => (text += d));
        res.on('end', () => resolve(text));
      });
      req.on('error', reject);
    });
    assert.equal(body, fs.readFileSync(path.join(root, 'index.html'), 'utf8'));
  } finally {
    const exited = new Promise((resolve) => child.once('exit', resolve));
    child.kill('SIGTERM');
    const code = await exited;
    assert.equal(code, 0, 'the signal closed the server rather than killing it');
  }
});
