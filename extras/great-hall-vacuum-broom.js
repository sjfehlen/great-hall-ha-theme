// Great Hall: swaps the robot in the vacuum more-info dialog for a sweeping broom.
// Load as a dashboard resource (type: module). No external requests.
// With "reduce motion" on, the sweep still runs but much slower and gentler.
// Wraps the illustration element when HA registers it and adds styles to its shadow root,
// so it does not depend on card-mod or on how deep the element sits in the dialog.
(() => {
  const TAG = "ha-state-control-vacuum-status";
  const BROOM =
    "M19.36,2.72L20.78,4.14L15.06,9.85C16.13,11.39 16.28,13.24 15.38,14.44L9.06,8.12C10.26,7.22 12.11,7.37 13.65,8.44L19.36,2.72M5.93,17.57C3.92,15.56 2.69,13.16 2.35,10.92L7.23,8.83L14.67,16.27L12.58,21.15C10.34,20.81 7.94,19.58 5.93,17.57Z";
  const MASK = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='${BROOM}'/%3E%3C/svg%3E")`;
  const CSS = `
    .vacuum-body-rotate, .particles { display: none; }
    .container::before {
      content: "";
      position: absolute;
      z-index: 1;
      left: 50%; top: 50%;
      width: 104px; height: 104px;
      margin: -52px 0 0 -52px;
      transform-origin: 78% 18%;
      background: var(--gh-broom-color, rgb(var(--gh-gilt, 211, 166, 37)));
      -webkit-mask: ${MASK} center / contain no-repeat;
      mask: ${MASK} center / contain no-repeat;
      filter: drop-shadow(0 2px 3px rgba(0, 0, 0, .35));
      transition: translate .6s ease, rotate .6s ease, opacity .4s ease, background .4s ease;
    }
    .docked::before { rotate: 12deg; translate: 0 10px; opacity: .8; }
    .idle::before, .paused::before { rotate: 0deg; opacity: .65; }
    .cleaning::before {
      animation: gh-wander 14s ease-in-out infinite, gh-sweep .7s ease-in-out infinite alternate;
    }
    .returning::before {
      animation: gh-return 3s ease-in-out infinite, gh-sweep 1.6s ease-in-out infinite alternate;
    }
    .error::before {
      background: var(--error-color, #c0392b);
      animation: gh-sweep .35s ease-in-out infinite alternate;
    }
    @keyframes gh-wander {
      0%, 100% { translate: -24px 14px; }
      20% { translate: 4px 22px; }
      40% { translate: 26px 6px; }
      60% { translate: 12px -20px; }
      80% { translate: -20px -14px; }
    }
    @keyframes gh-return {
      0%, 100% { translate: 0 0; }
      50% { translate: 0 18px; }
    }
    @keyframes gh-sweep {
      from { rotate: -14deg; }
      to { rotate: 14deg; }
    }
    @media (prefers-reduced-motion: reduce) {
      .cleaning::before { animation: gh-wander 40s ease-in-out infinite, gh-sweep 3s ease-in-out infinite alternate; }
      .returning::before, .error::before { animation: gh-sweep 3s ease-in-out infinite alternate; }
    }
  `;
  let sheet;
  try { sheet = new CSSStyleSheet(); sheet.replaceSync(CSS); } catch (e) { sheet = null; }
  const patch = (Base) =>
    class extends Base {
      createRenderRoot() {
        const root = super.createRenderRoot();
        if (sheet) {
          root.adoptedStyleSheets = [...root.adoptedStyleSheets, sheet];
        } else {
          const s = document.createElement("style");
          s.textContent = CSS;
          root.appendChild(s);
        }
        return root;
      }
    };
  const define = customElements.define.bind(customElements);
  customElements.define = function (name, ctor, options) {
    return define(name, name === TAG ? patch(ctor) : ctor, options);
  };
})();
