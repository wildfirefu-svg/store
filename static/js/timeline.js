import { API } from './api.js';

const DOMAIN_COLORS = {
    career: '#4A90D9',
    wealth: '#F5A623',
    relationship: '#E91E8C',
    health: '#27AE60',
    family: '#9B59B6',
    personality: '#1ABC9C',
    study: '#E74C3C',
    annual_fortune: '#8E99A4',
};

export const DOMAIN_LABELS = {
    career: '事业',
    wealth: '财运',
    relationship: '感情',
    health: '健康',
    family: '家庭',
    personality: '性格',
    study: '学业',
    annual_fortune: '年运',
};

function domainLabel(domain) {
    return DOMAIN_LABELS[domain] || domain || '其他';
}

function esc(value) {
    return String(value ?? '').replace(/[&<>"']/g, (ch) => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;',
    }[ch]));
}

function findDayunForYear(dayun, birthYear, year) {
    const age = year - birthYear;
    for (const dy of dayun || []) {
        const startAge = Number(dy.age ?? 0);
        const endAge = Number(dy.end_age ?? (startAge + 9));
        if (age >= startAge && age <= endAge) {
            return dy;
        }
    }
    return null;
}

export function renderTimeline(container, analyses, onFeedbackSubmitted) {
    if (!Array.isArray(analyses)) {
        return renderLifeChartTimeline(container, analyses);
    }
    container.innerHTML = '';
    if (!analyses.length) {
        container.innerHTML = '<div class="empty">暂无分析记录</div>';
        return;
    }
    for (const item of analyses) {
        const row = document.createElement('div');
        row.className = 'timeline-item';
        const title = document.createElement('strong');
        title.textContent = item.topic || item.analysis_type || '分析记录';
        const meta = document.createElement('span');
        meta.textContent = item.created_at ? ` · ${item.created_at}` : '';
        const body = document.createElement('div');
        body.className = 'timeline-summary';
        body.textContent = item.summary || item.content || item.ai_text || '';
        row.appendChild(title);
        row.appendChild(meta);
        row.appendChild(body);
        container.appendChild(row);
    }
}

export async function renderLifeChartTimeline(container, chartId) {
    try {
        const timelineResp = await fetch(`${API}/charts/${encodeURIComponent(chartId)}/timeline`);
        if (!timelineResp.ok) throw new Error('图表数据加载失败');

        const timeline = await timelineResp.json();
        const userEvents = timeline.user_events || [];
        const eventMappings = timeline.event_mappings_by_year || {};
        const futureWarnings = timeline.future_warnings || [];
        const domains = timeline.domains || Object.keys(DOMAIN_COLORS);
        const birthYear = timeline.birth_year || 1990;

        await renderLifeTimeline(container, timeline, userEvents, eventMappings, futureWarnings, domains, birthYear);
    } catch (err) {
        container.textContent = '';
        const p = document.createElement('p');
        p.className = 'report-placeholder';
        p.textContent = `加载失败: ${err.message}`;
        container.appendChild(p);
    }
}

