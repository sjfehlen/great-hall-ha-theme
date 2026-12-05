/* Great Hall - Filch vacuum card (fan-made, not affiliated with Harry Potter / Warner Bros.)
 * A custom Lovelace card that replaces the vacuum tile + more-info dialog with one rich card:
 * status, animated broom, controls, fan strength, per-room cleaning, room switches, upkeep.
 * Add as a dashboard resource (type: module), then use:
 *   type: custom:great-hall-filch-card
 *   entity: vacuum.home_vacuum
 * Optional: name, battery (sensor entity), script_prefix (default script.vacuum_clean_),
 *           switch_prefix (default switch.home_vacuum_swv_), maxes: {filter:150, main_brush:300, side_brush:200}
 * No network requests. */
(() => {
  if (customElements.get('great-hall-filch-card')) return;
  const G = 'rgb(var(--gh-gilt, 211,166,37))';
  const CSS = `
:host{display:block}
ha-card{position:relative;overflow:hidden;padding:14px 14px 16px;color:#f1e2b8;font-family:Georgia,'Palatino Linotype',serif;
 background:linear-gradient(90deg,rgba(0,0,0,.45) 0,rgba(0,0,0,.12) 4%,rgba(255,255,255,.05) 5%,transparent 7%),linear-gradient(145deg,#2d1e13,#150d07)!important;
 border:1px solid ${G}!important;border-radius:4px 12px 12px 4px!important;
 box-shadow:inset 0 0 0 4px transparent,inset 0 0 0 5px rgba(211,166,37,.4),4px 6px 16px rgba(0,0,0,.6)!important}
ha-card::after{display:none!important}
.top{display:flex;align-items:center;gap:12px}
.broom{--mdc-icon-size:44px;color:${G};width:56px;height:56px;display:flex;align-items:center;justify-content:center;
 border:1px solid rgba(211,166,37,.5);border-radius:8px;background:rgba(0,0,0,.25);flex:none}
.broom ha-icon{transform-origin:70% 20%;transform:rotate(-8deg)}
.cleaning .broom ha-icon{animation:sweep 1.6s ease-in-out infinite}
.returning .broom ha-icon{animation:ret 2.4s ease-in-out infinite}
.error .broom{color:#ff6b5a;border-color:#ff6b5a}.error .broom ha-icon{animation:shake .5s linear infinite}
@keyframes sweep{0%,100%{transform:rotate(-28deg) translateX(-3px)}50%{transform:rotate(18deg) translateX(3px)}}
@keyframes ret{0%,100%{transform:rotate(-8deg) translateX(0)}50%{transform:rotate(-8deg) translateX(8px)}}
@keyframes shake{0%,100%{transform:rotate(-8deg)}25%{transform:rotate(-14deg)}75%{transform:rotate(-2deg)}}
@media (prefers-reduced-motion:reduce){.cleaning .broom ha-icon{animation-duration:6s}.returning .broom ha-icon{animation-duration:9s}.error .broom ha-icon{animation-duration:2s}}
.id{flex:1;min-width:0}.name{font-size:1.35em;font-variant:small-caps;letter-spacing:.06em;color:${G}}
.state{opacity:.85;font-style:italic}
.batt{text-align:right;color:${G};--mdc-icon-size:22px;white-space:nowrap}.batt span{font-size:1.1em}
.bar{height:6px;border-radius:3px;background:rgba(255,255,255,.1);margin:10px 0 12px;overflow:hidden}
.bar i{display:block;height:100%;background:linear-gradient(90deg,#a07a18,${G})}
.row{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}
button{font:inherit;color:#f1e2b8;background:rgba(0,0,0,.28);border:1px solid rgba(211,166,37,.55);border-radius:8px;min-height:46px;cursor:pointer;
 display:flex;align-items:center;justify-content:center;gap:6px;padding:6px 10px;--mdc-icon-size:22px}
button:hover{background:rgba(211,166,37,.18)}button:active{transform:translateY(1px)}
button.on{background:rgba(211,166,37,.32);border-color:${G};color:#fff}
button ha-icon{color:${G}}
.sect{margin:14px 0 6px;font-variant:small-caps;letter-spacing:.08em;color:${G};border-bottom:1px solid rgba(211,166,37,.3);padding-bottom:3px}
.seg{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:6px}
.chips{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px}
.chips button{justify-content:flex-start;text-align:left}
.up{display:grid;gap:8px}.up div{display:grid;grid-template-columns:96px 1fr auto;gap:8px;align-items:center;font-size:.92em}
.up b{font-weight:normal;height:8px;border-radius:4px;background:rgba(255,255,255,.1);overflow:hidden}.up b i{display:block;height:100%;background:${G}}
.up b.low i{background:#ff6b5a}
.last{margin-top:10px;opacity:.8;font-style:italic;font-size:.92em}
.hide{display:none}`;
  const STATE = {cleaning: 'Sweeping', docked: 'Resting in the cupboard', returning: 'Returning to the cupboard',
    paused: 'Paused mid-sweep', idle: 'Idle', error: 'Something is amiss', unavailable: 'Out of reach', unknown: 'Unknown'};
  const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');
  class FilchCard extends HTMLElement {
    setConfig(c) {
      this._c = Object.assign({entity: 'vacuum.home_vacuum', name: 'Filch', battery: 'sensor.home_vacuum_battery',
        script_prefix: 'script.vacuum_clean_', switch_prefix: 'switch.home_vacuum_swv_',
        maxes: {filter: 150, main_brush: 300, side_brush: 200}}, c);
      this._sig = {};
    }
    getCardSize() { return 8; }
    static getStubConfig() { return {entity: 'vacuum.home_vacuum'}; }
    set hass(h) {
      this._h = h;
      if (!this._built) this._build();
      this._update();
    }
    _build() {
      this._built = true;
      const r = this.shadowRoot || this.attachShadow({mode: 'open'});
      r.innerHTML = `<style>${CSS}</style><ha-card><div class="wrap">
<div class="top"><div class="broom"><ha-icon icon="mdi:broom"></ha-icon></div>
<div class="id"><div class="name"></div><div class="state"></div></div>
<div class="batt"><ha-icon icon="mdi:battery"></ha-icon> <span></span></div></div>
<div class="bar"><i></i></div>
<div class="row">
<button data-s="start"><ha-icon icon="mdi:play"></ha-icon></button>
<button data-s="pause"><ha-icon icon="mdi:pause"></ha-icon></button>
<button data-s="stop"><ha-icon icon="mdi:stop"></ha-icon></button>
<button data-s="return_to_base"><ha-icon icon="mdi:home-import-outline"></ha-icon></button>
<button data-s="locate"><ha-icon icon="mdi:map-marker-radius"></ha-icon></button></div>
<div class="sect fanh">Strength</div><div class="seg fan"></div>
<div class="sect roomh">Scourgify · clean a single room</div><div class="chips rooms"></div>
<div class="sect wardh">Wards · rooms in a full clean</div><div class="chips wards"></div>
<div class="sect">Upkeep</div><div class="up"></div>
<div class="last"></div></div></ha-card>`;
      r.addEventListener('click', (e) => {
        const b = e.target.closest('button');
        if (!b) return;
        const h = this._h, ent = this._c.entity;
        if (b.dataset.s) h.callService('vacuum', b.dataset.s, {entity_id: ent});
        else if (b.dataset.fan) h.callService('vacuum', 'set_fan_speed', {entity_id: ent, fan_speed: b.dataset.fan});
        else if (b.dataset.script) h.callService('script', 'turn_on', {entity_id: b.dataset.script});
        else if (b.dataset.sw) h.callService('switch', 'toggle', {entity_id: b.dataset.sw});
      });
    }
    _set(key, html, el) { if (this._sig[key] !== html) { this._sig[key] = html; el.innerHTML = html; } }
    _update() {
      const h = this._h, c = this._c, r = this.shadowRoot, s = h.states[c.entity];
      const q = (x) => r.querySelector(x);
      if (!s) { q('.name').textContent = c.name; q('.state').textContent = 'Entity not found: ' + c.entity; return; }
      const a = s.attributes, st = s.state;
      q('ha-card').className = st;
      q('.name').textContent = c.name || a.friendly_name;
      q('.state').textContent = STATE[st] || st;
      const bt = h.states[c.battery], lvl = bt ? Number(bt.state) : Number(a.battery_level);
      const ok = Number.isFinite(lvl);
      q('.batt span').textContent = ok ? Math.round(lvl) + '%' : '';
      q('.batt ha-icon').setAttribute('icon', ok ? (lvl > 90 ? 'mdi:battery' : lvl > 20 ? 'mdi:battery-60' : 'mdi:battery-alert') : 'mdi:battery-unknown');
      q('.bar i').style.width = (ok ? Math.max(0, Math.min(100, lvl)) : 0) + '%';
      r.querySelectorAll('.row button').forEach((b) => {
        b.classList.toggle('on', (b.dataset.s === 'start' && st === 'cleaning') || (b.dataset.s === 'pause' && st === 'paused') || (b.dataset.s === 'return_to_base' && (st === 'returning' || st === 'docked')));
      });
      const fl = a.fan_speed_list || [];
      q('.fanh').classList.toggle('hide', !fl.length); q('.fan').classList.toggle('hide', !fl.length);
      this._set('fan', fl.map((f) => `<button data-fan="${f}" class="${f === a.fan_speed ? 'on' : ''}">${f}</button>`).join(''), q('.fan'));
      const rooms = (a.rooms || []).filter((n) => h.states[c.script_prefix + slug(n)]);
      q('.roomh').classList.toggle('hide', !rooms.length);
      this._set('rooms', rooms.map((n) => `<button data-script="${c.script_prefix + slug(n)}"><ha-icon icon="mdi:broom"></ha-icon>${n}</button>`).join(''), q('.rooms'));
      const wards = (a.rooms || []).filter((n) => h.states[c.switch_prefix + slug(n)]);
      q('.wardh').classList.toggle('hide', !wards.length);
      this._set('wards', wards.map((n) => { const e = c.switch_prefix + slug(n), on = h.states[e].state === 'on';
        return `<button data-sw="${e}" class="${on ? 'on' : ''}"><ha-icon icon="${on ? 'mdi:check-circle-outline' : 'mdi:circle-outline'}"></ha-icon>${n}</button>`; }).join(''), q('.wards'));
      const lab = {filter: 'Filter', main_brush: 'Main brush', side_brush: 'Side brush'};
      this._set('up', Object.keys(lab).filter((k) => a[k] !== undefined).map((k) => {
        const mx = c.maxes[k] || 100, pct = Math.max(0, Math.min(100, (a[k] / mx) * 100));
        return `<div><span>${lab[k]}</span><b class="${pct < 15 ? 'low' : ''}"><i style="width:${pct}%"></i></b><span>${a[k]} h</span></div>`; }).join(''), q('.up'));
      const bits = [];
      if (a.last_cleaned) bits.push('Last swept ' + a.last_cleaned + ' ago');
      if (a.last_clean_size !== undefined) bits.push(a.last_clean_size + ' m²');
      if (a.last_clean_duration !== undefined) bits.push(a.last_clean_duration + ' min');
      q('.last').textContent = bits.join(' · ');
    }
  }
  customElements.define('great-hall-filch-card', FilchCard);
  window.customCards = window.customCards || [];
  window.customCards.push({type: 'great-hall-filch-card', name: 'Great Hall: Filch', description: 'Rich vacuum card with rooms, strength and upkeep'});
})();
