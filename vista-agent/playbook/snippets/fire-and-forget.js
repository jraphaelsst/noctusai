// Fire-and-forget runner for long UI loops (javascript_tool awaits die at ~45 s).
// Install once, start with window.__run(codes), return immediately, poll window.__prog.
// Throttle >= 500 ms between steps (owner rule). `step` is the ONLY part you adapt: it must
// do one record's UI work and resolve; keep it write-free until the user consented.
// Reports codes/status only — never names or phones.
window.__prog = { done: 0, total: 0, errors: [], finished: false };
window.__run = (codes, step) => {
  window.__prog = { done: 0, total: codes.length, errors: [], finished: false };
  (async () => {
    for (const code of codes) {
      try { await step(code); } catch (e) { window.__prog.errors.push(String(code)); }
      window.__prog.done++;
      await new Promise((r) => setTimeout(r, 500));
    }
    window.__prog.finished = true;
  })();
  return 'started';
};
// Poll: JSON.stringify(window.__prog)
