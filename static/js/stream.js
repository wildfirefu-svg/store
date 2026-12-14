// ================================================================
// 玄机子 Frontend — 流式报告 + 工具条
// ================================================================

import { apiChatStream } from './api.js';
import { ChatHistory, CorrectionManager, MingzhuManager, PersistenceSync, ReportArchive } from './state.js';
import { renderMarkdown, stripMachineJson } from './markdown.js';
import { addChatMsg, ReportTabs } from './ui.js';

export function showReport(content) {
    document.getElementById('report-content').innerHTML = renderMarkdown(content);
}

// 报告状态徽标：区分「生成中·未校验」流式内容与「已发布档案」正式正文
export function setVersionBadge(text) {
    var el = document.getElementById('report-version-badge');
    if (!el) return;
    // v1.1 项 2：每次设置先清旧点击句柄，防止上一次拒收的弹窗残留在新徽标上
    el.onclick = null;
    if (text) {
        el.textContent = text;
        el.classList.remove('hidden');
    } else {
        el.textContent = '';
        el.classList.add('hidden');
    }
}

export function _sendWithStream(chartId, prompt, onSuccess, forceTab) {
    // v1.1 项 2：记录最近一次流式请求，校验拒收后可一键重新发起
    window._lastStreamRequest = { chartId: chartId, prompt: prompt, onSuccess: onSuccess, forceTab: forceTab };
    // v1.1 项 1：同一时刻只保留一条流式生成；新请求发出前自动中止仍在生成的旧流
    if (window._activeChatAbort) {
        try { window._activeChatAbort(); } catch (e) {}
        window._activeChatAbort = null;
    }
    window._viewingArchiveId = null;
    setVersionBadge('');
    document.getElementById('report-status').classList.remove('done');
    document.getElementById('report-content').innerHTML =
        '<div class="report-loading"><div class="skeleton-line"></div><div class="skeleton-line w70"></div><div class="skeleton-line w50"></div></div>';

    const c = document.getElementById('chat-messages');
    const msgEl = document.createElement('div');
    msgEl.className = 'chat-msg agent';
    msgEl.innerHTML = '<div class="sender">玄机子</div><div class="bubble"><div class="ai-loading"><span></span><span></span><span></span></div></div>';
    c.appendChild(msgEl);
    const bubble = msgEl.querySelector('.bubble');

    let replyText = '';
    let currentTool = null;
    let reportBuf = '';
    let currentTab = forceTab || 'overview';
    const reportStatus = document.getElementById('report-status');

    const trusted = document.getElementById('trusted-mode-toggle')?.checked;
    const streamOptions = {
        reasoning_mode: trusted ? 'trusted' : 'normal',
        memory_mode: trusted ? 'summary' : 'none'
    };
    if (forceTab) {
        streamOptions.topic = forceTab;
    }
    // v1.1 项 5：古籍原句——勾选即请求级开启四书供给（未勾选不传参，跟随服务端默认）
    if (document.getElementById('classic-supply-toggle')?.checked) {
        streamOptions.classicSupply = 1;
    }
    // v1.1 项 1：手动停止收口——气泡纯文本提示、恢复发送按钮、报告区退出加载态
    var sendBtn = document.getElementById('chat-send-btn');
    var sendBtnLabel = sendBtn ? sendBtn.textContent : '';
    function restoreSendBtn() {
        if (sendBtn) sendBtn.textContent = sendBtnLabel;
    }
    streamOptions.onAbort = function () {
        bubble._streamReady = false;
        var partial = stripMachineJson(replyText).replace('正在调用玄机子 AI 分析…', '').trim();
        bubble.textContent = partial ? partial + ' — ⏹ 已手动停止生成' : '⏹ 已手动停止生成';
        var abortChartId = chartId || (MingzhuManager.getCurrent() ? MingzhuManager.getCurrent().chart_id : null);
        if (abortChartId) {
            ChatHistory.append(abortChartId, 'agent', bubble.textContent, currentTool);
        }
        if (reportBuf) {
            reportStatus.classList.remove('done');
            reportStatus.textContent = '⏹ 已手动停止生成（未发布档案，右侧为已生成的部分内容）';
        } else {
            document.getElementById('report-content').innerHTML =
                '<p class="report-placeholder">已停止生成，可重新发起分析。</p>';
            reportStatus.classList.remove('done');
            reportStatus.textContent = '⏹ 已手动停止生成（未发布档案）';
        }
        setVersionBadge('');
        restoreSendBtn();
        window._activeChatAbort = null;
    };

    const streamApi = apiChatStream(chartId, prompt,
        function(delta, tool) {
            if (tool) currentTool = tool;
            replyText += delta;
            // Incremental update via textContent (avoids full DOM rebuild per token)
            if (!bubble._streamReady) {
                bubble.innerHTML = '<span class="stream-text"></span><span class="streaming-cursor">▌</span>';
                bubble._streamReady = true;
            }
            bubble.querySelector('.stream-text').textContent = stripMachineJson(replyText);
            if (c.scrollHeight - c.scrollTop - c.clientHeight < 50) {
                c.scrollTop = c.scrollHeight;
            }
        },
        function(text, tab) {
            if (forceTab) {
                tab = forceTab;
            } else if (currentTab === 'overview' && tab !== 'overview') {
                var store = ReportTabs._getStore();
                var baseTab = tab;
                var counter = 1;
                while (store[tab] !== undefined) {
                    counter++;
                    tab = baseTab + '_' + counter;
                }
                currentTab = tab;
            }
            reportBuf = text;
            showReportStreaming(tab, reportBuf);
        },
        function(toolName) {
            currentTool = toolName;
            const sender = msgEl.querySelector('.sender');
            sender.textContent = '玄机子 ';
            const tag = document.createElement('span');
            tag.className = 'tool-tag';
            tag.textContent = '🔧 ' + toolName;
            sender.appendChild(tag);
            reportStatus.textContent = '⏳ 玄机子正在' + toolName + '…';
        },
        function(doneData) {
            restoreSendBtn();
            window._activeChatAbort = null;
            var done = (doneData && typeof doneData === 'object') ? doneData : { corrections: doneData || 0 };
            var archiveId = done.archive_id || null;
            var curChart = MingzhuManager.getCurrent();
            if (archiveId && curChart) {
                ReportArchive.set(curChart.chart_id, currentTab, archiveId);
            }
            var versionTag = done.chart_version ? ' · 命盘 v' + done.chart_version : '';
            var degradedTag = done.degraded ? ' · ⚠️ ' + done.degraded : '';
            var conflictTag = done.conflict_note ? ' · ⚖️ ' + done.conflict_note : '';
            const cleanReply = stripMachineJson(replyText)
                .replace(/^正在调用玄机子 AI 分析…\s*/, '')
                .trim();
            const finalBubbleText = cleanReply || '分析完成，请查看右侧报告。';
            bubble.textContent = finalBubbleText;
            bubble._streamReady = false;
            const historyChartId = chartId || (curChart ? curChart.chart_id : null);
            if (historyChartId) {
                ChatHistory.append(historyChartId, 'agent', finalBubbleText, currentTool);
            }
            if (archiveId) {
                reportStatus.textContent = (done.reused ? '♻️ 复用已发布档案 ' : '✅ 已发布档案 ') + archiveId.slice(-8) + versionTag + degradedTag + conflictTag;
            } else {
                reportStatus.textContent = (trusted ? '✅ 可信推理完成（未发布档案）' : '✅ 分析完成（未发布档案）') + versionTag + degradedTag + conflictTag;
            }
            if (reportBuf) showReportFinal(currentTab, reportBuf, archiveId);
            if (!archiveId && done.validation_reasons && done.validation_reasons.length) {
                var vReasons = done.validation_reasons;
                setVersionBadge('⚠️ 校验未通过 · 未发布档案（点击查看原因）');
                var badgeEl = document.getElementById('report-version-badge');
                if (badgeEl) {
                    badgeEl.style.cursor = 'pointer';
                    badgeEl.title = vReasons.join('；');
                    badgeEl.onclick = function () {
                        var regen = confirm('本次生成未通过规则校验，未发布档案：' + vReasons.join('；') + '。点击「确定」将重新发起本次生成。');
                        if (regen && window._lastStreamRequest) {
                            var r = window._lastStreamRequest;
                            _sendWithStream(r.chartId, r.prompt, r.onSuccess, r.forceTab);
                        }
                    };
                }
                reportStatus.classList.remove('done');
                reportStatus.textContent = '⚠️ 校验未通过，未发布档案（点击右上角徽标查看原因）';
            } else if (archiveId) {
                setVersionBadge((done.reused ? '♻️ 复用档案 ' : '📄 已发布档案 ') + archiveId.slice(-8) + versionTag + degradedTag + conflictTag);
            } else if (versionTag || degradedTag) {
                setVersionBadge('未发布档案' + versionTag + degradedTag + conflictTag);
            }
            if (currentTool) {
                const sender = msgEl.querySelector('.sender');
                sender.textContent = '玄机子 ';
                const tag = document.createElement('span');
                tag.className = 'tool-tag';
                tag.textContent = '🔧 ' + currentTool;
                sender.appendChild(tag);
            }
            var correctBtn = document.getElementById('correct-btn');
            if (correctBtn) correctBtn.style.display = 'inline-flex';
            if (onSuccess) onSuccess();
        },
        streamOptions
    );
    // v1.1 项 1：登记可中断句柄；流式期间发送按钮切换为「停止生成」
    if (streamApi && typeof streamApi.abort === 'function') {
        window._activeChatAbort = streamApi.abort;
        if (sendBtn) sendBtn.textContent = '停止生成';
    }
}

