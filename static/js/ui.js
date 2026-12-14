// ================================================================
// 玄机子 Frontend — UI 交互
// ReportTabs / addChatMsg / refreshPanel / switchMingzhu / deleteMingzhu / showModal
// ================================================================

import { MingzhuManager, PersistenceSync, ChatHistory, ReportArchive, CorrectionManager } from './state.js';
import { API } from './api.js';
import { renderMarkdown, _escHtml, _plainText, stripMachineJson } from './markdown.js';
import { renderBaziTable, hasValidFourPillars } from './render-bazi.js';
import { renderZiweiTable, renderFullChart } from './render-ziwei.js';
import { renderLifeChartTimeline } from './timeline.js';
export { _escHtml };

// ── ReportTabs ──
export const ReportTabs = {
    _cache: {},
    _active: 'overview',
    _currentChart: null,

    init(chartId) {
        this._currentChart = chartId || null;
        if (chartId && !this._cache[chartId]) {
            this._cache[chartId] = {};
        }
        this._active = 'overview';
        this._renderTabs();
        var store = this._getStore();
        var content = store['overview'] || '';
        var el = document.getElementById('report-content');
        var statusEl = document.getElementById('report-status');
        if (content) {
            if (el) el.innerHTML = renderMarkdown(content);
            if (statusEl) { statusEl.className = 'report-status done'; statusEl.textContent = '✓ 已加载'; }
            var pdfBtn = document.getElementById('report-pdf-btn');
            if (pdfBtn) pdfBtn.classList.remove('hidden');
            var verBtn = document.getElementById('report-version-btn');
            if (verBtn) verBtn.classList.remove('hidden');
        } else {
            if (el) el.innerHTML = '<p class="report-placeholder">输入出生信息后，报告将在此显示</p>';
            if (statusEl) { statusEl.className = 'report-status'; statusEl.textContent = ''; }
            document.getElementById('report-pdf-btn').classList.add('hidden');
        }
    },

    _getStore() {
        if (!this._currentChart) return {};
        if (!this._cache[this._currentChart]) this._cache[this._currentChart] = {};
        return this._cache[this._currentChart];
    },

    _renderTabs() {
        var container = document.getElementById('report-tabs');
        var correctEl = document.getElementById('correct-count');
        var store = this._getStore();
        container.innerHTML = '';
        var tabNames = {
            'overview': '总览',
            'deep_report': '深度报告',
            'sihechu': '四合出',
            'wealth': '财运',
            'marriage': '感情',
            'career': '事业',
            'hehun': '合婚',
            'name': '取名',
            'health': '健康',
            'zeri': '择日',
            'liunian': '流年',
            'visualization': '图表',
        };
        function _tabLabel(tabId) {
            var numSuffix = '';
            var base = tabId;
            var m = tabId.match(/^(.+)_(\d+)$/);
            if (m) { base = m[1]; numSuffix = ' ' + _numCircle(parseInt(m[2])); }
            var label = tabNames[base] || base;
            return label + numSuffix;
        }
        function _numCircle(n) {
            var circles = ['①','②','③','④','⑤','⑥','⑦','⑧','⑨','⑩','⑪','⑫','⑬','⑭','⑮'];
            return circles[n - 1] || '(' + n + ')';
        }
        ReportTabs._tabNames = tabNames;
        ReportTabs._tabLabel = _tabLabel;
        ReportTabs._numCircle = _numCircle;
        var displayTabs = {};
        if (store['overview'] !== undefined || true) displayTabs['overview'] = _tabLabel('overview');
        if (ReportTabs._currentChart) displayTabs['visualization'] = _tabLabel('visualization');
        for (var tid in store) {
            if (tid === 'overview' || tid === 'visualization') continue;
            if (store[tid] !== undefined) displayTabs[tid] = _tabLabel(tid);
        }
        for (var tabId in displayTabs) {
            var span = document.createElement('span');
            span.className = 'report-tab' + (tabId === this._active ? ' active' : '');
            span.dataset.tab = tabId;
            span.setAttribute('role', 'tab');
            span.setAttribute('aria-selected', tabId === this._active ? 'true' : 'false');
            span.textContent = displayTabs[tabId];
            span.onclick = function(tid) { return function() { ReportTabs.switchTo(tid); }; }(tabId);
            container.appendChild(span);
        }
        if (correctEl) container.appendChild(correctEl);
    },

    set(tabId, content) {
        var store = this._getStore();
        store[tabId] = content;
        this._renderTabs();
    },

    switchTo(tabId) {
        var timelineEl = document.getElementById('life-timeline-container');
        if (tabId !== 'visualization' && timelineEl && typeof timelineEl._timelineCleanup === 'function') {
            try { timelineEl._timelineCleanup(); } catch (e) {}
        }
        this._active = tabId;
        this._renderTabs();
        if (tabId === 'visualization') {
            this._renderVisualization();
            return;
        }
        var store = this._getStore();
        var content = store[tabId];
        if (content === undefined) {
            for (var tid in store) {
                if (tid === 'visualization') continue;
                if (typeof store[tid] === 'string' && store[tid] !== undefined) {
                    content = store[tid];
                    this._active = tid;
                    this._renderTabs();
                    break;
                }
            }
        }
        var reportEl = document.getElementById('report-content');
        if (typeof content === 'string' && content !== '') {
            if (reportEl) reportEl.innerHTML = renderMarkdown(content);
            var pdfBtn = document.getElementById('report-pdf-btn');
            if (pdfBtn) pdfBtn.classList.remove('hidden');
            var verBtn = document.getElementById('report-version-btn');
            if (verBtn) verBtn.classList.remove('hidden');
        } else if (reportEl) {
            reportEl.innerHTML = '<p class="report-placeholder">输入出生信息后，报告将在此显示</p>';
        }
    },

    _renderVisualization() {
        var el = document.getElementById('report-content');
        var cur = MingzhuManager.getCurrent();
        if (!cur) { el.innerHTML = '<p class="report-placeholder">请先添加命主</p>'; return; }
        el.innerHTML = '<div id="life-timeline-container" class="life-timeline-container"></div>';
        renderLifeChartTimeline(document.getElementById('life-timeline-container'), cur.chart_id);
    },

    async _fetchAndRenderVisualization() {
        var el = document.getElementById('report-content');
        el.innerHTML = '<p class="report-placeholder">加载图表数据…</p>';
        var cur = MingzhuManager.getCurrent();
        if (!cur) { el.innerHTML = '<p class="report-placeholder">请先添加命主</p>'; return; }
        try {
            var r = await fetch(API + '/charts/' + cur.chart_id + '/visualization');
            if (!r.ok) throw new Error('图表数据加载失败');
            var data = await r.json();
            this.set('visualization', data);
            this._renderVisualization();
        } catch (e) {
            el.innerHTML = '<p class="report-placeholder">' + _escHtml(e.message) + '</p>';
        }
    },

    getActive() {
        return this._active;
    }
};