export async function renderLifeTimeline(container, timelineData, userEvents, eventMappingsByYear, futureWarnings, domains, birthYear) {
    if (container._timelineCleanup) {
        container._timelineCleanup();
        container._timelineCleanup = null;
    }

    const liunian = timelineData.liunian || [];
    const currentYear = new Date().getFullYear();
    const minYear = birthYear;
    const maxYear = Math.max(currentYear + 5, birthYear + 10);
    const years = [];
    for (let y = minYear; y <= maxYear; y++) years.push(y);

    const liunianMap = {};
    for (const ln of liunian) {
        if (ln.year) liunianMap[ln.year] = ln;
    }

    const domainKeys = Object.keys(DOMAIN_COLORS);
    const activeDomains = new Set(domainKeys);

    const chartDom = document.createElement('div');
    chartDom.style.width = '100%';
    chartDom.style.height = '350px';
    chartDom.style.minHeight = '320px';

    const buttonsHtml = `
        <div class="timeline-guide">
            <span class="timeline-guide-title">运势时间轴说明：</span>
            <span>顶部色带为每 10 年<b>大运区间</b>（含干支与起止岁数）；蓝色曲线为逐年<b>流年运势参考分</b>（结合原局喜用神与岁运关系推算）；彩色圆点为手动记录的<b>人生事件</b>。上方中文标签可筛选事件类别，点击任意年份可查看当年大运、流年与事件详情。</span>
        </div>
        <div class="timeline-domain-filters">
            ${domainKeys.map(d =>
                `<button type="button" class="domain-toggle active" data-domain="${d}" style="--dom-color:${DOMAIN_COLORS[d]}">${esc(domainLabel(d))}</button>`
            ).join('')}
            <button type="button" class="add-event-btn" id="timeline-add-event-btn">+ 添加事件</button>
        </div>
        <div class="timeline-warnings" id="timeline-warnings"></div>
    `;

    const detailPanel = document.createElement('div');
    detailPanel.className = 'timeline-year-detail';
    detailPanel.style.display = 'none';

    const refreshChart = () => {
        const myChart = chartDom._echarts;
        if (!myChart) return;
        const option = buildKLineOption(
            timelineData, userEvents, eventMappingsByYear,
            birthYear, liunianMap, years, activeDomains, DOMAIN_COLORS,
            chartDom.clientWidth || 0
        );
        myChart.setOption(option, true);
    };

    const modal = createAddEventModal(container, timelineData.chart_id, (newEvent) => {
        userEvents.push(newEvent);
        refreshChart();
        const detailYear = newEvent.event_year || detailPanel._currentYear;
        if (detailYear) {
            renderYearDetail(detailPanel, detailYear, timelineData, userEvents, eventMappingsByYear, birthYear);
            detailPanel.style.display = 'block';
        }
    });

    container.innerHTML = '';
    container.insertAdjacentHTML('beforeend', buttonsHtml);
    container.appendChild(chartDom);
    container.appendChild(detailPanel);

    bindDomainToggles(container, activeDomains, refreshChart);
    bindAddEventBtn(container, modal, birthYear);
    renderFutureWarnings(container, futureWarnings);

    const echarts = await loadEcharts();
    const myChart = echarts.init(chartDom);
    chartDom._echarts = myChart;
    chartDom._timelineData = timelineData;
    chartDom._userEvents = userEvents;
    chartDom._eventMappings = eventMappingsByYear;
    chartDom._birthYear = birthYear;
    chartDom._liunianMap = liunianMap;
    chartDom._years = years;
    chartDom._detailPanel = detailPanel;
    chartDom._modal = modal;
    chartDom._activeDomains = activeDomains;

    refreshChart();

    myChart.on('click', (params) => {
        const rawYear = Array.isArray(params.value) ? params.value[0] : (params.name || params.value);
        const year = parseInt(rawYear, 10);
        if (year) {
            renderYearDetail(detailPanel, year, timelineData, userEvents, eventMappingsByYear, birthYear);
            detailPanel.style.display = 'block';
        }
    });

    const resizeHandler = () => { myChart.resize(); refreshChart(); };
    window.addEventListener('resize', resizeHandler);
    container._timelineCleanup = () => {
        window.removeEventListener('resize', resizeHandler);
        if (myChart && !myChart.isDisposed?.()) myChart.dispose();
    };
}

