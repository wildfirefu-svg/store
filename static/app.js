// ================================================================
// 玄机子 Frontend v3 — 入口文件
// 模块化拆分：api.js / state.js / markdown.js / render-bazi.js /
//   render-ziwei.js / ui.js / stream.js 已独立加载
// ================================================================

import { API, apiCreateChart, apiUpdateChart, apiChatStream } from './js/api.js';
import { MingzhuManager, PersistenceSync, ChatHistory, CorrectionManager, ReportArchive } from './js/state.js';
import { renderMarkdown, _escHtml } from './js/markdown.js';
import { renderBaziTable } from './js/render-bazi.js';
import { renderZiweiTable, renderFullChart } from './js/render-ziwei.js';
import { ReportTabs, addChatMsg, refreshPanel, switchMingzhu, deleteMingzhu, showModal } from './js/ui.js';
import { _sendWithStream, showReportFinal, setVersionBadge } from './js/stream.js';
import { BaZiCharts } from './js/charts.js';
import { initAuth } from './js/auth.js';

// R-27：开启服务鉴权时，页面用同源登录换 HttpOnly 会话；未开启时本调用无副作用。
initAuth();

// ── 辅助函数 ──
function _hasValidPillars(chart) {
    var fp = chart && chart.four_pillars;
    return !!(fp && fp.year && fp.month && fp.day && fp.hour && fp.day.gan);
}

export function showToast(message, type, actionLabel, onAction) {
    var host = document.getElementById('toast-container');
    if (!host) {
        host = document.createElement('div');
        host.id = 'toast-container';
        host.className = 'toast-container';
        document.body.appendChild(host);
    }
    var item = document.createElement('div');
    item.className = 'toast-item toast-' + (type || 'info');
    var msgSpan = document.createElement('span');
    msgSpan.className = 'toast-msg';
    msgSpan.textContent = message;
    item.appendChild(msgSpan);
    if (actionLabel && typeof onAction === 'function') {
        var actBtn = document.createElement('button');
        actBtn.type = 'button';
        actBtn.className = 'toast-action-btn';
        actBtn.textContent = actionLabel;
        actBtn.addEventListener('click', function() {
            onAction();
            item.remove();
        });
        item.appendChild(actBtn);
    }
    var closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'toast-close-btn';
    closeBtn.textContent = '×';
    closeBtn.addEventListener('click', function() { item.remove(); });
    item.appendChild(closeBtn);
    host.appendChild(item);
    setTimeout(function() {
        if (item.parentNode) item.remove();
    }, actionLabel ? 8000 : 4200);
}

function _blobToBase64(blob) {
    return new Promise(function(resolve, reject) {
        var reader = new FileReader();
        reader.onload = function() {
            var res = String(reader.result || '');
            var comma = res.indexOf(',');
            resolve(comma >= 0 ? res.slice(comma + 1) : res);
        };
        reader.onerror = function() { reject(new Error('文件读取失败')); };
        reader.readAsDataURL(blob);
    });
}

async function _saveBlob(blob, filename) {
    var bridge = window.pywebview && window.pywebview.api;
    if (bridge && typeof bridge.save_file_base64 === 'function') {
        var b64 = await _blobToBase64(blob);
        var res = await bridge.save_file_base64(filename, b64);
        if (res && res.cancelled) return { saved: false, cancelled: true };
        if (!res || !res.saved) {
            throw new Error((res && res.error) || '文件保存未完成');
        }
        var savedPath = res.path || filename;
        showToast(
            '已保存至：' + savedPath,
            'success',
            typeof bridge.open_saved_file === 'function' ? '打开文件' : null,
            typeof bridge.open_saved_file === 'function'
                ? function() { bridge.open_saved_file(savedPath); }
                : null
        );
        return { saved: true, path: savedPath };
    }
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.style.display = 'none';
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(function() {
        if (a.parentNode) a.remove();
        URL.revokeObjectURL(url);
    }, 1500);
    showToast('已开始下载：' + filename, 'success');
    return { saved: true, browser: true };
}

function _hideToolBars() {
    ['hehun-bar','zeri-bar','liunian-bar','name-bar'].forEach(function(id) {
        var el = document.getElementById(id);
        if (el) el.classList.add('hidden');
    });
}
function _showToolBar(barId) {
    _hideToolBars();
    document.getElementById(barId).classList.remove('hidden');
}

function _buildAutoOverview(chart, mz) {
    var dm = chart.day_master, fp = chart.four_pillars, ws = chart.wuxing_stats;
    var dy = chart.da_yun || [], ds = chart.dayun_summary || {};
    var cp = ds.current_pillar || (dy.length > 0 ? dy[3] : {});

    var md = '# 命盘总览\n\n';
    md += '## 日主\n';
    md += '**' + dm.gan + dm.wuxing + dm.yinyang + '**';
    if (dm.shier_changsheng) md += '　坐' + dm.shier_changsheng;
    md += '\n\n';

    md += '## 月令\n';
    var mp = fp.month;
    md += mp.gan + mp.zhi + '（' + mp.gan_wuxing + mp.zhi_wuxing + '）　十神：' + (mp.shi_shen_gan || '') + '\n\n';

    md += '## 五行偏枯\n';
    var wuOrder = ['金','木','水','火','土'];
    var wuPairs = wuOrder.map(function(w) { return [w, ws[w.toLowerCase().replace('火','huo').replace('水','shui').replace('木','mu').replace('金','jin').replace('土','tu')] || 0]; });
    wuPairs.sort(function(a,b) { return b[1] - a[1]; });
    var wuBars = wuPairs.map(function(p) { return p[0] + ' ' + '█'.repeat(Math.max(1, p[1])) + ' ' + p[1]; }).join('　');
    md += wuBars + '\n';
    if (ws.missing && ws.missing.length > 0) md += '\n⚠️ 缺：' + ws.missing.join('、') + '（参考紫微宫位补足）\n';
    md += '\n';

    md += '## 当前大运\n';
    if (cp.gan) {
        md += '**' + cp.gan + cp.zhi + '**　' + cp.start_age + '–' + cp.end_age + '岁（' + (cp.years || '') + '）\n';
        md += '\n起运：' + (ds.starting_age || '?') + '岁　方向：' + (ds.direction || '') + '\n';
    } else { md += '数据缺失\n'; }
    md += '\n';
    md += '## 可问方向\n';
    md += '- 💰 财运　- 💕 感情　- 💼 事业\n';
    md += '- 🏥 健康　- 📖 学业　- 🔮 流年\n';
    md += '- 📅 择日　- 📆 流年运势　- ✏️ 取名\n';
    md += '\n';
    md += '## 可信度说明\n';
    md += '> 四柱排盘属于规则计算，确定性高。\n';
    md += '> 格局/用神/大运解读属于传统命理推断，依赖时辰准确性。\n';
    md += '> 健康/家庭/子女类判断对时辰高度敏感；时辰不准时仅作低置信参考。\n';
    md += '> 输入「报告」获取四合出（四派综合）深度分析。\n';
    return md;
}