// ── Chat & Panel UI ──
export function addChatMsg(role, text, tool) {
    const c = document.getElementById('chat-messages');
    const w = c.querySelector('.chat-welcome'); if (w) w.remove();
    const d = document.createElement('div');
    d.className = 'chat-msg ' + (role==='user'?'user':role==='system'?'system':'agent');
    const rawText = role==='user' ? text : (stripMachineJson(_plainText(text)) || '分析完成，请查看右侧报告。');
    const safeText = _escHtml(rawText);
    d.innerHTML = '<div class="sender">' + _escHtml(role==='user'?'您':role==='system'?'系统':'玄机子') + (tool?' <span class="tool-tag">🔧 '+_escHtml(tool)+'</span>':'') + '</div><div class="bubble">' + safeText + '</div>';
    c.appendChild(d);
    const cur = MingzhuManager.getCurrent();
    if (cur && role !== 'system') { ChatHistory.append(cur.chart_id, role, text, tool); }
    if (c.scrollHeight - c.scrollTop - c.clientHeight < 50) c.scrollTop = c.scrollHeight;
    return d;
}

function _formatBirthDisplay(raw) {
    if (!raw) return '出生时间未详';
    var s = String(raw).trim();
    var m = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})\s+(\d{0,2}):(\d{1,2})$/);
    if (m) {
        var hh = m[4] === '' ? '00' : m[4].padStart(2, '0');
        return m[1] + '-' + m[2].padStart(2, '0') + '-' + m[3].padStart(2, '0') + ' ' + hh + ':' + m[5].padStart(2, '0');
    }
    if (/^--/.test(s)) return '出生时间未详';
    return s;
}

