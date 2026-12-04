// ================================================================
// 玄机子 Frontend — 会话登录（R-27）
// 页面不保存长期 key：登录一次换服务端 HttpOnly 会话 cookie。
// 关闭鉴权（BAZI_API_KEY 为空）时本模块完全透明。
// ================================================================

let _overlay = null;
let _pending = null;
let _resolvePending = null;

function _el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
}

function _buildOverlay() {
    const wrap = _el('div', 'auth-overlay');
    wrap.setAttribute('role', 'dialog');
    wrap.setAttribute('aria-modal', 'true');
    wrap.style.cssText = [
        'position:fixed', 'inset:0', 'z-index:9999',
        'background:rgba(15,18,24,.72)', 'display:flex',
        'align-items:center', 'justify-content:center',
    ].join(';');

    const box = _el('div', 'auth-box');
    box.style.cssText = [
        'background:#fff', 'border-radius:12px', 'padding:24px 26px',
        'width:min(360px,90vw)', 'box-shadow:0 18px 48px rgba(0,0,0,.28)',
        'font-family:inherit', 'color:#1f2430',
    ].join(';');

    const title = _el('div', '', '需要登录');
    title.style.cssText = 'font-size:17px;font-weight:600;margin-bottom:6px';

    const hint = _el('div', '', '输入服务鉴权 Key（BAZI_API_KEY）。它只用于换本次会话，不会保存到浏览器。');
    hint.style.cssText = 'font-size:12.5px;color:#5b6472;line-height:1.5;margin-bottom:14px';

    const input = _el('input', 'auth-key');
    input.type = 'password';
    input.autocomplete = 'current-password';
    input.placeholder = '服务鉴权 Key';
    input.style.cssText = [
        'width:100%', 'box-sizing:border-box', 'padding:9px 11px',
        'border:1px solid #cfd6e2', 'border-radius:8px', 'font-size:14px',
    ].join(';');

    const err = _el('div', 'auth-error', '');
    err.style.cssText = 'font-size:12.5px;color:#c0392b;min-height:18px;margin-top:8px';

    const btn = _el('button', 'auth-submit', '登录');
    btn.type = 'button';
    btn.style.cssText = [
        'width:100%', 'margin-top:6px', 'padding:9px 12px', 'border:0',
        'border-radius:8px', 'background:#2f6feb', 'color:#fff',
        'font-size:14px', 'cursor:pointer',
    ].join(';');

    async function submit() {
        const key = input.value.trim();
        if (!key) {
            err.textContent = '请输入 Key';
            return;
        }
        btn.disabled = true;
        err.textContent = '';
        try {
            const r = await fetch('/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ key }),
                credentials: 'same-origin',
            });
            if (r.ok) {
                input.value = '';
                _close(true);
            } else if (r.status === 401) {
                err.textContent = 'Key 无效';
            } else if (r.status === 400) {
                err.textContent = '当前未启用服务鉴权';
            } else {
                err.textContent = '登录失败（HTTP ' + r.status + '）';
            }
        } catch (e) {
            err.textContent = '无法连接服务：' + (e && e.message ? e.message : e);
        } finally {
            btn.disabled = false;
            input.focus();
        }
    }

    btn.addEventListener('click', submit);
    input.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter') submit();
    });

    box.appendChild(title);
    box.appendChild(hint);
    box.appendChild(input);
    box.appendChild(err);
    box.appendChild(btn);
    wrap.appendChild(box);
    return wrap;
}

function _close(ok) {
    if (_overlay && _overlay.parentNode) _overlay.parentNode.removeChild(_overlay);
    _overlay = null;
    _pending = null;
    const resolve = _resolvePending;
    _resolvePending = null;
    if (resolve) resolve(!!ok);
}

export function ensureLogin() {
    if (_pending) return _pending;
    _pending = new Promise(function (resolve) {
        _resolvePending = resolve;
        _overlay = _buildOverlay();
        document.body.appendChild(_overlay);
        const input = _overlay.querySelector('.auth-key');
        if (input) input.focus();
        // 关闭（Esc）= 放弃，调用方按未认证处理
        _overlay.addEventListener('keydown', function (ev) {
            if (ev.key === 'Escape') _close(false);
        });
    });
    return _pending;
}

/**
 * 安装 fetch 拦截：401 时弹登录框，成功后重放一次原请求。
 * 只对同源业务请求生效；登录接口自身不拦截（避免递归）。
 */
export function installAuthFetch() {
    const orig = window.fetch.bind(window);
    window.fetch = async function (input, init) {
        const url = typeof input === 'string' ? input : (input && input.url) || '';
        const opts = Object.assign({ credentials: 'same-origin' }, init || {});
        let res = await orig(input, opts);
        const isAuthCall = url.indexOf('/api/auth/') === 0;
        if (res.status === 401 && !isAuthCall && !opts.__authRetried) {
            const ok = await ensureLogin();
            if (ok) {
                res = await orig(input, Object.assign({}, opts, { __authRetried: true }));
            }
        }
        return res;
    };
}

/** 启动时检查：需要鉴权且当前未认证 → 直接弹登录框。 */
export async function initAuth() {
    installAuthFetch();
    try {
        const r = await fetch('/api/auth/status', { credentials: 'same-origin' });
        if (!r.ok) return;
        const s = await r.json();
        if (s.auth_required && !s.authenticated) await ensureLogin();
    } catch (e) {
        // 状态查询失败不阻断页面：后续业务请求 401 时仍会触发登录
    }
}