function _expandPrompt(raw) {
    const kw = raw.replace(/\s/g, '');
    const layoutAndPlainRule =
        '- 排版要求：段落精炼（每段 2-4 句），关键结论用 > 引用框点明，多用短小标题与要点列表，避免大块文字墙；\n' +
        '- 自我认知深度：结合原局十神与大运，深入剖析外在形象 vs 内在驱动力、核心天赋长板、压力下的惯性盲区与自我消耗模式；\n' +
        '- 文末必须单列 `## 白话人生重点总结`：用普通人日常能看懂的大白话，依次讲清 5 件事（1.你的核心底色与最大优势；2.早年/当前大运/未来3-5年/中晚年关键节奏；3.最容易顺风发力的方向；4.一生最要避开的 2-3 个现实坑；5.眼下最值得立刻落地的 1-3 步）。';
    if (/^(报告|分析|帮我看看|看看|算|解读|详批|详测)$/.test(kw)) {
        return '请对此八字进行四合出（子平真诠+滴天髓+紫微斗数+盲派）综合分析，按以下结构输出完整报告：\n\n' +
            '## 一、八字排盘\n' +
            '## 二、共识结论（四派一致认定）\n' +
            '## 三、旺衰量化基准（得分表）\n' +
            '## 四、各派要点对比（表格）\n' +
            '## 五、各体系深度分析（子平/滴天髓/紫微/盲派各单独一节）\n' +
            '## 六、星平合参（八字←→紫微交叉验证）\n' +
            '## 七、分歧说明\n' +
            '## 八、应期共识（未来3年逐年预报）\n' +
            '## 九、纳音气质+五行补益\n' +
            '## 十、命理依据溯源\n' +
            '## 十一、命主画像与深层自我认知（外在形象与内在驱动、天赋长板与能量盲区、少年/青年/中年/晚年+当前大运+未来三年）\n' +
            '## 十二、白话人生重点总结\n' +
            '## 十三、免责声明\n\n' +
            '**输出要求**：\n' +
            '- 所有对比/统计类数据必须用 Markdown 表格\n' +
            '- 每张表格必须有表头行\n' +
            '- 评分用 ⭐ 视觉标记\n' +
            '- 每个判断给出理法依据和象法翻译\n' +
            '- 引用经典原文标注出处\n' +
            layoutAndPlainRule;
    }
    // 深度报告：15章完整模板 + 白话人生重点总结
    if (/^(深度报告|深度分析|深度解读|深度详批|深度)$/.test(kw)) {
        window._forceDeepReport = true;
        return '请严格遵循系统提示词中的通用命盘分析模板（15章完整版），生成八字命盘深度分析报告。每章标题、每个表格列均不可跳过。\n\n必须包含全部15章及白话总结：一、八字排盘 | 二、五行力量分析（量化表+流通路径+旺衰表）| 三、格局判定 | 四、用神体系（六位表）| 五、十神全局统计 | 六、刑冲合会深度解析（关系总表+重点解读）| 七、神煞系统（吉神/凶煞/特殊组合）| 八、大运分析（10步列表+当前大运详解+人生关键年份）| 九、七维人生解读（深挖性格张力、内在驱动力、压力盲区及事业/财运/感情/健康/学业/流年）| 十、胎元命宫身宫 | 十一、五行补益 | 十二、命理溯源 | 十三、行动纲领（P0/P1/P2+时间窗口）| 十四、综合总结精华（8条）| 十五、附录速查卡 | 白话人生重点总结 | 免责声明\n\n输出要求：每章标题## N、章节名，所有数据用Markdown表格，star评分不全部同级，每个判断附依据。数据不足时写—，不删表格列。\n' + layoutAndPlainRule;
    }
    const tableRule =
        '\n\n**输出格式要求**：\n' +
        '- 统计数据、对比信息、评分、运势时间线必须使用 Markdown 表格呈现；\n' +
        '- 段落保持短小清晰（每段 2-4 句），重点结论用 > 引用框突出，深入剖析命主的底层心理驱动与现实盲区；\n' +
        '- 文末必须附 `## 白话重点总结`（零术语大白话，点透底层规律、关键时间节点、避坑点与 1-3 条眼下可执行建议）。\n' +
        '表格示例：\n| 列1 | 列2 |\n|---|---|\n| 值1 | 值2 |';
    if (/^(财运|钱|发财|投资)/.test(kw)) {
        return '请对此八字的财运进行深度分析，包括：日主旺衰能否担财、财星是否得力、食伤能否生财、比劫是否夺财、赚钱模式与守财盲区、大运流年财运走势、最佳求财方向和行业建议。' + tableRule;
    }
    if (/^(感情|婚姻|结婚|恋爱|桃花|夫妻)/.test(kw)) {
        return '请对此八字的婚姻感情进行深度分析，包括：配偶宫状态、财官星与日主关系、婚姻宫有无冲合刑害、亲密关系依恋与冲突模式、紫微夫妻宫解读、大运流年感情走势、改善建议。' + tableRule;
    }
    if (/^(事业|工作|官运|升职|跳槽|创业)/.test(kw)) {
        return '请对此八字的事业官运进行深度分析，包括：官杀状态、印星配合、食伤制杀、格局层次、最适发的角色定位与职涯盲区、适合行业和岗位类型、大运流年事业走势。' + tableRule;
    }
    return raw;
}

// ── 事件绑定 ──

// 发送按钮
document.getElementById('chat-send-btn').addEventListener('click', function() {
    // v1.1 项 1：流式生成中此按钮显示「停止生成」，点击即中止当前生成
    if (window._activeChatAbort) {
        window._activeChatAbort();
        return;
    }
    const inp = document.getElementById('chat-input');
    const text = inp.value.trim();
    if (!text) return;
    const cur = MingzhuManager.getCurrent();
    if (!cur) { showModal(); addChatMsg('agent', '请先添加命主并完成排盘，然后再开始分析。'); return; }

    if (CorrectionManager.isCorrecting()) {
        CorrectionManager.endCorrection();
        addChatMsg('user', '🔧 指正：' + text);
        inp.value = ''; inp.style.height = 'auto';
        const activeTab = ReportTabs.getActive();
        const targetTab = (activeTab && activeTab !== 'overview' && activeTab !== 'visualization') ? activeTab : null;
        const store = ReportTabs._getStore();
        const originalReport = (activeTab && store && store[activeTab]) ? String(store[activeTab]).slice(0, 6000) : '';
        const prompt = '用户指出以下分析有误，请重新审视并修正报告中对应的章节（仅修正有误部分，保留其余内容不变）：\n\n用户反馈：' + text +
            '\n\n当前报告标签：' + (activeTab || 'overview') +
            (originalReport ? '\n\n原报告全文：\n\n' + originalReport : '') +
            '\n\n请直接输出修正后的完整报告，不要在正文中重复引用已被指正或删除的错误表述，并在文末保留白话重点总结。';
        _sendWithStream(cur.chart_id, prompt, function() {
            CorrectionManager.increment();
        }, targetTab);
        return;
    }

    const prompt = _expandPrompt(text);
    var isDeep = window._forceDeepReport || false;
    window._forceDeepReport = false;
    addChatMsg('user', text);
    inp.value = ''; inp.style.height = 'auto';
    _sendWithStream(cur.chart_id, prompt, null, isDeep ? 'deep_report' : null);
});

// 指正按钮（再次点击可退出指正）
document.getElementById('correct-btn').addEventListener('click', function() {
    if (CorrectionManager.isCorrecting()) {
        CorrectionManager.endCorrection();
    } else {
        CorrectionManager.startCorrection();
    }
});

// 取消指正按钮
var correctCancelBtn = document.getElementById('correct-cancel-btn');
if (correctCancelBtn) {
    correctCancelBtn.addEventListener('click', function() {
        CorrectionManager.endCorrection();
        document.getElementById('chat-input').focus();
    });
}

// Textarea auto-resize
var chatInput = document.getElementById('chat-input');
chatInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 120) + 'px';
});
chatInput.addEventListener('keydown', function(e) {
    if (e.key === 'Escape' && CorrectionManager.isCorrecting()) {
        e.preventDefault();
        CorrectionManager.endCorrection();
        return;
    }
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        document.getElementById('chat-send-btn').click();
    }
});

// Esc 关闭已打开的弹窗（指正模式中仍优先退出指正）
document.addEventListener('keydown', function(e) {
    if (e.key !== 'Escape' || CorrectionManager.isCorrecting()) return;
    var closed = false;
    document.querySelectorAll('.modal:not(.hidden)').forEach(function(m) {
        m.classList.add('hidden');
        closed = true;
    });
    document.querySelectorAll('.modal-overlay').forEach(function(m) {
        if (m.style.display === 'flex') { m.style.display = 'none'; closed = true; }
    });
    if (closed) e.preventDefault();
});

// Panel toggle
document.getElementById('panel-toggle').addEventListener('click', function() {
    document.getElementById('app-container').classList.toggle('panel-collapsed');
});
document.getElementById('panel-add-btn').addEventListener('click', showModal);
document.getElementById('add-mingzhu-btn').addEventListener('click', showModal);
document.getElementById('add-mingzhu-modal').addEventListener('click', function(e) {
    if (e.target === e.currentTarget) e.currentTarget.classList.add('hidden');
});

