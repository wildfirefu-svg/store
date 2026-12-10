// ================================================================
// 玄机子 Frontend — Markdown 渲染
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
        return line.replace(/^\||\|$/g, '').split('|').map(function(c) { return _escHtml(c.trim()); });
    };
    const header = parseRow(lines[0]);
    let h = '<table><thead><tr>';
    header.forEach(function(c) { h += '<th>' + c + '</th>'; });
    h += '</tr></thead><tbody>';
    for (let i = 2; i < lines.length; i++) {
        const cells = parseRow(lines[i]);
        h += '<tr>';
        cells.forEach(function(c) { h += '<td>' + c + '</td>'; });
        h += '</tr>';
    }
    h += '</tbody></table>';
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

// 机读结构化摘要（xuanjizi_srp_v1）识别：命中则折叠为可展开的调试块，不裸露在报告正文
function _isSrpJson(text) {
    return text.indexOf('{') !== -1 &&
        /xuanjizi_srp_v1|"reasoning_protocol"|"severity_items"|"domain_judgments"|"event_mappings"/.test(text);
}

function _renderCode(code) {
    return '<pre><code>' + _escHtml(code) + '</code></pre>';
}

function _foldMachineJson(code) {
    return '<details class="machine-json"><summary>机读摘要（调试）</summary>' +
        _renderCode(code) + '</details>';
}

function _renderText(text) {
    const blocks = text.split(/\n\n/);
    return blocks.map(function(block) {
        const lines = block.split('\n');
        if (lines.length >= 2 && lines[0].startsWith('|') && /^[\s\-:|]*\-+[\s\-:|]*\|$/.test(lines[1])) {
            return _renderMdTable(lines);
        }
        if (_isSrpJson(block)) {
            return _foldMachineJson(block);
        }
        const nonEmpty = lines.filter(function(l) { return l.trim() !== ''; });
        if (nonEmpty.length > 0 && nonEmpty.every(function(l) { return /^- /.test(l); })) {
            return '<ul>' + nonEmpty.map(function(l) { return _renderMdBlock(l); }).join('') + '</ul>';
        }
        return _renderMdBlock(block);
    }).join('<br><br>');
}

const _FENCE_RE = /^\s*```/;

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
            parts.push(_renderText(lines.slice(i).join('\n')));
            break;
        }
        if (fenceStart > i) {
            parts.push(_renderText(lines.slice(i, fenceStart).join('\n')));
        }
        let fenceEnd = -1;
        for (let j = fenceStart + 1; j < lines.length; j++) {
            if (_FENCE_RE.test(lines[j])) { fenceEnd = j; break; }
        }
        const code = fenceEnd === -1
            ? lines.slice(fenceStart + 1).join('\n')
            : lines.slice(fenceStart + 1, fenceEnd).join('\n');
        parts.push(_isSrpJson(code) ? _foldMachineJson(code) : _renderCode(code));
        i = (fenceEnd === -1) ? lines.length : fenceEnd + 1;
    }
    return parts.join('<br><br>');
}