export function refreshPanel() {
    const list = MingzhuManager.getAll(), cur = MingzhuManager.getCurrent();
    document.getElementById('mingzhu-count').textContent = '共 ' + list.length + ' 份命盘';
    const container = document.getElementById('mingzhu-list');
    if (list.length === 0) { container.innerHTML = '<div class="mingzhu-empty">点击右上角 ＋ 添加首位命主</div>'; return; }
    container.innerHTML = list.map(m => {
        const dmBadge = m.day_master ? '<span class="pattern">' + _escHtml(m.day_master) + '</span>' : '';
        return '<div class="mingzhu-card' + (m.chart_id===cur?.chart_id?' active':'') + '" data-chart-id="' + _escHtml(m.chart_id) + '">' +
            '<span class="mingzhu-edit" data-edit-id="' + _escHtml(m.chart_id) + '" title="编辑命主资料">✎</span>' +
            '<span class="mingzhu-delete" data-delete-id="' + _escHtml(m.chart_id) + '" title="删除命盘">×</span>' +
            '<div class="card-top"><div class="name">' + _escHtml(m.name) + '</div>' + dmBadge + '</div>' +
            '<div class="info">' + _escHtml(_formatBirthDisplay(m.birth)) + '</div></div>';
    }).join('') + '<div class="add-card" id="add-mingzhu-card-btn">＋ 新增命主</div>';
    // Bind event listeners (ES modules — no global onclick)
    container.querySelectorAll('.mingzhu-card').forEach(function(card) {
        card.addEventListener('click', function() { switchMingzhu(card.dataset.chartId); });
    });
    container.querySelectorAll('.mingzhu-edit').forEach(function(btn) {
        btn.addEventListener('click', function(e) { e.stopPropagation(); showEditModal(btn.dataset.editId); });
    });
    container.querySelectorAll('.mingzhu-delete').forEach(function(btn) {
        btn.addEventListener('click', function(e) { e.stopPropagation(); deleteMingzhu(btn.dataset.deleteId); });
    });
    var addBtn = document.getElementById('add-mingzhu-card-btn');
    if (addBtn) addBtn.addEventListener('click', showModal);
    document.getElementById('current-mingzhu-label').textContent = cur ? cur.name : '';
    ['hehun-p1','hehun-p2'].forEach(id => { const s=document.getElementById(id); if(s) s.innerHTML = list.map(m=>'<option value="'+_escHtml(m.chart_id)+'">'+_escHtml(m.name + (m.birth ? '（' + String(m.birth).split(' ')[0] + '）' : ''))+'</option>').join(''); });
}

export function switchMingzhu(chartId) {
    // v1.1 项 1：切换命主时自动中止仍在进行的流式生成
    if (window._activeChatAbort) {
        try { window._activeChatAbort(); } catch (e) {}
        window._activeChatAbort = null;
    }
    if (CorrectionManager.isCorrecting()) {
        CorrectionManager.endCorrection();
    }
    MingzhuManager.setCurrent(chartId); refreshPanel();
    var mz = MingzhuManager.getAll().find(function(x) { return x.chart_id === chartId; });
    var chatContainer = document.getElementById('chat-messages');
    chatContainer.innerHTML = '<div class="chat-welcome"><p>正在加载 <b>' + _escHtml(mz ? mz.name : '命主') + '</b> 的数据…</p></div>';
    ReportTabs.init(chartId);

    // Parallel fetch: chat history + reports
    if (mz && chartId) {
        Promise.allSettled([
            PersistenceSync.loadChatHistory(chartId).then(function(serverMsgs) {
                if (serverMsgs && serverMsgs.length > 0) {
                    localStorage.setItem('bazi_chat_' + chartId, JSON.stringify(serverMsgs));
                }
                ChatHistory.restore(chartId, addChatMsg);
            }),
            PersistenceSync.loadReports(chartId).then(function(reports) {
                if (reports && Object.keys(reports).length > 0) {
                    ReportTabs._cache[chartId] = Object.assign(
                        ReportTabs._cache[chartId] || {}, reports
                    );
                    ReportTabs._renderTabs();
                }
                var store = ReportTabs._getStore();
                var firstTab = 'overview';
                for (var tid in store) {
                    if (tid !== 'overview' && store[tid] !== undefined) { firstTab = tid; break; }
                }
                ReportTabs.switchTo(firstTab);
                var correctBtn = document.getElementById('correct-btn');
                if (correctBtn) {
                    var hasContent = false;
                    for (var tid2 in store) {
                        if (store[tid2] !== undefined) { hasContent = true; break; }
                    }
                    correctBtn.style.display = hasContent ? 'inline-flex' : 'none';
                }
            }),
            PersistenceSync.loadReportArchives(chartId).then(function(byTab) {
                ReportArchive.hydrate(chartId, byTab);
            })
        ]).catch(function() {});
    } else {
        ChatHistory.restore(chartId, addChatMsg);
        var store = ReportTabs._getStore();
        var firstTab = 'overview';
        for (var tid in store) {
            if (tid !== 'overview' && store[tid] !== undefined) { firstTab = tid; break; }
        }
        ReportTabs.switchTo(firstTab);
    }

    document.getElementById('bazi-table').innerHTML = '<p style="text-align:center;color:var(--text-tertiary);padding:20px">加载中…</p>';
    document.getElementById('ziwei-table').innerHTML = '';

    if (mz && hasValidFourPillars(mz._chart)) {
        renderFullChart(mz._chart);
        return;
    }

    fetch(API + '/chart/' + chartId).then(r => r.json()).then(c => {
        if (hasValidFourPillars(c)) {
            if (mz) { mz._chart = c; MingzhuManager.save(mz); }
            renderFullChart(c);
        } else {
            return Promise.reject(new Error('empty'));
        }
    }).catch(function() {
        fetch(API + '/charts/' + chartId + '/data').then(function(r2) { return r2.json(); }).then(function(full) {
            if (full && hasValidFourPillars(full.chart_data)) {
                if (mz) { mz._chart = full.chart_data; MingzhuManager.save(mz); }
                renderFullChart(full.chart_data);
            } else {
                renderBaziTable(full ? full.chart_data : null);
            }
        }).catch(function() {
            renderBaziTable(null);
        });
    });
}

