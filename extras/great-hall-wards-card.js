/* Great Hall - Wards security card (fan-made, not affiliated with Harry Potter / Warner Bros.)
 * Alarm panel with arm/disarm, live doors, windows and motion, and who is home.
 *   type: custom:great-hall-wards-card
 *   entity: alarm_control_panel.alarmo
 * Optional: name, code (sent with arm/disarm if your panel needs one), hide_labels: [list of label ids to skip]
 * Entities that are hidden, diagnostic/config, or carry a hide label are skipped. No network requests. */
(() => {
  if (customElements.get('great-hall-wards-card')) return;
  const G = 'rgb(var(--gh-gilt, 211,166,37))';
  const CSS = `
:host{display:block}
ha-card{position:relative;overflow:hidden;padding:14px 14px 16px;color:#f1e2b8;font-family:Georgia,'Palatino Linotype',serif;
 background:linear-gradient(90deg,rgba(0,0,0,.45) 0,rgba(0,0,0,.12) 4%,rgba(255,255,255,.05) 5%,transparent 7%),linear-gradient(145deg,#2d1e13,#150d07)!important;
 border:1px solid ${G}!important;border-radius:4px 12px 12px 4px!important;
 box-shadow:inset 0 0 0 4px transparent,inset 0 0 0 5px rgba(211,166,37,.4),4px 6px 16px rgba(0,0,0,.6)!important}
ha-card::after{display:none!important}
.top{display:flex;align-items:center;gap:12px}
.shield{--mdc-icon-size:44px;color:${G};width:56px;height:56px;display:flex;align-items:center;justify-content:center;border:1px solid rgba(211,166,37,.5);border-radius:8px;background:rgba(0,0,0,.25);flex:none}
.armed_home .shield,.armed_away .shield,.armed_night .shield{color:#7fd69a;border-color:#7fd69a}
.pending .shield,.arming .shield{color:#ffb74d;border-color:#ffb74d;animation:pulse 1s ease-in-out infinite}
.triggered .shield{color:#ff6b5a;border-color:#ff6b5a;animation:pulse .5s ease-in-out infinite}
@keyframes pulse{50%{box-shadow:0 0 16px currentColor}}
@media (prefers-reduced-motion:reduce){.shield{animation-duration:4s!important}}
.id{flex:1;min-width:0}.name{font-size:1.35em;font-variant:small-caps;letter-spacing:.06em;color:${G}}.state{opacity:.85;font-style:italic}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(90px,1fr));gap:8px;margin-top:12px}
button{font:inherit;color:#f1e2b8;background:rgba(0,0,0,.28);border:1px solid rgba(211,166,37,.55);border-radius:8px;min-height:46px;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:6px;padding:6px 10px;--mdc-icon-size:22px}
button:hover{background:rgba(211,166,37,.18)}button:active{transform:translateY(1px)}
button.on{background:rgba(211,166,37,.32);border-color:${G};color:#fff}button ha-icon{color:${G}}
.sect{margin:14px 0 6px;font-variant:small-caps;letter-spacing:.08em;color:${G};border-bottom:1px solid rgba(211,166,37,.3);padding-bottom:3px}
.chips{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px}
.chip{display:flex;align-items:center;gap:8px;padding:8px 10px;border:1px solid rgba(211,166,37,.3);border-radius:8px;background:rgba(0,0,0,.2);--mdc-icon-size:20px;min-height:24px}
.chip small{display:block;opacity:.7;font-style:italic}.chip ha-icon{color:${G}}
.chip.open{border-color:#ffb74d}.chip.open ha-icon{color:#ffb74d}.chip.away{opacity:.55}
.last{margin-top:10px;opacity:.8;font-style:italic;font-size:.92em}.hide{display:none}`;
  const STATE = {disarmed: 'The wards are down', armed_home: 'Wards raised: home', armed_away: 'Wards raised: away', armed_night: 'Wards raised: night',
    arming: 'Raising the wards', pending: 'Speak the word, quickly', triggered: 'Intruder!', disarming: 'Lowering the wards', unavailable: 'Out of reach', unknown: 'Unknown'};
  const ICON = {disarmed: 'mdi:shield-off-outline', armed_home: 'mdi:shield-home', armed_away: 'mdi:shield-lock', armed_night: 'mdi:shield-moon', triggered: 'mdi:shield-alert', pending: 'mdi:shield-alert-outline', arming: 'mdi:shield-sync-outline'};
  const MODES = [[1, 'arm_home', 'Home', 'mdi:shield-home'], [2, 'arm_away', 'Away', 'mdi:shield-lock'], [4, 'arm_night', 'Night', 'mdi:shield-moon']];
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  class WardsCard extends HTMLElement {
    setConfig(c) { this._c = Object.assign({entity: 'alarm_control_panel.alarmo', name: 'The Wards', hide_labels: ['hide_in_the_great_hall', 'stuga_hidden']}, c); this._sig = {}; }
    getCardSize() { return 6; }
    static getStubConfig() { return {entity: 'alarm_control_panel.alarmo'}; }
    set hass(h) { this._h = h; if (!this._built) this._build(); this._update(); }
    _build() {
      this._built = true;
      const r = this.shadowRoot || this.attachShadow({mode: 'open'});
      r.innerHTML = `<style>${CSS}</style><ha-card><div class="top"><div class="shield"><ha-icon icon="mdi:shield-off-outline"></ha-icon></div>
<div class="id"><div class="name"></div><div class="state"></div></div></div>
<div class="row modes"></div>
<div class="sect doorh">Alohomora · doors &amp; windows</div><div class="chips doors"></div>
<div class="sect movh">Revelio · motion</div><div class="chips mov"></div>
<div class="sect peeph">Homenum Revelio · who is home</div><div class="chips people"></div>
<div class="last"></div></ha-card>`;
      r.addEventListener('click', (e) => {
        const b = e.target.closest('button[data-svc]');
        if (!b) return;
        const d = {entity_id: this._c.entity};
        if (this._c.code) d.code = this._c.code;
        this._h.callService('alarm_control_panel', b.dataset.svc, d);
      });
    }
    _set(k, html, el) { if (this._sig[k] !== html) { this._sig[k] = html; el.innerHTML = html; } }
    _skip(id) {
      const reg = this._h.entities && this._h.entities[id];
      if (!reg) return false;
      return !!(reg.hidden || reg.entity_category || (reg.labels || []).some((l) => this._c.hide_labels.includes(l)));
    }
    _list(cls, test) {
      const h = this._h;
      return Object.keys(h.states).filter((id) => id.startsWith('binary_sensor.') && test(h.states[id].attributes.device_class) && h.states[id].state !== 'unavailable' && !this._skip(id))
        .map((id) => h.states[id]).sort((a, b) => (a.attributes.friendly_name || '').localeCompare(b.attributes.friendly_name || ''));
    }
    _update() {
      const h = this._h, c = this._c, r = this.shadowRoot, s = h.states[c.entity], q = (x) => r.querySelector(x);
      if (!s) { q('.name').textContent = c.name; q('.state').textContent = 'Entity not found: ' + c.entity; return; }
      const a = s.attributes, st = s.state;
      q('ha-card').className = st;
      q('.name').textContent = c.name;
      q('.state').textContent = (STATE[st] || st) + (a.changed_by ? ' · by ' + a.changed_by : '');
      q('.shield ha-icon').setAttribute('icon', ICON[st] || 'mdi:shield-outline');
      const f = a.supported_features || 0;
      const modes = MODES.filter((m) => f & m[0]).map((m) => `<button data-svc="alarm_${m[1]}" class="${st === 'armed_' + m[1].slice(4) ? 'on' : ''}"><ha-icon icon="${m[3]}"></ha-icon>${m[2]}</button>`);
      modes.push(`<button data-svc="alarm_disarm" class="${st === 'disarmed' ? 'on' : ''}"><ha-icon icon="mdi:shield-off-outline"></ha-icon>Disarm</button>`);
      this._set('modes', modes.join(''), q('.modes'));
      const doors = this._list('d', (dc) => dc === 'door' || dc === 'window' || dc === 'opening' || dc === 'garage_door');
      q('.doorh').classList.toggle('hide', !doors.length);
      this._set('doors', doors.map((d) => { const on = d.state === 'on'; return `<div class="chip ${on ? 'open' : ''}"><ha-icon icon="${on ? 'mdi:door-open' : 'mdi:door-closed'}"></ha-icon><div>${esc(d.attributes.friendly_name || d.entity_id)}<small>${on ? 'Open' : 'Closed'}</small></div></div>`; }).join(''), q('.doors'));
      const mov = this._list('m', (dc) => dc === 'motion' || dc === 'occupancy' || dc === 'presence');
      q('.movh').classList.toggle('hide', !mov.length);
      this._set('mov', mov.map((d) => { const on = d.state === 'on'; return `<div class="chip ${on ? 'open' : ''}"><ha-icon icon="${on ? 'mdi:motion-sensor' : 'mdi:motion-sensor-off'}"></ha-icon><div>${esc(d.attributes.friendly_name || d.entity_id)}<small>${on ? 'Movement' : 'Still'}</small></div></div>`; }).join(''), q('.mov'));
      const ppl = Object.keys(h.states).filter((id) => id.startsWith('person.')).map((id) => h.states[id]);
      q('.peeph').classList.toggle('hide', !ppl.length);
      this._set('people', ppl.map((p) => { const home = p.state === 'home'; return `<div class="chip ${home ? '' : 'away'}"><ha-icon icon="${home ? 'mdi:home-account' : 'mdi:walk'}"></ha-icon><div>${esc(p.attributes.friendly_name || p.entity_id)}<small>${home ? 'At home' : esc(p.state === 'not_home' ? 'Away' : p.state)}</small></div></div>`; }).join(''), q('.people'));
      const lt = a.last_triggered ? new Date(a.last_triggered) : null;
      q('.last').textContent = lt && !isNaN(lt) ? 'Last alarm: ' + lt.toLocaleString() : '';
    }
  }
  customElements.define('great-hall-wards-card', WardsCard);
  window.customCards = window.customCards || [];
  window.customCards.push({type: 'great-hall-wards-card', name: 'Great Hall: Wards', description: 'Alarm panel with live doors, motion and people'});
})();
