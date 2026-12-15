#!/usr/bin/env python3
"""v1.1 批次 D（项 4）：report_to_pdf 排版升级回归。

覆盖：随包字体机制（assets/fonts + sys._MEIPASS 回退）、Markdown 引用块
解析与渲染、「白话重点总结」高亮卡片合并、PDF 大纲书签（start_section）、
跨页表格重绘表头。
"""

import io
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import report_to_pdf as rp

pypdf = pytest.importorskip('pypdf')


def _gen_pdf(lines, template='dark'):
    """generate_pdf 到临时目录，返回 (pdf_path, PdfReader)。"""
    base = tempfile.gettempdir()
    md_path = os.path.join(base, 'v11d_case.md')
    pdf_path = os.path.join(base, 'v11d_case.pdf')
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    try:
        rp.generate_pdf(md_path, pdf_path, template=template)
        with open(pdf_path, 'rb') as f:
            data = f.read()
        reader = pypdf.PdfReader(io.BytesIO(data))
        return pdf_path, reader
    finally:
        if os.path.isfile(md_path):
            os.unlink(md_path)


def _flatten_outline(reader):
    out = []

    def walk(items, depth=0):
        for it in items:
            if isinstance(it, list):
                walk(it, depth + 1)
            else:
                out.append((depth, it.title))

    walk(reader.outline)
    return out


class TestBundledFonts:
    def test_bundled_font_dir_resolves_repo_assets(self):
        d = rp._bundled_font_dir()
        assert d is not None
        assert os.path.basename(d) == 'fonts'
        assert os.path.isdir(d)

    def test_font_candidates_start_with_bundled_entries(self):
        assert rp.FONT_CANDIDATES_HEADER[0].endswith('xuanjizi-header.ttf')
        assert rp.FONT_CANDIDATES_BODY[0].endswith('xuanjizi-body.ttf')
        # 系统字体回退仍在候选表内
        assert 'C:/Windows/Fonts/simhei.ttf' in rp.FONT_CANDIDATES_HEADER
        assert 'C:/Windows/Fonts/simkai.ttf' in rp.FONT_CANDIDATES_BODY

    def test_bundled_candidates_with_custom_dir(self, tmp_path, monkeypatch):
        fake = tmp_path / 'fonts'
        fake.mkdir()
        (fake / 'xuanjizi-header.ttf').write_bytes(b'fake-font')
        monkeypatch.setattr(rp, '_bundled_font_dir', lambda: str(fake))
        cands = rp._bundled_candidates(rp._BUNDLED_HEADER_FILES)
        assert cands[0] == str(fake / 'xuanjizi-header.ttf')
        assert os.path.exists(rp._first_existing(cands))

    def test_first_existing_skips_none_entries(self):
        assert rp._first_existing([None, '/nonexistent/a.ttf']) == '/nonexistent/a.ttf'

    def test_bundled_candidates_empty_dir_returns_empty(self, monkeypatch):
        monkeypatch.setattr(rp, '_bundled_font_dir', lambda: None)
        assert rp._bundled_candidates(('x.ttf',)) == []

    def test_repo_bundled_fonts_are_used_and_embedded(self):
        """R-77：随包 OFL 字体实际生效——生成 PDF 时使用并内嵌 XuanJiZiSans，而非系统回退字体。"""
        assert rp.FONT_HEADER.endswith('xuanjizi-header.ttf')
        assert rp.FONT_BODY.endswith('xuanjizi-body.ttf')
        assert os.path.isfile(rp.FONT_HEADER) and os.path.isfile(rp.FONT_BODY)
        pdf_path, reader = _gen_pdf([
            '# 随包字体核验', '', '日主乙木，取用离火。', '', '## 小节', '', '正文段落。',
        ])
        try:
            names = set()
            for page in reader.pages:
                res = page.get('/Resources')
                if res is None:
                    continue
                fonts = res.get('/Font')
                if fonts is None:
                    continue
                for _key, ref in fonts.get_object().items():
                    names.add(str(ref.get_object().get('/BaseFont')))
            joined = ' '.join(names)
            assert 'XuanJiZiSans' in joined, names
            assert 'SimHei' not in joined and 'SimKai' not in joined, names
            text = ''.join((p.extract_text() or '') for p in reader.pages)
            assert '随包字体核验' in text and '日主乙木' in text
        finally:
            if os.path.isfile(pdf_path):
                os.unlink(pdf_path)

    def test_bundled_font_license_is_preserved(self):
        fonts_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'fonts')
        license_path = os.path.join(fonts_dir, 'LICENSE-NotoSansSC.txt')
        assert os.path.isfile(license_path)
        content = open(license_path, encoding='utf-8').read()
        assert 'SIL Open Font License' in content
        assert 'Reserved Font Name' in content


