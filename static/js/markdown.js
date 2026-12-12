// ================================================================
// 玄机子 Frontend — Markdown 渲染与机读摘要过滤
// ================================================================

export function _escHtml(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

// 历史聊天记录里存过 <b>/<br> 等标签，气泡只显示纯文本，渲染前先还原
export function _plainText(s) {
    return String(s == null ? '' : s)
        .replace(/<br\s*\/?>/gi, '\n')
        .replace(/<\/?(?:b|strong|i|em)\b[^>]*>/gi, '');
}

export function _renderInline(raw) {
    return _escHtml(String(raw == null ? '' : raw))
        .replace(/`([^`\n]+)`/g, '<code>$1</code>')
        .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
        .replace(/(?<!\*)\*([^*\n]+)\*(?!\*)/g, '<em>$1</em>');
}

export function _renderMdTable(lines) {
    const parseRow = function(line) {
        return line.replace(/^\||\|$/g, '').split('|').map(function(c) {
            return _renderInline(c.trim());
        });
    };
    const header = parseRow(lines[0]);
    const wide = header.length >= 6 ? ' class="table-wide"' : '';
    let h = '<div class="table-scroll"><table' + wide + '><thead><tr>';
    header.forEach(function(c) { h += '<th>' + c + '</th>'; });
    h += '</tr></thead><tbody>';
    for (let i = 2; i < lines.length; i++) {
        const cells = parseRow(lines[i]);
        h += '<tr>';
        cells.forEach(function(c) { h += '<td>' + c + '</td>'; });
        h += '</tr>';
    }
    h += '</tbody></table></div>';
    return h;
}

export function _renderMdBlock(block) {
    return String(block == null ? '' : block)
        .replace(/^#### (.+)$/gm, function(_, t) { return '<h4>' + _renderInline(t) + '</h4>'; })
        .replace(/^### (.+)$/gm, function(_, t) { return '<h3>' + _renderInline(t) + '</h3>'; })
        .replace(/^## (.+)$/gm, function(_, t) { return '<h2>' + _renderInline(t) + '</h2>'; })
        .replace(/^# (.+)$/gm, function(_, t) { return '<h1>' + _renderInline(t) + '</h1>'; })
        .replace(/^(?:-{3,}|\*{3,})$/gm, '<hr>')
        .replace(/^- (.+)$/gm, function(_, t) { return '<li>' + _renderInline(t) + '</li>'; })
        .replace(/^(?!<(?:h[1-4]|li|hr)>)(.+)$/gm, function(_, t) { return _renderInline(t); })
        .replace(/\n/g, '<br>');
}

const _SRP_KEY_RE = /xuanjizi_srp_v1|"prompt_version"|"reasoning_protocol"|"revised_section"|"severity_items"|"counter_evidence"|"domain_judgments"|"event_mappings"/;
const _SUMMARY_HEADING_TAIL_RE = /(?:^|\n+)#{1,3}\s*(?:[一二三四五六七八九十\d]+[、.．\s]*)?结构化摘要\s*$/;
const _FENCE_RE = /^\s*```/;

// 机读结构化摘要（xuanjizi_srp_v1）识别：命中则折叠或剥离，不裸露在用户正文
function _isSrpJson(text) {
    return text.indexOf('{') !== -1 && _SRP_KEY_RE.test(text);
}

function _stripTrailingSummaryHeading(text) {
    return text.replace(_SUMMARY_HEADING_TAIL_RE, '').replace(/\n+$/, '');
}

function _splitLeadingBareJson(block) {
    if (!_isSrpJson(block)) return null;
    const lines = block.split('\n');
    for (let i = 0; i < lines.length; i++) {
        if (/^\s*\{/.test(lines[i])) {
            const tail = lines.slice(i).join('\n');
            if (_isSrpJson(tail)) {
                return {
                    before: _stripTrailingSummaryHeading(lines.slice(0, i).join('\n')),
                    json: tail,
                };
            }
        }
    }
    return { before: '', json: block };
}

function _stripBareSrpFromText(text, keptParts) {
    const blocks = text.split(/\n\n/);
    const keptBlocks = [];
    for (let i = 0; i < blocks.length; i++) {
        const block = blocks[i];
        const split = _splitLeadingBareJson(block);
        if (split) {
            if (split.before.trim()) {
                keptBlocks.push(split.before);
            } else if (keptBlocks.length > 0) {
                const prev = _stripTrailingSummaryHeading(keptBlocks[keptBlocks.length - 1]);
                if (prev) keptBlocks[keptBlocks.length - 1] = prev;
                else keptBlocks.pop();
            } else if (keptParts && keptParts.length > 0) {
                const prevPart = _stripTrailingSummaryHeading(keptParts[keptParts.length - 1]);
                if (prevPart) keptParts[keptParts.length - 1] = prevPart;
                else keptParts.pop();
            }
            continue;
        }
        keptBlocks.push(block);
    }
    return keptBlocks.join('\n\n');
}

// 剥离聊天/流式文本中的机读 JSON（含未闭合流式围栏与孤立「结构化摘要」小节标题）
export function stripMachineJson(text) {
    if (!text) return '';
    const lines = String(text).split('\n');
    const keptParts = [];
    let i = 0;
    while (i < lines.length) {
        let fenceStart = -1;
        for (let j = i; j < lines.length; j++) {
            if (_FENCE_RE.test(lines[j])) { fenceStart = j; break; }
        }
        if (fenceStart === -1) {
            const clean = _stripBareSrpFromText(lines.slice(i).join('\n'), keptParts);
            if (clean.trim()) keptParts.push(clean);
            break;
        }
        if (fenceStart > i) {
            const cleanBefore = _stripBareSrpFromText(lines.slice(i, fenceStart).join('\n'), keptParts);
            if (cleanBefore.trim()) keptParts.push(cleanBefore);
        }
        let fenceEnd = -1;
        for (let j = fenceStart + 1; j < lines.length; j++) {
            if (_FENCE_RE.test(lines[j])) { fenceEnd = j; break; }
        }
        const code = fenceEnd === -1
            ? lines.slice(fenceStart + 1).join('\n')
            : lines.slice(fenceStart + 1, fenceEnd).join('\n');
        const rawFence = fenceEnd === -1
            ? lines.slice(fenceStart).join('\n')
            : lines.slice(fenceStart, fenceEnd + 1).join('\n');
        if (_isSrpJson(code)) {
            if (keptParts.length > 0) {
                const prev = _stripTrailingSummaryHeading(keptParts[keptParts.length - 1]);
                if (prev) keptParts[keptParts.length - 1] = prev;
                else keptParts.pop();
            }
        } else {
            keptParts.push(rawFence);
        }
        i = (fenceEnd === -1) ? lines.length : fenceEnd + 1;
    }
    return keptParts.join('\n\n').trim();
}

function _renderCode(code) {
    return '<pre><code>' + _escHtml(code) + '</code></pre>';
}

function _foldMachineJson(code) {
    return '<details class="machine-json"><summary>机读摘要（调试）</summary>' +
        _renderCode(code) + '</details>';
}

function _trimLastRenderedHeading(parts) {
    if (!parts.length) return;
    parts[parts.length - 1] = parts[parts.length - 1]
        .replace(/(?:<br>)*<h[1-4](?:\s+id="[^"]*")?>(?:[一二三四五六七八九十\d]+[、.．\s]*)?结构化摘要<\/h[1-4]>(?:<br>)*$/i, '');
    if (!parts[parts.length - 1].trim()) parts.pop();
}

const _TABLE_SEP_RE = /^\|[\s\-:|]*\-+[\s\-:|]*\|$/;
const _UL_RE = /^[-*•]\s+(.*)$/;
const _OL_RE = /^\d+[.、]\s+(.*)$/;
const _QUOTE_RE = /^>\s?(.*)$/;
const _HR_RE = /^(?:-{3,}|\*{3,})$/;
const _HEADING_RE = /^(#{1,4})\s+(.+)$/;
const _PLAIN_SUMMARY_RE = /白话(?:人生)?重点总结/;

function _isSpecialLine(line) {
    const t = line.trim();
    return !t
        || _HR_RE.test(t)
        || _HEADING_RE.test(t)
        || _QUOTE_RE.test(line)
        || _UL_RE.test(line)
        || _OL_RE.test(line)
        || t.startsWith('|');
}

function _plainTitle(raw) {
    return String(raw || '')
        .replace(/\*\*(.+?)\*\*/g, '$1')
        .replace(/`([^`]+)`/g, '$1')
        .replace(/\*([^*]+)\*/g, '$1')
        .trim();
}

function _renderText(text, state) {
    const lines = String(text || '').split('\n');
    const out = [];
    let i = 0;

    function _pushPlainTextBlock(rawBlock) {
        const subLines = rawBlock.split('\n');
        let idx = 0;
        while (idx < subLines.length) {
            const cur = subLines[idx];
            if (!cur.trim()) { idx++; continue; }
            const hm = _HEADING_RE.exec(cur.trim());
            if (hm) {
                const level = hm[1].length;
                const rawTitle = hm[2].trim();
                if (level === 2) {
                    if (state.inPlainSummary) {
                        out.push('</section>');
                        state.inPlainSummary = false;
                    }
                    state.secSeq += 1;
                    const secId = 'rpt-sec-' + state.secSeq;
                    const isPlainSummary = _PLAIN_SUMMARY_RE.test(rawTitle);
                    state.toc.push({ id: secId, title: _plainTitle(rawTitle), isPlainSummary: isPlainSummary });
                    if (isPlainSummary) {
                        out.push('<section class="report-plain-summary">');
                        state.inPlainSummary = true;
                    }
                    out.push('<h2 id="' + secId + '">' + _renderInline(rawTitle) + '</h2>');
                } else {
                    out.push('<h' + level + '>' + _renderInline(rawTitle) + '</h' + level + '>');
                }
                idx++;
                continue;
            }
            if (_HR_RE.test(cur.trim())) {
                out.push('<hr>');
                idx++;
                continue;
            }
            const pLines = [];
            while (idx < subLines.length && subLines[idx].trim() && !_HEADING_RE.test(subLines[idx].trim()) && !_HR_RE.test(subLines[idx].trim())) {
                pLines.push(_renderInline(subLines[idx]));
                idx++;
            }
            if (pLines.length) out.push('<p>' + pLines.join('<br>') + '</p>');
        }
    }

    while (i < lines.length) {
        const line = lines[i];
        const trimmed = line.trim();
        if (!trimmed) { i++; continue; }

        // 裸机读 JSON 块检测（按空行块检查，防止把前置正文吞掉）
        if (/^\s*\{/.test(line) || line.indexOf('{') !== -1 || (i + 1 < lines.length && !_isSpecialLine(line))) {
            let blockEnd = i + 1;
            while (blockEnd < lines.length && lines[blockEnd].trim() && !_FENCE_RE.test(lines[blockEnd])) blockEnd++;
            const chunk = lines.slice(i, blockEnd).join('\n');
            if (_isSrpJson(chunk)) {
                const split = _splitLeadingBareJson(chunk);
                if (split) {
                    if (split.before.trim()) {
                        _pushPlainTextBlock(split.before);
                    } else {
                        _trimLastRenderedHeading(out);
                    }
                    if (state.inPlainSummary) {
                        out.push('</section>');
                        state.inPlainSummary = false;
                    }
                    out.push(_foldMachineJson(split.json));
                    i = blockEnd;
                    continue;
                }
            }
        }

        // 表格块
        if (trimmed.startsWith('|') && i + 1 < lines.length && _TABLE_SEP_RE.test(lines[i + 1].trim())) {
            let tEnd = i + 2;
            while (tEnd < lines.length && lines[tEnd].trim().startsWith('|')) tEnd++;
            out.push(_renderMdTable(lines.slice(i, tEnd)));
            i = tEnd;
            continue;
        }

        // 分隔线
        if (_HR_RE.test(trimmed)) {
            out.push('<hr>');
            i++;
            continue;
        }

        // 标题 h1-h4
        const hm = _HEADING_RE.exec(trimmed);
        if (hm) {
            const level = hm[1].length;
            const rawTitle = hm[2].trim();
            if (level === 2) {
                if (state.inPlainSummary) {
                    out.push('</section>');
                    state.inPlainSummary = false;
                }
                state.secSeq += 1;
                const secId = 'rpt-sec-' + state.secSeq;
                const isPlainSummary = _PLAIN_SUMMARY_RE.test(rawTitle);
                state.toc.push({ id: secId, title: _plainTitle(rawTitle), isPlainSummary: isPlainSummary });
                if (isPlainSummary) {
                    out.push('<section class="report-plain-summary">');
                    state.inPlainSummary = true;
                }
                out.push('<h2 id="' + secId + '">' + _renderInline(rawTitle) + '</h2>');
            } else {
                out.push('<h' + level + '>' + _renderInline(rawTitle) + '</h' + level + '>');
            }
            i++;
            continue;
        }

        // 引用块
        if (_QUOTE_RE.test(line)) {
            const qLines = [];
            while (i < lines.length && _QUOTE_RE.test(lines[i])) {
                qLines.push(_renderInline(_QUOTE_RE.exec(lines[i])[1]));
                i++;
            }
            out.push('<blockquote>' + qLines.join('<br>') + '</blockquote>');
            continue;
        }

        // 无序列表
        if (_UL_RE.test(line)) {
            const items = [];
            while (i < lines.length && _UL_RE.test(lines[i])) {
                items.push('<li>' + _renderInline(_UL_RE.exec(lines[i])[1]) + '</li>');
                i++;
            }
            out.push('<ul>' + items.join('') + '</ul>');
            continue;
        }

        // 有序列表
        if (_OL_RE.test(line)) {
            const items = [];
            while (i < lines.length && _OL_RE.test(lines[i])) {
                items.push('<li>' + _renderInline(_OL_RE.exec(lines[i])[1]) + '</li>');
                i++;
            }
            out.push('<ol>' + items.join('') + '</ol>');
            continue;
        }

        // 普通段落
        const pLines = [];
        while (i < lines.length && !_isSpecialLine(lines[i])) {
            pLines.push(_renderInline(lines[i]));
            i++;
        }
        if (pLines.length) {
            out.push('<p>' + pLines.join('<br>') + '</p>');
        } else {
            // 兜底：避免未匹配的 | 开头普通行死循环
            out.push('<p>' + _renderInline(lines[i]) + '</p>');
            i++;
        }
    }
    return out.join('');
}

function _buildTocHtml(toc) {
    if (!toc || toc.length < 3) return '';
    const items = toc.map(function(item) {
        const cls = 'report-toc-item' + (item.isPlainSummary ? ' report-toc-highlight' : '');
        return '<a href="#' + _escHtml(item.id) + '" class="' + cls + '" data-target="' + _escHtml(item.id) + '">' + _escHtml(item.title) + '</a>';
    }).join('');
    return '<nav class="report-toc" aria-label="报告目录"><span class="report-toc-label">目录</span>' + items + '</nav>';
}

export function renderMarkdown(md, options) {
    if (!md) return '';
    const lines = String(md).split('\n');
    const parts = [];
    const state = { secSeq: 0, toc: [], inPlainSummary: false };
    let i = 0;
    while (i < lines.length) {
        let fenceStart = -1;
        for (let j = i; j < lines.length; j++) {
            if (_FENCE_RE.test(lines[j])) { fenceStart = j; break; }
        }
        if (fenceStart === -1) {
            const rendered = _renderText(lines.slice(i).join('\n'), state);
            if (rendered) parts.push(rendered);
            break;
        }
        if (fenceStart > i) {
            const before = _renderText(lines.slice(i, fenceStart).join('\n'), state);
            if (before) parts.push(before);
        }
        let fenceEnd = -1;
        for (let j = fenceStart + 1; j < lines.length; j++) {
            if (_FENCE_RE.test(lines[j])) { fenceEnd = j; break; }
        }
        const code = fenceEnd === -1
            ? lines.slice(fenceStart + 1).join('\n')
            : lines.slice(fenceStart + 1, fenceEnd).join('\n');
        if (_isSrpJson(code)) {
            _trimLastRenderedHeading(parts);
            if (state.inPlainSummary) {
                parts.push('</section>');
                state.inPlainSummary = false;
            }
            parts.push(_foldMachineJson(code));
        } else {
            parts.push(_renderCode(code));
        }
        i = (fenceEnd === -1) ? lines.length : fenceEnd + 1;
    }
    if (state.inPlainSummary) {
        parts.push('</section>');
        state.inPlainSummary = false;
    }
    const bodyHtml = parts.join('');
    const showToc = !options || options.toc !== false;
    const tocHtml = showToc ? _buildTocHtml(state.toc) : '';
    return tocHtml + bodyHtml;
}
