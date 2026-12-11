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

export function _renderMdTable(lines) {
    const parseRow = function(line) {
        return line.replace(/^\||\|$/g, '').split('|').map(function(c) {
            return _escHtml(c.trim()).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');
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
    return block
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
        .replace(/^### (.+)$/gm, '<h3>$1</h3>')
        .replace(/^## (.+)$/gm, '<h2>$1</h2>')
        .replace(/^# (.+)$/gm, '<h1>$1</h1>')
        .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
        .replace(/^- (.+)$/gm, '<li>$1</li>')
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
        .replace(/(?:<br>)*<h[1-3]>(?:[一二三四五六七八九十\d]+[、.．\s]*)?结构化摘要<\/h[1-3]>(?:<br>)*$/i, '');
    if (!parts[parts.length - 1].trim()) parts.pop();
}

function _renderText(text) {
    const blocks = text.split(/\n\n/);
    const out = [];
    for (let i = 0; i < blocks.length; i++) {
        const block = blocks[i];
        const lines = block.split('\n');
        if (lines.length >= 2 && lines[0].startsWith('|') && /^\|[\s\-:|]*\-+[\s\-:|]*\|$/.test(lines[1])) {
            out.push(_renderMdTable(lines));
            continue;
        }
        if (/^-{3,}$/.test(block.trim())) {
            out.push('<hr>');
            continue;
        }
        const split = _splitLeadingBareJson(block);
        if (split) {
            if (split.before.trim()) {
                out.push(_renderMdBlock(split.before));
            } else {
                _trimLastRenderedHeading(out);
            }
            out.push(_foldMachineJson(split.json));
            continue;
        }
        const nonEmpty = lines.filter(function(l) { return l.trim() !== ''; });
        if (nonEmpty.length > 0 && nonEmpty.some(function(l) { return /^>\s?/.test(l); })) {
            const runs = [];
            let cur = null;
            lines.forEach(function(l) {
                if (l.trim() === '') return;
                const isQuote = /^>\s?/.test(l);
                if (isQuote !== cur) {
                    runs.push({ quote: isQuote, body: [] });
                    cur = isQuote;
                }
                runs[runs.length - 1].body.push(isQuote ? l.replace(/^>\s?/, '') : l);
            });
            runs.forEach(function(run) {
                const text = run.body.join('\n');
                if (run.quote) out.push('<blockquote>' + _renderMdBlock(text) + '</blockquote>');
                else out.push(_renderMdBlock(text));
            });
            continue;
        }
        if (nonEmpty.length > 0 && nonEmpty.every(function(l) { return /^- /.test(l); })) {
            out.push('<ul>' + nonEmpty.map(function(l) { return _renderMdBlock(l); }).join('') + '</ul>');
            continue;
        }
        out.push(_renderMdBlock(block));
    }
    return out.join('<br><br>');
}

export function renderMarkdown(md) {
    if (!md) return '';
    const lines = String(md).split('\n');
    const parts = [];
    let i = 0;
    while (i < lines.length) {
        let fenceStart = -1;
        for (let j = i; j < lines.length; j++) {
            if (_FENCE_RE.test(lines[j])) { fenceStart = j; break; }
        }
        if (fenceStart === -1) {
            const rendered = _renderText(lines.slice(i).join('\n'));
            if (rendered) parts.push(rendered);
            break;
        }
        if (fenceStart > i) {
            const before = _renderText(lines.slice(i, fenceStart).join('\n'));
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
            parts.push(_foldMachineJson(code));
        } else {
            parts.push(_renderCode(code));
        }
        i = (fenceEnd === -1) ? lines.length : fenceEnd + 1;
    }
    return parts.join('<br><br>');
}