class TestQuoteBlocks:
    def test_consecutive_quote_lines_merge_into_one_block(self):
        blocks = rp.parse_markdown_to_blocks([
            '> 第一行', '> 第二行', '', '普通段落',
        ])
        quotes = [b for b in blocks if b[0] == 'quote']
        assert len(quotes) == 1
        assert '第一行' in quotes[0][1] and '第二行' in quotes[0][1]
        assert any(b[0] == 'para' for b in blocks)

    def test_draw_quote_advances_and_empty_is_noop(self):
        pdf = rp.BaziReportPDF('dark')
        pdf.add_page()
        y0 = pdf.get_y()
        pdf.draw_quote('')
        assert pdf.get_y() == y0  # 空引用块不产生输出
        pdf.draw_quote('引用内容：日主乙木，取用离火。')
        assert pdf.get_y() > y0

    def test_quote_renders_in_all_templates(self):
        lines = ['# 报告', '', '> 引用文字', '', '## 小节', '', '正文。']
        for tpl in ('dark', 'modern', 'scroll', 'night'):
            pdf_path, reader = _gen_pdf(lines, template=tpl)
            try:
                assert len(reader.pages) >= 1
                assert os.path.getsize(pdf_path) > 100
            finally:
                if os.path.isfile(pdf_path):
                    os.unlink(pdf_path)


class TestSummaryCard:
    def test_summary_section_merged_into_single_block(self):
        blocks = rp.parse_markdown_to_blocks([
            '## 白话重点总结', '要点一。', '', '- 列表要点', '要点二。', '## 下一节',
        ])
        merged = rp._merge_summary_card(blocks)
        kinds = [b[0] for b in merged]
        assert kinds.count('summary') == 1
        # 卡片吸收标题与其后续段落，但下一个标题必须原样保留
        assert kinds == ['summary', 'h2']
        assert merged[1][1] == '下一节'
        title, body = merged[0][1]
        assert '白话重点总结' in title
        assert '要点一' in body and '要点二' in body and '列表要点' in body

    def test_summary_merge_stops_at_next_heading(self):
        blocks = rp.parse_markdown_to_blocks([
            '### 白话重点总结', '要点。', '## 下一个标题', '正文',
        ])
        merged = rp._merge_summary_card(blocks)
        kinds = [b[0] for b in merged]
        assert kinds == ['summary', 'h2', 'para']

    def test_draw_summary_card_renders_and_advances(self):
        pdf = rp.BaziReportPDF('dark')
        pdf.add_page()
        y0 = pdf.get_y()
        pdf.draw_summary_card('## 白话重点总结', '要点一。\n\n要点二。')
        assert pdf.get_y() > y0 + 10

    def test_summary_card_end_to_end_all_templates(self):
        lines = [
            '# 报告', '',
            '## 白话重点总结', '整体格局中和。', '', '- 事业宜稳',
            '', '## 第一节', '正文。',
        ]
        for tpl in ('dark', 'modern', 'scroll', 'night'):
            pdf_path, reader = _gen_pdf(lines, template=tpl)
            try:
                # 总结卡吸收标题后，大纲里不应再出现「白话重点总结」书签
                titles = [t for _, t in _flatten_outline(reader)]
                assert all('白话重点总结' not in t for t in titles)
            finally:
                if os.path.isfile(pdf_path):
                    os.unlink(pdf_path)


class TestBookmarks:
    def test_headings_produce_nested_outline(self):
        lines = [
            '# 主标题', '',
            '## 第一节', '正文。',
            '### 子节', '正文。',
            '## 第二节', '正文。',
        ]
        pdf_path, reader = _gen_pdf(lines)
        try:
            flat = _flatten_outline(reader)
            titles = [t for _, t in flat]
            assert '主标题' in titles
            assert '第一节' in titles and '第二节' in titles
            # h1 -> 级 0，h2 -> 级 1
            lv = {t: d for d, t in flat}
            assert lv['主标题'] == 0
            assert lv['第一节'] == 1
        finally:
            if os.path.isfile(pdf_path):
                os.unlink(pdf_path)


class TestTablePagination:
    def test_long_table_splits_across_pages(self):
        lines = ['# 报告', '', '## 长表', '', '| 列一 | 列二 |', '|---|---|']
        for i in range(60):
            lines.append('| 数据%d | 说明第%d行 |' % (i, i))
        pdf_path, reader = _gen_pdf(lines)
        try:
            assert len(reader.pages) >= 2  # 跨页断行发生
        finally:
            if os.path.isfile(pdf_path):
                os.unlink(pdf_path)

    def test_draw_table_render_helpers_shapes(self):
        pdf = rp.BaziReportPDF('dark')
        pdf.add_page()
        rows = [['列一', '列二'], ['甲', '乙'], ['丙', '丁']]
        col_w = pdf._calc_col_widths(2, rows, pdf.w - pdf.l_margin - pdf.r_margin)
        hh = pdf._measure_table_row(rows[0], 2, col_w, 4.8, 2.0, 1.2)
        assert hh > 0
        y0 = pdf.get_y()
        pdf._render_table_row(rows[0], 0, 2, col_w, 7.5, 4.8, 2.0, 1.2, pdf.l_margin, hh)
        assert pdf.get_y() > y0


class TestRegression:
    def test_minimal_report_still_generates(self):
        pdf_path, reader = _gen_pdf(['# 简单报告', '', '一段正文。'])
        try:
            assert os.path.getsize(pdf_path) > 100
            assert len(reader.pages) >= 1
        finally:
            if os.path.isfile(pdf_path):
                os.unlink(pdf_path)
