// Copyright (c) Microsoft Corporation. All rights reserved.
// MIT, onnxruntime v1.14.0 simple-e2e-tests.ts, R98 adapter.cjs 17472617348.
// Bounded iteration from Node v22.23.5 doc/api/timers.md, timersPromises.setInterval.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {execFileSync} = require('node:child_process');
const path = require('node:path');
const {setInterval} = require('node:timers/promises');
const ort = require('onnxruntime-node');

(async () => {
  const uid = process.getuid();
  const gid = process.getgid();
  assert.equal(uid, Number(execFileSync('id', ['-u', 'r98d06fixture'])));
  assert.equal(gid, Number(execFileSync('id', ['-g', 'r98d06fixture'])));
  assert.notEqual(uid, 0);
  assert.notEqual(uid, 65534);
  const status = fs.readFileSync('/proc/self/status', 'utf8');
  for (const k of ['CapInh','CapPrm','CapEff','CapBnd','CapAmb']) {
    assert.match(status, new RegExp('^' + k + ':\\s*0+$', 'm'));
  }
  assert.match(status, /^NoNewPrivs:\s*1$/m);
  const links = JSON.parse(execFileSync('ip', ['-json','link','show']));
  assert.deepEqual(links.map(x => x.ifname), ['lo']);
  assert.deepEqual(JSON.parse(execFileSync('ip', ['-json','route','show','default'])), []);
  const model = path.join(__dirname, 'test_types_float.onnx');
  const session = await ort.InferenceSession.create(model, {
    executionProviders: ['cpu'], intraOpNumThreads: 1, interOpNumThreads: 1
  });
  const data = Float32Array.from([1,2,3,4,5]);
  const native = Object.keys(require.cache).filter(p => p.endsWith('.node'));
  assert.equal(native.length, 1);
  let iteration = 0;
  for await (const start of setInterval(500, Date.now())) {
    const output = await session.run({input: new ort.Tensor('float32', data, [1,5])});
    assert.equal(output.output.type, 'float32');
    assert.equal(output.output.size, 5);
    assert.deepEqual(Array.from(output.output.data), Array.from(data));
    console.log(JSON.stringify({
      pid: process.pid, invocation: process.env.INVOCATION_ID, uid, gid,
      iteration: ++iteration, native_addons: native, output: Array.from(output.output.data),
      package_version: require('onnxruntime-node/package.json').version,
      runner_node: process.version, capabilities_zero: true, no_new_privs: true,
      interfaces: links.map(x => x.ifname), synthetic_fixture_only: true,
      r30_executed: false, production_admission: false
    }));
    if (Date.now() - start > 40000) break;
  }
})().catch(e => { console.error(e); process.exit(1); });
