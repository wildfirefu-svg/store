; 玄机子 Windows 安装器（Inno Setup 6/7）
; 目标：普通用户免管理员安装、卸载不删除 %LOCALAPPDATA%\XuanJiZi 用户资料。
; 构建：python installer\build_installer.py（先运行 PyInstaller app.spec 生成 dist\XuanJiZi）
;       该脚本先把产物暂存到 build\installer-stage，再调用 iscc，避免直接压缩被占用文件。

#define AppName "玄机子"
#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif
#ifndef BuildId
  #define BuildId "20261023"
#endif
#define Publisher "XuanJiZi"
#define AppId "{{8F3D2A1B-7C4E-4B59-9A20-6E1C5D2B7A44}"
#ifndef StageDir
  #define StageDir "..\build\installer-stage\XuanJiZi"
#endif

[Setup]
AppId={#AppId}
AppName={#AppName}
AppVersion={#AppVersion}-{#BuildId}
AppPublisher={#Publisher}
DefaultDirName={localappdata}\Programs\XuanJiZi
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist\installer
#ifdef NoUninstallRegKey
  #ifdef NoCompression
    #define NameSuffix "-noreg-nocomp"
  #else
    #define NameSuffix "-noreg"
  #endif
#else
  #ifdef NoCompression
    #define NameSuffix "-nocomp"
  #else
    #define NameSuffix ""
  #endif
#endif
OutputBaseFilename=XuanJiZi-Setup-{#AppVersion}-{#BuildId}{#NameSuffix}
#ifdef NoCompression
Compression=none
#else
Compression=lzma2
#endif
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\static\icons\xuanjizi.ico
UninstallDisplayIcon={app}\XuanJiZi.exe
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; 某些受控环境禁止写 HKCU 卸载键；构建测试变体时可跳过注册表键（卸载程序仍生成并可运行）。
#ifdef NoUninstallRegKey
CreateUninstallRegKey=no
#endif
; 用户数据位于 %LOCALAPPDATA%\XuanJiZi，安装目录只放程序文件
SetupLogging=yes

[Languages]
Name: "chinesesimp"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务："; Flags: unchecked

[Files]
Source: "{#StageDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\XuanJiZi.exe"
Name: "{group}\卸载 {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\XuanJiZi.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\XuanJiZi.exe"; Description: "启动 {#AppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; 只清理安装目录内部产物；%LOCALAPPDATA%\XuanJiZi（资料/资源/备份）由应用管理，卸载保留。
Type: filesandordirs; Name: "{app}\_internal"