function buildKLineOption(timelineData, userEvents, eventMappingsByYear, birthYear, liunianMap, years, activeDomains, domainColors, chartWidth = 0) {
    const dayun = timelineData.dayun || [];
    const yearLabels = years.map(String);
    const minYear = years[0];
    const maxYear = years[years.length - 1];
    const currentYear = new Date().getFullYear();

    const dayunLineData = years.map((y) => {
        const dy = findDayunForYear(dayun, birthYear, y);
        return dy && dy.score !== undefined ? Number(Number(dy.score).toFixed(3)) : null;
    });

    const liunianScores = years.map((y) => {
        const ln = liunianMap[y];
        return ln && ln.score !== undefined && ln.score !== null ? Number(Number(ln.score).toFixed(3)) : null;
    });

    const liunianBars = years.map((y) => {
        const ln = liunianMap[y];
        return ln && ln.score !== undefined && ln.score !== null ? Math.round(Number(ln.score) * 100) : 0;
    });

    const markAreas = [];
    dayun.forEach((dy, idx) => {
        const startAge = Number(dy.age ?? 0);
        const endAge = Number(dy.end_age ?? (startAge + 9));
        const startYear = birthYear + startAge;
        const endYear = birthYear + endAge;
        if (endYear < minYear || startYear > maxYear) return;
        const clampedStart = Math.max(minYear, startYear);
        const clampedEnd = Math.min(maxYear, endYear);
        const isCurrent = Boolean(dy.is_current) || (currentYear >= startYear && currentYear <= endYear);
        const fillColor = isCurrent
            ? 'rgba(216, 181, 116, 0.16)'
            : (idx % 2 === 0 ? 'rgba(216, 181, 116, 0.06)' : 'rgba(74, 144, 217, 0.06)');
        markAreas.push([
            {
                xAxis: String(clampedStart),
                itemStyle: {
                    color: fillColor,
                    borderColor: isCurrent ? 'rgba(216, 181, 116, 0.45)' : 'rgba(255, 255, 255, 0.06)',
                    borderWidth: isCurrent ? 1 : 0.5,
                },
                label: {
                    show: true,
                    position: 'insideTop',
                    distance: 4,
                    formatter: (chartWidth > 0 && chartWidth < 520)
                        ? `${dy.gan_zhi || ''}大运`
                        : `${dy.gan_zhi || ''}大运\n${startAge}-${endAge}岁`,
                    fontSize: 10,
                    lineHeight: 13,
                    color: isCurrent ? '#EAD09B' : '#C6B185',
                    fontWeight: isCurrent ? 700 : 500,
                },
            },
            { xAxis: String(clampedEnd) },
        ]);
    });

    const markLines = [];
    if (currentYear >= minYear && currentYear <= maxYear) {
        markLines.push({
            xAxis: String(currentYear),
            lineStyle: { color: '#C94438', type: 'dashed', width: 1.2 },
            label: {
                show: true,
                formatter: '今年',
                color: '#E57F68',
                fontSize: 10,
                position: 'insideEndTop',
            },
        });
    }

    const userEventScatters = [];
    for (const ev of userEvents) {
        const year = Number(ev.event_year);
        if (!year || year < minYear || year > maxYear || !activeDomains.has(ev.domain)) continue;
        userEventScatters.push({
            value: [String(year), Number((0.46 + (ev.impact_level || 3) * 0.06).toFixed(2))],
            symbol: 'circle',
            symbolSize: 12,
            itemStyle: {
                color: domainColors[ev.domain] || '#888',
                borderColor: '#F2EFE9',
                borderWidth: 1.5,
                shadowBlur: 6,
                shadowColor: 'rgba(0,0,0,0.45)',
            },
            domain: ev.domain,
            title: ev.title,
            impact_level: ev.impact_level,
        });
    }

    return {
        backgroundColor: 'transparent',
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(20, 24, 33, 0.96)',
            borderColor: 'rgba(216, 181, 116, 0.42)',
            borderWidth: 1,
            textStyle: { color: '#F2EFE9', fontSize: 12 },
            axisPointer: { type: 'cross', lineStyle: { color: 'rgba(216, 181, 116, 0.45)' } },
            formatter: function(params) {
                if (!params || !params.length) return '';
                const year = parseInt(params[0].axisValue ?? params[0].name, 10);
                if (!year) return '';
                const age = year - birthYear;
                const ln = liunianMap[year];
                const dy = findDayunForYear(dayun, birthYear, year);

                let html = `<strong>${year}年</strong> <span style="color:#A29B8E">（${age}岁）</span><br/>`;
                if (dy) {
                    const dyPct = dy.score !== undefined ? (Number(dy.score) * 100).toFixed(0) + '%' : '—';
                    html += `<span style="color:#EAD09B">大运：${esc(dy.gan_zhi || '—')}（${dy.age}–${dy.end_age}岁）· 参考分 ${dyPct}</span><br/>`;
                }
                if (ln) {
                    const lnPct = ln.score !== undefined && ln.score !== null ? (Number(ln.score) * 100).toFixed(0) + '%' : '—';
                    html += `流年：${esc(ln.gan_zhi || '—')} · 综合参考分 <b>${lnPct}</b><br/>`;
                }

                const evs = userEvents.filter(e => Number(e.event_year) === year && activeDomains.has(e.domain));
                if (evs.length) {
                    html += '<div style="margin-top:6px;border-top:1px solid rgba(255,255,255,0.12);padding-top:4px">';
                    for (const ev of evs) {
                        const color = domainColors[ev.domain] || '#888';
                        html += `<span style="color:${color};font-size:11px">●</span> ${esc(ev.title)}（${esc(domainLabel(ev.domain))}）<br/>`;
                    }
                    html += '</div>';
                }
                return html;
            },
        },
        legend: {
            top: 4,
            textStyle: { color: '#C6C0B4', fontSize: 11.5 },
            selected: { '大运区间': true, '流年运势': true, '流年柱状': false, '用户事件': true },
        },
        grid: { left: 48, right: 44, top: 48, bottom: 34 },
        xAxis: {
            type: 'category',
            data: yearLabels,
            boundaryGap: false,
            axisLabel: { fontSize: 10.5, color: '#A29B8E', interval: 2 },
            axisLine: { lineStyle: { color: 'rgba(216, 181, 116, 0.25)' } },
            splitLine: { show: false },
            axisTick: { alignWithLabel: true },
        },
        yAxis: [
            {
                name: '运势',
                nameTextStyle: { color: '#A29B8E', fontSize: 11 },
                type: 'value',
                min: 0,
                max: 1,
                axisLabel: { formatter: v => (v * 100).toFixed(0) + '%', fontSize: 10, color: '#A29B8E' },
                splitLine: { lineStyle: { color: 'rgba(255, 255, 255, 0.06)' } },
            },
            {
                name: '强度',
                nameTextStyle: { color: '#A29B8E', fontSize: 11 },
                type: 'value',
                min: 0,
                max: 100,
                axisLabel: { fontSize: 10, color: '#A29B8E' },
                splitLine: { show: false },
            },
        ],
        series: [
            {
                name: '大运区间',
                type: 'line',
                xAxisIndex: 0,
                yAxisIndex: 0,
                data: dayunLineData,
                lineStyle: { width: 0 },
                symbol: 'none',
                itemStyle: { color: '#D8B574' },
                markArea: {
                    silent: true,
                    data: markAreas,
                },
                markLine: markLines.length ? { silent: true, symbol: 'none', data: markLines } : undefined,
            },
            {
                name: '流年运势',
                type: 'line',
                xAxisIndex: 0,
                yAxisIndex: 0,
                data: liunianScores,
                smooth: 0.3,
                lineStyle: { color: '#5DA3E8', width: 2.2 },
                itemStyle: { color: '#5DA3E8' },
                areaStyle: { color: 'rgba(93, 163, 232, 0.10)' },
                connectNulls: true,
            },
            {
                name: '流年柱状',
                type: 'bar',
                xAxisIndex: 0,
                yAxisIndex: 1,
                data: liunianBars,
                barWidth: '58%',
                itemStyle: { color: 'rgba(216, 181, 116, 0.28)' },
            },
            {
                name: '用户事件',
                type: 'scatter',
                xAxisIndex: 0,
                yAxisIndex: 0,
                data: userEventScatters,
                label: { show: false },
            },
        ],
    };
}