// R-P06-7：确认修订 → SSE 重生成（走既有模型链路）→ 发布新版替代原档案
async function _confirmRevision(archiveId, revisionId) {
    var cur = MingzhuManager.getCurrent();
    document.getElementById('archive-version-modal').classList.add('hidden');
    var statusEl = document.getElementById('report-status');
    var contentEl = document.getElementById('report-content');
    window._viewingArchiveId = null;
    statusEl.classList.remove('done');
    statusEl.textContent = '⏳ 修订重生成中 · 未校验';
    setVersionBadge('⏳ 修订重生成中 · 未校验');
    contentEl.innerHTML = '<div class="report-loading"><div class="skeleton-line"></div><div class="skeleton-line w70"></div><div class="skeleton-line w50"></div></div>';

    var text = '';
    var done = null;
    var error = null;
    try {
        var r = await fetch(API + '/archives/' + encodeURIComponent(archiveId)
            + '/revisions/' + encodeURIComponent(revisionId) + '/regenerate/stream');
        if (!r.ok || !r.body) throw new Error('HTTP ' + r.status);
        var reader = r.body.getReader();
        var decoder = new TextDecoder();
        var buffer = '';
        var evName = '';
        var dataLines = [];
        function handle() {
            if (!evName || !dataLines.length) return;
            var d;
            try { d = JSON.parse(dataLines.join('\n')); } catch (e) { d = null; }
            if (evName === 'reply' && d && d.text) {
                text += d.text;
                contentEl.innerHTML = renderMarkdown(text) + '<span class="streaming-cursor">▌</span>';
            } else if (evName === 'error') {
                error = d || {error: 'unknown'};
            } else if (evName === 'done') {
                done = d || {};
            }
        }
        for (;;) {
            var res = await reader.read();
            if (res.done) break;
            buffer += decoder.decode(res.value, {stream: true});
            var lines = buffer.split(/\r?\n/);
            buffer = lines.pop();
            for (var i = 0; i < lines.length; i++) {
                var line = lines[i];
                if (line === '') { handle(); evName = ''; dataLines = []; }
                else if (line.indexOf('event:') === 0) evName = line.slice(6).trim();
                else if (line.indexOf('data:') === 0) dataLines.push(line.slice(5).trimStart());
            }
        }
    } catch (e) {
        error = {error: 'network', detail: String((e && e.message) || e)};
    }

    statusEl.classList.add('done');
    if (done && done.archive_id) {
        var verTag = done.chart_version ? ' · 命盘 v' + done.chart_version : '';
        statusEl.textContent = '✅ 修订已发布档案 ' + String(done.archive_id).slice(-8) + verTag;
        setVersionBadge('📄 修订已发布档案 ' + String(done.archive_id).slice(-8) + verTag);
        if (cur) {
            ReportArchive.set(cur.chart_id, ReportTabs.getActive(), done.archive_id);
            try { PersistenceSync.saveReport(cur.chart_id, ReportTabs.getActive(), text, done.archive_id); } catch (e) { /* 持久化失败不影响展示 */ }
        }
    } else {
        var msg = error ? ('❌ 修订重生成失败：' + (error.error || 'unknown'))
                        : '❌ 修订重生成未完成，修订保持待确认';
        statusEl.textContent = msg;
        setVersionBadge(msg);
    }
}

// ── PDF 下载（异步 job：按当前报告页绑定的已发布档案取数，保证聊天/页面/PDF 同源） ──
async function _openArchiveVersion(chartId, archiveId) {    try {
        var r = await fetch(API + '/archives/' + encodeURIComponent(archiveId));
        if (!r.ok) { alert('档案读取失败: HTTP ' + r.status); return; }
        var a = await r.json();
        var text = a.narrative_text || '';
        if (!text) {
            text = '> 该档案未保存聊天正文，请用「PDF」按此版本导出结构化报告，或在该版本的页面报告中查看。';
        }
        document.getElementById('report-content').innerHTML = renderMarkdown(text);
        var statusEl = document.getElementById('report-status');
        var verTag = a.chart_version ? ' · 命盘 v' + a.chart_version : '';
        var degTag = '';
        var evs = a.evidence_json || [];
        for (var ei = 0; ei < evs.length; ei++) {
            if (evs[ei] && evs[ei].kind === 'knowledge_retrieval') {
                if (evs[ei].state === 'failed') degTag = ' · ⚠️ 知识检索失败';
                else if (evs[ei].state === 'empty') degTag = ' · ⚠️ 知识检索为空';
                break;
            }
        }
        var conTag = '';
        for (var ci = 0; ci < evs.length; ci++) {
            if (evs[ci] && evs[ci].kind === 'rule_set' && (evs[ci].conflicts || []).length) {
                conTag = ' · ⚖️ 流派冲突（两法并列保留）';
                break;
            }
        }
        var badgeText = (a.status === 'published' ? '📄 已发布档案 ' : '🗂️ 历史版本（' + (a.status || '未知') + '）') + String(archiveId).slice(-8) + verTag + degTag + conTag;
        statusEl.className = 'report-status done';
        statusEl.textContent = badgeText;
        setVersionBadge(badgeText);
        window._viewingArchiveId = archiveId;
        document.getElementById('report-pdf-btn').classList.remove('hidden');
        document.getElementById('archive-version-modal').classList.add('hidden');
    } catch(e) { alert('档案读取失败: ' + e.message); }
}

// F2：按版本只读查看历史命盘（重进「🕘 版本」点当前版本可切回）
async function _viewChartVersion(chartId, version) {
    try {
        var r = await fetch(API + '/charts/' + encodeURIComponent(chartId) + '/versions/' + version);
        if (!r.ok) { alert('命盘版本读取失败: HTTP ' + r.status); return; }
        var v = await r.json();
        var data = v.chart_data || {};
        if (!data.four_pillars) { alert('该版本命盘数据缺失'); return; }
        renderBaziTable(data);
        try { if (data.ziwei) { renderZiweiTable(data); } } catch (e) { /* 紫微盘仅展示 */ }
        setVersionBadge('🔭 正在查看命盘 v' + version + (v.is_current ? '（当前）' : '（历史版本 · 只读）'));
        window._viewingArchiveId = null;
        window._viewingChartVersion = version;
        document.getElementById('archive-version-modal').classList.add('hidden');
    } catch (e) { alert('命盘版本读取失败: ' + e.message); }
}

var _ARCHIVE_STATUS_LABELS = { published: '已发布', failed: '生成失败', superseded: '已被替代' };
var _TOPIC_LABELS = { overview: '总览', wealth: '财运', marriage: '感情', career: '事业', hehun: '合婚', name: '取名', health: '健康', zeri: '择日', liunian: '流年', sihechu: '四合出', deep_report: '深度报告' };

