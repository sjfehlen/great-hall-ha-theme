/* Great Hall - Hearth thermostat card (fan-made, not affiliated with Harry Potter / Warner Bros.)
 * Climate card with big temperature, target +/-, mode, fan and preset buttons, humidity, and room temperatures.
 *   type: custom:great-hall-hearth-card
 *   entity: climate.honeywell_thermostat
 * Optional: name, step (default 1), hide_labels: [label ids to skip], exclude: [entity_id patterns for room temps, e.g. "sensor.pirateweather_*"]
 * Room temperatures list non-diagnostic, non-hidden temperature sensors. No network requests. */
(() => {
  if (customElements.get('great-hall-hearth-card')) return;
  const G = 'rgb(var(--gh-gilt, 211,166,37))';
  const CSS = `
:host{display:block}
ha-card{position:relative;overflow:hidden;padding:14px 14px 16px;color:#f1e2b8;font-family:Georgia,'Palatino Linotype',serif;
 background:linear-gradient(90deg,rgba(0,0,0,.45) 0,rgba(0,0,0,.12) 4%,rgba(255,255,255,.05) 5%,transparent 7%),linear-gradient(145deg,#2d1e13,#150d07)!important;
 border:1px solid ${G}!important;border-radius:4px 12px 12px 4px!important;
 box-shadow:inset 0 0 0 4px transparent,inset 0 0 0 5px rgba(211,166,37,.4),4px 6px 16px rgba(0,0,0,.6)!important}
ha-card::after{display:none!important}
ha-card.heat{box-shadow:inset 0 0 0 4px transparent,inset 0 0 0 5px rgba(211,166,37,.4),0 0 22px rgba(255,140,50,.3),4px 6px 16px rgba(0,0,0,.6)!important}
ha-card.cool{box-shadow:inset 0 0 0 4px transparent,inset 0 0 0 5px rgba(211,166,37,.4),0 0 22px rgba(90,170,255,.3),4px 6px 16px rgba(0,0,0,.6)!important}
.top{display:flex;align-items:center;gap:12px}
.flame{--mdc-icon-size:44px;color:${G};width:56px;height:56px;display:flex;align-items:center;justify-content:center;border:1px solid rgba(211,166,37,.5);border-radius:8px;background:rgba(0,0,0,.25);flex:none}
.heating .flame{color:#ff9a3c;border-color:#ff9a3c;animation:fl 1.4s ease-in-out infinite}
.cooling .flame{color:#6cb8ff;border-color:#6cb8ff;animation:fl 2.2s ease-in-out infinite}
@keyframes fl{50%{box-shadow:0 0 16px currentColor}}
@media (prefers-reduced-motion:reduce){.flame{animation-duration:6s!important}}
.id{flex:1;min-width:0}.name{font-size:1.35em;font-variant:small-caps;letter-spacing:.06em;color:${G}}.state{opacity:.85;font-style:italic}
.now{text-align:right;line-height:1}.now b{font-size:2.4em;font-weight:normal;color:#fff}.now small{display:block;opacity:.75;font-size:.85em;margin-top:4px}
.set{display:flex;align-items:center;justify-content:center;gap:14px;margin:14px 0 4px}
.set.hide{display:none}
.set button{width:56px;min-height:56px;font-size:1.6em}.set .val{min-width:110px;text-align:center}.set .val b{display:block;font-size:2em;font-weight:normal;color:${G}}.set .val small{opacity:.7;font-style:italic}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(90px,1fr));gap:8px;margin-top:10px}
button{font:inherit;color:#f1e2b8;background:rgba(0,0,0,.28);border:1px solid rgba(211,166,37,.55);border-radius:8px;min-height:46px;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:6px;padding:6px 10px;--mdc-icon-size:22px}
button:hover{background:rgba(211,166,37,.18)}button:active{transform:translateY(1px)}
button.on{background:rgba(211,166,37,.32);border-color:${G};color:#fff}button ha-icon{color:${G}}
.sect{margin:14px 0 6px;font-variant:small-caps;letter-spacing:.08em;color:${G};border-bottom:1px solid rgba(211,166,37,.3);padding-bottom:3px}
.chips{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px}
.chip{display:flex;justify-content:space-between;gap:8px;padding:8px 10px;border:1px solid rgba(211,166,37,.3);border-radius:8px;background:rgba(0,0,0,.2)}
.chip b{font-weight:normal;color:${G}}.hide{display:none}`;
  const ACT = {heating: 'Feeding the fire', cooling: 'Summoning the frost', idle: 'Resting', off: 'Hearth is cold', fan: 'Circulating air', drying: 'Drying', defrosting: 'Defrosting'};
  const MODE = {off: ['Off', 'mdi:power'], heat: ['Incendio', 'mdi:fire'], cool: ['Glacius', 'mdi:snowflake'], heat_cool: ['Both', 'mdi:sun-snowflake-variant'], auto: ['Auto', 'mdi:thermostat-auto'], dry: ['Dry', 'mdi:water-percent'], fan_only: ['Fan', 'mdi:fan']};
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const rx = (p) => new RegExp('^' + p.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*') + '$');
  class HearthCard extends HTMLElement {
    setConfig(c) {
      this._c = Object.assign({entity: 'climate.honeywell_thermostat', name: 'The Hearth', step: 1, hide_labels: ['hide_in_the_great_hall', 'stuga_hidden'], exclude: ['sensor.pirateweather_*']}, c);
      this._sig = {}; this._ex = this._c.exclude.map(rx);
    }
    getCardSize() { return 6; }
    static getStubConfig() { return {entity: 'climate.honeywell_thermostat'}; }
    set hass(h) { this._h = h; if (!this._built) this._build(); this._update(); }
    _build() {
      this._built = true;
      const r = this.shadowRoot || this.attachShadow({mode: 'open'});
      r.innerHTML = `<style>${CSS}</style><ha-card><div class="top"><div class="flame"><ha-icon icon="mdi:fire"></ha-icon></div>
<div class="id"><div class="name"></div><div class="state"></div></div><div class="now"><b></b><small></small></div></div>
<div class="set single"><button data-d="-1">−</button><div class="val"><b></b><small>target</small></div><button data-d="1">+</button></div>
<div class="set dual hide"><div class="val"><small>low</small><b class="lo"></b><div><button data-k="low" data-d="-1">−</button> <button data-k="low" data-d="1">+</button></div></div>
<div class="val"><small>high</small><b class="hi"></b><div><button data-k="high" data-d="-1">−</button> <button data-k="high" data-d="1">+</button></div></div></div>
<div class="row modes"></div>
<div class="sect fanh">Circulation</div><div class="row fans"></div>
<div class="sect preh">Presets</div><div class="row pres"></div>
<div class="sect roomh">Rooms</div><div class="chips rooms"></div></ha-card>`;
      r.addEventListener('click', (e) => {
        const b = e.target.closest('button');
        if (!b) return;
        const h = this._h, ent = this._c.entity, a = h.states[ent].attributes, st = this._c.step;
        if (b.dataset.m) h.callService('climate', 'set_hvac_mode', {entity_id: ent, hvac_mode: b.dataset.m});
        else if (b.dataset.f) h.callService('climate', 'set_fan_mode', {entity_id: ent, fan_mode: b.dataset.f});
        else if (b.dataset.p) h.callService('climate', 'set_preset_mode', {entity_id: ent, preset_mode: b.dataset.p});
        else if (b.dataset.d) {
          const d = Number(b.dataset.d) * st;
          if (b.dataset.k) {
            const lo = a.target_temp_low + (b.dataset.k === 'low' ? d : 0), hi = a.target_temp_high + (b.dataset.k === 'high' ? d : 0);
            h.callService('climate', 'set_temperature', {entity_id: ent, target_temp_low: lo, target_temp_high: hi});
          } else h.callService('climate', 'set_temperature', {entity_id: ent, temperature: Math.min(a.max_temp, Math.max(a.min_temp, a.temperature + d))});
        }
      });
    }
    _set(k, html, el) { if (this._sig[k] !== html) { this._sig[k] = html; el.innerHTML = html; } }
    _skip(id) {
      if (this._ex.some((x) => x.test(id))) return true;
      const reg = this._h.entities && this._h.entities[id];
      return !!(reg && (reg.hidden || reg.entity_category || (reg.labels || []).some((l) => this._c.hide_labels.includes(l))));
    }
    _update() {
      const h = this._h, c = this._c, r = this.shadowRoot, s = h.states[c.entity], q = (x) => r.querySelector(x);
      if (!s) { q('.name').textContent = c.name; q('.state').textContent = 'Entity not found: ' + c.entity; return; }
      const a = s.attributes, st = s.state, u = a.temperature_unit || '°';
      q('ha-card').className = st === 'heat' || st === 'cool' ? st : '';
      q('.top').className = 'top ' + (a.hvac_action || '');
      q('.name').textContent = c.name;
      q('.state').textContent = ACT[a.hvac_action] || ACT[st] || st;
      q('.now b').textContent = a.current_temperature !== undefined ? Math.round(a.current_temperature) + '°' : '–';
      q('.now small').textContent = a.current_humidity !== undefined ? a.current_humidity + '% humidity' : '';
      q('.flame ha-icon').setAttribute('icon', st === 'cool' ? 'mdi:snowflake' : st === 'heat_cool' ? 'mdi:sun-snowflake-variant' : st === 'off' ? 'mdi:fire-off' : 'mdi:fire');
      const dual = a.target_temp_low != null && a.target_temp_high != null;
      q('.single').classList.toggle('hide', dual || st === 'off' || a.temperature == null);
      q('.dual').classList.toggle('hide', !dual);
      q('.single .val b').textContent = a.temperature != null ? a.temperature + u : '';
      if (dual) { q('.lo').textContent = a.target_temp_low + u; q('.hi').textContent = a.target_temp_high + u; }
      this._set('modes', (a.hvac_modes || []).map((m) => `<button data-m="${m}" class="${m === st ? 'on' : ''}"><ha-icon icon="${(MODE[m] || ['', 'mdi:thermostat'])[1]}"></ha-icon>${(MODE[m] || [m])[0]}</button>`).join(''), q('.modes'));
      const fm = a.fan_modes || [];
      q('.fanh').classList.toggle('hide', !fm.length);
      this._set('fans', fm.map((f) => `<button data-f="${esc(f)}" class="${f === a.fan_mode ? 'on' : ''}">${esc(f)}</button>`).join(''), q('.fans'));
      const pm = a.preset_modes || [];
      q('.preh').classList.toggle('hide', !pm.length);
      this._set('pres', pm.map((p) => `<button data-p="${esc(p)}" class="${p === a.preset_mode ? 'on' : ''}">${esc(p === 'none' ? 'Normal' : p)}</button>`).join(''), q('.pres'));
      const temps = Object.keys(h.states).filter((id) => id.startsWith('sensor.') && h.states[id].attributes.device_class === 'temperature' && !isNaN(Number(h.states[id].state)) && !this._skip(id))
        .map((id) => h.states[id]).sort((x, y) => (x.attributes.friendly_name || '').localeCompare(y.attributes.friendly_name || ''));
      q('.roomh').classList.toggle('hide', !temps.length);
      this._set('rooms', temps.map((t) => `<div class="chip"><span>${esc((t.attributes.friendly_name || t.entity_id).replace(/ ?temperature$/i, ''))}</span><b>${Math.round(Number(t.state))}${esc(t.attributes.unit_of_measurement || '°')}</b></div>`).join(''), q('.rooms'));
    }
  }
  customElements.define('great-hall-hearth-card', HearthCard);
  window.customCards = window.customCards || [];
  window.customCards.push({type: 'great-hall-hearth-card', name: 'Great Hall: Hearth', description: 'Thermostat card with modes, fan, presets and room temperatures'});
})();
