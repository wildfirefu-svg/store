# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for 玄机子 desktop app."""
import sys
from pathlib import Path

root = Path('.')

a = Analysis(
    ['desktop_app.py'],
    # zeri/liunian_calendar/name_analysis/name_wuxing_data/case_retrieval/bazi_kb/hehun
    # 只在 knowledge-base/ 里，Analysis 阶段必须把该子目录加入搜索路径（e428 失败的 7 项）。
    pathex=[str(root), str(root / 'knowledge-base')],
    binaries=[],
    datas=[
        ('templates', 'templates'),
        ('static', 'static'),
        ('knowledge-base', 'knowledge-base'),
        ('prompts', 'prompts'),
        ('report_to_pdf.py', '.'),
        ('config.py', '.'),
        # R-72：案例检索回退路径读的基准盘；缺它则 /api/tools/case/search 恒空。
        ('tests/benchmark_charts', 'tests/benchmark_charts'),
    ],
    hiddenimports=[
        'uvicorn.loops.auto',
        'uvicorn.protocols.http.httptools_impl',
        'uvicorn.protocols.http.auto',
        'uvicorn.logging',
        'fastapi',
        'pydantic',
        'pydantic.deprecated.decorator',
        'sqlite3',
        'json',
        'asyncio',
        'fpdf',
        'importlib.util',
        'auto_analyzer',
        'config',
        'claude_api',
        'report_builder',
        'report_to_pdf',
        'lunar_calendar',
        # Lazily imported by api_server._import_tool / report_to_pdf; PyInstaller
        # cannot see them statically, so they must be declared explicitly.
        'zeri',
        'liunian_calendar',
        'name_analysis',
        'name_wuxing_data',
        'case_retrieval',
        'bazi_kb',
        'hehun',
        'chart_to_image',
        # chart_to_image renders PNG charts with matplotlib (kept per D07).
        'matplotlib',
        'matplotlib.pyplot',
        'numpy',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tests',
        'docs',
        'reports',
        'quality',
        'tools',
        'scipy',
        'pandas',
        'playwright',
        'pytest',
        'pip',
        'setuptools',
        'tkinter',
        # R-48（e506 裁定 3）：训练/向量栈只被 case_retrieval / case_dense_index /
        # case_reranker 的函数体内延迟导入，且每条都有 ImportError 兜底；
        # r126 首版也不含它们。保留 PDF(fpdf/report_to_pdf)、制图(matplotlib) 与
        # 知识库检索(bazi_kb/gejue/shensha FTS)，向量检索按默认关闭的 BAZI_RAG_VECTOR 降级。
        'torch',
        'transformers',
        'sentence_transformers',
        'chromadb',
        'onnxruntime',
        'sklearn',
    ],
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    [],
    exclude_binaries=True,
    name='XuanJiZi',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    console=False,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='XuanJiZi',
)
