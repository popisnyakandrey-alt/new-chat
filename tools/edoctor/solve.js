const fs = require('fs');
const vm = require('vm');
const html = fs.readFileSync(process.argv[2], 'utf8');
const scripts = [];
const re = /<script[^>]*>([\s\S]*?)<\/script>/gi;
let m;
while ((m = re.exec(html)) !== null) {
  if (/src=/i.test(m[0])) continue;
  if (m[1].trim().length) scripts.push(m[1]);
}
if (!scripts.length) { console.error('no inline script'); process.exit(2); }
const code = scripts.find(s => s.includes('n5tcm358gv5h') || s.includes('wsidchk')) || scripts[scripts.length - 1];

let captured = null;
function makeEl(tag) {
  const el = {
    tagName: (tag || '').toUpperCase(), style: {}, children: [], attributes: {},
    innerHTML: '', value: '', name: '', type: '', action: '', method: '',
    appendChild(c) { this.children.push(c); if (c) c.parentNode = this; return c; },
    setAttribute(k, v) { this.attributes[k] = v; this[k] = v; },
    getAttribute(k) { return this.attributes[k]; },
    submit() { captured = { action: this.action, method: this.method, fields: this.children.map(c => ({ name: c.name, value: c.value })) }; },
    addEventListener(ev, fn) { if (typeof fn === 'function') { try { fn(); } catch (e) {} } },
    removeEventListener() {}, getElementsByTagName() { return []; },
    parentNode: null,
  };
  return el;
}
const bodyEl = makeEl('body');
const challengeEl = makeEl('div');
challengeEl.id = 'n5tcm358gv5h';
challengeEl.parentNode = bodyEl;
const document = {
  body: bodyEl, documentElement: makeEl('html'), head: makeEl('head'), cookie: '',
  getElementById: (id) => (id === 'n5tcm358gv5h' ? challengeEl : null),
  getElementsByTagName: () => [], querySelector: () => null, querySelectorAll: () => [],
  createElement: (t) => makeEl(t), createTextNode: (t) => ({ text: t }),
  addEventListener(ev, fn) { if (typeof fn === 'function') { try { fn(); } catch (e) {} } },
  removeEventListener() {}, write() {},
};
function PluginArray() {} function Plugin() {} function MimeTypeArray() {} function MimeType() {}
const navPlugins = Object.create(PluginArray.prototype);
navPlugins[0] = Object.create(Plugin.prototype); navPlugins.length = 1;
const navMime = Object.create(MimeTypeArray.prototype);
navMime[0] = Object.create(MimeType.prototype); navMime.length = 1;
const navigator = {
  userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
  appVersion: '5.0 (Windows)', platform: 'Win32', language: 'ru-RU', languages: ['ru-RU', 'ru'],
  plugins: navPlugins, mimeTypes: navMime, hardwareConcurrency: 8, cookieEnabled: true,
};
const window = {
  navigator, document, location: { href: 'https://edoctor.by/', pathname: '/', search: '', hash: '' },
  outerWidth: 1920, outerHeight: 1080, innerWidth: 1440, innerHeight: 900,
  screen: { width: 1920, height: 1080 },
  addEventListener(ev, fn) { if (typeof fn === 'function') { try { fn(); } catch (e) {} } },
  removeEventListener() {},
  setTimeout: (fn) => { try { fn(); } catch (e) {} return 0; }, clearTimeout() {},
  setInterval: () => 0, clearInterval() {},
  XMLHttpRequest: function () { this.open = () => {}; this.send = () => {}; this.setRequestHeader = () => {}; },
  PluginArray, Plugin, MimeTypeArray, MimeType, console,
  atob: (s) => Buffer.from(s, 'base64').toString('binary'),
  btoa: (s) => Buffer.from(s, 'binary').toString('base64'),
};
window.window = window; window.self = window; window.top = window;
const sandbox = Object.assign({}, window);
sandbox.globalThis = sandbox; sandbox.window = window;
sandbox.URLSearchParams = URLSearchParams; sandbox.URL = URL; sandbox.TextEncoder = TextEncoder;
vm.createContext(sandbox);
try { vm.runInContext(code, sandbox, { timeout: 5000 }); } catch (e) { /* capture may still be set */ }
if (!captured) {
  const find = (el) => { if (!el) return null; if (el.tagName === 'FORM') return el; for (const c of el.children || []) { const r = find(c); if (r) return r; } return null; };
  const f = find(bodyEl);
  if (f) captured = { action: f.action, method: f.method, fields: f.children.map(c => ({ name: c.name, value: c.value })) };
}
if (!captured) { console.error('no form captured'); process.exit(3); }
console.log(JSON.stringify(captured));