document.getElementById('report-version-btn').addEventListener('click', async function() {
    var cur = MingzhuManager.getCurrent();
    if (!cur) { alert('请先添加命主'); return; }
    var listEl = document.getElementById('archive-version-list');
    document.getElementById('archive-version-modal').classList.remove('hidden');
    listEl.innerHTML = '<p class="report-placeholder">加载中…</p>';
    try {
        var r = await fetch(API + '/archives?chart_id=' + encodeURIComponent(cur.chart_id) + '&status=');
        var data = await r.json();
        var archives = data.archives || [];
        if (!archives.length) { listEl.innerHTML = '<p class="report-placeholder">暂无分析档案</p>'; return; }
        listEl.innerHTML = archives.map(function(a) {
            var id = a.id || '';
            var when = String(a.created_at || '').replace('T', ' ').slice(0, 16);
            var topicKey = a.topic || a.analysis_type;
            var statusLabel = _ARCHIVE_STATUS_LABELS[a.status] || a.status || '';
            return '<button class="archive-version-item" data-archive-id="' + _escHtml(id) + '">'
                + '<span class="archive-version-meta">' + _escHtml(statusLabel + ' · ' + when) + '</span>'
                + '<span class="archive-version-topic">' + _escHtml(_TOPIC_LABELS[topicKey] || topicKey || '分析') + ' · ' + _escHtml(id.slice(-8)) + ' · v' + _escHtml(String(a.chart_version || 1)) + '</span>'
                + '</button>';
        }).join('');
        listEl.querySelectorAll('.archive-version-item').forEach(function(btn) {
            btn.addEventListener('click', function() {
                _openArchiveVersion(cur.chart_id, btn.getAttribute('data-archive-id'));
            });
        });
    } catch(e) { listEl.innerHTML = '<p class="report-placeholder">加载失败：' + _escHtml(e.message) + '</p>'; }
    // R-P06-7：待确认修订列表（确认后走既有流式链路重新生成并替代原档案）
    var revListEl = document.getElementById('archive-revision-list');
    revListEl.innerHTML = '<p class="report-placeholder">检查修订中…</p>';
    try {
        var publishedArchives = (data.archives || []).filter(function(a) { return a.status === 'published'; });
        var revItems = [];
        for (var pi = 0; pi < publishedArchives.length; pi++) {
            var rr = await fetch(API + '/archives/' + encodeURIComponent(publishedArchives[pi].id) + '/revisions');
            if (!rr.ok) continue;
            var rd = await rr.json();
            (rd.revisions || []).forEach(function(rv) {
                if (rv.status === 'proposed') {
                    revItems.push({archive_id: publishedArchives[pi].id, revision: rv});
                }
            });
        }
        if (!revItems.length) {
            revListEl.innerHTML = '<p class="report-placeholder">暂无待确认修订</p>';
        } else {
            revListEl.innerHTML = '<div class="archive-version-meta" style="padding:4px 8px">待确认修订（确认后将重新生成并替代原档案）</div>'
                + revItems.map(function(it, ix) {
                    return '<button class="archive-version-item" data-rev-ix="' + ix + '">'
                        + '<span class="archive-version-meta">' + _escHtml(it.revision.reason || '修订') + ' · ' + _escHtml(String(it.revision.created_at || '').replace('T', ' ').slice(0, 16)) + '</span>'
                        + '<span class="archive-version-topic">针对档案 ' + _escHtml(String(it.archive_id).slice(-8)) + ' · 点击确认并重新生成</span>'
                        + '</button>';
                }).join('');
            revListEl.querySelectorAll('[data-rev-ix]').forEach(function(btn) {
                btn.addEventListener('click', function() {
                    var it = revItems[parseInt(btn.getAttribute('data-rev-ix'), 10)];
                    _confirmRevision(it.archive_id, it.revision.id);
                });
            });
        }
    } catch(e) { revListEl.innerHTML = '<p class="report-placeholder">修订加载失败</p>'; }
    // F2：命盘版本列表（旧版本原样读回，只读查看；点当前版本可切回）
    var cvListEl = document.getElementById('chart-version-list');
    cvListEl.innerHTML = '<p class="report-placeholder">加载中…</p>';
    try {
        var cvr = await fetch(API + '/charts/' + encodeURIComponent(cur.chart_id) + '/versions');
        var cv = await cvr.json();
        var cvItems = (cv.versions || []).slice().reverse();
        if (!cvItems.length) {
            cvListEl.innerHTML = '<p class="report-placeholder">暂无命盘版本</p>';
        } else {
            cvListEl.innerHTML = '<div class="archive-version-meta" style="padding:4px 8px">命盘版本（当前 v'
                + _escHtml(String(cv.current_version)) + '，点击只读查看）</div>'
                + cvItems.map(function(v) {
                    return '<button class="archive-version-item" data-cv="' + v.version + '">'
                        + '<span class="archive-version-meta">v' + v.version + (v.is_current ? ' · 当前' : ' · 历史') + '</span>'
                        + '<span class="archive-version-topic">' + _escHtml(v.name || '') + ' · ' + _escHtml(String(v.content_hash || '')) + '</span>'
                        + '</button>';
                }).join('');
            cvListEl.querySelectorAll('[data-cv]').forEach(function(btn) {
                btn.addEventListener('click', function() {
                    _viewChartVersion(cur.chart_id, parseInt(btn.getAttribute('data-cv'), 10));
                });
            });
        }
    } catch(e) { cvListEl.innerHTML = '<p class="report-placeholder">命盘版本加载失败</p>'; }
});

document.getElementById('archive-version-close').addEventListener('click', function() {
    document.getElementById('archive-version-modal').classList.add('hidden');
});

// R-P10-1：数据备份与恢复（桌面/网页共用入口，走 /api/admin/* 与导出 bundle）
var dataToolsModal = document.getElementById('data-tools-modal');
document.getElementById('data-tools-link').addEventListener('click', function(e) {
    e.preventDefault();
    dataToolsModal.classList.remove('hidden');
});
document.getElementById('data-tools-close').addEventListener('click', function() {
    dataToolsModal.classList.add('hidden');
});
dataToolsModal.addEventListener('click', function(e) {
    if (e.target === e.currentTarget) e.currentTarget.classList.add('hidden');
});

document.getElementById('data-backup-btn').addEventListener('click', async function() {
    var btn = this;
    btn.disabled = true;
    try {
        var r = await fetch(API + '/admin/backup/download', { method: 'POST' });
        if (!r.ok) { showToast('备份失败: HTTP ' + r.status, 'error'); return; }
        var blob = await r.blob();
        var m = (r.headers.get('content-disposition') || '').match(/filename="?([^";]+)"?/);
        var filename = m ? m[1] : 'bazi-backup.db';
        var sha = r.headers.get('x-backup-sha256') || '';
        var out = await _saveBlob(blob, filename);
        if (out && out.saved && sha) {
            var msgEl = document.getElementById('data-tools-msg');
            if (msgEl) msgEl.textContent = '最近备份 SHA-256: ' + sha.slice(0, 16) + '…';
        }
    } catch (e) { showToast('备份失败: ' + e.message, 'error'); }
    finally { btn.disabled = false; }
});

document.getElementById('data-restore-btn').addEventListener('click', function() {
    document.getElementById('data-restore-file').click();
});
document.getElementById('data-restore-file').addEventListener('change', async function() {
    var file = this.files && this.files[0];
    this.value = '';
    if (!file) return;
    if (!confirm('恢复将用所选备份覆盖当前本地数据（恢复前会自动备份当前库）。确定继续？')) return;
    try {
        var fd = new FormData();
        fd.append('file', file);
        var r = await fetch(API + '/admin/restore/upload', { method: 'POST', body: fd });
        if (!r.ok) {
            var detail = '';
            try { detail = (await r.json()).detail || ''; } catch (e) {}
            alert('恢复失败: HTTP ' + r.status + (detail ? ('，' + detail) : ''));
            return;
        }
        var result = await r.json();
        alert('恢复完成（恢复前备份: ' + (result.pre_restore_backup || '已保留') + '）。请刷新页面查看数据。');
    } catch (e) { alert('恢复失败: ' + e.message); }
});

document.getElementById('data-export-btn').addEventListener('click', async function() {
    var cur = MingzhuManager.getCurrent();
    if (!cur) { showToast('请先添加命主并完成排盘', 'warn'); return; }
    try {
        var r = await fetch(API + '/charts/' + encodeURIComponent(cur.chart_id) + '/export');
        if (!r.ok) { showToast('导出失败: HTTP ' + r.status, 'error'); return; }
        var blob = await r.blob();
        await _saveBlob(blob, 'bazi_export_' + (cur.name || cur.chart_id) + '.json');
    } catch (e) { showToast('导出失败: ' + e.message, 'error'); }
});

document.getElementById('report-pdf-btn').addEventListener('click', async function() {
    var cur = MingzhuManager.getCurrent();
    if (!cur) { showToast('请先添加或选择一位命主', 'warn'); return; }
    var modeMap = {sihechu: 5, wealth: 1, marriage: 1, career: 1, health: 1, name: 1, hehun: 6};
    var activeTab = ReportTabs.getActive();
    var mode = modeMap[activeTab] || 1;
    var archiveId = window._viewingArchiveId || ReportArchive.get(cur.chart_id, activeTab);
    var btn = this;
    var origHtml = btn.innerHTML;
    btn.disabled = true;
    btn.classList.add('is-loading');
    btn.innerHTML = '<span class="btn-spinner"></span><span>生成中…</span>';
    try {
        var payload = {chart_id: cur.chart_id, mode: mode};
        if (archiveId) payload.archive_id = archiveId;
        var r = await fetch(API + '/analyze/pdf', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });
        // 历史标签若绑定的档案无结构化结论或已失效，自动回退按当前命盘结构化导出
        if (!r.ok && archiveId && (r.status === 404 || r.status === 409)) {
            r = await fetch(API + '/analyze/pdf', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({chart_id: cur.chart_id, mode: mode})
            });
        }
        if (!r.ok) {
            var errDetail = '';
            try { errDetail = (await r.json()).detail || ''; } catch (e) {}
            showToast('PDF 生成失败: HTTP ' + r.status + (errDetail ? '（' + errDetail + '）' : ''), 'error');
            return;
        }
        var job = await r.json();
        for (var i = 0; i < 150; i++) {
            await new Promise(function(res) { setTimeout(res, 400); });
            var s = await fetch(API + '/jobs/' + job.job_id);
            if (!s.ok) break;
            var st = await s.json();
            if (st.status === 'done') {
                var dl = await fetch(API + '/jobs/' + job.job_id + '/download');
                if (!dl.ok) {
                    showToast('PDF 下载失败: HTTP ' + dl.status, 'error');
                    return;
                }
                var pdfBlob = await dl.blob();
                var safeTitle = String(cur.name || cur.chart_id || '命盘').replace(/[<>:"/\\|?*]+/g, '_');
                await _saveBlob(pdfBlob, '玄机子命理报告_' + safeTitle + '.pdf');
                return;
            }
            if (st.status === 'error') {
                showToast('PDF 生成失败：' + (st.error || '未知错误'), 'error');
                return;
            }
        }
        showToast('PDF 生成超时，请稍后重试', 'error');
    } catch(e) {
        showToast('PDF 导出失败: ' + e.message, 'error');
    } finally {
        btn.disabled = false;
        btn.classList.remove('is-loading');
        btn.innerHTML = origHtml;
    }
});

