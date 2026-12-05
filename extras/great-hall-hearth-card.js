/* Great Hall - thermostat card (fan-made, not affiliated with Harry Potter / Warner Bros.)
 * A dial thermostat like Home Assistant's own card (drag the arc or use - / +), plus mode, fan, preset and room temperatures.
 *   type: custom:great-hall-hearth-card
 *   entity: climate.honeywell_thermostat
 * Optional: name, step (default: the entity's target_temp_step, else 0.5 C / 1 F),
 *           rooms: [explicit list of temperature sensor entity_ids to show as rooms],
 *           hide_labels: [label ids to skip], exclude: [entity_id patterns to skip, e.g. "sensor.pirateweather_*"]
 * Without `rooms`, the Rooms section lists temperature sensors that are assigned to an area (one per area);
 * hidden, diagnostic and labelled entities are skipped. Colors follow the active theme. No network requests. */
(() => {
  if (customElements.get('great-hall-hearth-card')) return;
  const G = 'rgb(var(--gh-gilt, 211,166,37))';
  const GA = (a) => `rgba(var(--gh-gilt, 211,166,37),${a})`;
  const CSS = `
:host{display:block}
ha-card{padding:8px 14px 16px;color:var(--primary-text-color);font-family:Georgia,'Palatino Linotype',serif;background:none!important;border:none!important;box-shadow:none!important}
.dialwrap{position:relative;width:min(300px,100%);margin:0 auto;touch-action:none;user-select:none}
svg{display:block;width:100%;height:auto;overflow:visible}
.track{fill:none;stroke:${GA(.22)};stroke-width:12;stroke-linecap:round}
.fill{fill:none;stroke:${G};stroke-width:12;stroke-linecap:round}
.heat .fill,.heating .fill{stroke:#ff9a3c}.cool .fill,.cooling .fill{stroke:#6cb8ff}
.cur{fill:var(--primary-text-color);stroke:${G};stroke-width:2}
.knob{fill:var(--card-background-color,#241f1a);stroke:${G};stroke-width:3;cursor:grab}
.heat .knob{stroke:#ff9a3c}.cool .knob{stroke:#6cb8ff}
.center{position:absolute;left:0;right:0;top:30%;text-align:center;pointer-events:none}
.center .act{font-style:italic;opacity:.8;min-height:1.2em}
.center .big{font-size:3.2em;line-height:1.05;color:var(--primary-text-color)}
.center .big sup{font-size:.4em;vertical-align:top;position:relative;top:.45em;opacity:.7}
.center .sub{opacity:.75;font-size:.92em;margin-top:2px}
.pm{display:flex;justify-content:center;gap:56px;margin-top:-52px;position:relative}
.pm button{width:48px;height:48px;min-height:48px;border-radius:50%;font-size:1.7em;padding:0;line-height:1}
.dual{display:flex;justify-content:center;gap:28px;margin:10px 0 0}
.dual .val{text-align:center}.dual .val b{display:block;font-size:2em;font-weight:normal;color:${G}}.dual .val small{opacity:.7;font-style:italic}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(90px,1fr));gap:8px;margin-top:12px}
button{font:inherit;color:var(--primary-text-color);background:${GA(.08)};border:1px solid ${GA(.55)};border-radius:8px;min-height:46px;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:6px;padding:6px 10px;--mdc-icon-size:22px}
button:hover{background:${GA(.2)}}button:active{transform:translateY(1px)}
button.on{background:${GA(.3)};border-color:${G}}button ha-icon{color:${G}}
.sect{margin:14px 0 6px;font-variant:small-caps;letter-spacing:.08em;color:${G};border-bottom:1px solid ${GA(.3)};padding-bottom:3px}
.chips{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px}
.chip{display:flex;justify-content:space-between;gap:8px;padding:8px 10px;border:1px solid ${GA(.3)};border-radius:8px;background:${GA(.06)}}
.chip b{font-weight:normal;color:${G}}
.hide{display:none!important}`;
  const ACT = {heating: 'Heating', cooling: 'Cooling', idle: 'Idle', off: 'Off', fan: 'Fan running', drying: 'Drying', defrosting: 'Defrosting'};
  const MODE = {off: ['Off', 'mdi:power'], heat: ['Heat', 'mdi:fire'], cool: ['Cool', 'mdi:snowflake'], heat_cool: ['Heat/Cool', 'mdi:sun-snowflake-variant'], auto: ['Auto', 'mdi:thermostat-auto'], dry: ['Dry', 'mdi:water-percent'], fan_only: ['Fan', 'mdi:fan']};
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const rx = (p) => new RegExp('^' + p.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*') + '$');
  const R = 80, C = 100, A0 = 135, SWEEP = 270;
  const pt = (deg) => [C + R * Math.cos(deg * Math.PI / 180), C + R * Math.sin(deg * Math.PI / 180)];
  const arc = (f0, f1) => {
    if (f1 - f0 < 0.002) return '';
    const a = A0 + SWEEP * f0, b = A0 + SWEEP * f1, p = pt(a), q = pt(b);
    return `M${p[0].toFixed(2)} ${p[1].toFixed(2)}A${R} ${R} 0 ${(b - a) > 180 ? 1 : 0} 1 ${q[0].toFixed(2)} ${q[1].toFixed(2)}`;
  };
  class HearthCard extends HTMLElement {
    setConfig(c) {
      this._c = Object.assign({entity: 'climate.honeywell_thermostat', name: 'Thermostat', hide_labels: ['hide_in_the_great_hall', 'stuga_hidden'], exclude: ['sensor.pirateweather_*']}, c);
      this._sig = {}; this._ex = this._c.exclude.map(rx); this._drag = null; this._pend = null;
    }
    getCardSize() { return 7; }
    static getStubConfig() { return {entity: 'climate.honeywell_thermostat'}; }
    set hass(h) { this._h = h; if (!this._built) this._build(); this._update(); }
    _step(a) {
      if (this._c.step) return this._c.step;
      if (a.target_temp_step) return a.target_temp_step;
      return a.temperature_unit === '°F' ? 1 : 0.5;
    }
    _build() {
      this._built = true;
      const r = this.shadowRoot || this.attachShadow({mode: 'open'});
      r.innerHTML = `<style>${CSS}</style><ha-card><div class="dialwrap">
<svg viewBox="0 0 200 200"><path class="track"/><path class="fill"/><circle class="cur" r="4"/><circle class="knob" r="9"/></svg>
<div class="center"><div class="act"></div><div class="big"></div><div class="sub"></div></div></div>
<div class="pm"><button data-d="-1">−</button><button data-d="1">+</button></div>
<div class="dual hide"><div class="val"><small>low</small><b class="lo"></b><div><button data-k="low" data-d="-1">−</button> <button data-k="low" data-d="1">+</button></div></div>
<div class="val"><small>high</small><b class="hi"></b><div><button data-k="high" data-d="-1">−</button> <button data-k="high" data-d="1">+</button></div></div></div>
<div class="row modes"></div>
<div class="sect fanh">Fan</div><div class="row fans"></div>
<div class="sect preh">Presets</div><div class="row pres"></div>
<div class="sect roomh">Rooms</div><div class="chips rooms"></div></ha-card>`;
      r.addEventListener('click', (e) => {
        const b = e.target.closest('button');
        if (!b) return;
        const h = this._h, ent = this._c.entity, a = h.states[ent].attributes, st = this._step(a);
        if (b.dataset.m) h.callService('climate', 'set_hvac_mode', {entity_id: ent, hvac_mode: b.dataset.m});
        else if (b.dataset.f) h.callService('climate', 'set_fan_mode', {entity_id: ent, fan_mode: b.dataset.f});
        else if (b.dataset.p) h.callService('climate', 'set_preset_mode', {entity_id: ent, preset_mode: b.dataset.p});
        else if (b.dataset.d) {
          const d = Number(b.dataset.d) * st;
          if (b.dataset.k) {
            const lo = a.target_temp_low + (b.dataset.k === 'low' ? d : 0), hi = a.target_temp_high + (b.dataset.k === 'high' ? d : 0);
            h.callService('climate', 'set_temperature', {entity_id: ent, target_temp_low: lo, target_temp_high: hi});
          } else this._nudge(d);
        }
      });
      const svg = r.querySelector('svg'), wrap = r.querySelector('.dialwrap');
      const val = (e) => {
        const a = this._h.states[this._c.entity].attributes, box = svg.getBoundingClientRect();
        const x = (e.clientX - box.left) / box.width * 200 - C, y = (e.clientY - box.top) / box.height * 200 - C;
        let rel = (Math.atan2(y, x) * 180 / Math.PI - A0 + 720) % 360;
        if (rel > SWEEP) rel = rel > SWEEP + (360 - SWEEP) / 2 ? 0 : SWEEP;
        const st = this._step(a), raw = a.min_temp + (rel / SWEEP) * (a.max_temp - a.min_temp);
        return Math.min(a.max_temp, Math.max(a.min_temp, Math.round(raw / st) * st));
      };
      wrap.addEventListener('pointerdown', (e) => {
        const s = this._h.states[this._c.entity];
        if (!s || s.state === 'off' || s.attributes.temperature == null) return;
        wrap.setPointerCapture(e.pointerId);
        this._drag = val(e); this._update();
      });
      wrap.addEventListener('pointermove', (e) => {
        if (this._drag == null) return;
        this._drag = val(e); this._update();
      });
      wrap.addEventListener('pointerup', () => {
        if (this._drag == null) return;
        const v = this._drag; this._drag = null; this._pend = v;
        this._h.callService('climate', 'set_temperature', {entity_id: this._c.entity, temperature: v});
        setTimeout(() => { this._pend = null; this._update(); }, 1500);
        this._update();
      });
      wrap.addEventListener('pointercancel', () => { this._drag = null; this._update(); });
    }
    _nudge(d) {
      const a = this._h.states[this._c.entity].attributes;
      const cur = this._pend != null ? this._pend : a.temperature;
      this._pend = Math.min(a.max_temp, Math.max(a.min_temp, Math.round((cur + d) * 100) / 100));
      this._update();
      clearTimeout(this._t);
      this._t = setTimeout(() => {
        this._h.callService('climate', 'set_temperature', {entity_id: this._c.entity, temperature: this._pend});
        setTimeout(() => { this._pend = null; this._update(); }, 1500);
      }, 700);
    }
    _set(k, html, el) { if (this._sig[k] !== html) { this._sig[k] = html; el.innerHTML = html; } }
    _skip(id) {
      if (this._ex.some((x) => x.test(id))) return true;
      const reg = this._h.entities && this._h.entities[id];
      return !!(reg && (reg.hidden || reg.entity_category || (reg.labels || []).some((l) => this._c.hide_labels.includes(l))));
    }
    _area(id) {
      const h = this._h, e = h.entities && h.entities[id];
      if (!e) return null;
      if (e.area_id) return e.area_id;
      const d = e.device_id && h.devices && h.devices[e.device_id];
      return d && d.area_id ? d.area_id : null;
    }
    _rooms() {
      const h = this._h, c = this._c, out = [], seen = {};
      const ids = c.rooms || Object.keys(h.states).filter((id) => id.startsWith('sensor.') && h.states[id].attributes.device_class === 'temperature' && !this._skip(id) && this._area(id));
      ids.forEach((id) => {
        const s = h.states[id];
        if (!s || isNaN(Number(s.state))) return;
        const ar = this._area(id), key = c.rooms ? id : ar;
        if (seen[key]) return;
        seen[key] = 1;
        const name = !c.rooms && ar && h.areas && h.areas[ar] ? h.areas[ar].name : (s.attributes.friendly_name || id).replace(/ ?temperature$/i, '');
        out.push([name, Number(s.state), s.attributes.unit_of_measurement || '°']);
      });
      return out.sort((x, y) => x[0].localeCompare(y[0]));
    }
    _update() {
      const h = this._h, c = this._c, r = this.shadowRoot, s = h.states[c.entity], q = (x) => r.querySelector(x);
      if (!s) { q('.act').textContent = 'Entity not found: ' + c.entity; return; }
      const a = s.attributes, st = s.state, u = a.temperature_unit || '°';
      const min = a.min_temp != null ? a.min_temp : 7, max = a.max_temp != null ? a.max_temp : 35;
      const fr = (v) => Math.min(1, Math.max(0, (v - min) / (max - min)));
      const dual = a.target_temp_low != null && a.target_temp_high != null;
      const tgt = this._drag != null ? this._drag : (this._pend != null ? this._pend : a.temperature);
      q('ha-card').className = (st === 'heat' || st === 'cool' ? st : st === 'off' ? 'off' : '') + ' ' + (a.hvac_action || '');
      q('.track').setAttribute('d', arc(0, 1));
      let f0 = 0, f1 = tgt != null ? fr(tgt) : 0;
      if (dual) { f0 = fr(a.target_temp_low); f1 = fr(a.target_temp_high); } else if (st === 'cool') { f0 = f1; f1 = 1; }
      q('.fill').setAttribute('d', st === 'off' ? '' : arc(f0, f1));
      const kn = q('.knob');
      if (dual || tgt == null || st === 'off') kn.setAttribute('r', 0);
      else { const p = pt(A0 + SWEEP * fr(tgt)); kn.setAttribute('r', 9); kn.setAttribute('cx', p[0]); kn.setAttribute('cy', p[1]); }
      const cu = q('.cur');
      if (a.current_temperature != null) { const p = pt(A0 + SWEEP * fr(a.current_temperature)); cu.setAttribute('cx', p[0]); cu.setAttribute('cy', p[1]); cu.setAttribute('r', 4); } else cu.setAttribute('r', 0);
      q('.act').textContent = ACT[a.hvac_action] || ACT[st] || st;
      q('.big').innerHTML = st === 'off' ? 'Off' : dual ? `${a.target_temp_low}–${a.target_temp_high}<sup>${esc(u)}</sup>` : tgt != null ? `${tgt}<sup>${esc(u)}</sup>` : (a.current_temperature != null ? `${Math.round(a.current_temperature)}<sup>${esc(u)}</sup>` : '–');
      const sub = [];
      if (a.current_temperature != null) sub.push('Currently ' + Math.round(a.current_temperature * 10) / 10 + u);
      if (a.current_humidity != null) sub.push(a.current_humidity + '%');
      q('.sub').textContent = sub.join(' · ');
      q('.pm').classList.toggle('hide', dual || st === 'off' || a.temperature == null);
      q('.dual').classList.toggle('hide', !dual);
      if (dual) { q('.lo').textContent = a.target_temp_low + u; q('.hi').textContent = a.target_temp_high + u; }
      this._set('modes', (a.hvac_modes || []).map((m) => `<button data-m="${m}" class="${m === st ? 'on' : ''}"><ha-icon icon="${(MODE[m] || ['', 'mdi:thermostat'])[1]}"></ha-icon>${(MODE[m] || [m])[0]}</button>`).join(''), q('.modes'));
      const fm = a.fan_modes || [];
      q('.fanh').classList.toggle('hide', !fm.length);
      this._set('fans', fm.map((f) => `<button data-f="${esc(f)}" class="${f === a.fan_mode ? 'on' : ''}">${esc(f)}</button>`).join(''), q('.fans'));
      const pm = a.preset_modes || [];
      q('.preh').classList.toggle('hide', !pm.length);
      this._set('pres', pm.map((p) => `<button data-p="${esc(p)}" class="${p === a.preset_mode ? 'on' : ''}">${esc(p === 'none' ? 'Normal' : p)}</button>`).join(''), q('.pres'));
      const rooms = this._rooms();
      q('.roomh').classList.toggle('hide', !rooms.length);
      this._set('rooms', rooms.map((t) => `<div class="chip"><span>${esc(t[0])}</span><b>${Math.round(t[1])}${esc(t[2])}</b></div>`).join(''), q('.rooms'));
    }
  }
  customElements.define('great-hall-hearth-card', HearthCard);
  window.customCards = window.customCards || [];
  window.customCards.push({type: 'great-hall-hearth-card', name: 'Great Hall: Thermostat', description: 'Dial thermostat with modes, fan, presets and room temperatures'});
})();