function renderYearDetail(panel, year, timelineData, userEvents, eventMappingsByYear, birthYear) {
    const liunian = timelineData.liunian || [];
    const ln = liunian.find(l => Number(l.year) === year) || {};
    const dy = findDayunForYear(timelineData.dayun || [], birthYear, year);
    const age = year - birthYear;
    const mappings = eventMappingsByYear[year] || [];
    const evs = userEvents.filter(e => Number(e.event_year) === year);
    const warnings = (timelineData.future_warnings || []).filter(w => Number(w.year) === year);

    const scoreTxt = ln.score !== undefined && ln.score !== null ? (Number(ln.score) * 100).toFixed(0) + '%' : '暂无';
    const dayunTxt = dy ? `大运 ${esc(dy.gan_zhi || '')}（${dy.age}–${dy.end_age}岁） · ` : '';

    let html = `<div class="year-detail-header">
        <strong>${year}年</strong> <span class="year-detail-age">（${age}岁）</span>
        <span class="year-detail-score">${dayunTxt}流年 ${esc(ln.gan_zhi || '—')} · 参考分 ${scoreTxt}</span>
    </div>`;

    if (mappings.length) {
        html += '<div class="year-detail-section"><strong>命理分析</strong>';
        for (const m of mappings) {
            const domain = m.domain ? `<span class="em-domain">${esc(domainLabel(m.domain))}</span>` : '';
            const confidence = m.confidence !== undefined && m.confidence !== null ? (m.confidence * 100).toFixed(0) + '%' : '—';
            html += `<div class="em-item">${domain}${esc(m.tendency || m.event || '')} <span class="year-detail-muted">置信：${confidence}</span></div>`;
        }
        html += '</div>';
    }

    if (evs.length) {
        html += '<div class="year-detail-section"><strong>真实事件</strong>';
        for (const ev of evs) {
            html += `<div class="ev-item"><span class="ev-domain">${esc(domainLabel(ev.domain))}</span>${esc(ev.title)} <span class="year-detail-muted">影响 ${esc(ev.impact_level)} 级</span></div>`;
        }
        html += '</div>';
    }

    if (warnings.length) {
        html += '<div class="year-detail-section"><strong>关键提示</strong>';
        for (const w of warnings) {
            const urgency = ['low', 'medium', 'high'].includes(w.urgency) ? w.urgency : 'low';
            html += `<div class="warning-item urgency-${urgency}">${esc(w.message)}</div>`;
        }
        html += '</div>';
    }

    if (!mappings.length && !evs.length && !warnings.length) {
        html += '<div class="year-detail-empty">该年份暂无手动事件或额外提醒，可点击右上角「+ 添加事件」记录关键节点。</div>';
    }

    panel.innerHTML = html;
    panel._currentYear = year;
}