document.getElementById('visualization-btn').addEventListener('click', function() {
    ReportTabs.switchTo('visualization');
});

document.getElementById('share-card-btn').addEventListener('click', function() {
    var cur = MingzhuManager.getCurrent();
    if (!cur) { showToast('请先添加或选择一位命主', 'warn'); return; }
    var cardUrl = '/card?id=' + encodeURIComponent(cur.chart_id);
    if (window.pywebview) {
        window.location.href = cardUrl;
    } else {
        window.open(cardUrl, '_blank');
    }
});

// 顶部导航「命理卡片」与工具条入口一致：直接打开当前命主的卡片页
document.getElementById('nav-card-link').addEventListener('click', function(e) {
    e.preventDefault();
    var cur = MingzhuManager.getCurrent();
    if (!cur) { showToast('请先添加或选择一位命主', 'warn'); return; }
    var cardUrl = '/card?id=' + encodeURIComponent(cur.chart_id);
    if (window.pywebview) {
        window.location.href = cardUrl;
    } else {
        window.open(cardUrl, '_blank');
    }
});

// ── Solar time checkbox ──
window._solarOriginal = null;
document.getElementById('solar-time-check').addEventListener('change', async function() {
    const hEl = document.getElementById('pick-hour'), mEl = document.getElementById('pick-minute');
    if (this.checked) {
        const h = parseInt(hEl.value) || 0;
        const m = parseInt(mEl.value) || 0;
        window._solarOriginal = { hour: h, minute: m };
        const y = parseInt(document.getElementById('pick-year').value) || 2000;
        const mo = parseInt(document.getElementById('pick-month').value) || 1;
        const loc = document.getElementById('mingzhu-location').value || '北京';
        try {
            const r = await fetch('/api/solar-time', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({year: y, month: mo, day: 1, hour: h, minute: m, location: loc})
            });
            if (r.ok) {
                const d = await r.json();
                hEl.value = d.adjusted_hour; mEl.value = d.adjusted_minute;
            }
        } catch(e) { console.error('solar-time fetch error:', e); }
    } else {
        if (window._solarOriginal) {
            hEl.value = window._solarOriginal.hour; mEl.value = window._solarOriginal.minute;
            window._solarOriginal = null;
        }
    }
});

// ── Chart tab switching ──
document.querySelectorAll('.chart-tab').forEach(function(tab) {
    tab.addEventListener('click', function() {
        document.querySelectorAll('.chart-tab').forEach(function(t) {
            t.classList.remove('active');
            t.setAttribute('aria-selected', 'false');
        });
        this.classList.add('active');
        this.setAttribute('aria-selected', 'true');
        const target = this.dataset.chart;
        document.getElementById('bazi-section').classList.toggle('hidden', target !== 'bazi');
        document.getElementById('ziwei-section').classList.toggle('hidden', target !== 'ziwei');
    });
});

// ── Calendar toggle ──
document.querySelectorAll('.toggle-btn').forEach(function(b) {
    b.addEventListener('click', function() {
        document.querySelectorAll('.toggle-btn').forEach(function(x) { x.classList.remove('active'); });
        b.classList.add('active');
    });
});

// ── 排盘 / 编辑保存提交 ──
document.getElementById('mingzhu-submit-btn').addEventListener('click', async function() {
    const getV = function(id) { const el = document.getElementById(id); return parseInt(el.value) || 0; };
    const modal = document.getElementById('add-mingzhu-modal');
    const editChartId = modal ? (modal.dataset.editChartId || '') : '';
    const calType = document.querySelector('.toggle-btn.active')?.dataset?.cal || 'solar';
    let b = {
        year: getV('pick-year'), month: getV('pick-month'), day: getV('pick-day'),
        hour: getV('pick-hour'), minute: getV('pick-minute'),
        gender: document.getElementById('mingzhu-gender').value,
        location: (document.getElementById('mingzhu-location').value || '').trim() || '北京',
        use_solar_time: document.getElementById('solar-time-check').checked
    };

    if (calType === 'lunar') {
        try {
            const lr = await fetch('/api/lunar-to-solar', {
                method: 'POST', headers: {'Content-Type':'application/json'},
                body: JSON.stringify({year: b.year, month: b.month, day: b.day, is_leap: false})
            });
            if (lr.ok) {
                const ld = await lr.json();
                b.year = ld.solar_year; b.month = ld.solar_month; b.day = ld.solar_day;
            }
        } catch(e) { console.error('lunar convert error:', e); }
    }

    const name = (document.getElementById('mingzhu-name').value || '').trim() || '命主';
    const btn = document.getElementById('mingzhu-submit-btn');

    if (editChartId) {
        btn.textContent = '保存中…'; btn.disabled = true;
        try {
            const res = await apiUpdateChart(editChartId, {
                year: b.year, month: b.month, day: b.day,
                hour: b.hour, minute: b.minute,
                gender: b.gender, location: b.location,
                use_solar_time: b.use_solar_time,
                name: name,
            });
            const updatedChart = res.chart;
            const bi = res.birth_info || b;
            const updatedName = res.name || name;
            const mz = {
                chart_id: editChartId,
                name: updatedName,
                birth: bi.year + '-' + String(bi.month).padStart(2,'0') + '-' + String(bi.day).padStart(2,'0') + ' ' + String(bi.hour).padStart(2,'0') + ':' + String(bi.minute).padStart(2,'0'),
                gender: bi.gender || b.gender,
                day_master: updatedChart.day_master.gan + updatedChart.day_master.wuxing,
                _chart: updatedChart,
            };
            const cur = MingzhuManager.getCurrent();
            const isCurrent = !cur || cur.chart_id === editChartId;
            MingzhuManager.save(mz);
            if (isCurrent) MingzhuManager.setCurrent(editChartId);
            modal.dataset.editChartId = '';
            modal.classList.add('hidden');
            refreshPanel();
            if (isCurrent) {
                renderFullChart(updatedChart);
                showReportFinal('overview', _buildAutoOverview(updatedChart, mz));
            }
            showToast('已更新「' + updatedName + '」资料（命盘 v' + (res.version || 1) + '）', 'success');
        } catch (err) {
            alert('保存失败：' + (err && err.message ? err.message : '未知错误'));
        } finally {
            btn.textContent = '保存修改'; btn.disabled = false;
        }
        return;
    }

    btn.textContent = '排盘中…'; btn.disabled = true;

    const chart = await apiCreateChart(b);
    btn.textContent = '排盘'; btn.disabled = false;
    if (!chart) { alert('排盘失败'); return; }

    const mz = { chart_id: chart.chart_id, name: name,
        birth: b.year+'-'+String(b.month).padStart(2,'0')+'-'+String(b.day).padStart(2,'0')+' '+String(b.hour).padStart(2,'0')+':'+String(b.minute).padStart(2,'0'),
        gender: b.gender, day_master: chart.day_master.gan+chart.day_master.wuxing,
        _chart: chart };
    MingzhuManager.save(mz); MingzhuManager.setCurrent(chart.chart_id);
    PersistenceSync.saveChartToServer(chart.chart_id, name,
        {year: b.year, month: b.month, day: b.day, hour: b.hour, minute: b.minute, gender: b.gender, location: b.location},
        chart);
    ReportTabs.init(chart.chart_id);
    document.getElementById('add-mingzhu-modal').classList.add('hidden');
    refreshPanel();

    renderFullChart(chart);

    const g = b.gender==='male'?'男':'女';
    document.getElementById('chat-messages').innerHTML = '';
    addChatMsg('agent', '已为 ' + name + ' 排盘完毕。\n出生：' + mz.birth + ' ' + g + ' ' + b.location + '\n日主：' + chart.day_master.gan + chart.day_master.wuxing + chart.day_master.yinyang + '\n\n输入「报告」「分析」或具体问题开始解读。');

    showReportFinal('overview', _buildAutoOverview(chart, mz));
    document.getElementById('chat-input').focus();
});

