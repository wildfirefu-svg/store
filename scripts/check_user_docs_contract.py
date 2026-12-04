"""校验面向用户的文档里「可机检的事实」是否与代码一致（只读）。

动机：`docs/user/*.md` 是交付物的一部分，里面的环境变量名、默认值、目录名、命令开关、端点路径
一旦与代码漂移，用户就会照着错的说明操作。历史上有过同类问题（quickstart 曾把 PDF 说明写成会
重调模型、known-limitations 数字过期、隐私说明把默认库路径写成程序目录等），但此前没有自动检查。

做法：维护一张「文档声明 → 代码证据」的对照表。每条声明必须在文档里出现（锚点，纯文本包含），
且在代码里找到对应字面量（同样纯文本包含，避免正则转义脆弱）。任一条不满足即 FAIL 并打印条目。

用法：python scripts/check_user_docs_contract.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]

# (claim_id, doc_path, doc_anchor, code_path, code_literal, note)
# 空 code_literal 表示只校验「文档里有这句」或「被引用文件存在」。
CLAIMS: list[tuple[str, str, str, str, str, str]] = [
    (
        "quickstart.desktop_entry",
        "docs/user/quickstart.md",
        "desktop_app.py",
        "desktop_app.py",
        "",
        "源码运行入口存在",
    ),
    (
        "quickstart.deepseek_key",
        "docs/user/quickstart.md",
        "DEEPSEEK_API_KEY",
        "config.py",
        'DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY"',
        "主模型 Key 的读取位置",
    ),
    (
        "quickstart.anthropic_key_optional",
        "docs/user/quickstart.md",
        "ANTHROPIC_API_KEY",
        "config.py",
        'ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY"',
        "可选通道 Key",
    ),
    (
        "quickstart.max_tokens_default",
        "docs/user/quickstart.md",
        "`BAZI_MAX_TOKENS`",
        "config.py",
        'MAX_TOKENS = int(os.environ.get("BAZI_MAX_TOKENS", "16384"))',
        "默认 16384",
    ),
    (
        "quickstart.temperature_default",
        "docs/user/quickstart.md",
        "`BAZI_TEMPERATURE`",
        "config.py",
        'DEFAULT_TEMPERATURE = float(os.environ.get("BAZI_TEMPERATURE", "0.3"))',
        "默认 0.3",
    ),
    (
        "quickstart.thinking_default",
        "docs/user/quickstart.md",
        "`DEEPSEEK_THINKING`",
        "config.py",
        'DEEPSEEK_THINKING = os.environ.get("DEEPSEEK_THINKING", "enabled")',
        "默认 enabled，值 enabled/disabled",
    ),
    (
        "quickstart.flash_cap",
        "docs/user/quickstart.md",
        "393216",
        "deepseek_profile.py",
        "FLASH_MAX_OUTPUT_TOKENS = 393216",
        "Flash 通道输出上限",
    ),
    (
        "quickstart.default_model",
        "docs/user/quickstart.md",
        "deepseek-flash",
        "deepseek_profile.py",
        'FLASH_MODEL = "deepseek-flash"',
        "默认模型名",
    ),
    (
        "quickstart.api_port",
        "docs/user/quickstart.md",
        "`BAZI_API_PORT`",
        "config.py",
        'API_PORT = int(os.environ.get("BAZI_API_PORT"',
        "端口可改",
    ),
    (
        "quickstart.user_data_dir",
        "docs/user/quickstart.md",
        "%LOCALAPPDATA%\\XuanJiZi",
        "user_data.py",
        "APP_DIR_NAME = 'XuanJiZi'",
        "用户数据目录名",
    ),
    (
        "quickstart.user_data_dir_windows",
        "docs/user/quickstart.md",
        "%LOCALAPPDATA%\\XuanJiZi",
        "user_data.py",
        "os.environ.get('LOCALAPPDATA')",
        "Windows 落盘位置",
    ),
    (
        "quickstart.backups_dir",
        "docs/user/quickstart.md",
        "backups/",
        "api_server.py",
        "'backups'",
        "服务端备份目录",
    ),
    (
        "quickstart.kb_build_flag",
        "docs/user/quickstart.md",
        "knowledge-base/bazi_kb.py --build",
        "knowledge-base/bazi_kb.py",
        "add_argument('--build'",
        "知识库构建命令",
    ),
    (
        "quickstart.pdf_no_model_call",
        "docs/user/quickstart.md",
        "不会再次调用模型",
        "api_server.py",
        "",
        "PDF 导出为本地渲染（说明性，代码侧无模型调用入口）",
    ),
    (
        "known_limitations.exists",
        "docs/user/quickstart.md",
        "docs/user/known-limitations.md",
        "docs/user/known-limitations.md",
        "",
        "限制清单被引用且存在",
    ),
    (
        "data_privacy.exists",
        "docs/user/quickstart.md",
        "docs/user/data-and-privacy.md",
        "docs/user/data-and-privacy.md",
        "",
        "隐私说明被引用且存在",
    ),
    (
        "data_privacy.local_storage",
        "docs/user/data-and-privacy.md",
        "默认数据库（Windows，含安装版）",
        "user_data.py",
        "def default_db_path",
        "本机存储位置有实现入口",
    ),
    (
        "data_privacy.local_storage_env_override",
        "docs/user/data-and-privacy.md",
        "BAZI_DB_PATH",
        "data_store.py",
        "os.environ.get('BAZI_DB_PATH')",
        "显式路径优先",
    ),
    (
        "data_privacy.delete_chart",
        "docs/user/data-and-privacy.md",
        "DELETE /api/charts/{chart_id}",
        "api_server.py",
        '@app.delete("/api/charts/{chart_id}")',
        "删除命盘端点",
    ),
    (
        "data_privacy.export_chart",
        "docs/user/data-and-privacy.md",
        "GET /api/charts/{chart_id}/export",
        "api_server.py",
        '@app.get("/api/charts/{chart_id}/export")',
        "导出端点",
    ),
    (
        "data_privacy.backup_endpoint",
        "docs/user/data-and-privacy.md",
        "POST /api/admin/backup",
        "api_server.py",
        '@app.post("/api/admin/backup")',
        "备份端点（落盘路径）",
    ),
    (
        "data_privacy.restore_endpoint",
        "docs/user/data-and-privacy.md",
        "POST /api/admin/restore",
        "api_server.py",
        '@app.post("/api/admin/restore")',
        "恢复端点（落盘路径）",
    ),
    (
        "data_privacy.ui_backup_wiring",
        "docs/user/data-and-privacy.md",
        "数据备份",
        "static/app.js",
        "/admin/backup/download",
        "桌面入口已接线备份下载",
    ),
    (
        "data_privacy.ui_restore_wiring",
        "docs/user/data-and-privacy.md",
        "数据备份",
        "static/app.js",
        "/admin/restore/upload",
        "桌面入口已接线恢复上传",
    ),
    (
        "data_privacy.delete_client",
        "docs/user/data-and-privacy.md",
        "DELETE /api/clients/{client_id}",
        "api_server.py",
        '@app.delete("/api/clients/{client_id}")',
        "删除命主端点",
    ),
    (
        "data_privacy.audit_endpoint",
        "docs/user/known-limitations.md",
        "versions、audit",
        "api_server.py",
        '@app.get("/api/admin/audit")',
        "审计接口存在（限制清单引用）",
    ),
    (
        "data_privacy.ui_entry_element",
        "docs/user/data-and-privacy.md",
        "数据备份",
        "templates/index.html",
        'id="data-tools-link"',
        "桌面入口按钮存在",
    ),
    (
        "known_limitations.p10_1_desktop_wired",
        "docs/user/known-limitations.md",
        "桌面端已接入",
        "static/app.js",
        "/admin/backup/download",
        "限制清单不得再称备份导出桌面未接入（R-P10-1 已关闭）",
    ),
    (
        "known_limitations.r19_fixed",
        "docs/user/known-limitations.md",
        "R-19 校验器主语归因缺口（已修复",
        "analysis_validator.py",
        "_ATTRIB_SOURCE_RE",
        "限制清单须反映 R-19 已修复",
    ),
    (
        "data_privacy.audit_resolved",
        "docs/user/data-and-privacy.md",
        "e54 关闭 R-P10-4",
        "api_server.py",
        '@app.get("/api/admin/audit")',
        "隐私说明不得再称无审计接口",
    ),
    (
        "p11_checklist.r126_payload_identity",
        "docs/user/p11-packaging-checklist.md",
        "491734fa99c3d858",
        "docs/acceptance/software-delivery/r13-2026-10-22/release-manifest.json",
        "491734fa99c3d858423f1712b1da914141eb851aea2f6b497512c0af5ef9febe",
        "安装记录里的载荷身份必须与发布清单一致（r126）",
    ),
    (
        "readme.api_port_default",
        "README.md",
        "`BAZI_API_PORT`",
        "config.py",
        'API_PORT = int(os.environ.get("BAZI_API_PORT", "8000"))',
        "README 的端口表与 config.py 默认值一致",
    ),
    (
        "readme.mcp_sse_transport",
        "README.md",
        "mcp_server.py --transport sse",
        "mcp_server.py",
        "choices=['stdio', 'sse']",
        "README 的 MCP 启动命令在 argparse 里存在",
    ),
    (
        "readme.docker_compose",
        "README.md",
        "docker-compose up --build",
        "docker-compose.yml",
        "",
        "README 引用的 compose 文件存在",
    ),
    (
        "known_limitations.session_fix_status",
        "docs/user/known-limitations.md",
        "修复状态（2026-11-09，e378）：源码已实现",
        "api_server.py",
        "httponly=True",
        "R-27 修复状态段与源码的 HttpOnly 会话实现绑定",
    ),
    (
        "known_limitations.mcp_default_host",
        "docs/user/known-limitations.md",
        "SSE **只接受本机回环**（默认 `127.0.0.1`，`localhost` 归一为 `127.0.0.1`）",
        "mcp_server.py",
        "mcp.settings.host = host",
        "R-28 事实（e506 裁定 A，e508 落地）：MCP SSE 只接受本机回环，改回全网卡就要同步改这段与门",
    ),
    (
        "readme.login_rate_limit",
        "README.md",
        "登录接口默认限流 10 次/60 秒",
        "config.py",
        "/api/auth/login:10,60",
        "README 的登录预算与限流默认值一致",
    ),
    (
        "readme.session_ttl",
        "README.md",
        "BAZI_SESSION_TTL",
        "api_server.py",
        'os.environ.get("BAZI_SESSION_TTL"',
        "README 的会话有效期变量名与代码读取的变量一致",
    ),
    (
        "readme.api_host",
        "README.md",
        "BAZI_API_HOST",
        "config.py",
        'os.environ.get("BAZI_API_HOST", "127.0.0.1")',
        "README 的监听地址变量名与代码默认值一致",
    ),
    (
        "p11_checklist.install_driver_flags",
        "docs/user/p11-packaging-checklist.md",
        "--expect-regkey no",
        "installer/install_driver.py",
        "'--expect-regkey'",
        "清单里的装卸驱动开关真实存在",
    ),
]


def check_claim(claim: tuple[str, str, str, str, str, str]) -> list[str]:
    claim_id, doc_rel, anchor, code_rel, literal, _note = claim
    problems: list[str] = []
    doc = ROOT / doc_rel
    code = ROOT / code_rel
    if not doc.exists():
        return [f"{claim_id}: 文档不存在 {doc_rel}"]
    if not code.exists():
        return [f"{claim_id}: 代码不存在 {code_rel}"]
    doc_text = doc.read_text(encoding="utf-8")
    if anchor not in doc_text:
        problems.append(f"{claim_id}: 文档 {doc_rel} 里找不到锚点 {anchor!r}")
    if literal:
        code_text = code.read_text(encoding="utf-8")
        if literal not in code_text:
            problems.append(f"{claim_id}: {code_rel} 里找不到证据 {literal!r}")
    return problems


def main() -> int:
    failures: list[str] = []
    for claim in CLAIMS:
        failures.extend(check_claim(claim))
    if failures:
        print(f"RESULT: FAIL ({len(failures)} issue(s))")
        for item in failures:
            print(f"[FAIL] {item}")
        return 1
    print("RESULT: PASS")
    print(f"claims_checked={len(CLAIMS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
