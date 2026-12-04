# 玄机子 Windows 安装器

普通用户（免管理员）安装包，使用 [Inno Setup](https://jrsoftware.org/isinfo.php) 构建。

## 构建

```powershell
# 1) 先构建应用目录（PyInstaller onedir）
python -m PyInstaller app.spec --noconfirm --distpath dist --workpath build

# 2) 构建安装器（需要 iscc 在 PATH；scoop install inno-setup 或官方安装）
python installer/build_installer.py --version 0.1.0 --build-id 20261023
```

产物：`dist/installer/XuanJiZi-Setup-<version>-<build-id>.exe` 与 `manifest.json`（含 setup/exe 的 SHA-256）。
构建脚本会先把 `dist/XuanJiZi` 暂存到 `build/installer-stage` 再压缩；受管环境偶发压缩句柄错误时会自动重新暂存并重试。

## 安装行为

- 默认目录：`%LOCALAPPDATA%\Programs\XuanJiZi`（当前用户，无需管理员）。
- 程序文件只写安装目录；**用户资料**在 `%LOCALAPPDATA%\XuanJiZi`（数据库、打包资源、临时文件、备份），由应用管理。
- 卸载**不删除** `%LOCALAPPDATA%\XuanJiZi`（资料保留）；需要彻底清除时由用户手动删除该目录。
- 安装器不包含 `.env`、真实用户库、日志或测试数据（只打包 `dist/XuanJiZi` 产物）。

## 受控环境测试变体

某些受控/沙箱环境禁止写入 `HKCU\...\Uninstall` 注册表键，安装会回滚失败。可用以下参数构建测试变体（不写卸载键，卸载程序仍生成，可从安装目录运行 `unins000.exe`）：

```powershell
python installer/build_installer.py --version 0.1.0 --build-id 20261023 \
  --no-uninstall-regkey --no-compression
```

`--no-compression` 用于规避压缩阶段的偶发句柄错误；该变体更大，不建议作为发布产物。发布产物应使用默认压缩与卸载注册表键，并在干净 Windows 上完成 Add/Remove Programs 卸载验证。