// ── 合婚 ──
document.getElementById('hehun-toggle-btn').addEventListener('click', function() {
    document.getElementById('hehun-bar').classList.toggle('hidden');
});
document.getElementById('hehun-close-btn').addEventListener('click', function() {
    document.getElementById('hehun-bar').classList.add('hidden');
});
document.getElementById('hehun-analyze-btn').addEventListener('click', async function() {
    const p1 = document.getElementById('hehun-p1').value;
    const p2 = document.getElementById('hehun-p2').value;
    if (p1 === p2) { alert('请选择两个不同的命主'); return; }
    document.getElementById('hehun-bar').classList.add('hidden');
    const allMz = MingzhuManager.getAll();
    const m1 = allMz.find(function(x) { return x.chart_id === p1; });
    const m2 = allMz.find(function(x) { return x.chart_id === p2; });
    const body = { chart_id1: p1, chart_id2: p2 };
    if (m1 && m1.gender) body.gender1 = m1.gender;
    if (m2 && m2.gender) body.gender2 = m2.gender;
    const r = await fetch(API + '/tools/hehun', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    });
    if (!r.ok) { alert('合婚计算失败'); return; }
    const d = await r.json();
    addChatMsg('user', '合婚分析：' + (m1 ? m1.name : p1) + ' × ' + (m2 ? m2.name : p2));
    var prompt = '请严格按照系统提示词中的"合婚分析模板"格式，根据以下双方完整八字与合婚测算数据生成合婚报告。双方（person1 与 person2）均已提供完整四柱八字、五行与大运信息，请直接做全面对比（总体评分表、双方旺衰用神对比、日柱及四柱合冲、优势与风险、相处模式剖析、综合建议），并在文末单列 `## 白话重点总结`。\n\n合婚数据：\n' + JSON.stringify(d, null, 2);
    _sendWithStream(p1, prompt, null, 'hehun');
});

// ── 择日 ──
document.getElementById('zeri-toggle-btn').addEventListener('click', function() {
    var bar = document.getElementById('zeri-bar');
    if (bar.classList.contains('hidden')) {
        var now = new Date();
        document.getElementById('zeri-year').value = now.getFullYear();
        document.getElementById('zeri-month').value = now.getMonth() + 1;
        _showToolBar('zeri-bar');
    } else { bar.classList.add('hidden'); }
});
document.getElementById('zeri-close-btn').addEventListener('click', function() {
    document.getElementById('zeri-bar').classList.add('hidden');
});
function _safeCell(v) {
    return String(v == null || v === '' ? '—' : v).replace(/\|/g, '／').replace(/\r?\n/g, ' ');
}

function _buildZeriReportMarkdown(d, cur) {
    var dates = Array.isArray(d.dates) ? d.dates : [];
    var purpose = d.purpose || '通用';
    var header = '# 择日报告 · ' + purpose + '（' + d.year + '年' + d.month + '月）';
    var dmText = cur && cur.day_master ? '日主 **' + cur.day_master + '**' : '当前命盘';
    var firstXishen = (dates[0] && Array.isArray(dates[0].xishen_used) && dates[0].xishen_used.length)
        ? dates[0].xishen_used.join('、') : '按命盘五行自动平衡';

    var lines = [
        header,
        '> **测算对象**：' + (cur ? cur.name : '命主') + '（' + dmText + '）　｜　**喜用参考五行**：' + firstXishen + '\n' +
        '> **筛选口径**：综合建除十二神黄黑道、传统宜忌、日柱与命主四柱冲害合及神煞（天乙/文昌）、喜用神五行逐日比对后按分排序。',
    ];

    if (!dates.length) {
        lines.push('暂无符合该月份条件的优选日期推荐。');
        return lines.join('\n\n');
    }

    lines.push('## 一、本月优选吉日总览');

    var tbl = [
        '| 排名 | 公历日期 | 星期 | 日柱（纳音） | 建除 / 黄黑道 | 日干十神 | 冲煞 | 综合评分 | 推荐吉时 |',
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- |',
    ];
    dates.forEach(function(dt, i) {
        var ganzhiStr = (dt.ri_ganzhi || '—') + (dt.nayin ? '（' + dt.nayin + '）' : '');
        var jcStr = (dt.ri_chen || '—') + '日（' + (dt.huangdao ? '黄道' : '黑道') + '）';
        var scoreStr = '**' + dt.score + '分**' + (dt.level ? ' · ' + dt.level : '');
        var topHr = (Array.isArray(dt.good_hours) && dt.good_hours.length)
            ? dt.good_hours.slice(0, 2).map(function(h) { return h.shichen + ' ' + h.range; }).join('；')
            : '—';
        tbl.push(
            '| 第 ' + (i + 1) + ' 名 | ' + _safeCell(dt.date) + ' | 周' + _safeCell(dt.weekday) +
            ' | ' + _safeCell(ganzhiStr) + ' | ' + _safeCell(jcStr) + ' | ' + _safeCell(dt.shishen) +
            ' | ' + _safeCell(dt.chong_sha) + ' | ' + scoreStr + ' | ' + _safeCell(topHr) + ' |'
        );
    });
    lines.push(tbl.join('\n'));

    lines.push('## 二、逐日详解与实操建议');

    dates.forEach(function(dt, i) {
        var title = '### ' + (i + 1) + '. ' + dt.date + '（周' + (dt.weekday || '') + '） · ' +
            (dt.ri_ganzhi || '') + '日 · ' + (dt.level || (dt.huangdao ? '吉日' : '可用')) + '（' + dt.score + '分）';
        lines.push(title);

        var bullets = [];
        var daoTag = dt.huangdao ? '黄道吉日' : '黑道值日';
        var wxNote = dt.day_wuxing ? '，日柱五行 **' + dt.day_wuxing + '**' : '';
        var nyNote = dt.nayin ? '，纳音 **' + dt.nayin + '**' : '';
        bullets.push('- **基本格局**：' + (dt.ri_chen || '') + '日（' + daoTag + '）' + wxNote + nyNote +
            (dt.shishen ? '，日干十神为 **' + dt.shishen + '**' : '') +
            (dt.chong_sha ? '，当日 **' + dt.chong_sha + '**' : '') + '。');

        if (dt.jianchu_desc) {
            bullets.push('- **建除含义**：' + dt.jianchu_desc);
        }

        var yiTxt = Array.isArray(dt.yi) && dt.yi.length ? dt.yi.join('、') : '常规事务';
        var jiTxt = Array.isArray(dt.ji) && dt.ji.length ? dt.ji.join('、') : '无特殊大忌';
        bullets.push('- **黄历宜忌**：宜 ' + yiTxt + '；忌 ' + jiTxt + '。');

        if (Array.isArray(dt.score_breakdown) && dt.score_breakdown.length) {
            var bdTxt = dt.score_breakdown.map(function(b) {
                var sign = b.delta >= 0 ? '+' + b.delta : String(b.delta);
                return b.factor + '（' + sign + '分：' + b.explanation + '）';
            }).join('；');
            bullets.push('- **评分依据拆解**：' + bdTxt);
        } else if (Array.isArray(dt.detail) && dt.detail.length) {
            bullets.push('- **测算依据**：' + dt.detail.join('；'));
        }

        if (Array.isArray(dt.good_hours) && dt.good_hours.length) {
            var ghTxt = dt.good_hours.map(function(h) {
                return '**' + h.shichen + '（' + h.range + '，' + h.ganzhi + '）**：' + h.reason;
            }).join('；');
            bullets.push('- **推荐吉时**：' + ghTxt + '。');
        }

        if (Array.isArray(dt.avoid_hours) && dt.avoid_hours.length) {
            var ahTxt = dt.avoid_hours.map(function(h) {
                return h.shichen + '（' + h.range + '，' + h.reason + '）';
            }).join('；');
            bullets.push('- **避忌时段**：' + ahTxt + '。');
        }

        if (dt.advice) {
            bullets.push('- **实操建议**：' + dt.advice);
        }

        lines.push(bullets.join('\n'));
    });

    return lines.join('\n\n');
}

