/* Job windows close by themselves when their job ends well.
 *
 * KhAutoClose.arm(dialog, {seconds, label, onClose, toast})
 *   A job window (job-windows.js) or the Export panel whose job just finished SUCCESSFULLY shows
 *   "Done ✓ — closing in 3s" with a "Keep open" button, counts down and closes. Moving the mouse over the window,
 *   clicking, scrolling or typing in it, or "Keep open" cancels: it stays open ("Done ✓ — kept open").
 *   Failed, stopped, cancelled jobs and jobs that finished with a warning never arm it (the caller decides).
 *   A pointer that merely rests over the window (e.g. it was left there after pressing Export) does not count as hover:
 *   only a move does.
 *   After it closes, ``toast`` (optional) shows a short toast so the result stays one click away: the file (▶ Play),
 *   Show (the job's window again), Exports… — each an {label, href | run} action.
 * KhAutoClose.enabled()  Preferences → Recording → "Close job windows when done" (prefs.jobAutoClose, default on).
 * KhAutoClose.toast(text, actions, ms)  the toast by itself.
 * Pure helpers (countdownText, isSuccess) are exported for node tests.
 */
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const SECONDS = 3;

  function countdownText(n) { return n > 0 ? `Done ✓ — closing in ${n}s` : "Done ✓ — closing…"; }

  /** A job that ended well: done, nothing in its chain failed, no warning, not stopped / cancelled. */
  function isSuccess(job) {
    if (!job || job.status !== "done" || job.stopped || job.cancelled) return false;
    if ((job.results || []).some((x) => x && x.code)) return false;            // an optional step of the chain failed
    if ((job.chain || []).some((c) => c && c.status === "failed")) return false;
    if (job.warning || (job.warnings && job.warnings.length)) return false;
    return true;
  }

  function enabled() {
    const p = root.studio && root.studio.prefs ? root.studio.prefs() : null;
    return !p || p.jobAutoClose !== false;
  }

  const armed = new Map();  // dialog -> state

  function disarm(dlg, keep) {
    const s = armed.get(dlg);
    if (!s) return;
    clearInterval(s.timer);
    s.off.forEach((f) => f());
    armed.delete(dlg);
    if (keep && s.bar.isConnected) {
      s.bar.classList.add("kept");
      s.bar.querySelector(".jac-text").textContent = "Done ✓ — kept open";
      const k = s.bar.querySelector(".jac-keep"); if (k) k.remove();
    } else s.bar.remove();
  }

  function arm(dlg, opts) {
    opts = opts || {};
    if (!dlg || !dlg.open || armed.has(dlg) || !enabled()) return false;
    if (dlg.classList.contains("minimized")) return false;  // its chip shows it is done
    const old = dlg.querySelector(".jac-bar"); if (old) old.remove();
    let left = opts.seconds != null ? opts.seconds : SECONDS;
    const bar = document.createElement("div");
    bar.className = "jac-bar"; bar.setAttribute("role", "status"); bar.setAttribute("aria-live", "polite");
    bar.innerHTML = `<span class="jac-text">${esc(countdownText(left))}</span> <button type="button" class="btn jac-keep" title="Keep this window open">Keep open</button>`;
    const host = opts.host || dlg.querySelector(".jw-body") || dlg;
    host.prepend(bar);
    const s = { bar, timer: 0, off: [] };
    armed.set(dlg, s);
    const cancel = () => disarm(dlg, true);
    const on = (el, ev, fn) => { el.addEventListener(ev, fn, true); s.off.push(() => el.removeEventListener(ev, fn, true)); };
    // the user is looking at it / working in it: it stays
    ["pointermove", "pointerdown", "wheel", "keydown"].forEach((ev) => on(dlg, ev, cancel));
    on(dlg, "close", () => disarm(dlg, false));
    bar.querySelector(".jac-keep").onclick = (ev) => { ev.stopPropagation(); cancel(); };
    s.timer = setInterval(() => {
      left -= 1;
      if (!armed.has(dlg)) return;
      bar.querySelector(".jac-text").textContent = countdownText(left);
      if (left > 0) return;
      disarm(dlg, false);
      if (dlg.open) dlg.close();
      if (opts.onClose) { try { opts.onClose(); } catch (_) {} }
      if (opts.toast) toast(opts.toast.text, opts.toast.actions, opts.toast.ms);
    }, 1000);
    return true;
  }

  // ---------------------------------------------------------------- the toast
  let tbox = null;
  function toast(text, actions, ms) {
    if (typeof document === "undefined") return null;
    if (!tbox) {
      tbox = document.createElement("div");
      tbox.id = "jacToasts"; tbox.className = "jac-toasts"; tbox.setAttribute("aria-live", "polite");
      document.body.appendChild(tbox);
    }
    const t = document.createElement("div");
    t.className = "jac-toast"; t.setAttribute("role", "status");
    t.innerHTML = `<span class="jac-t-text">${esc(text)}</span>` + (actions || []).map((a, i) => a.href
      ? `<a class="btn jac-t-act" data-i="${i}" href="${esc(a.href)}" target="_blank" rel="noopener">${esc(a.label)}</a>`
      : `<button type="button" class="btn jac-t-act" data-i="${i}">${esc(a.label)}</button>`).join("") +
      '<button type="button" class="jac-t-x" title="Dismiss" aria-label="Dismiss">×</button>';
    tbox.appendChild(t);
    let timer = 0;
    const gone = () => { clearTimeout(timer); t.remove(); };
    const later = () => { clearTimeout(timer); timer = setTimeout(gone, ms || 9000); };
    t.addEventListener("pointerenter", () => clearTimeout(timer));
    t.addEventListener("pointerleave", later);
    t.querySelectorAll(".jac-t-act").forEach((b) => {
      const a = actions[+b.dataset.i];
      b.addEventListener("click", () => { if (a.run) { try { a.run(); } catch (_) {} } gone(); });
    });
    t.querySelector(".jac-t-x").onclick = gone;
    later();
    return t;
  }

  const api = { arm, disarm, enabled, toast, countdownText, isSuccess, armed: (dlg) => armed.has(dlg), SECONDS };
  root.KhAutoClose = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