export function deleteMingzhu(chartId) {
    var mz = MingzhuManager.getAll().find(function(x) { return x.chart_id === chartId; });
    if (!confirm('确定删除命主「' + (mz ? mz.name : chartId) + '」？其命盘与报告记录将一并删除。')) return;
    MingzhuManager.remove(chartId);
    ChatHistory.remove(chartId);
    PersistenceSync.deleteChartFromServer(chartId);
    const list = MingzhuManager.getAll();
    if (list.length > 0) { switchMingzhu(list[0].chart_id); } else {
        document.getElementById('chat-messages').innerHTML = '<div class="chat-welcome"><p>请添加命主</p></div>';
        document.getElementById('report-content').innerHTML = '<p class="report-placeholder">等待输入</p>';
        document.getElementById('bazi-table').innerHTML = '<p style="text-align:center;padding:20px">等待输入…</p>';
        document.getElementById('ziwei-table').innerHTML = '';
    }
    refreshPanel();
}

function _resetModalCalendar() {
    document.querySelectorAll('.toggle-btn').forEach(function(btn) {
        btn.classList.toggle('active', btn.dataset.cal === 'solar');
    });
    var solarEl = document.getElementById('solar-time-check');
    if (solarEl) solarEl.checked = false;
    window._solarOriginal = null;
}

export function showModal() {
    var modal = document.getElementById('add-mingzhu-modal');
    if (!modal) return;
    modal.dataset.editChartId = '';
    var titleEl = document.getElementById('modal-title');
    if (titleEl) titleEl.textContent = '添加命主';
    var submitEl = document.getElementById('mingzhu-submit-btn');
    if (submitEl) { submitEl.textContent = '排盘'; submitEl.disabled = false; }
    var nameEl = document.getElementById('mingzhu-name');
    if (nameEl) nameEl.value = '';
    _resetModalCalendar();
    modal.classList.remove('hidden');
}

export async function showEditModal(chartId) {
    if (!chartId) return;
    var modal = document.getElementById('add-mingzhu-modal');
    if (!modal) return;
    var mz = MingzhuManager.getAll().find(function(x) { return x.chart_id === chartId; });
    var bi = (mz && mz._chart && mz._chart.birth_info) ? Object.assign({}, mz._chart.birth_info) : {};

    if (!bi.year || bi.month == null || bi.day == null) {
        try {
            var resp = await fetch(`/api/charts/${encodeURIComponent(chartId)}/data`);
            if (resp.ok) {
                var full = await resp.json();
                if (full && full.birth_info) bi = Object.assign({}, full.birth_info);
                if (mz && !mz.name && full && full.name) mz.name = full.name;
            }
        } catch (e) {}
    }

    if ((!bi.year || !bi.month || !bi.day) && mz && mz.birth) {
        var bm = String(mz.birth).match(/^(\d{4})-(\d{1,2})-(\d{1,2})(?:\s+(\d{1,2}):(\d{1,2}))?/);
        if (bm) {
            bi.year = parseInt(bm[1], 10);
            bi.month = parseInt(bm[2], 10);
            bi.day = parseInt(bm[3], 10);
            bi.hour = bm[4] !== undefined ? parseInt(bm[4], 10) : 0;
            bi.minute = bm[5] !== undefined ? parseInt(bm[5], 10) : 0;
        }
    }

    modal.dataset.editChartId = chartId;
    var titleEl = document.getElementById('modal-title');
    if (titleEl) titleEl.textContent = '编辑命主资料';
    var submitEl = document.getElementById('mingzhu-submit-btn');
    if (submitEl) { submitEl.textContent = '保存修改'; submitEl.disabled = false; }
    _resetModalCalendar();

    if (bi.year) document.getElementById('pick-year').value = bi.year;
    if (bi.month) document.getElementById('pick-month').value = bi.month;
    if (bi.day) document.getElementById('pick-day').value = bi.day;
    document.getElementById('pick-hour').value = bi.hour !== undefined ? bi.hour : 0;
    document.getElementById('pick-minute').value = bi.minute !== undefined ? bi.minute : 0;
    document.getElementById('mingzhu-name').value = (mz && mz.name) ? mz.name : '';
    document.getElementById('mingzhu-gender').value = (bi.gender || (mz && mz.gender) || 'male');
    document.getElementById('mingzhu-location').value = bi.location || '北京';

    modal.classList.remove('hidden');
}