document.getElementById('zeri-analyze-btn').addEventListener('click', async function() {
    var cur = MingzhuManager.getCurrent();
    if (!cur) { alert('请先添加命主'); return; }
    var y = parseInt(document.getElementById('zeri-year').value, 10) || new Date().getFullYear();
    var m = parseInt(document.getElementById('zeri-month').value, 10) || new Date().getMonth() + 1;
    var purpose = document.getElementById('zeri-purpose').value;
    var r = await fetch(API + '/tools/zeri', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({chart_id: cur.chart_id, year: y, month: m, purpose: purpose, top_n: 5})
    });
    if (!r.ok) { alert('查询失败'); return; }
    var d = await r.json();
    document.getElementById('zeri-bar').classList.add('hidden');
    addChatMsg('user', '择日：' + y + '年' + m + '月 · ' + purpose);
    var md = _buildZeriReportMarkdown(d, cur);
    ReportTabs.set('zeri', md);
    ReportTabs.switchTo('zeri');
    PersistenceSync.saveReport(cur.chart_id, 'zeri', md, null);
});

// ── 流年 ──
document.getElementById('liunian-toggle-btn').addEventListener('click', function() {
    var bar = document.getElementById('liunian-bar');
    if (bar.classList.contains('hidden')) {
        document.getElementById('liunian-year').value = new Date().getFullYear();
        _showToolBar('liunian-bar');
    } else { bar.classList.add('hidden'); }
});
document.getElementById('liunian-close-btn').addEventListener('click', function() {
    document.getElementById('liunian-bar').classList.add('hidden');
});
document.getElementById('liunian-analyze-btn').addEventListener('click', async function() {
    var cur = MingzhuManager.getCurrent();
    if (!cur) { alert('请先添加命主'); return; }
    var ty = parseInt(document.getElementById('liunian-year').value) || new Date().getFullYear();
    document.getElementById('liunian-bar').classList.add('hidden');
    var r = await fetch(API + '/tools/liunian', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({chart_id: cur.chart_id, target_year: ty})
    });
    if (!r.ok) { alert('查询失败'); return; }
    var d = await r.json();
    var prompt = '请严格按照系统提示词中的"流年分析模板"格式，根据以下数据生成' + ty + '年流年运势报告。必须包含：年运总览+年度关键词、月度运势表（12个月×5列）、最佳月份、需注意的月份、年度建议。\n\n流年数据：\n' + JSON.stringify(d, null, 2);
    addChatMsg('user', '流年分析：' + ty + '年运势报告');
    _sendWithStream(cur.chart_id, prompt, null, 'liunian');
});

// ── 取名 ──
document.getElementById('name-toggle-btn').addEventListener('click', function() {
    var bar = document.getElementById('name-bar');
    if (bar.classList.contains('hidden')) { _showToolBar('name-bar'); }
    else { bar.classList.add('hidden'); }
});
document.getElementById('name-close-btn').addEventListener('click', function() {
    document.getElementById('name-bar').classList.add('hidden');
});
document.getElementById('name-tab-eval').addEventListener('click', function() {
    document.getElementById('name-tab-eval').classList.add('active');
    document.getElementById('name-tab-gen').classList.remove('active');
    document.getElementById('name-eval-fields').style.display = '';
    document.getElementById('name-gen-fields').style.display = 'none';
});
document.getElementById('name-tab-gen').addEventListener('click', function() {
    document.getElementById('name-tab-gen').classList.add('active');
    document.getElementById('name-tab-eval').classList.remove('active');
    document.getElementById('name-eval-fields').style.display = 'none';
    document.getElementById('name-gen-fields').style.display = '';
});
document.getElementById('name-analyze-btn').addEventListener('click', async function() {
    var cur = MingzhuManager.getCurrent();
    if (!cur) { alert('请先添加命主'); return; }
    var isEval = document.getElementById('name-tab-eval').classList.contains('active');
    if (isEval) {
        var name = document.getElementById('name-eval-name').value.trim();
        var gender = document.getElementById('name-eval-gender').value;
        if (!name) { alert('请输入姓名'); return; }
        var r = await fetch(API + '/tools/name/eval', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({chart_id: cur.chart_id, name: name, gender: gender})
        });
        if (!r.ok) { alert('查询失败'); return; }
        var d = await r.json();
        document.getElementById('name-bar').classList.add('hidden');
        addChatMsg('user', '名字评测：' + name);
        var prompt = '请严格按照系统提示词中的"名字分析模板"格式，根据以下数据生成名字评测报告。必须包含：总分+等级、评分明细表（4维度）、五格数理表（5格）、五行匹配分析、建议。\n\n姓名：' + name + '\n评测数据：\n' + JSON.stringify(d, null, 2);
        _sendWithStream(cur.chart_id, prompt, null, 'name');
    } else {
        var surname = document.getElementById('name-gen-surname').value.trim();
        var gender = document.getElementById('name-gen-gender').value;
        if (!surname) { alert('请输入姓氏'); return; }
        var r = await fetch(API + '/tools/name/gen', {
            method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({chart_id: cur.chart_id, surname: surname, gender: gender, top_n: 5})
        });
        if (!r.ok) { alert('查询失败'); return; }
        var d = await r.json();
        document.getElementById('name-bar').classList.add('hidden');
        addChatMsg('user', '取名推荐：' + surname + '姓' + (gender === 'male' ? ' · 男' : ' · 女'));
        var candidates = Array.isArray(d) ? d : (d.names || d.candidates || []);
        var prompt = '请严格按照系统提示词中的"名字分析模板"格式，为以下候选名字逐一评测并排序。必须包含：总排名表、每个名字的评分明细表+五格数理表+五行匹配分析。\n\n姓氏：' + surname + '　性别：' + gender + '\n候选名字：\n' + JSON.stringify(candidates, null, 2);
        _sendWithStream(cur.chart_id, prompt, null, 'name');
    }
});

document.querySelectorAll('.mnav-btn').forEach(function(btn) {
    btn.addEventListener('click', function() {
        const panel = this.dataset.panel;
        document.querySelectorAll('.mnav-btn').forEach(function(b) { b.classList.remove('active'); });
        this.classList.add('active');
        const chat = document.querySelector('.chat-column');
        const chart = document.querySelector('.chart-column');
        const report = document.querySelector('.report-column');
        const mingzhu = document.querySelector('.mingzhu-panel');
        [chat, chart, report, mingzhu].forEach(function(el) {
            el.classList.remove('mobile-visible', 'mobile-hidden');
        });
        if (panel === 'chat') {
            chat.classList.remove('mobile-hidden');
        } else if (panel === 'chart') {
            chat.classList.add('mobile-hidden');
            chart.classList.add('mobile-visible');
        } else if (panel === 'report') {
            chat.classList.add('mobile-hidden');
            report.classList.add('mobile-visible');
        } else if (panel === 'mingzhu') {
            chat.classList.add('mobile-hidden');
            mingzhu.classList.add('mobile-visible');
        }
    });
});