function bindDomainToggles(container, activeDomains, refreshChart) {
    container.querySelectorAll('.domain-toggle').forEach(btn => {
        btn.addEventListener('click', () => {
            const d = btn.dataset.domain;
            if (activeDomains.has(d)) {
                activeDomains.delete(d);
                btn.classList.remove('active');
            } else {
                activeDomains.add(d);
                btn.classList.add('active');
            }
            refreshChart();
        });
    });
}

function bindAddEventBtn(container, modal, birthYear) {
    const btn = container.querySelector('#timeline-add-event-btn');
    if (btn) {
        btn.addEventListener('click', () => {
            modal.show(birthYear);
        });
    }
}

function createAddEventModal(container, chartId, onSuccess) {
    let modalEl = null;

    function buildModal() {
        const overlay = document.createElement('div');
        overlay.className = 'modal-overlay';
        overlay.innerHTML = `
            <div class="modal-content">
                <h3>添加人生事件</h3>
                <form id="add-event-form" class="event-modal-form">
                    <div class="form-group">
                        <label>年份</label>
                        <input type="number" id="ev-year" min="1900" max="2100" placeholder="如 2020" required>
                    </div>
                    <div class="form-group">
                        <label>领域</label>
                        <select id="ev-domain">
                            <option value="career">事业</option>
                            <option value="wealth">财运</option>
                            <option value="relationship">感情</option>
                            <option value="health">健康</option>
                            <option value="family">家庭</option>
                            <option value="personality">性格</option>
                            <option value="study">学业</option>
                            <option value="annual_fortune">年运</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label>标题</label>
                        <input type="text" id="ev-title" maxlength="100" placeholder="事件标题" required>
                    </div>
                    <div class="form-group">
                        <label>描述</label>
                        <textarea id="ev-desc" rows="3" maxlength="2000" placeholder="详细描述（可选）"></textarea>
                    </div>
                    <div class="form-group">
                        <label>影响等级（1-5）</label>
                        <input type="number" id="ev-impact" min="1" max="5" value="3">
                    </div>
                    <div class="modal-actions">
                        <button type="submit" class="btn-primary">保存</button>
                        <button type="button" class="btn-cancel">取消</button>
                    </div>
                </form>
            </div>`;

        document.body.appendChild(overlay);
        modalEl = overlay;

        overlay.querySelector('.btn-cancel').addEventListener('click', () => hide());
        overlay.addEventListener('click', (e) => { if (e.target === overlay) hide(); });

        overlay.querySelector('#add-event-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const payload = {
                event_year: parseInt(overlay.querySelector('#ev-year').value, 10),
                domain: overlay.querySelector('#ev-domain').value,
                title: overlay.querySelector('#ev-title').value,
                description: overlay.querySelector('#ev-desc').value,
                impact_level: parseInt(overlay.querySelector('#ev-impact').value, 10),
            };

            try {
                const resp = await fetch(`${API}/charts/${encodeURIComponent(chartId)}/life-events`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload),
                });
                if (!resp.ok) throw new Error('保存失败');
                const saved = await resp.json();
                hide();
                onSuccess(saved);
            } catch (err) {
                alert('保存失败: ' + err.message);
            }
        });

        return overlay;
    }

    function show(suggestedYear) {
        if (!modalEl) buildModal();
        const now = new Date().getFullYear();
        modalEl.querySelector('#ev-year').value = suggestedYear || now;
        modalEl.style.display = 'flex';
    }

    function hide() {
        if (modalEl) modalEl.style.display = 'none';
    }

    return { show, hide };
}