function ensureReportTab(tabId) { ReportTabs.set(tabId, ''); }
function activateReportTab(tabId) { ReportTabs.switchTo(tabId); }

function showReportStreaming(tab, content) {
    var store = ReportTabs._getStore();
    store[tab] = content;
    ReportTabs._active = tab;
    ReportTabs._renderTabs();
    document.getElementById('report-content').innerHTML =
        renderMarkdown(content, { toc: false }) + '<span class="streaming-cursor">▌</span>';
    var statusEl = document.getElementById('report-status');
    statusEl.classList.remove('done');
    statusEl.textContent = '⏳ 生成中 · 未校验（尚未发布为正式档案）';
    setVersionBadge('⏳ 生成中 · 未校验');
}

function _buildOverview() {
    var store = ReportTabs._getStore();
    var getLabel = ReportTabs._tabLabel || function(t) { return t; };
    var parts = [];
    for (var tid in store) {
        if (tid === 'overview' || tid === 'visualization') continue;
        if (typeof store[tid] === 'string' && store[tid]) {
            var h2s = store[tid].match(/^## (.+)$/gm);
            if (h2s && h2s.length > 0) {
                parts.push('#### ' + getLabel(tid));
                for (var i = 0; i < Math.min(h2s.length, 5); i++) {
                    parts.push('- ' + h2s[i].replace(/^## /, ''));
                }
            } else {
                parts.push('- **' + getLabel(tid) + '**：已有分析结果');
            }
        }
    }
    if (parts.length === 0) return '输入出生信息后，报告将在此显示';
    return '# 分析总览\n\n' + parts.join('\n');
}

export function showReportFinal(tab, content, archiveId) {
    var store = ReportTabs._getStore();
    store[tab] = content;
    if (tab !== 'overview') {
        var curOverview = store['overview'];
        if (!curOverview || curOverview === '输入出生信息后，报告将在此显示' || curOverview.indexOf('# 分析总览\n') === 0) {
            store['overview'] = _buildOverview();
        }
    }
    ReportTabs._active = tab;
    ReportTabs._renderTabs();
    document.getElementById('report-content').innerHTML = renderMarkdown(content);
    document.getElementById('report-status').classList.add('done');
    document.getElementById('report-pdf-btn').classList.remove('hidden');
    setVersionBadge(archiveId ? '📄 已发布档案 ' + String(archiveId).slice(-8) : '✅ 分析完成 · 未发布档案');
    var versionBtn = document.getElementById('report-version-btn');
    if (versionBtn) versionBtn.classList.remove('hidden');
    var cur = MingzhuManager.getCurrent();
    if (cur) { PersistenceSync.saveReport(cur.chart_id, tab, content, archiveId || null); }
    if (cur && archiveId) { ReportArchive.set(cur.chart_id, tab, archiveId); }
}

function _hideToolBars() {
    ['zeri-bar','liunian-bar','name-bar','hehun-bar'].forEach(function(id) {
        document.getElementById(id).classList.add('hidden');
    });
}