// ── 初始化 ──
(async function initApp() {
    await PersistenceSync.loadFromServer();
    refreshPanel();

    var cur = MingzhuManager.getCurrent();
    if (!cur) {
        var all = MingzhuManager.getAll();
        if (all.length > 0) {
            MingzhuManager.setCurrent(all[0].chart_id);
            cur = all[0];
            refreshPanel();
        }
    }

    ReportTabs.init(cur ? cur.chart_id : null);

    if (cur) {
        document.getElementById('current-mingzhu-label').textContent = cur.name;
        if (_hasValidPillars(cur._chart)) {
            renderFullChart(cur._chart);
        } else {
            try {
                var resp = await fetch(API + '/charts/' + cur.chart_id + '/data');
                if (resp.ok) {
                    var full = await resp.json();
                    if (_hasValidPillars(full.chart_data)) {
                        cur._chart = full.chart_data;
                        MingzhuManager.save(cur);
                        renderFullChart(full.chart_data);
                    } else {
                        renderBaziTable(full.chart_data || null);
                    }
                } else {
                    renderBaziTable(null);
                }
            } catch(e) {
                renderBaziTable(null);
            }
        }

        var serverHistory = await PersistenceSync.loadChatHistory(cur.chart_id);
        if (serverHistory && serverHistory.length > 0) {
            localStorage.setItem('bazi_chat_' + cur.chart_id, JSON.stringify(serverHistory));
        }
        ChatHistory.restore(cur.chart_id, addChatMsg);

        try {
            var byTab = await PersistenceSync.loadReportArchives(cur.chart_id);
            ReportArchive.hydrate(cur.chart_id, byTab);
        } catch(e) {}

        try {
            var serverReports = await PersistenceSync.loadReports(cur.chart_id);
            if (serverReports && Object.keys(serverReports).length > 0) {
                ReportTabs._cache[cur.chart_id] = serverReports;
                ReportTabs._renderTabs();
                var store = ReportTabs._getStore();
                var activeTab = ReportTabs._active || 'overview';
                var content = store[activeTab];
                if (content) {
                    var el = document.getElementById('report-content');
                    if (el) {
                        el.innerHTML = renderMarkdown(content);
                        document.getElementById('report-status').className = 'report-status done';
                        document.getElementById('report-status').textContent = '✓ 已加载';
                        document.getElementById('report-pdf-btn').classList.remove('hidden');
                        document.getElementById('report-version-btn').classList.remove('hidden');
                    }
                }
                var initCorrectBtn = document.getElementById('correct-btn');
                if (initCorrectBtn) {
                    var hasAnyReport = Object.keys(store).some(function(k) { return store[k] !== undefined; });
                    initCorrectBtn.style.display = hasAnyReport ? 'inline-flex' : 'none';
                }
            }
        } catch(e) {}
    }

    // 报告顶部章节目录点击平滑定位
    var reportContentEl = document.getElementById('report-content');
    if (reportContentEl) {
        reportContentEl.addEventListener('click', function(e) {
            var tocLink = e.target.closest('.report-toc-item[data-target]');
            if (!tocLink) return;
            e.preventDefault();
            var targetEl = document.getElementById(tocLink.getAttribute('data-target'));
            if (targetEl) targetEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
    }
})();

// ================================================================
// v1.1 项 6：真/平太阳时对比 — 弹窗并排展示两种口径四柱，可按口径更新命盘
// ================================================================
(function () {
    var btn = document.getElementById('solar-compare-btn');
    var modal = document.getElementById('solar-compare-modal');
    var body = document.getElementById('solar-compare-body');
    var applyBtn = document.getElementById('solar-compare-apply-btn');
    var closeBtn = document.getElementById('solar-compare-close-btn');
    if (!btn || !modal || !body || !applyBtn) return;

    var compareCtx = null; // {chartId, name, birth}

    btn.addEventListener('click', async function () {
        var cur = MingzhuManager.getCurrent();
        var bi = (cur && cur._chart && cur._chart.birth_info) || null;
        if (!cur || !cur.chart_id || !bi || typeof bi.hour !== 'number') {
            showToast('请先选择一个出生时辰明确的命主', 'warn');
            return;
        }
        btn.disabled = true;
        try {
            var r = await fetch(API + '/chart/solar-compare', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    year: bi.year, month: bi.month, day: bi.day,
                    hour: bi.hour, minute: bi.minute,
                    gender: bi.gender, location: bi.location,
                }),
            });
            if (!r.ok) { showToast('对比失败：HTTP ' + r.status, 'error'); return; }
            var d = await r.json();
            compareCtx = { chartId: cur.chart_id, name: cur.name, birth: d.birth };

            var parts = [];
            var locNote = '出生地：' + _escHtml(d.location_canonical || d.birth.location || '未提供');
            if (d.longitude !== null && d.longitude !== undefined) {
                locNote += '（东经 ' + d.longitude + '°，经度校正 ' +
                    (d.longitude_offset_minutes > 0 ? '+' : '') + d.longitude_offset_minutes +
                    ' 分，均时差 ' + (d.eot_minutes > 0 ? '+' : '') + d.eot_minutes + ' 分）';
            }
            parts.push('<div class="sc-meta">' + locNote +
                (d.precision_note ? '<br>' + _escHtml(d.precision_note) : '') + '</div>');
            var rows = [['year', '年柱'], ['month', '月柱'], ['day', '日柱'], ['hour', '时柱']];
            parts.push('<table class="sc-table"><thead><tr><th>柱位</th><th>' +
                _escHtml(d.civil.label) + '</th><th>' + _escHtml(d.clock.label) + '</th></tr></thead><tbody>');
            rows.forEach(function (pair) {
                var c1 = d.civil.four_pillars[pair[0]] || '—';
                var c2 = d.clock.four_pillars[pair[0]] || '—';
                parts.push('<tr' + (c1 !== c2 ? ' class="sc-diff"' : '') + '><td>' +
                    pair[1] + '</td><td>' + c1 + '</td><td>' + c2 + '</td></tr>');
            });
            parts.push('</tbody></table>');
            if (d.identical) {
                parts.push('<div class="sc-note">两种口径四柱一致：真太阳时校正未改变任何柱位。</div>');
            } else {
                var names = { year: '年柱', month: '月柱', day: '日柱', hour: '时柱' };
                var diffNames = d.diff_pillars.map(function (x) { return names[x.pillar] || x.pillar; }).join('、');
                parts.push('<div class="sc-note sc-note-warn">高亮柱位因口径不同而变化（' + _escHtml(diffNames) +
                    '）。出生时间为钟表时刻时按默认真太阳时口径即可；若时间已校正过，请选钟表时刻口径。</div>');
            }
            var bw = d.boundary_warnings || [];
            if (bw.length) {
                parts.push('<div class="boundary-warnings">' + bw.map(function (w) {
                    return '<div class="boundary-warning-item">⚠ ' + _escHtml(w.message) + '</div>';
                }).join('') + '</div>');
            }
            body.innerHTML = parts.join('');
            modal.classList.remove('hidden');
        } catch (err) {
            showToast('对比失败：' + (err && err.message ? err.message : '网络错误'), 'error');
        } finally {
            btn.disabled = false;
        }
    });

    applyBtn.addEventListener('click', async function () {
        if (!compareCtx) return;
        var basisEl = document.querySelector('input[name="solar-basis"]:checked');
        var useClock = !!(basisEl && basisEl.value === 'clock');
        var b = compareCtx.birth;
        applyBtn.disabled = true;
        try {
            var payload = {
                year: b.year, month: b.month, day: b.day,
                hour: b.hour, minute: b.minute,
                gender: b.gender, location: b.location,
                use_solar_time: useClock,
            };
            if (!useClock) payload.time_basis = 'civil';
            var res = await apiUpdateChart(compareCtx.chartId, payload);
            var updatedChart = res.chart;
            var bi = res.birth_info || b;
            var mz = {
                chart_id: compareCtx.chartId,
                name: res.name || compareCtx.name,
                birth: bi.year + '-' + String(bi.month).padStart(2, '0') + '-' + String(bi.day).padStart(2, '0') +
                    ' ' + String(bi.hour).padStart(2, '0') + ':' + String(bi.minute).padStart(2, '0'),
                gender: bi.gender || b.gender,
                day_master: updatedChart.day_master.gan + updatedChart.day_master.wuxing,
                _chart: updatedChart,
            };
            MingzhuManager.save(mz);
            MingzhuManager.setCurrent(compareCtx.chartId);
            modal.classList.add('hidden');
            refreshPanel();
            renderFullChart(updatedChart);
            showToast('已按' + (useClock ? '钟表时刻' : '真太阳时') + '口径更新命盘（命盘 v' + (res.version || 1) + '）', 'success');
        } catch (err) {
            alert('保存失败：' + (err && err.message ? err.message : '未知错误'));
        } finally {
            applyBtn.disabled = false;
        }
    });

    if (closeBtn) closeBtn.addEventListener('click', function () { modal.classList.add('hidden'); });
    modal.addEventListener('click', function (e) {
        if (e.target === modal) modal.classList.add('hidden');
    });
})();