function renderFutureWarnings(container, warnings) {
    const el = container.querySelector('#timeline-warnings');
    if (!el || !warnings.length) return;

    const now = new Date().getFullYear();
    const rank = { low: 0, medium: 1, high: 2 };
    const byYear = new Map();
    warnings.forEach(w => {
        if (w.year < now || w.year > now + 5) return;
        const item = byYear.get(w.year) || { year: w.year, urgency: 'low', msgs: [] };
        if (rank[w.urgency] !== undefined && rank[w.urgency] > rank[item.urgency]) {
            item.urgency = w.urgency;
        }
        if (w.message && !item.msgs.includes(w.message)) item.msgs.push(w.message);
        byYear.set(w.year, item);
    });

    const next5 = Array.from(byYear.values()).sort((a, b) => a.year - b.year).slice(0, 5);
    if (!next5.length) return;

    el.innerHTML = `<div class="warnings-title">未来5年关键节点</div>
        ${next5.map(item => {
            return `
            <div class="warning-badge urgency-${item.urgency}">
                <span class="warning-year">${esc(item.year)}年</span>
                <span class="warning-msg">${esc(item.msgs.join('；'))}</span>
            </div>`;
        }).join('')}`;
}

let _echarts = null;
async function loadEcharts() {
    if (_echarts) return _echarts;
    if (window.echarts) {
        _echarts = window.echarts;
        return _echarts;
    }
    throw new Error('图表库未加载，请刷新页面重试');
}
